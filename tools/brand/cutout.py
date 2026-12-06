"""cutout.py comp.jpg out.png cx,cy  -> bag only (largest component at the click), holes filled, soft edge, baked contact shadow"""
import os, sys, subprocess, numpy as np, cv2
src,out,pt=sys.argv[1],sys.argv[2],sys.argv[3]; cx,cy=map(int,pt.split(","))
T=os.environ.get("LIFTSUBJECT", "liftsubject")  # a subject-lift CLI (Apple Vision): in.jpg out.png at:x,y
img=cv2.imread(src); H,W=img.shape[:2]
subprocess.run([T,src,"/tmp/_cut.png",f"at:{cx/W:.4f},{cy/H:.4f}"],capture_output=True)
m=cv2.imread("/tmp/_cut.png",cv2.IMREAD_UNCHANGED)[...,3]
b=(m>110).astype(np.uint8)
n,lab,st,_=cv2.connectedComponentsWithStats(b); k=lab[cy,cx] or 1+np.argmax(st[1:,4])
bag=(lab==k).astype(np.uint8)
# fill holes
inv=bag.copy()*255; ff=np.zeros((H+2,W+2),np.uint8); cv2.floodFill(inv,ff,(0,0),255); bag=((bag*255)|cv2.bitwise_not(inv))>0
bag=bag.astype(np.uint8)
# open to drop beans touching the base, then keep the biggest blob again
bag=cv2.morphologyEx(bag,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(41,41)))
n,lab,st,_=cv2.connectedComponentsWithStats(bag); bag=(lab==1+np.argmax(st[1:,4])).astype(np.uint8)
import os
if os.environ.get('SAVEMASK'): cv2.imwrite(os.environ['SAVEMASK'], bag*255)
if os.environ.get('CLIP'):
    clip=cv2.imread(os.environ['CLIP'],0)>0; clip=cv2.dilate(clip.astype(np.uint8),np.ones((7,7),np.uint8))>0; bag=(bag>0)&clip; bag=bag.astype(np.uint8)
# soft alpha: use Vision's soft alpha inside, 1px erode, 0.7px feather
alpha=np.where(bag>0, np.maximum(m.astype(np.float32)/255.0, 0), 0)
alpha=cv2.erode(alpha,np.ones((3,3),np.uint8)); alpha=cv2.GaussianBlur(alpha,(0,0),0.7)
x,y,w,h=cv2.boundingRect(bag)
# contact shadow: flattened ellipse under the base + soft ambient
pad=int(h*0.06); sh=np.zeros((H+2*pad,W+2*pad),np.float32)
base_y=y+h+pad; cxs=x+w//2+pad
cv2.ellipse(sh,(cxs,base_y-int(h*0.012)),(int(w*0.50),int(h*0.022)),0,0,360,1.0,-1)
sh=cv2.GaussianBlur(sh,(0,0),h*0.010)*0.42
amb=np.zeros_like(sh); cv2.ellipse(amb,(cxs+int(w*0.03),base_y-int(h*0.01)),(int(w*0.50),int(h*0.035)),0,0,360,1.0,-1); amb=cv2.GaussianBlur(amb,(0,0),h*0.025)*0.16
shadow=np.clip(sh+amb,0,0.7)
A=np.zeros_like(sh); A[pad:pad+H,pad:pad+W]=alpha
RGB=np.zeros((H+2*pad,W+2*pad,3),np.float32); RGB[pad:pad+H,pad:pad+W]=img.astype(np.float32)/255.0
# composite subject over shadow (shadow is black with alpha)
outA=A+shadow*(1-A); outRGB=(RGB*A[...,None])/np.maximum(outA[...,None],1e-4)
x0,y0=x,y; x1,y1=x+w+2*pad,y+h+2*pad
crop=np.dstack([outRGB,outA])[y0:y1,x0:x1]
cv2.imwrite(out,(np.clip(crop,0,1)*255).astype(np.uint8))
print(out, crop.shape)
