"""Build deterministic local skill bundles; not a marketplace plugin."""
import argparse, zipfile
from pathlib import Path
import engine

def build(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    root=engine.ROOT
    skills=list((root/".agents/skills").iterdir())
    common=[p for p in skills if not p.name.startswith(("pp-youtube","pp-instagram"))]
    for platform in ("youtube","instagram","complete"):
        chosen=skills if platform=="complete" else common+[p for p in skills if p.name.startswith("pp-"+platform)]
        paths=[root/n for n in ("README.md","AGENTS.md",".gitignore","engine.py","resume.py","notion_sync.py","production.py","research.py","analytics.py","build_packages.py","narrated.py","uat_drafts.py","build_plugins.py","usage.py","platform_uat.py","requirements-render.txt")]
        paths+=list((root/"docs").glob("*.md"))+[p for p in (root/"config").glob("*.json") if not p.name.endswith(".local.json")]
        paths+=list((root/"tests").glob("*.py"))+list((root/"examples").rglob("*.json"))
        paths+= [f for p in chosen for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts]
        target=out/f"paper-pop-{platform}.zip"
        with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED) as z:
            z.writestr("bundle.json", '{"platform":"'+platform+'","skill_count":'+str(len(chosen))+ '}')
            for f in sorted(set(paths)):
                if f.is_file():z.write(f,f.relative_to(root))
        with zipfile.ZipFile(target) as z:
            if z.testzip():raise ValueError("zip integrity failure")
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",default=str(engine.WORK/"dist"));a=p.parse_args();print(build(a.out))
