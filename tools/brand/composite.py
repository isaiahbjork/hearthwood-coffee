"""Warp a designed label onto a bag photo, lit by the bag's own shading.
usage: composite.py photo.jpg label.png out.jpg "x,y x,y x,y x,y" [u0,v0,u1,v1]
quad = the OLD label's TL TR BR BL in the photo; extents are in old-label units (0..1)."""
import sys, numpy as np, cv2
photo, labelp, out, quad = sys.argv[1:5]
ext = [float(v) for v in (sys.argv[5] if len(sys.argv)>5 and sys.argv[5] != "-" else "-0.06,-0.07,1.03,1.07").split(",")]
STRIPE = [float(v) for v in (sys.argv[6] if len(sys.argv)>6 else "-0.04,0.17").split(",")]
img = cv2.imread(photo).astype(np.float32)/255.0
lab = cv2.imread(labelp, cv2.IMREAD_UNCHANGED).astype(np.float32)/255.0
if lab.shape[2]==3: lab=np.dstack([lab, np.ones(lab.shape[:2],np.float32)])
Q = np.float32([[float(a) for a in p.split(",")] for p in quad.split()])
Hu = cv2.getPerspectiveTransform(np.float32([[0,0],[1,0],[1,1],[0,1]]), Q)
u0,v0,u1,v1 = ext
corners_u = np.float32([[u0,v0],[u1,v0],[u1,v1],[u0,v1]]).reshape(-1,1,2)
dst = cv2.perspectiveTransform(corners_u, Hu).reshape(-1,2)
lh, lw = lab.shape[:2]
Hl = cv2.getPerspectiveTransform(np.float32([[0,0],[lw,0],[lw,lh],[0,lh]]), dst)
H, W = img.shape[:2]
# supersample the warp for clean edges
S=2
Hs = np.diag([S,S,1]).astype(np.float64) @ Hl
warp = cv2.warpPerspective(lab, Hs, (W*S, H*S), flags=cv2.INTER_AREA if False else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0,0,0,0))
warp = cv2.resize(warp, (W,H), interpolation=cv2.INTER_AREA)
import os as _o
if _o.environ.get('BLUR'): warp = cv2.GaussianBlur(warp,(0,0),float(_o.environ['BLUR']))
a = warp[...,3:4]
import os
if os.environ.get('OCCLUDE'):
    hsv0=cv2.cvtColor((img*255).astype(np.uint8),cv2.COLOR_BGR2HSV)
    occ=((hsv0[...,0]>=5)&(hsv0[...,0]<=28)&(hsv0[...,1]>48)).astype(np.uint8)
    occ=cv2.morphologyEx(occ,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    occ=cv2.GaussianBlur(occ.astype(np.float32),(0,0),1.2)[...,None]
    a=a*(1-np.clip(occ*1.4,0,1))
# shading from the photo: remove old print (inpaint), blur, normalise to paper white
gray = cv2.cvtColor((img*255).astype(np.uint8), cv2.COLOR_BGR2GRAY)
hsv = cv2.cvtColor((img*255).astype(np.uint8), cv2.COLOR_BGR2HSV)
region = (a[...,0] > 0.001).astype(np.uint8)
region = cv2.dilate(region, np.ones((25,25),np.uint8))
smooth = cv2.medianBlur(gray, 31)
printmask = (((smooth.astype(int) - gray.astype(int)) > 10) | (hsv[...,1] > 38)) & (region>0)
printmask = cv2.dilate(printmask.astype(np.uint8)*255, np.ones((7,7),np.uint8))
clean = cv2.inpaint((img*255).astype(np.uint8), printmask, 9, cv2.INPAINT_TELEA)
cg = cv2.cvtColor(clean, cv2.COLOR_BGR2GRAY).astype(np.float32)/255.0
# rebuild shading under the old stripe: rectify, interpolate across the stripe along u, warp back
RS=(900,1200); U0,U1,V0,V1=-0.15,1.15,-0.12,1.12
Hr = cv2.getPerspectiveTransform(cv2.perspectiveTransform(np.float32([[U0,V0],[U1,V0],[U1,V1],[U0,V1]]).reshape(-1,1,2),Hu).reshape(-1,2), np.float32([[0,0],[RS[0],0],[RS[0],RS[1]],[0,RS[1]]]))
rect = cv2.warpPerspective(cg, Hr, RS, flags=cv2.INTER_LINEAR)
ux=lambda u:int(round((u-U0)/(U1-U0)*RS[0]))
a0,a1=ux(STRIPE[0]),ux(STRIPE[1])
w=np.linspace(0,1,a1-a0)[None,:]
lv=np.median(rect[:,a0-8:a0],axis=1)[:,None]; rv=np.median(rect[:,a1:a1+8],axis=1)[:,None]
rect[:,a0:a1]=lv*(1-w)+rv*w
back = cv2.warpPerspective(rect, np.linalg.inv(Hr), (W,H), flags=cv2.INTER_LINEAR)
inq = cv2.warpPerspective(np.ones(RS[::-1],np.float32), np.linalg.inv(Hr), (W,H))>0.5
cg = np.where(inq, back, cg)
cg = cv2.GaussianBlur(cg, (0,0), 7)
vals = cg[region>0]
white = np.percentile(vals, 92)
shade = np.clip(cg/white, 0.35, 1.06)[...,None]
# fine paper grain from the original (high-pass), only a touch
cgr = cv2.cvtColor(clean, cv2.COLOR_BGR2GRAY).astype(np.float32)/255.0
hp = np.clip(cgr - cv2.GaussianBlur(cgr,(0,0),2), -0.04, 0.04)[...,None]
rgb = warp[...,:3]*shade + hp*0.6
# a faint sheen: lift highlights where the bag is brightest
rgb = np.clip(rgb + np.clip(shade-1.0,0,1)*0.25, 0, 1)
outimg = img*(1-a) + rgb*a
cv2.imwrite(out, (np.clip(outimg,0,1)*255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
cv2.imwrite(out.replace(".jpg","-mask.png"), printmask)
print("label quad", dst.round(1).tolist())
