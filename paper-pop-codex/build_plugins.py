"""Codex compatibility plugin archives for local install; no remote submission."""
import argparse,json,zipfile
from pathlib import Path
import engine,build_packages

def build(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    raw=out/"project-bundles";build_packages.build(raw)
    for platform in ("youtube","instagram","complete"):
        name="paper-pop-"+platform
        manifest={"name":name,"version":"0.4.0","description":"PAPER POP: Korean academic branding and trend editorial workflows; local Codex Plus","skills":"./skills/","requires_local_executor":True}
        with zipfile.ZipFile(raw/(name+".zip")) as src,zipfile.ZipFile(out/(name+"-plugin.zip"),"w",zipfile.ZIP_DEFLATED) as dst:
            dst.writestr(name+"/.codex-plugin/plugin.json",json.dumps(manifest,ensure_ascii=False,indent=2))
            for path in src.namelist():
                if path.startswith(".agents/skills/"):
                    path2="skills/"+path.removeprefix(".agents/skills/")
                    # Keep project-local skills too, for opening the unpacked project without plugin install.
                    dst.writestr(name+"/"+path2,src.read(path))
                dst.writestr(name+"/"+path,src.read(path))
            dst.writestr(name+"/PLUGIN_SETUP.md","Open the unpacked directory as the Codex workspace; Python tools require this working directory. See docs/codex-local.md. Do not install both plugin and project skills simultaneously.")
        with zipfile.ZipFile(out/(name+"-plugin.zip")) as z:
            if z.testzip():raise ValueError("plugin zip integrity failure")
            names=z.namelist()
            expected=12 if platform=="complete" else 9
            if sum(x.startswith(name+"/skills/") and x.endswith("/SKILL.md") for x in names)!=expected:raise ValueError("plugin skill count mismatch")
    return out

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",default=str(engine.WORK/"plugins"));a=p.parse_args();print(build(a.out))
