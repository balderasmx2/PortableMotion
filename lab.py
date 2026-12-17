"""Original single-shot reference exercise. Build and register it from the CLI."""
from pathlib import Path
import json,subprocess,tempfile
import numpy as np
from fixture import landscape
from motion import create,run,RUNS

def build():
    RUNS.mkdir(exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='lab-',dir=RUNS))
    base=landscape(1)
    truth=list(range(48))
    plate=truth.copy()
    plate.remove(15)
    plate.insert(30,30)
    for name,order in [('Original',truth),('Plate',plate),('Handheld',truth)]:
        def sample(k):
            x=50+10*k
            y=42
            if name=='Handheld':
                x+=round(4*np.sin(k*.31));y+=round(5*np.cos(k*.4))
            image=base[y:y+432,x:x+768].copy()
            if name=='Plate':image=image[:,:,[2,1,0]]
            return image.tobytes()
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','768x432','-r','24','-i','-','-f','lavfi','-i','sine=frequency=330:duration=2','-c:v','libx264','-crf','13','-pix_fmt','yuv420p','-c:a','aac',str(out/(name+'.mp4'))],input=b''.join(map(sample,order)),check=True)
    (out/'truth.json').write_text(json.dumps(plate))
    case,ref,donor=[create(out/(k+'.mp4')).name for k in ('Original','Plate','Handheld')]
    for r in [ref,donor]:run(case,['reference',r])
    return case,ref,donor
if __name__=='__main__':print('Original, plate, movement:',*build())
