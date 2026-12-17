from lab import build
from motion import *
from verify_fixture import audio
import numpy as np
def exercise():
    case,plate,ref=build()
    print(case,plate,ref,flush=True)
    root=RUNS/case
    src=Path(json.loads((root/'source.json').read_text())['path'])
    for args in ['conform flow '+plate,'transfer flow '+ref+' 75','handheld flow documentary 80 42 1 .4','handheld flow floating 85 123 1 .4 prores','steady flow 5 23']:
        r=run(case,['render',*args.split()])
        print(args,r['output'],r['peak_zoom'],r['synthetic'],flush=True)
        if 'alignment' in r:
            print(r['alignment'],flush=True)
            assert r['synthetic']==[15]
            assert all(i==j if i<15 or i>=31 else j in (i-1,i) for i,j in enumerate(r['alignment']['plate_frames']) if j is not None)
        if r['mode']=='transfer':assert r['peak_zoom']>1
        assert audio(src)==audio(root/r['output']/r['movie'])
    return case
if __name__=='__main__':exercise()
