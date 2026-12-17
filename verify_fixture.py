from motion import *
from engine import cv,step,frames
import numpy as np
def audio(p):
    return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-vn','-c:a','copy','-f','hash','-hash','sha256','-'],text=True).strip()
def spread(p):
    # Variation around the constant pan in shot 2. Exclude the cut.
    last=None;vectors=[]
    for i,frame in enumerate(frames(p)):
        if i<72:continue
        g=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        if last is not None:vectors.append(step(last,g,1)[1:3])
        last=g
    return round(float(np.linalg.norm(np.std(vectors,axis=0))),3)
def verify(c):
    src=Path(json.loads((c/'source.json').read_text())['path'])
    truth=json.loads((src.parent/'truth.json').read_text())
    meta=probe(src);a=audio(src)
    report=dict(input_jitter_px=spread(src),audio=a,versions=[])
    for event in map(json.loads,(c/'events.jsonl').read_text().splitlines()):
        if event['tool']!='render':continue
        r=event['result'];p=c/r['output']/r.get('movie','motion.mp4')
        assert probe(p)==meta and check_times(p,meta['fps'])==144 and audio(p)==a
        assert r['after']['cuts']==[truth['cut']]
        assert r['synthetic']==([] if r['mode'] not in ('both','smooth') else [e['frame'] for e in truth['frames'] if e['hold'] and r.get('range',[0,143])[0]<=e['frame']<=r.get('range',[0,143])[1]])
        report['versions'].append(dict(version=r['output'],jitter_px=spread(p),audio_match=True))
    if not report['versions']:raise ValueError('No results')
    print(json.dumps(report));save(c/'verification.json',json.dumps(report,indent=2))
if __name__=='__main__':verify(Path(sys.argv[1]))
