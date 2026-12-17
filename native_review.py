"""Post-render inspection. Never change the locked case or its decisions."""
from pathlib import Path
import json,sys,tempfile,csv,re
import cv2 as cv
from motion import RUNS,sha,save
from engine import frames

def build(case,version):
    if not re.fullmatch(r'pm-[a-z0-9_-]{8}',case) or not re.fullmatch(r'(both|smooth)-[a-z0-9_-]{8}',version):
        raise ValueError('Expected a cadence repair case and version')
    root=RUNS/case
    events=list(map(json.loads,(root/'events.jsonl').read_text().splitlines()))
    if any(e['tool']=='invalidated' and e['result']['output']==version for e in events):
        raise ValueError('Invalidated version')
    r=next(e['result'] for e in events if e['tool']=='render' and e['result']['output']==version)
    meta=json.loads((root/'data.json').read_text())
    src=Path(json.loads((root/'source.json').read_text())['path'])
    dst=root/version/r['movie']
    with (dst.parent/'map.csv').open() as file:
        ids=[int(row['frame']) for row in csv.DictReader(file) if row['synthetic']=='True']
    if not ids or ids!=r['synthetic']:raise ValueError('Missing or inconsistent map')
    if sha(src)!=meta['sha256'] or sha(dst)!=r['sha256']:raise ValueError('Source or version changed')
    out=Path(tempfile.mkdtemp(dir=RUNS,prefix='native-'))
    print(out,flush=True)
    extra=r.get('extra_frames',[])
    details=dict(case=case,version=version,source=meta['sha256'],render=r['sha256'],meta=meta['meta'],
                 ids=ids,extra=extra,clearance=False,review='pending',frames={})
    save(out/'trace.json',json.dumps(details))
    def framefile(key,image):
        name=key+'.png'
        if not cv.imwrite(str(out/name),image,[cv.IMWRITE_PNG_COMPRESSION,1]):raise OSError(name)
        details['frames'][name]=sha(out/name)
    wanted={j for i in ids for j in [i-1,i,i+1]}
    for i,(a,b) in enumerate(zip(frames(src),frames(dst),strict=True)):
        if a.shape!=b.shape or a.shape[:2]!=(meta['meta']['height'],meta['meta']['width']):raise ValueError('Dimensions changed')
        if i in ids:framefile('source-'+str(i),a)
        if i in wanted:framefile('render-'+str(i),b)
    if i+1!=meta['summary']['frames'] or len(details['frames'])!=len(wanted)+len(ids):raise ValueError('Incomplete decode')
    if sha(src)!=meta['sha256'] or sha(dst)!=r['sha256']:raise ValueError('Media changed')
    details['decoded']=i+1
    save(out/'trace.json',json.dumps(details,indent=2))
    viewer(out,details)
    return out
def viewer(out,details):
    template=Path(__file__).with_name("native_review.html").read_text()
    save(out/"index.html",template.replace("__DATA__",json.dumps(details).replace("<",r"\u003c")))
if __name__=='__main__':build(*sys.argv[1:])
