"""Export a silent quarter-speed inspection copy from a verified render."""
from pathlib import Path
import json, re, subprocess, tempfile, sys
from fractions import Fraction
import cv2 as cv
import numpy as np
from engine import frames
from motion import RUNS, sha, check_times

def export(case_id, version):
    if not re.fullmatch(r'pm-[a-z0-9_-]{8}',case_id):raise ValueError('Bad case')
    case=RUNS/case_id
    data=json.loads((case/'data.json').read_text())
    events=map(json.loads,(case/'events.jsonl').read_text().splitlines())
    render=next(e['result'] for e in events if e['tool']=='render' and e['result']['output']==version)
    if not re.fullmatch(r'(both|smooth|steady)-[a-z0-9_-]{8}',version):raise ValueError('Invalid render')
    src=Path(json.loads((case/'source.json').read_text())['path'])
    dst=case/version/('motion.mov' if render.get('movie')=='motion.mov' else 'motion.mp4')
    def verify():
        if sha(src)!=data['sha256'] or sha(dst)!=render['sha256'] or render['source_id']!=data['source_id']:
            raise ValueError('Source or render changed')
    verify()
    folder=Path(tempfile.mkdtemp(dir=case,prefix='proof-'))
    out=folder/'review.mp4'
    fps=data['meta']['fps']
    command=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s','1600x900','-r',fps,'-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
    rows=data['rows'];rebuilt=set(render['synthetic'])
    lime=(120,255,188);red=(75,58,255);amber=(85,190,255);muted=(176,163,148);white=(248,248,244)
    trace=dict(case=case_id,version=version,source_id=data['source_id'],source_sha256=data['sha256'],render_sha256=render['sha256'],command=command,speed=.25,clearance=False,status='pending')
    def save():(folder/'trace.json').write_text(json.dumps(trace,indent=2))
    save()
    try:
        with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
            for row,orig,fixed in zip(rows,frames(src),frames(dst),strict=True):
                i=row['frame'];image=np.full((900,1600,3),(21,17,14),np.uint8)
                def text(x,y,s,size=.8,color=white,weight=2):
                    cv.putText(image,s,(x,y),cv.FONT_HERSHEY_SIMPLEX,size,color,weight,cv.LINE_AA)
                text(42,67,'PORTABLE  /  MOTION',1,lime)
                text(1000,65,'FRAME REVIEW     /     0.25x     /     NO AUDIO',.68,muted)
                text(42,146,'Original',1.3)
                text(816,146,dict(both='Cadence + stabilization',smooth='Cadence repair',steady='Stabilization',conform='Conformed plate',transfer='Motion transfer',handheld='Camera look')[render['mode']],1.22)
                h,w=orig.shape[:2];s=min(744/w,422/h)
                for x,im in [(40,orig),(816,fixed)]:
                    tile=cv.resize(im,(round(w*s),round(h*s)),interpolation=cv.INTER_AREA)
                    y=180+(422-len(tile))//2;l=x+(744-tile.shape[1])//2
                    image[y:y+len(tile),l:l+tile.shape[1]]=tile
                if row['dip']:cv.rectangle(image,(40,180),(783,601),red if row['repair'] else amber,9)
                if i in rebuilt:cv.rectangle(image,(816,180),(1559,601),lime,7)
                text(42,660,'F%04d    %.3f s'%(i,i/float(Fraction(fps))),.88)
                if row['dip']:text(425,660,'CADENCE FLAG' if row['repair'] else 'REVIEW ONLY',.82,red if row['repair'] else amber)
                text(816,660,'REBUILT' if i in rebuilt else 'STABILIZED' if render['mode'] in ('both','steady') and row['zoom']>1 and render.get('range',[0,len(rows)])[0]<=i<=render.get('range',[0,len(rows)])[1] else 'NO SYNTHESIS',.82,lime if i in rebuilt else muted)
                for r in rows:
                    x=42+round(1513*r['frame']/len(rows))
                    cv.line(image,(x,715),(x,752),red if r['repair'] else amber if r['dip'] else white if r['cut'] else (65,57,49),max(1,min(7,1100//len(rows))))
                x=42+round(1513*i/len(rows));cv.line(image,(x,700),(x,767),lime,4)
                text(42,828,'SOURCE  /  '+data['source_id']+'      '+str(len(rows))+' frames',.68,muted)
                text(816,828,render['engine']+'     /     '+str(len(rebuilt))+' frames rebuilt',.68,lime)
                proc.stdin.write(image.tobytes()*4)
        if proc.returncode or check_times(out,fps)!=4*len(rows):raise ValueError('Invalid review output')
        verify();trace.update(status='verified',sha256=sha(out),frames=4*len(rows))
    except Exception as e:
        trace.update(status='failed',error=str(e));raise
    finally:save()
    return out
if __name__=='__main__':print(export(*sys.argv[1:]))
