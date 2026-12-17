"""Shot-local cadence and translation analysis. First frame is zero."""
import numpy as np
import cv2 as cv
from pathlib import Path
import os,sys
cv.setNumThreads(4)
def step(a,b,scale):
    diff=float(cv.absdiff(a,b).mean())
    if diff<0.4:return [diff,0.,0.,1.,0.,False]
    p=cv.goodFeaturesToTrack(a,320,.01,7,blockSize=5)
    if p is None or len(p)<8:return [diff,0.,0.,0.,0.,diff>14]
    q,ok,err=cv.calcOpticalFlowPyrLK(a,b,p,None,winSize=(21,21),maxLevel=3)
    valid=(ok.ravel()==1)&(err.ravel()<22)
    v=(q-p).reshape(-1,2)[valid]
    if len(v)<8:return [diff,0.,0.,0.,0.,diff>14]
    m=np.median(v,axis=0)
    conf=float((np.linalg.norm(v-m,axis=1)<1.65).sum()/len(p))
    speed=float(np.percentile(np.linalg.norm(v,axis=1),95)/scale)
    return [diff,float(m[0]/scale),float(m[1]/scale),conf,speed,bool(diff>50 or (diff>14 and conf<.28))]
def plan(steps,w,h):
    n=len(steps)
    a=np.asarray(steps,float)
    borders=[0]+[i for i in range(1,n) if steps[i][5]]+[n]
    rows=[]
    for i,(diff,x,y,confidence,speed,cut) in enumerate(steps):
        low=0<i<n-1 and diff<min(1.8,.28*min(a[i-1,0],a[i+1,0])) and min(a[i-1,0],a[i+1,0])>1.5
        safe=low and not cut and not steps[i+1][5] and a[i+1,4]<w*.068 and a[i+1,3]>.18
        rows.append(dict(frame=i,delta=round(diff,4),confidence=round(confidence,3),fast=speed>=w*.068,cut=bool(cut),dip=bool(low),repair=bool(safe),dx=0.,dy=0.,zoom=1.))
    for lo,hi in zip(borders,borders[1:]):
        hits={i for i in range(lo,hi) if rows[i]['repair'] and rows[i]['delta']<.55}
        periodic=set()
        for k in hits:
            for period in range(2,25):
                if k+period in hits and k+2*period in hits:
                    periodic.update([k,k+period,k+2*period])
        for j in range(lo,hi):rows[j]['repair']=j in periodic
        if hi-lo<6:continue
        flow=a[lo:hi,1:3].copy(); flow[0]=0
        for j in range(1,len(flow)-1):
            if rows[j+lo]['repair']:flow[j:j+2]=flow[j:j+2].mean(axis=0)
        good=(a[lo:hi,3]>=.5)&(a[lo:hi,4]<w*.068)
        good[0]=True
        # Break the trajectory where there is no reliable global translation.
        boundaries=[0]+[int(i) for i in np.flatnonzero(~good)]+[hi-lo]
        for start,end in zip(boundaries,boundaries[1:]):
            if end-start<6:continue
            pos=np.cumsum(flow[start:end],axis=0)
            t=np.arange(len(pos))
            smoothed=[]
            for k in t:
                idx=abs(t-k)<=8
                X=np.column_stack((np.ones(idx.sum()),t[idx]-k))
                weight=np.exp(-.5*((t[idx]-k)/4.)**2)[:,None]
                smoothed.append(np.linalg.lstsq(X*weight,pos[idx]*weight,rcond=None)[0][0])
            shift=np.array(smoothed)-pos
            if np.sqrt((shift**2).sum(axis=1).mean())<max(.6,w/1300):continue
            z=float(np.max(np.abs(shift)/[w,h]))
            shift*=min(1.,.034/max(z,.00001))
            for i,(dx,dy) in enumerate(shift,lo+start):
                rows[i].update(dx=round(float(dx),3),dy=round(float(dy),3))
        z=max(max(abs(r['dx'])/w,abs(r['dy'])/h) for r in rows[lo:hi])
        if z:
            for r in rows[lo:hi]:r['zoom']=round(1/(1-2*z-4/min(w,h)),6)
    return rows

def frames(src):
    c=cv.VideoCapture(str(src))
    c.set(cv.CAP_PROP_ORIENTATION_AUTO,0)
    try:
        while True:
            ok,frame=c.read()
            if not ok:break
            yield frame
    finally:c.release()
