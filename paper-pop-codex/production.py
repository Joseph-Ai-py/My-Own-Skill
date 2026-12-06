"""Deterministic platform deliverables and local media. No external LLM/TTS API."""
import argparse, hashlib, json, math, re, shutil, subprocess
from pathlib import Path
import engine

def require_valid(doc):
    err=engine.validate(doc)
    if err: raise ValueError("; ".join(err))

def timecode(t, srt=False):
    ms=round(t*1000); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); s,ms=divmod(ms,1000)
    return f"{h:02d}:{m:02d}:{s:02d}{',' if srt else '.'}{ms:03d}"

def timeline(items,seconds):
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0 or not items: raise ValueError("invalid duration/items")
    if any(not isinstance(x.get("text"),str) or not x["text"].strip() for x in items): raise ValueError("empty narration")
    weights=[max(1,len(re.sub(r"\s","",x["text"]))) for x in items]
    total=sum(weights); pos=0; result=[]
    for i,(item,w) in enumerate(zip(items,weights)):
        end=seconds if i==len(items)-1 else pos+seconds*w/total
        result.append({"start":round(pos,3),"end":round(end,3),"narration":item["text"],"claim_ids":item.get("claim_ids",[])})
        pos=end
    return result

def package(doc,out,platform):
    require_valid(doc)
    if platform not in ("instagram","youtube"): raise ValueError("unknown platform")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    items=doc["public_items"]
    # Generated text is supplied by Codex; this module does not invent research.
    seconds=30 if platform=="instagram" else 45
    rows=timeline(items,seconds)
    citation=doc.get("citation_copy","DRAFT")
    meta={"platform":platform,"status":"DRAFT_FOR_EDITOR","title":items[0]["text"],"caption":"\n\n".join(x["text"] for x in items)+"\n\n"+citation,
          "timeline_estimated":True,"sources":[x["doi"] for x in doc["sources"]],"duration":seconds,"timeline":rows,
          "thumbnail_copy":items[0]["text"],"chapters":[{"time":r["start"],"title":r["narration"]} for r in rows],"source_sha256":hashlib.sha256(json.dumps(doc,ensure_ascii=False,sort_keys=True).encode()).hexdigest()}
    engine.write(out/"package.json",meta)
    (out/"captions.srt").write_text("\n\n".join(f'{i}\n{timecode(r["start"],True)} --> {timecode(r["end"],True)}\n{r["narration"]}' for i,r in enumerate(rows,1))+"\n",encoding="utf-8")
    if platform=="instagram": engine.render(doc,out/"carousel.html")
    return meta

def _wrap(draw,text,font,width):
    """Prefer Korean whitespace boundaries; split a single oversized token only."""
    result=[]
    for para in text.splitlines() or [""]:
        line=""
        for word in para.split():
            candidate=(line+" "+word).strip()
            if draw.textlength(candidate,font=font)<=width:
                line=candidate;continue
            if line:result.append(line);line=""
            if draw.textlength(word,font=font)<=width:line=word;continue
            for char in word:
                if line and draw.textlength(line+char,font=font)>width:
                    result.append(line);line=char
                else:line+=char
        result.append(line)
    return "\n".join(result)

def png(doc,out,font_path,size=(1080,1350)):
    require_valid(doc)
    from PIL import Image, ImageDraw, ImageFont
    if not Path(font_path).is_file(): raise ValueError("Korean-capable font required")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    w,h=size
    if (w,h) not in ((1080,1350),(1080,1920),(1920,1080),(1280,720)): raise ValueError("unsupported canvas")
    paths=[]
    for i,item in enumerate(doc["public_items"],1):
        im=Image.new("RGB",(w,h),"#D9F650" if i==1 else "#F2F0E7");d=ImageDraw.Draw(im)
        margin=round(w*.085)
        header=ImageFont.truetype(str(font_path),max(20,round(w*.033)))
        d.text((margin,margin),f"PAPER POP.  /  {i:02d}",font=header,fill="#171717")
        citation=doc.get("citation_copy","DRAFT")
        footer=_wrap(d,citation,header,w-2*margin)
        box=d.multiline_textbbox((0,0),footer,font=header,spacing=8)
        fh=box[3]-box[1]
        if fh>h*.20: raise ValueError("citation too long")
        fy=h-margin-fh
        for fs in range(round(w*.064),max(22,round(w*.032))-1,-2):
            f=ImageFont.truetype(str(font_path),fs)
            body=_wrap(d,item["text"],f,w-2*margin)
            b=d.multiline_textbbox((0,0),body,font=f,spacing=18)
            bh=b[3]-b[1]
            if bh<fy-2*margin-80: break
        else: raise ValueError("text overflow")
        d.multiline_text((margin,margin+100),body,font=f,fill="#171717",spacing=18)
        d.multiline_text((margin,fy),footer,font=header,fill="#171717",spacing=8)
        path=out/f"{i:02d}.png";im.save(path)
        with Image.open(path) as chk:
            chk.verify()
        paths.append(path)
    return paths

