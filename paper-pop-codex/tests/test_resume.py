import tempfile, unittest
from pathlib import Path
import engine, resume

class ResumeTests(unittest.TestCase):
    def test_empty(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(resume.inspect(t)["next"], "discover")
    def test_changed_artifact(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"artifact"; p.write_text("one")
            engine.checkpoint("discover", p, t)
            self.assertEqual(resume.inspect(t)["next"], "review")
            p.write_text("two")
            self.assertEqual(resume.inspect(t)["next"], "discover")
    def test_all(self):
        with tempfile.TemporaryDirectory() as t:
            for stage in resume.STAGES:
                p = Path(t)/(stage+".txt"); p.write_text(stage)
                engine.checkpoint(stage,p,t)
            self.assertIsNone(resume.inspect(t)["next"])
    def test_budget(self):
        c=engine.read(engine.ROOT/"config/budget.json")
        self.assertTrue(resume.preflight(c,28000)["allowed"])
        self.assertFalse(resume.preflight(c,28001)["allowed"])
        self.assertFalse(resume.preflight(c,1,2)["allowed"])
        self.assertFalse(resume.preflight(c,1)["quota_verified"])
    def test_unsafe(self):
        c=engine.read(engine.ROOT/"config/budget.json"); c["paid_api_allowed"]=True
        with self.assertRaises(ValueError): resume.preflight(c,1)
