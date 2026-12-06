"""Render Korean draft narration with local eSpeak NG; measured slide/audio timing."""
import argparse, json, math, re, shutil, subprocess, wave
from pathlib import Path
import engine, production

def speak(text,path):
    if not shutil.which("espeak-ng"): raise RuntimeError("install espeak-ng locally")
    if not text.strip():raise ValueError("empty narration")
    subprocess.run(["espeak-ng","-v","ko","-s","165","-w",str(path),"--stdin"],input=text,text=True,check=True,capture_output=True)
    with wave.open(str(path),"rb") as w:
        if w.getnframes()<=0 or w.getframerate()<=0:raise ValueError("empty audio")
        return w.getnframes()/w.getframerate()

def join_wav(paths,out):
    with wave.open(str(out),"wb") as target:
        expected=None
        for p in paths:
            with wave.open(str(p),"rb") as source:
                params=(source.getnchannels(),source.getsampwidth(),source.getframerate(),source.getcomptype())
                if expected is None:
                    expected=params;target.setnchannels(params[0]);target.setsampwidth(params[1]);target.setframerate(params[2]);target.setcomptype(params[3],"not compressed")
                elif params!=expected:raise ValueError("audio format mismatch")
                target.writeframes(source.readframes(source.getnframes()))

def build(doc,out,font,layout="vertical"):
    production.require_valid(doc)
    if layout not in ("vertical","horizontal"):raise ValueError("invalid layout")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    size=(1080,1920) if layout=="vertical" else (1920,1080)
    frame_doc={**doc,"public_items":[{**item,"text":item.get("display_text",item["text"])} for item in doc["public_items"]]}
    frames=production.png(frame_doc,out/"frames",font,size)
    clips=[];rows=[];pos=0
    for i,item in enumerate(doc["public_items"],1):
        clip=out/f"voice-{i:02d}.wav";duration=speak(item["text"],clip)
        clips.append(clip);rows.append({"start":pos,"end":pos+duration,"narration":item["text"],"claim_ids":item["claim_ids"]});pos+=duration
    audio=out/"narration.wav";join_wav(clips,audio)
    concat=out/"frames.concat.txt"
    paths=[p.resolve() for p in frames]
    if any(re.search(r"['\r\n\\]",str(p)) for p in paths):raise ValueError("unsafe path")
    concat.write_text("".join(f"file '{p.as_posix()}'\nduration {r['end']-r['start']:.9f}\n" for p,r in zip(paths,rows))+f"file '{paths[-1].as_posix()}'\n",encoding="utf-8")
    srt=out/"captions.srt"
    srt.write_text("\n\n".join(f'{i}\n{production.timecode(r["start"],True)} --> {production.timecode(r["end"],True)}\n{r["narration"]}' for i,r in enumerate(rows,1))+"\n",encoding="utf-8")
    video=out/"narrated.mp4"
    subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-f","concat","-safe","0","-i",str(concat),"-i",str(audio),"-map","0:v:0","-map","1:a:0","-t",f"{pos:.9f}","-r","24","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p","-c:a","aac","-movflags","+faststart",str(video)],check=True,capture_output=True)
    streams=production.probe(video)
    v=next(s for s in streams["streams"] if s["codec_type"]=="video")
    a=next(s for s in streams["streams"] if s["codec_type"]=="audio")
    actual=float(streams["format"]["duration"])
    if [v["width"],v["height"]]!=list(size) or abs(actual-pos)>.25 or abs(float(a.get("duration",actual))-pos)>.25:raise ValueError("media timing/dimensions mismatch")
    report={"status":"DRAFT_ONLY","layout":layout,"size":list(size),"duration":actual,"audio":True,"tts":"espeak-ng ko, draft robotic voice; listen before publication","timeline":rows,"video":str(video),"subtitle":str(srt),"format_note":"actual duration; not forced to 30/45 seconds or long-form target","human_qa":"pending","chapters":[{"seconds":round(r["start"],3),"title":doc["public_items"][i].get("display_text",r["narration"])} for i,r in enumerate(rows)]}
    engine.write(out/"narrated-manifest.json",report)
    return report

def main():
    p=argparse.ArgumentParser();p.add_argument("file");p.add_argument("out");p.add_argument("--font",required=True);p.add_argument("--layout",choices=["vertical","horizontal"],default="vertical")
    a=p.parse_args();r=build(engine.read(a.file),a.out,a.font,a.layout);print(json.dumps({k:r[k] for k in ("status","layout","duration","audio")},ensure_ascii=False))
if __name__=="__main__":main()
