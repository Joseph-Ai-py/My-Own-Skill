import copy, json, os, shutil, tempfile, unittest, zipfile
from pathlib import Path
import engine, production, notion_sync, analytics, research, build_packages

class MockTransport:
    def __init__(self):self.rows=[];self.pages={"allowed":{"id":"allowed"}};self.calls=0
    def schema(self,ds):return {"DOI":"rich_text","Title":"title","User Note":"rich_text"}
    def query_exact(self,ds,prop,key):return copy.deepcopy([r for r in self.rows if r["properties"].get(prop)==key])
    def create(self,ds,values):self.calls+=1;self.rows.append({"id":"row"+str(self.calls),"properties":dict(values)})
    def update(self,id,values):self.calls+=1;next(r for r in self.rows if r["id"]==id)["properties"].update(values)
    def fetch(self,id):return self.pages[id]

def conf():return {"read_page_ids":["allowed"],"write_data_source_ids":["ds"],"mapping":{"research":{"data_source_id":"ds","unique_property":"DOI","fields":{"title":"Title","note":"User Note"},"agent_owned_properties":["Title"]}}}
def rec(title="one"):return {"key":"10.1234/A","values":{"title":title}}
def fixture():return engine.read(engine.ROOT/"examples/content.synthetic.json")

class Extended(unittest.TestCase):
    def test_sync_idempotence(self):
        t=MockTransport()
        for _ in range(3):
            p=notion_sync.prepare(conf(),"research",rec(),t)
            self.assertEqual(notion_sync.apply(conf(),"research",rec(),p,notion_sync.digest(p),t)["status"],"verified")
        self.assertEqual(len(t.rows),1);self.assertEqual(t.calls,1)
    def test_conflict(self):
        t=MockTransport();p=notion_sync.prepare(conf(),"research",rec(),t);t.create("ds",{"DOI":"10.1234/a","Title":"other"})
        with self.assertRaises(notion_sync.SyncError):notion_sync.apply(conf(),"research",rec(),p,notion_sync.digest(p),t)
    def test_duplicate(self):
        t=MockTransport()
        for _ in range(2):t.create("ds",{"DOI":"10.1234/a","Title":"x"})
        with self.assertRaises(notion_sync.SyncError):notion_sync.prepare(conf(),"research",rec(),t)
    def test_owned(self):
        t=MockTransport();r=rec();r["values"]["note"]="overwrite"
        with self.assertRaises(notion_sync.SyncError):notion_sync.prepare(conf(),"research",r,t)
    def test_context(self):
        t=MockTransport();self.assertEqual(len(notion_sync.context(conf(),["allowed","allowed"],t)),1)
        with self.assertRaises(notion_sync.SyncError):notion_sync.context(conf(),["other"],t)
    def test_approval_hash(self):
        t=MockTransport();p=notion_sync.prepare(conf(),"research",rec(),t)
        with self.assertRaises(notion_sync.SyncError):notion_sync.apply(conf(),"research",rec(),p,"fake",t)
    def test_update_preserves_user(self):
        t=MockTransport();t.create("ds",{"DOI":"10.1234/a","Title":"old","User Note":"keep"})
        p=notion_sync.prepare(conf(),"research",rec(),t);notion_sync.apply(conf(),"research",rec(),p,notion_sync.digest(p),t)
        self.assertEqual(t.rows[0]["properties"]["User Note"],"keep")
    def test_write_uncertain(self):
        t=MockTransport();p=notion_sync.prepare(conf(),"research",rec(),t)
        def bad(*args):raise TimeoutError()
        t.create=bad;self.assertEqual(notion_sync.apply(conf(),"research",rec(),p,notion_sync.digest(p),t)["status"],"pending_sync")
    def test_rank(self):self.assertEqual(research.rank(dict(evidence=100,relevance=100,method=100,story=100,freshness=100)),100)
    def test_gate(self):self.assertEqual(research.review_gate({"access":"abstract_only"})["status"],"DRAFT_ONLY")
    def test_trend(self):self.assertEqual(research.trend_gate([])["status"],"insufficient_data")
    def test_packages(self):
        with tempfile.TemporaryDirectory() as d:
            for platform in ("instagram","youtube"):
                p=Path(d)/platform;m=production.package(fixture(),p,platform)
                self.assertEqual(m["status"],"DRAFT_FOR_EDITOR");self.assertTrue((p/"captions.srt").is_file())
                self.assertEqual(m["timeline"][-1]["end"],m["duration"])
    def test_png_video(self):
        font=os.environ.get("PAPER_POP_FONT")
        if not font:self.skipTest("set PAPER_POP_FONT for render integration")
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);images=production.png(fixture(),p/"png",font)
            self.assertEqual(len(images),8)
            frames=production.png(fixture(),p/"frames",font,(1080,1920))
            r=production.video(frames,p/"video.mp4",2)
            self.assertEqual(r["size"],[1080,1920]);self.assertFalse(r["audio"]);self.assertAlmostEqual(r["duration"],2,places=1)
    def test_engagement(self):self.assertEqual(analytics.engagement({"saves":5,"reach":100})["save_rate_reach"],5)
    def test_missing_reach(self):self.assertIsNone(analytics.engagement({"saves":5,"views":100})["save_rate_reach"])
    def test_comparison(self):
        t=dict(id="target",account="a",format="reel",age_hours=24,traffic="organic",views=100)
        rows=[{**t,"id":str(i),"views":10} for i in range(10)]
        self.assertEqual(analytics.matched_relative(t,rows)["ratio"],10)
    def test_retention(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"r.csv";p.write_text("seconds,retention_percent\n0,100\n10,80\n20,78\n")
            self.assertEqual(analytics.retention(p)[0]["drop_percentage_points"],20)
    def test_zip(self):
        if (engine.ROOT/"bundle.json").exists():self.skipTest("build all platform bundles from the complete checkout")
        with tempfile.TemporaryDirectory() as d:
            build_packages.build(d)
            for platform,count in (("youtube",9),("instagram",9),("complete",12)):
                with zipfile.ZipFile(Path(d)/f"paper-pop-{platform}.zip") as z:
                    self.assertEqual(sum(x.endswith("/SKILL.md") for x in z.namelist()),count);self.assertIsNone(z.testzip())

if __name__=="__main__":unittest.main()
