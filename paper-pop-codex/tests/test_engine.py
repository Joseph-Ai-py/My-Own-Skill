import copy, tempfile, unittest
from pathlib import Path
import engine

def draft():
    return {"status":"DRAFT","synthetic":True,"sources":[{"doi":"10.1234/example","access":"metadata_only","update_status":"unknown","study_design":"survey"}],"claims":[{"id":"C1","doi":"10.1234/example","locator":"synthetic fixture","text":"가상 주장","kind":"result","causal_level":"association"}],"public_items":[{"text":"가상 예시 & <test>","claim_ids":["C1"]} for _ in range(8)],"citation_copy":"가상 예시 / 게시 금지"}

class Tests(unittest.TestCase):
    def test_doi(self): self.assertEqual(engine.doi("https://doi.org/10.1234/ABC"),"10.1234/abc")
    def test_hook(self): self.assertEqual(engine.hook([90,85,30,90,85,80]),58)
    def test_bad_hook(self):
        with self.assertRaises(ValueError): engine.hook([float("nan")]*6)
    def test_relative(self): self.assertEqual(engine.relative(30,[10]*10)["ratio"],3)
    def test_insufficient(self): self.assertEqual(engine.relative(30,[1]*9)["status"],"insufficient_data")
    def test_zero(self): self.assertEqual(engine.relative(30,[0]*10)["status"],"insufficient_data")
    def test_draft(self): self.assertEqual(engine.validate(draft()),[])
    def test_ready(self):
        d=draft();d["status"]="READY_FOR_HUMAN_REVIEW";self.assertTrue(engine.validate(d))
    def test_retracted(self):
        d=draft();d["sources"][0]["update_status"]="retracted";self.assertTrue(engine.validate(d))
    def test_causal(self):
        d=draft();d["claims"][0]["causal_level"]="causal";self.assertTrue(engine.validate(d))
    def test_unknown_claim(self):
        d=draft();d["public_items"][0]["claim_ids"]=["bad"];self.assertTrue(engine.validate(d))
    def test_malformed(self):
        d=draft();d["public_items"]=None;self.assertTrue(engine.validate(d))
    def test_render(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"a.html";self.assertEqual(engine.render(draft(),p)["slides"],8);self.assertIn("&lt;test&gt;",p.read_text(encoding="utf-8"))
    def test_cache(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"db";engine.cache_put("x",{"a":1},p);engine.cache_put("x",{"a":2},p);self.assertEqual(engine.cache_get("x",p),{"a":2})
    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"x";p.write_text("hello");r=engine.checkpoint("review",p,Path(t)/"cp");self.assertEqual(len(r["sha256"]),64)
    def test_notion_guard(self):
        with self.assertRaises(ValueError): engine.notion_plan({},"research",{"key":"10.1234/a"})
    def test_notion_plan_only(self):
        c={"write_data_source_ids":["id"],"mapping":{"research":{"data_source_id":"id","unique_property":"DOI","fields":{"title":"Title"}}}}
        self.assertEqual(engine.notion_plan(c,"research",{"key":"10.1234/A"})["status"],"PLAN_ONLY")
    def test_discover(self):
        x={"DOI":"10.1234/a","title":["fixture"]};r=engine.discover("brand",fetch=lambda _:{"message":{"items":[x,x]}});self.assertEqual(len(r["candidates"]),1)
    def test_skill_count(self):
        paths=list((engine.ROOT/".agents/skills").glob("*/SKILL.md"));self.assertEqual(len(paths), engine.read(engine.ROOT/"bundle.json")["skill_count"] if (engine.ROOT/"bundle.json").exists() else 12)
        for p in paths: self.assertIn("name: "+p.parent.name,p.read_text(encoding="utf-8"))

if __name__=="__main__": unittest.main()
