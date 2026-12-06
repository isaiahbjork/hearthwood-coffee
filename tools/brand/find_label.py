"""find_label.py photo.jpg cx,cy topx,topy [ratio]  -> prints old-label quad TL TR BR BL
cx,cy: a point on the bag (selects the Vision instance); topx,topy: a point toward the bag's top (clip end)."""
import sys, subprocess, numpy as np, cv2, os, tempfile
photo=sys.argv[1]; cx,cy=map(float,sys.argv[2].split(",")); tx,ty=map(float,sys.argv[3].split(","))
ratio=float(sys.argv[4]) if len(sys.argv)>4 else 0.738
T=os.environ.get("LIFTSUBJECT", "liftsubject")  # a subject-lift CLI (Apple Vision): in.jpg out.png at:x,y
tmp=tempfile.mktemp(suffix=".png")
img=cv2.imread(photo); H,W=img.shape[:2]
r=subprocess.run([T,photo,tmp,f"at:{cx/W:.4f},{cy/H:.4f}"],capture_output=True,text=True)
m=cv2.imread(tmp,cv2.IMREAD_UNCHANGED)
if m is None or m.shape[2]<4:
    r=subprocess.run([T,photo,tmp,"all"],capture_output=True,text=True); m=cv2.imread(tmp,cv2.IMREAD_UNCHANGED)
a=(m[...,3]>127).astype(np.uint8)
# keep the component containing the click
n,lab,st,_=cv2.connectedComponentsWithStats(a)
k=lab[int(cy),int(cx)]
if k==0: k=1+np.argmax(st[1:,4])
bag=(lab==k).astype(np.uint8)
# fill holes
ff=bag.copy()*255; h2,w2=ff.shape; msk=np.zeros((h2+2,w2+2),np.uint8); inv=ff.copy(); cv2.floodFill(inv,msk,(0,0),255); bagf=(ff|cv2.bitwise_not(inv))>0
gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(int); hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV)
med=np.median(gray[bagf])
ink=(((gray<med-35) if os.environ.get("SATONLY") is None else False)|(hsv[...,1]>45))&bagf
ink=cv2.morphologyEx(ink.astype(np.uint8)*255,cv2.MORPH_OPEN,np.ones((21,21),np.uint8))
n,lab2,st2,_=cv2.connectedComponentsWithStats(ink)
best=None
for i in range(1,n):
    ys,xs=np.where(lab2==i)
    if len(xs)<800: continue
    rect=cv2.minAreaRect(np.column_stack([xs,ys]).astype(np.float32))
    (w,h)=rect[1]; el=max(w,h)/max(1,min(w,h))
    if el>4 and (best is None or len(xs)>best[0]): best=(len(xs),rect)
if best is None: print("no stripe found"); sys.exit(1)
rect=best[1]; box=cv2.boxPoints(rect)
c=np.array(rect[0]); w,h=rect[1]
# long axis
e1=box[1]-box[0]; e2=box[2]-box[1]
d=e1 if np.linalg.norm(e1)>np.linalg.norm(e2) else e2
L=np.linalg.norm(d); d=d/L; ws=min(np.linalg.norm(e1),np.linalg.norm(e2))
if np.dot(d,np.array([tx,ty])-c)>0: d=-d   # d points DOWN (away from top)
nrm=np.array([-d[1],d[0]])
ys,xs=np.where(bagf); bc=np.array([xs.mean(),ys.mean()])
if np.dot(nrm,bc-c)<0: nrm=-nrm
TL=c-d*L/2-nrm*ws/2; BL=c+d*L/2-nrm*ws/2; TR=TL+nrm*L*ratio; BR=BL+nrm*L*ratio
print(" ".join(f"{p[0]:.0f},{p[1]:.0f}" for p in (TL,TR,BR,BL)))
os.remove(tmp)
