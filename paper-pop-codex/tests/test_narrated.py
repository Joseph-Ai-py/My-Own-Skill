import os, tempfile, unittest
from pathlib import Path
import engine, narrated

class Narrated(unittest.TestCase):
    def test_real_drafts(self):
        paths=list((engine.ROOT/"examples/paper-drafts").glob("*.json"))
        self.assertEqual(len(paths),5)
        for p in paths:
            d=engine.read(p);self.assertEqual(engine.validate(d),[]);self.assertEqual(d["status"],"DRAFT")
            d["status"]="READY_FOR_HUMAN_REVIEW";self.assertTrue(engine.validate(d))
    def test_speech_and_sync(self):
        font=os.environ.get("PAPER_POP_FONT")
        if not font:self.skipTest("font not configured")
        doc=engine.read(engine.ROOT/"examples/content.synthetic.json")
        doc["public_items"]=doc["public_items"][:2]
        with tempfile.TemporaryDirectory() as tmp:
            r=narrated.build(doc,Path(tmp),font,"horizontal")
            self.assertTrue(r["audio"]);self.assertEqual(r["size"],[1920,1080]);self.assertEqual(r["status"],"DRAFT_ONLY")
            self.assertAlmostEqual(r["duration"],r["timeline"][-1]["end"],delta=.25)