def probe(path):
    if not shutil.which("ffprobe"): raise RuntimeError("ffprobe unavailable")
    r=subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)],check=True,capture_output=True,text=True)
    return json.loads(r.stdout)

def video(images,out,seconds,audio=None):
    if not shutil.which("ffmpeg"): raise RuntimeError("ffmpeg unavailable")
    if type(seconds) not in (int,float) or not math.isfinite(seconds) or seconds<=0 or not images: raise ValueError("invalid duration")
    out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    paths=[Path(p).resolve() for p in images]
    if any(not p.is_file() for p in paths): raise ValueError("missing image")
    # Use fixed file list and shell-free command. Refuse unsafe concat paths.
    if any(re.search(r"['\r\n\\]",str(p)) for p in paths): raise ValueError("unsafe concat path")
    concat=out.with_suffix(".concat.txt")
    concat.write_text("".join(f"file '{p.as_posix()}'\nduration {seconds/len(paths):.6f}\n" for p in paths)+f"file '{paths[-1].as_posix()}'\n",encoding="utf-8")
    args=["ffmpeg","-nostdin","-y","-v","error","-f","concat","-safe","0","-i",str(concat)]
    if audio:
        if not Path(audio).is_file(): raise ValueError("audio missing")
        streams=probe(audio)["streams"]
        if not any(s["codec_type"]=="audio" for s in streams): raise ValueError("no audio stream")
        args+=["-i",str(audio),"-map","0:v:0","-map","1:a:0","-af","apad","-c:a","aac"]
    else: args+=["-an"]
    args+=["-t",str(seconds),"-r","24","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    subprocess.run(args,check=True,capture_output=True)
    report=probe(out);vs=next(s for s in report["streams"] if s["codec_type"]=="video")
    duration=float(report["format"]["duration"])
    if abs(duration-seconds)>.3: raise ValueError("video duration mismatch")
    return {"status":"MEDIA_DRAFT","path":str(out),"duration":duration,"size":[vs["width"],vs["height"]],"audio":any(s["codec_type"]=="audio" for s in report["streams"]),"sha256":hashlib.sha256(out.read_bytes()).hexdigest()}

def speech(text,out,model):
    # Offline Piper installation and Korean voice model must be supplied by user.
    if not shutil.which("piper") or not Path(model).is_file(): raise RuntimeError("local Piper and licensed Korean model required")
    if not text.strip(): raise ValueError("empty speech")
    subprocess.run(["piper","--model",str(model),"--output_file",str(out)],input=text,text=True,check=True,capture_output=True)
    return probe(out)

def main():
    p=argparse.ArgumentParser();p.add_argument("file");p.add_argument("out");p.add_argument("--platform",choices=["instagram","youtube"],required=True);p.add_argument("--font");p.add_argument("--video",action="store_true");p.add_argument("--audio");p.add_argument("--seconds",type=float)
    a=p.parse_args();doc=engine.read(a.file);out=Path(a.out);meta=package(doc,out,a.platform)
    if a.font:
        paths=png(doc,out/"png",a.font)
        meta["png_count"]=len(paths)
        if a.video:
            frames=png(doc,out/"frames",a.font,(1080,1920))
            meta["video"]=video(frames,out/"vertical.mp4",a.seconds or meta["duration"],a.audio)
        if a.platform=="youtube": png({**doc,"public_items":doc["public_items"][:1]},out/"thumbnail",a.font,(1280,720))
    elif a.video: raise ValueError("font required for video")
    engine.write(out/"manifest.json",meta)
    print(json.dumps({"status":meta["status"],"manifest":str(out/"manifest.json")},ensure_ascii=False))
if __name__=="__main__": main()
