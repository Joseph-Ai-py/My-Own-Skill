import json,tempfile,unittest,zipfile
from pathlib import Path
import engine,usage,build_plugins

class ReleaseTools(unittest.TestCase):
    def test_usage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"trace.jsonl";p.write_text("\n".join(json.dumps(x) for x in [{"type":"item.completed","item":{"text":"private"}},{"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":30,"output_tokens":20}}]))
            r=usage.summarize(p);self.assertEqual(r["uncached_input_tokens"],70);self.assertIsNone(r["quota_remaining"]);self.assertNotIn("private",json.dumps(r))
    def test_no_usage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"t";p.write_text('{"type":"turn.completed"}\n');self.assertFalse(usage.summarize(p)["measured"])
    def test_plugin(self):
        if (engine.ROOT/"bundle.json").exists():self.skipTest("complete repository required")
        with tempfile.TemporaryDirectory() as d:
            build_plugins.build(d)
            for platform,count in (("youtube",9),("instagram",9),("complete",12)):
                name="paper-pop-"+platform
                with zipfile.ZipFile(Path(d)/(name+"-plugin.zip")) as z:
                    m=json.loads(z.read(name+"/.codex-plugin/plugin.json"));self.assertEqual(m["skills"],"./skills/");self.assertEqual(sum(x.startswith(name+"/skills/") and x.endswith("/SKILL.md") for x in z.namelist()),count)
                    self.assertFalse(any("notion.local.json" in x or "/workspace/" in x for x in z.namelist()))
