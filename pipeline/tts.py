import json, subprocess, sys, wave, numpy as np
SR=44100; import os
VOICE=os.environ.get("PIPER_VOICE", os.path.expanduser("~/voices/de_DE-thorsten-high.onnx"))
S=json.load(open("script.json")); SPEED=float(sys.argv[1]) if len(sys.argv)>1 else 1.12
GAP=0.3; t=0.0; out=[]
for i,s in enumerate(S):
    raw=f"r{i}.wav"
    subprocess.run([sys.executable,"-m","piper","-m",VOICE,"-f",raw],input=s["t"].encode(),check=True,capture_output=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",raw,"-af",f"silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,atempo={SPEED},aresample={SR}","-ac","1",f"v{i}.wav"],check=True)
    with wave.open(f"v{i}.wav") as w: d=w.getnframes()/SR
    out.append({"start":round(t,3),"dur":round(d,3)}); t+=d+GAP
json.dump({"lines":out,"voice_end":round(t-GAP,3)},open("timing.json","w"),indent=0)
print("voice end",round(t-GAP,2))
