"""Frame Fixer adapter. Conform a second plate onto the primary shot's timeline."""
import numpy as np
import cv2
from engine import frames
from sync import sync

# Adapted from offline-frame-fixer/frame_fixer/structure.py, Apache 2.0.
def signature(gray: np.ndarray) -> np.ndarray:
    g = gray.astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    # local contrast normalisation: removes grading / exposure / style tone differences
    mu = cv2.GaussianBlur(g, (0, 0), 6)
    sd = np.sqrt(cv2.GaussianBlur((g - mu) ** 2, (0, 0), 6)) + 4.0
    g = (g - mu) / sd
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.GaussianBlur(np.sqrt(gx * gx + gy * gy), (0, 0), 1.5)
    v = mag.ravel()
    v = v - v.mean()
    n = np.linalg.norm(v)
    return (v / n if n > 1e-6 else v).astype(np.float32)


def signatures(src):
    return np.stack([signature(cv2.cvtColor(cv2.resize(f,(192,108),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2GRAY)) for f in frames(src)])

def match(original,plate,n,m):
    if max(n,m)>900 or min(n,m)<10:raise ValueError('Use one shot of 10–900 frames per input')
    a,b=signatures(original),signatures(plate)
    if len(a)!=n or len(b)!=m:raise ValueError('Incomplete source or plate')
    result=sync(b,a)
    if min(result.score)<.4 or np.median(result.score)<.65 or np.median(np.subtract(result.score,result.second))<.035:
        raise ValueError('Weak or ambiguous structure. Check the plate manually.')
    selected=[None]*n
    for i,j in enumerate(result.mapping):
        if selected[j] is None or result.score[i]>result.score[selected[j]]:selected[j]=i
    missing=[i for i,x in enumerate(selected) if x is None]
    if any(i in (0,n-1) or selected[i-1] is None for i in missing):
        raise ValueError('Missing edge or consecutive frames. Trim or repair the plate first.')
    return dict(plate_frames=selected,missing=missing,events=result.events,median_score=float(np.median(result.score)))

def aligned(plate,mapping,interpolate):
    it=enumerate(frames(plate))
    prev=None
    gap=False
    for index in mapping:
        if index is None:
            gap=True
            continue
        image=next((f for i,f in it if i==index),None)
        if image is None:raise ValueError('Plate decode failed')
        if gap:yield interpolate(prev,image)
        yield image
        prev=image
        gap=False
