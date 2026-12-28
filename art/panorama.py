"""Interpretation of the public-domain West Lake handscroll attributed to Li Song.
Source: https://commons.wikimedia.org/wiki/File:李嵩_西湖图卷.jpg
"""
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent
rng = np.random.default_rng(1090)
scroll = cv.imread(str(root/'scroll.jpg'))
w,h = 3000,1800
scan = cv.resize(scroll,(w,1210),interpolation=cv.INTER_AREA)
gray = cv.cvtColor(scan,cv.COLOR_BGR2GRAY)
# Reconstruct the landscape underneath collector seals. Sample intact ridges from the same scroll.
for x,y,r,dx in [(250,26,29,116),(975,46,48,-300),(1140,32,28,-415),(1140,102,27,-430),(1256,40,38,-844),(1384,49,50,-1010),(18,119,120,84),(1471,250,31,-100),(1480,365,35,-90),(16,375,32,80)]:
    if r==120: continue
    xx,yy,rr=round(x*2),round(y*2.42),round(r*2.6)
    left,right=max(xx-rr-44,0),min(xx+rr+44,w)
    top,bottom=max(yy-rr-44,0),min(yy+rr+44,len(scan))
    Y,X=np.ogrid[top:bottom,left:right]
    mask=np.clip((rr+32-np.hypot(X-xx,Y-yy))/30,0,1)
    piece=gray[top:bottom,left:right]
    piece[:]=piece*(1-mask)+gray[top:bottom,left+2*dx:right+2*dx]*mask
# Remove high-frequency moiré, preserve fine brushwork.
gray=cv.GaussianBlur(gray[:,83:-96],(3,3),.52)
gray=cv.resize(gray,(w,1190))
Y,X=np.ogrid[:h,:w]

def wash(nx,ny):
    return cv.resize(rng.standard_normal((ny,nx),dtype=np.float32),(w,h),interpolation=cv.INTER_CUBIC)

def smooth(a):
    a=np.clip(a,0,1);return a*a*(3-2*a)

cloud=wash(7,11)*.52+wash(15,21)*.25+wash(28,50)*.12+wash(70,90)*.06
paper=wash(630,310)*.8+wash(130,180)*.7+rng.standard_normal((h,w),dtype=np.float32)*2.5
sky=Y/1800
base=np.zeros((h,w,3),np.float32)+[240,241,232]
base+=cloud[:,:,None]*6
base-=np.exp(-((sky-.35)/.17)**2)[:,:,None]*[36,17,10]
# Slightly lengthen the open water under the causeway for the inscriptions.
a=290
img=np.pad(gray,((a,h-a-len(gray)),(0,0)),mode='edge').astype(np.float32)
ink=np.clip((218-img)/164,0,1)
mist=smooth((Y-a+cloud*27)/138)*smooth((a+1186-Y+cloud*34)/162)
ink*=1-.47*np.exp(-((Y-620+cloud*47)/70)**2)
water=np.exp(-((Y-940)/410)**2)*(.9+cloud*.12)
pigment=np.stack([226-209*ink,234-185*ink,219-164*ink],axis=2)
pigment-=water[:,:,None]*[46,21,10]
pigment+=cloud[:,:,None]*5
out=base*(1-mist[:,:,None])+pigment*mist[:,:,None]+paper[:,:,None]
for name,width,height,aspect in [('lake',3000,1800,1.8),('portrait',1000,1800,.52)]:
    cx,cy=(2670,271) if name=='portrait' else (2160,338)
    sun=np.hypot((X-cx)*aspect*1800/w,Y-cy)
    wash=np.exp(-sun[:,:,None]**2/110000)*[18,-6,-20]-smooth((69-sun)/3)[:,:,None]*[41,124,131]
    image=Image.fromarray(np.uint8(np.clip(out+wash*(1-mist[:,:,None]),0,255)))
    image.resize((width,height),Image.Resampling.LANCZOS).save(root.parent/f'public/{name}.webp',quality=89)

