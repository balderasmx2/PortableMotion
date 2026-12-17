"""Original pan across two drawn landscapes. Known holds, jitter and a hard cut."""
import cv2 as cv,numpy as np,subprocess,json
from pathlib import Path
def landscape(n):
    rng=np.random.default_rng(100+n)
    w,h=1400,520
    palette=[('#332e6b','#ff9778','#fff3ab',['#ba5870','#933e60','#602d52','#331e42']),('#142d58','#50d2ca','#f3fcff',['#328797','#245c7d','#193c60','#0d1b3d'])][n]
    def color(s):return list(bytes.fromhex(s[1:]))[::-1]
    a,b,sun,colors=palette
    img=np.tile(np.linspace(color(a),color(b),h,dtype=np.uint8)[:,None],(1,w,1))
    x=720 if not n else 540
    cv.circle(img,(x,188),77,color(sun),-1,cv.LINE_AA)
    for i in range(100):
        pt=(int(rng.integers(w)),int(rng.integers(180)))
        cv.circle(img,pt,1,color(sun),-1,cv.LINE_AA)
    for i,c in enumerate(colors):
        points=[(x,int(242+55*i+rng.integers(-55,45))) for x in range(0,w+70,65)]
        cv.fillPoly(img,[np.array(points+[(w,h),(0,h)])],color(c),lineType=cv.LINE_AA)
        for x in range(0,w,14):
            y=int(np.interp(x,*zip(*points)))
            r=int(rng.integers(4,12+i*2))
            if i>0:cv.fillConvexPoly(img,np.array([(x-r,y+10),(x,y-3*r),(x+r,y+10)]),color(c),cv.LINE_AA)
    for x in [330,830,1100]:
        cv.line(img,(x,122),(x,458),color(colors[-1]),5)
        for y in [144,160]:cv.line(img,(x-31,y),(x+31,y),color(colors[-1]),5)
        for off in [-25,25]:
            pts=[(x+off+k,140+int(55*np.sin(np.pi*k/500))) for k in range(501)]
            cv.polylines(img,[np.array(pts)],False,color(colors[-1]),2,cv.LINE_AA)
    return img
def build(out):
    out=Path(out);out.mkdir(exist_ok=False)
    rng=np.random.default_rng(315)
    p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24','-s','768x432','-r','24','-i','-','-f','lavfi','-i','sine=frequency=330:duration=6','-c:v','libx264','-crf','14','-pix_fmt','yuv420p','-c:a','aac',str(out/'Pan.mp4')],stdin=subprocess.PIPE)
    truth=[]
    for n in range(2):
        scene=landscape(n)
        for i in range(72):
            dx,dy=map(int,rng.integers(-5,6,2)) if n else (0,0)
            x=50+6*i+dx;y=45+dy
            hold=not n and i%4==1 and i>1
            if not hold:frame=scene[y:y+432,x:x+768].copy()
            p.stdin.write(frame.tobytes())
            truth.append(dict(frame=len(truth),hold=hold,dx=dx,dy=dy))
    p.stdin.close()
    if p.wait():raise RuntimeError('Fixture encode failed')
    (out/'truth.json').write_text(json.dumps(dict(cut=72,frames=truth)))
if __name__=='__main__':
    import sys
    build(sys.argv[1])