def analyze(src):
    prev=None;steps=[];history=[];returns={}
    for f in frames(src):
        h,w=f.shape[:2]; scale=min(1.,640/w)
        im=cv.cvtColor(cv.resize(f,None,fx=scale,fy=scale,interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
        thumb=cv.resize(im,(160,90),interpolation=cv.INTER_AREA)
        if len(history)==2 and cv.absdiff(thumb,history[0]).mean()<1.5 and cv.absdiff(thumb,history[1]).mean()>3:
            score=similarity_metrics(thumb,history[0])
            if score['ssim']>.99 and score['phash_distance']<=6:returns[len(steps)]=score
        history=(history+[thumb])[-2:]
        steps.append([0.,0.,0.,1.,0.,False] if prev is None else step(prev,im,scale));prev=im
    if len(steps)<3:raise ValueError('At least three readable frames required')
    rows=plan(steps,w,h)
    for i,score in returns.items():
        if not rows[i]['cut'] and not rows[i-1]['cut']:rows[i]['return_match']=score
    return rows
def steady(frame,r):
    z=r['zoom']
    if z==1:return frame
    h,w=frame.shape[:2]
    M=np.array([[z,0,(1-z)*w/2+r['dx']*z],[0,z,(1-z)*h/2+r['dy']*z]])
    return cv.warpAffine(frame,M,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
def flow_mid(a,b):
    h,w=a.shape[:2];s=min(1,900/w)
    x,y=[cv.cvtColor(cv.resize(im,None,fx=s,fy=s),cv.COLOR_BGR2GRAY) for im in (a,b)]
    dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    grid=np.stack(np.meshgrid(np.arange(w),np.arange(h)),axis=2).astype('float32')
    def warp(f,p,q):
        field=cv.resize(dis.calc(p,q,None),(w,h))*(.5/s)
        return cv.remap(f,grid-field,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    return cv.addWeighted(warp(a,x,y),.5,warp(b,y,x),.5,0)
def rife():
    import torch
    if not torch.cuda.is_available():raise RuntimeError('CUDA unavailable. Choose flow.')
    root=Path(os.environ.get('RIFE_HOME',Path.home()/'Practical-RIFE')).resolve()
    sys.path.insert(0,str(root))
    from train_log.IFNet_HDv3 import IFNet
    net=IFNet()
    state=torch.load(root/'train_log/flownet.pkl',map_location='cpu',weights_only=True)
    net.load_state_dict({k.removeprefix('module.'):v for k,v in state.items() if k.removeprefix('module.') in net.state_dict()},strict=True)
    net.eval().cuda()
    @torch.inference_mode()
    def mid(a,b):
        h,w=a.shape[:2]
        t=torch.from_numpy(np.concatenate((a,b),axis=2)).permute(2,0,1)[None].cuda().float()/255.
        t=torch.nn.functional.pad(t,(0,-w%64,0,-h%64),mode='replicate')
        out=net(t,.5,[16,8,4,2,1])[2][-1][0,:,:h,:w]
        if not torch.isfinite(out).all():raise ValueError('Invalid RIFE output')
        return out.permute(1,2,0).mul(255).round().clamp(0,255).byte().cpu().numpy()
    return mid

def flag_sheet(previous,current,following,path):
    """Compare decoded source frames before any preview compression."""
    a,b=[cv.cvtColor(x,cv.COLOR_BGR2GRAY) for x in (previous,current)]
    delta=cv.absdiff(a,b)
    ratio=100*float(np.count_nonzero(delta>32))/delta.size
    diff=cv.cvtColor(cv.convertScaleAbs(delta,alpha=12),cv.COLOR_GRAY2BGR)
    width=320
    size=(width,max(1,round(width*current.shape[0]/current.shape[1])))
    strip=np.hstack([cv.resize(x,size,interpolation=cv.INTER_AREA)
                     for x in (previous,current,diff,following)])
    if not cv.imwrite(str(path),strip,[cv.IMWRITE_JPEG_QUALITY,91]):
        raise OSError('Could not write frame evidence')
    return dict(**similarity_metrics(cv.resize(a,(160,90),interpolation=cv.INTER_AREA),cv.resize(b,(160,90),interpolation=cv.INTER_AREA)),changed_pct=round(ratio,5),identical=bool(np.array_equal(previous,current)))

def make_evidence(src,rows,case):
    targets={r['frame'] for r in rows if r['dip']}
    if not targets:return
    previous=current=None
    for i,f in enumerate(frames(src)):
        if i-1 in targets:
            rows[i-1].update(flag_sheet(previous,current,f,case/f'flag-{i-1}.jpg'))
            targets.remove(i-1)
            if not targets:break
        previous,current=current,f
    if targets:raise ValueError('Missing source frame evidence')

def similarity_metrics(a,b):
    """Small grayscale proxies. Extra evidence only, never a repair trigger."""
    def bits(im):
        v=cv.dct(cv.resize(im,(32,32)).astype(np.float32))[:8,:8].flatten()[1:]
        return v>np.median(v)
    x,y=a.astype(np.float32),b.astype(np.float32)
    def blur(v):return cv.GaussianBlur(v,(11,11),1.5)
    mx,my=blur(x),blur(y)
    vx,vy=blur(x*x)-mx*mx,blur(y*y)-my*my
    cov=blur(x*y)-mx*my
    score=((2*mx*my+6.5025)*(2*cov+58.5225))/((mx*mx+my*my+6.5025)*(vx+vy+58.5225))
    return dict(phash_distance=int(np.count_nonzero(bits(a)!=bits(b))),ssim=round(float(score.mean()),5))

def tiled_mid(left,right,mid):
    """Bound model memory on UHD inputs. Crossfade overlapping tile estimates."""
    h,w=left.shape[:2]
    if w*h<=960*540:return mid(left,right)
    def anchors(n,tile):
        last=max(0,n-tile)
        return np.linspace(0,last,1+int(np.ceil(last/(tile-128))),dtype=int)
    total=np.zeros((h,w,3),np.float32)
    weight=np.zeros((h,w,1),np.float32)
    for y in anchors(h,512):
        for x in anchors(w,768):
            region=np.s_[y:y+512,x:x+768]
            patch=mid(left[region],right[region])
            ph,pw=patch.shape[:2]
            def ramp(n,offset,limit):
                a=np.ones(n,np.float32)
                if offset:a[:64]=np.linspace(0,1,64)
                if offset+n<limit:a[-64:]=np.linspace(1,0,64)
                return a
            k=(ramp(ph,y,h)[:,None]*ramp(pw,x,w)[None,:])[:,:,None]
            total[region]+=patch*k
            weight[region]+=k
    return np.rint(total/weight).clip(0,255).astype(np.uint8)
