"""Bounded 2D camera paths. Rotation is in degrees, translation in output pixels."""
import math
import cv2 as cv
import numpy as np
from engine import frames

PRESETS={'locked':(0,0),'subtle':(.003,.16),'documentary':(.007,.38),
         'action':(.013,.68),'floating':(.005,.12),'custom':(.006,.4)}

def transfer(path, count, lock=False):
    prev=None
    motion=[]
    for f in frames(path):
        im=cv.cvtColor(cv.resize(f,(480,270)),cv.COLOR_BGR2GRAY)
        if prev is not None:
            corners=cv.goodFeaturesToTrack(prev,300,.01,7)
            if corners is None or len(corners)<12:raise ValueError('Too few reference features')
            q,ok,err=cv.calcOpticalFlowPyrLK(prev,im,corners,None)
            mask=(ok.ravel()==1)&(err.ravel()<24)
            if mask.sum()<12:raise ValueError('Reference tracking failed')
            a,good=cv.estimateAffinePartial2D(corners[mask],q[mask],ransacReprojThreshold=1.6)
            if a is None or good.sum()<12 or good.mean()<.55:raise ValueError('No dominant reference movement')
            x,y=a@np.array([240,135,1])-np.array([240,135])
            motion.append([x/480,y/270,math.degrees(math.atan2(-a[1,0],a[0,0]))])
        prev=im
    if len(motion)<4:raise ValueError('Reference too short')
    curve=np.cumsum(np.vstack([[0.,0.,0.],motion]),axis=0)
    if lock:return -curve
    # Subtract the linear pan, leaving the handheld component.
    curve-=np.linspace(curve[0],curve[-1],len(curve))
    t=np.linspace(0,len(curve)-1,count)
    return np.stack([np.interp(t,np.arange(len(curve)),v) for v in curve.T],axis=1)

def camera_path(rows,meta,fps,profile,strength,seed,rate,roll,reference=None):
    w,h=meta['width'],meta['height']
    if not (0<=strength<=200 and 0<=seed<=999999 and .1<=rate<=4 and 0<=roll<=2):
        raise ValueError('Camera controls out of range')
    if reference:
        path=transfer(reference,len(rows),profile=='locked')*(1 if profile=='locked' else strength/100)
    else:
        amp,rot=PRESETS[profile]
        if profile=='custom':rot=roll
        rng=np.random.default_rng(seed)
        t=np.arange(len(rows))/fps
        if profile=='floating':rate*=.28
        # A slow sway with smaller, faster operator corrections.
        path=np.zeros((len(t),3))
        for freq,gain in [(.29,.75),(.67,.38),(1.32,.18),(2.7,.09),(4.9,.035)]:
            phase=t[:,None]*2*np.pi*freq*rate*rng.uniform(.85,1.15,3)+rng.uniform(0,2*np.pi,3)
            path+=np.sin(phase)*gain
        path*=np.array([amp,amp*1.4,rot])*strength/100
    path[:,:2]*=[w,h]
    if not np.isfinite(path).all() or np.max(np.abs(path[:,2]))>4:raise ValueError('Excess rotation. Lower intensity.')
    def margin(p):
        x,y,r=map(abs,p);a=math.radians(r)
        return max((w+2*x)*math.cos(a)/w+(h+2*y)*math.sin(a)/w,
                   (h+2*y)*math.cos(a)/h+(w+2*x)*math.sin(a)/h)
    z=max(map(margin,path))
    if z>1:z+=4/min(w,h)
    if z>1.14:raise ValueError('Crop exceeds 14%. Lower intensity or use a steadier reference.')
    for row,(x,y,r) in zip(rows,path):
        row.update(dx=float(x),dy=float(y),angle=float(r),zoom=float(z))

def warp(image,row):
    if row['zoom']==1:return image
    h,w=image.shape[:2]
    matrix=cv.getRotationMatrix2D(((w-1)/2,(h-1)/2),row['angle'],row['zoom'])
    matrix[:,2]+=[row['dx'],row['dy']]
    return cv.warpAffine(image,matrix,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
