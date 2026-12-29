import numpy as np, sys
from PIL import Image
from scipy import ndimage
IMG=sys.argv[1]  # path to the original plan image (not shipped)
PXM=8.5           # image pixels per metre (assumed: main east corridor = 3.2 m as labelled)
RES=0.1; MARG=6.0
im=np.array(Image.open(IMG).convert('RGB')).astype(int); Hh,Ww=im.shape[:2]
r,g,b=im[...,0],im[...,1],im[...,2]
S=Ww/2576.0
def rect(m,x0,y0,x1,y1): m[int(y0*S):int(y1*S),int(x0*S):int(x1*S)]=True
# --- corridor mask
dark=(r<60)&(g>90)&(g<170)&(b<110); dark=ndimage.binary_opening(dark)
lab,n=ndimage.label(dark); sz=ndimage.sum(dark,lab,range(1,n+1)); keep=np.isin(lab,[i+1 for i,s in enumerate(sz) if s>800]); keep[int(1100*S):,:int(700*S)]=False
k=ndimage.binary_closing(keep,structure=np.ones((3,3)),iterations=16)
inv=~k; lab,n=ndimage.label(inv); sz=ndimage.sum(inv,lab,range(1,n+1))
for i,s in enumerate(sz):
    if s<2500: k[lab==i+1]=True
rect(k,1160,560,1315,690); rect(k,540,195,548,222); rect(k,1265,535,1345,615)
k=ndimage.binary_opening(k,structure=np.ones((3,3)),iterations=2)
lab,n=ndimage.label(k); sz=ndimage.sum(k,lab,range(1,n+1)); cor=lab==(1+int(np.argmax(sz)))
# --- building footprint from drawn lines
ln=(np.maximum(np.maximum(r,g),b)<150)&~dark
ln[:int(85*S)]=False; ln[int(1140*S):]=False; ln[:,:int(400*S)]=False; ln[:,int(2300*S):]=False
fp=ndimage.binary_closing(ln,structure=np.ones((3,3)),iterations=14); fp=ndimage.binary_fill_holes(fp)
fp=ndimage.binary_opening(fp,structure=np.ones((3,3)),iterations=6)
ys,xs=np.nonzero(cor|fp); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
Wm=(x1-x0)/PXM+2*MARG; Dm=(y1-y0)/PXM+2*MARG
print('extent m',Wm,Dm)
Wm=float(np.ceil(Wm/10)*10); Dm=float(np.ceil(Dm/10)*10)
nx,ny=int(Wm/RES),int(Dm/RES)
ii=((np.arange(nx)+0.5)*RES-MARG)*PXM+x0; jj=y1-((np.arange(ny)+0.5)*RES-MARG)*PXM    # y flipped (up)
ii=np.clip(ii.astype(int),0,Ww-1); jj=np.clip(jj.astype(int),0,Hh-1)
def samp(m): return m[np.ix_(jj,ii)]
walk=samp(cor); foot=samp(fp)&~walk
# image coord -> metre helper
def to_m(px,py): return ((px-x0)/PXM+MARG,(y1-py)/PXM+MARG)
np.savez_compressed('G_raster.npz',walk=walk,foot=foot,W=Wm,D=Dm,x0=x0,y1=y1,PXM=PXM,MARG=MARG)
print('W,D',Wm,Dm,'walk m2',walk.sum()*RES*RES,'foot m2',foot.sum()*RES*RES)
# key points (display coords -> real px -> m)
for nm,(dx,dy) in dict(lobby=(1237,625),exitW=(612,605),exitNW=(440,212),exitS=(1072,1112),exitC=(1340,690),exitNE=(1475,300),exitSE=(2085,935)).items():
    print(nm,[round(v,1) for v in to_m(dx*S,dy*S)])
Image.fromarray((np.where(walk,255,np.where(foot,110,0))[::-1]).astype('uint8')).resize((nx//4,ny//4)).save('G_raster.png')
