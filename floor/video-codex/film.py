import os,sys,math,ctypes as ct,subprocess,functools
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from math import sin,cos,pi,sqrt,acos,atan2,radians,degrees
from functools import lru_cache
X,Y,Z=np.eye(3)
D=pi/180
def length(v):return sqrt(v@v)
def norm(v):return v/max(1e-10,length(v))
def vec(x,y,z):return np.array([x,y,z])
def lerp(a,b,t):return a+(b-a)*t
def smooth(a,b,t):
 x=max(0,min(1,(t-a)/(b-a)))
 return x*x*(3-2*x)
def rot(v,a):return vec(cos(a)*v[0]-sin(a)*v[1],sin(a)*v[0]+cos(a)*v[1],v[2])
def ortho(n,axis):return norm(n-axis*(n@axis))
def cross(a,b):return vec(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unitarray(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)
S=2
W,H=904,600
ww,hh=W*S,H*S
target=Z*.174-X*.05
look=norm(vec(-.66,-.81,-.89))
eye=target-look*5.2
rt=norm(cross(look,Z)); up=cross(rt,look)
camera=np.array([eye,rt,up,look],np.float32)
focal=5.2*341*S
def proj(p):
 x=p-eye
 return (np.array([W/2,H/2])+vec(x@rt,-x@up,0)[:2]*focal/(S*(x@look)))
def floor():
 rng=np.random.default_rng(411)
 j,i=np.mgrid[:hh,:ww].astype('f')
 a=(i-ww/2)/focal;b=(hh/2-j)/focal
 depth=-eye[2]/(look[2]+b*up[2])
 x=eye[0]+depth*(look[0]+a*rt[0]+b*up[0])
 y=eye[1]+depth*(look[1]+a*rt[1]+b*up[1])
 strip=np.floor(y/.106).astype(int);along=(x+strip*.893+np.sin(strip*131)*.23)/1.62
 plank=np.floor(along).astype(int)
 def noise(*size):return rng.standard_normal(size).astype('f')
 light=4.2*noise(512,512)[strip,plank]
 grain=(y+.0019*np.sin(x*9+strip)+.0007*np.sin(21*x+strip*.23))
 light+=1.8*np.sin(640*grain)+1.2*np.sin(1351*grain)+1.0*noise(hh,ww)
 light+=1.7*noise(8192,128)[np.int32(grain*1264),np.int32(x*2)]
 light-=np.clip(1-abs(y/.106-np.round(y/.106))*66,0,1)*18
 light-=np.clip(1-abs(along-np.round(along))*860,0,1)*17
 light+=11*np.exp(-((x+.9)**2+(y-.53)**2)*.78)-9*((i/ww-.5)**2+(j/hh-.5)**2)*2
 # Studio tape on half-metre centres.
 grid=np.minimum(abs(x*2-np.round(x*2)),abs(y*2-np.round(y*2)))
 light-=np.clip(1-grid*170,0,1)*41
 light-=np.clip(1-np.minimum(abs(x),abs(y))*240,0,1)*22
 rgb=np.array([222,205,182])+light[...,None]*np.array([1.,1.,1.04])
 return np.clip(rgb,0,255).astype('uint8')
lib=ct.CDLL('./raster.so')
lib.draw.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,ct.c_void_p,ct.c_float,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int]
lib.draw.restype=None
TEAL=np.array([15,149,161]);RED=np.array([236,88,49]);IV=np.array([242,239,222])
MIST=np.array([179,196,199]);NAVY=np.array([34,55,77]);FLEX=np.array([52,74,89]);BLACK=np.array([26,38,53])
@lru_cache(None)
def ring(n,m):
 a=np.arange(n)*2*pi/n
 I=np.arange(n*(m-1));J=I+1-n*((I+1)%n==0)
 idx=np.stack((I,J,I+n,J,J+n,I+n),axis=1).reshape(-1,3)
 return np.cos(a)[None,:,None],np.sin(a)[None,:,None],idx
@lru_cache(None)
def orb(n):
 t=np.linspace(-pi/2,pi/2,n+1)
 return np.stack((np.sin(t),np.cos(t),np.cos(t)),axis=1)
class Mesh:
 def __init__(self):
  self.v=[];self.tr=[];self.occ=[];self.n=0;self.mins={};self.name='body'
 def cast(self,p,r):self.occ.append([*p,r])
 def loft(self,p,A,B,C,profile,col,n=32,front=False):
  P=np.array(profile)
  cs,sn,idx=ring(n,len(P))
  h=P[:,0,None,None];a=P[:,1,None,None];b=P[:,2,None,None]
  v=p+h*C+a*cs*A+b*sn*B
  if P.shape[1]>3:v+=P[:,3,None,None]*B
  tangent=cs*A/np.maximum(a,.0001)+sn*B/np.maximum(b,.0001)
  tangent=unitarray(tangent)
  dV=np.empty_like(v)
  dV[1:-1]=v[2:]-v[:-2];dV[0]=v[1]-v[0];dV[-1]=v[-1]-v[-2]
  N=unitarray(tangent*np.sum(dV*C,axis=2,keepdims=True)-C*np.sum(tangent*dV,axis=2,keepdims=True))
  if a[0,0,0]<.001:N[0]=-C
  if a[-1,0,0]<.001:N[-1]=C
  clr=np.broadcast_to(col,v.shape)
  if front:
   clr=clr*(.68+.32*np.clip(.7+sn*1.35,0,1))
  self.mins[self.name]=min(self.mins.get(self.name,2),v[:,:,2].min())
  v[:,:,2]=np.maximum(.0001,v[:,:,2])
  self.v.append(np.concatenate([v,N,clr],axis=2).reshape(-1,9));self.tr.append(idx+self.n);self.n+=v.shape[0]*v.shape[1]
 def ball(self,p,r,c,axes=(X,Y,Z),n=20,occ=False):
  if np.isscalar(r):r=(r,r,r)
  A,B,C=axes
  self.loft(p,A,B,C,orb(n//2)*[r[2],r[0],r[1]],c,n)
  if occ:self.cast(p,min(r))
 def limb(self,p,q,prof,c,hint):
  C=norm(q-p);A=ortho(hint,C);B=cross(C,A)
  self.loft(p,A,B,C,prof*np.array([length(q-p),1,1]),c)
  for t in [.1,.31,.52,.73,.92]:self.cast(lerp(p,q,t),np.interp(t,prof[:,0],prof[:,1]))
 def image(self,bg):
  b=bg.copy()
  vert=np.array(np.concatenate(self.v),np.float32,order='C')
  tri=np.array(np.concatenate(self.tr),np.int32,order='C')
  occ=np.array(self.occ,np.float32)
  lib.draw(b.ctypes.data,ww,hh,camera.ctypes.data,focal,vert.ctypes.data,len(vert),tri.ctypes.data,len(tri),occ.ctypes.data,len(occ))
  return Image.fromarray(b).resize((W,H),Image.Resampling.LANCZOS)
def profile(*rows):return np.array(rows,dtype=float)*[1,.001,.001]
thigh=profile((-.11,0,0),(-.08,51,55),(0,75,82),(.16,79,85),(.36,74,78),(.58,63,69),(.78,52,55),(.93,48,50),(.965,44,47),(.985,0,0))
calf=profile((.015,0,0),(.03,44,44),(.13,47,51),(.27,51,56),(.38,49,53),(.56,39,44),(.76,29,34),(.94,26,29),(1,25,25),(1.04,0,0))
upper=profile((-.15,0,0),(-.11,35,38),(0,48,50),(.16,51,53),(.3,47,45),(.5,40,42),(.75,36,38),(.91,31,33),(.97,27,30),(.99,0,0))
lower=profile((.01,0,0),(.045,30,30),(.19,36,38),(.32,36,36),(.57,29,29),(.83,22,23),(.97,21,21),(1.02,0,0))
def body(b):
 m=Mesh();stats={}
 roll=smooth(0,1.14,b);turn=smooth(2.68,3.54,b)
 # Spine orientation is solved segment by segment. The base rotates first in the descent.
 rise=smooth(1.94,2.88,b);align=smooth(3.34,4,b)
 lean=sin(pi*smooth(1.94,3.5,b))
 pitch=(9.3*roll+62.7*rise+18*align)
 rollAngle=90*D*roll;yaw=-pi*.5*turn
 pelroll=rollAngle*(1-turn)
 def basis(pitch,flex=0,turnAngle=yaw,angle=rollAngle):
  a=pitch*D
  U=-X*cos(a)+Z*sin(a);T=X*sin(a)+Z*cos(a)
  R=T*sin(angle)-Y*cos(angle);F=T*cos(angle)+Y*sin(angle)
  return [rot(v,turnAngle) for v in (U*cos(flex*D)+F*sin(flex*D),R,F*cos(flex*D)-U*sin(flex*D))]
 pdown=smooth(4,6.57,b);mdown=smooth(4.07,7.23,b);tdown=smooth(4.23,7.85,b);hdown=smooth(4.72,8,b)
 def spine(d,curve):
  if b>=4:return basis(90*(1-d),0,0,0)
  return basis(pitch,curve*lean)
 U,R,F=spine(pdown,2);V,Sr,G=spine(mdown,9);T,Q,J=spine(tdown,19)
 N,K,L=spine(hdown,25)
 cradle=.45*roll*(1-rise)
 N,K=N*cos(cradle)-K*sin(cradle),K*cos(cradle)+N*sin(cradle)
 N,L=N*cos(.085*(1-smooth(0,1,b)+smooth(7,8,b)))-L*sin(.085*(1-smooth(0,1,b)+smooth(7,8,b))),L*cos(.085*(1-smooth(0,1,b)+smooth(7,8,b)))+N*sin(.085*(1-smooth(0,1,b)+smooth(7,8,b)))
 # Lateral weight transfer onto the left hip, then onto both ischia.
 p=vec(.0,.143*sin(pelroll),.116+.054*sin(pelroll)**2)
 if b<4:
  pelvicPitch=7*roll+51*smooth(2.0,2.92,b)+32*smooth(2.84,3.58,b)
  A,B,C=basis(pelvicPitch)
  p[2]=.116+.054*abs(B[2])**1.8+.006*sin(2*pelvicPitch*D)**2
 else:
  A,B,C=U,R,F
  p[2]+=.006*sin(2*pdown*pi*.5)**2
 waist=p+.135*U
 stern=waist+.128*V
 sh=stern+.201*T
 neck=sh+.058*T
 head=neck+.158*N
 m.loft(p,B,C,A,[(-.114,0,0),(-.102,.085,.061),(-.077,.134,.09),(-.029,.155,.112),(.025,.158,.112),(.084,.141,.099),(.117,.117,.086),(.131,0,0)],NAVY,40,True)
 m.cast(p,.118)
 for sign in (-1,1):m.cast(p+.065*sign*B,.085)
 m.ball(waist,(.115,.086,.105),FLEX,(Sr,G,V),32)
 m.cast(waist,.084)
 m.loft(stern,Q,J,T,[(-.098,0,0),(-.093,.109,.081),(-.06,.12,.089),(-.01,.135,.099),(.059,.151,.11),(.133,.163,.112),(.181,.166,.096),(.214,.153,.081),(.235,.108,.067),(.254,.068,.052),(.26,0,0)],IV,40,True)
 for q in (-.066,.066):
  for t in (.013,.118,.181):m.cast(stern+T*t+Q*q,.084)
 m.ball(stern+J*.111+T*.13,(.012,.003,.026),NAVY,(Q,J,T))
 m.ball(neck+N*.022,(.054,.051,.097),FLEX,(K,L,N))
 m.name='head'
 m.loft(head,K,L,N,[(-.12,0,0,.03),(-.111,.036,.051,.033),(-.083,.058,.068,.017),(-.041,.072,.089,.006),(.01,.08,.097,0),(.054,.078,.09,-.004),(.091,.059,.072,-.006),(.113,.036,.044,-.007),(.121,0,0,-.008)],IV,40,True)
 m.cast(head,.092)
 m.ball(head+L*.091-N*.023,(.014,.021,.027),IV,(K,L,N))
 for side in (-1,1):
  m.ball(head+L*.092+K*.031*side+N*.002,(.014,.005,.005),NAVY,(K,L,N))
  m.ball(head+K*.075*side-N*.015,(.011,.019,.027),MIST,(K,L,N))
 m.ball(head+L*.091-N*.061,(.017,.003,.002),FLEX,(K,L,N))
 for sign,c,label in [(-1,TEAL,'L'),(1,RED,'R')]:
  left=sign<0
  m.name=label+' leg'
  hip=p+sign*.087*B
  bend=(smooth(1.45,2.035,b)*(1-smooth(2.92,5.46,b))) if left else 0
  sideRoll=sin(pelroll)
  # The lower leg folds back against the floor, then the knee turns upward as the hip opens.
  flex=90*D*bend
  az=(-.052*sign-.115)*sideRoll if not left else .10*sideRoll
  ca,sa=cos(az),sin(az)
  axis=vec(ca,sa,0)
  # Elevation of the knee fold is independent of the yaw of the trunk.
  fold=smooth(2.55,3.87,b) if left else 0
  kpeak=fold*sin(flex/2)*.421
  unstack=smooth(1.48,2.1,b)
  kneeZ=.067+(.085*(1-unstack) if not left else .007)*sideRoll+kpeak
  ankleZ=.055+.018*bend*fold+.005*sideRoll+(.086*(1-unstack)-.004 if not left else -.004)*sideRoll
  dz=kneeZ-hip[2];dz2=ankleZ-kneeZ
  e1=math.asin(dz/.444);e2=math.asin(dz2/.439)
  flat=acos(np.clip((cos(flex)-sin(e1)*sin(e2))/(cos(e1)*cos(e2)),-1,1))
  # Fade out the horizontal component as the bent leg approaches vertical.
  flat*=1-smooth(.86,1,fold)
  def legdir(a,e):return rot(axis,a)*cos(e)+Z*sin(e)
  knee=hip+.444*legdir(.51*flat,e1)
  ankle=knee+.439*legdir(-.49*flat,e2)
  toe=norm(Y*sin(pelroll)+Z*cos(pelroll))
  toe=ortho(toe,norm(ankle-knee))
  fw=norm(ankle-knee);side=cross(fw,toe)
  m.ball(hip,.067,FLEX)
  m.limb(hip,knee,thigh,c,B);m.ball(knee,.047,FLEX,occ=True)
  m.limb(knee,ankle,calf,c*.90+IV*.1,side)
  m.name=label+' foot'
  m.ball(ankle,.029,FLEX)
  m.loft(ankle,side,fw,toe,[(-.054,0,0,.018),(-.047,.027,.039,.018),(-.021,.034,.057,.015),(.012,.036,.059,.012),(.053,.038,.045,.023),(.107,.047,.034,.04),(.154,.045,.027,.046),(.18,.032,.02,.048),(.19,0,0,.049)],c,28)
  for q in (0,.075,.144):m.cast(ankle+toe*q+.033*fw,.04)
  if left:stats['knee']=degrees(acos(np.clip(norm(knee-hip)@fw,-1,1)))
  m.name=label+' arm'
  shoulder=sh+Q*sign*.18
  m.ball(shoulder,.052,c,occ=True)
  # Planar palm path. Wrist IK fixes forearm length and keeps the slide on the floor.
  sweep=smooth(4,8,b)
  alpha=(77+10*sin(pi*sweep)-32*sweep)*D
  finaldir=sign*-Y*sin(alpha)-X*cos(alpha)
  if b<4:
   gather=smooth(0,1,b)
   overhead=norm(-X+Y*(-sign)*(1-gather))
   if left:
    angle=pi*.5*smooth(1.48,2.23,b)
    hdir=norm(lerp(overhead,-X*cos(angle)+Y*sin(angle),smooth(1.35,1.48,b)))
    hdir=norm(lerp(hdir,finaldir,smooth(2.54,3.93,b)))
    wristH=.028
   else:
    # Wide arc through forward and right. Continue rotating with the trunk.
    a=pi*(smooth(1.4,2.60,b))
    hdir=lerp(overhead,rot(-X*cos(a)+Y*sin(a),yaw),smooth(1.3,1.40,b))
    hdir=norm(lerp(hdir,finaldir,smooth(3.41,4,b)))
    wristH=lerp(.028,shoulder[2],smooth(.04,1.02,b))
    wristH=lerp(wristH,.028,smooth(2.76,3.96,b))
  else:hdir=finaldir;wristH=.028
  # The forearm follows the elbow nearly straight. At the side support it softens to absorb the weight.
  l1,l2=.3,.273
  reach=.5715-(.055*sin(pi*smooth(1.59,3.11,b)) if left else .0)
  dh=wristH-shoulder[2]
  horizontal=sqrt(max(.0001,reach**2-dh**2))
  wrist=shoulder+horizontal*hdir+dh*Z
  line=norm(wrist-shoulder);dist=length(wrist-shoulder)
  along=(l1*l1-l2*l2+dist*dist)/(2*dist)
  pole=norm(-cross(Z,hdir)*(-sign)+.12*Z)
  elbow=shoulder+line*along+ortho(pole,line)*sqrt(max(0,l1*l1-along*along))
  m.limb(shoulder,elbow,upper,c,Q);m.ball(elbow,.032,FLEX,occ=True)
  m.limb(elbow,wrist,lower,c*.87+IV*.13,Q)
  m.name=label+' hand'
  m.ball(wrist,.022,FLEX)
  handDir=norm(hdir-.085*Z);across=cross(Z,hdir);normal=cross(handDir,across)
  m.loft(wrist,across,normal,handDir,[(-.013,0,0),(0,.021,.017),(.036,.033,.024),(.071,.038,.022),(.096,.034,.017),(.147,.028,.013),(.169,.018,.009),(.174,0,0)],c,24)
  m.ball(wrist+handDir*.072+sign*across*.034,(.013,.014,.036),c,(across,normal,handDir))
  m.cast(wrist+handDir*.08,.034)
  stats[label+' arm error']=abs(length(wrist-elbow)-l2)
 stats.update(m.mins);stats['pitch']=degrees(acos(T@Z));stats['azimuth']=degrees(atan2(J[1],J[0]))
 return m,stats
# Timing is in score beats, with zero at the opening double bar.
bars=[1530,1346,1164,978,794,612,432,256,92]
def play(b):
 if b<0:return np.interp(b,[-1.5,-.05,0],[1730,1545,1530])
 return np.interp(b,np.arange(9),bars)
def phrase(b):
 if b<0:return 'Prep','Lie on your back. Extend both legs and open the arms in a wide V.'
 if b>=8:return 'Final pose','Rest on your back with both arms in the opening V.'
 return ('M('+str(7+int(b)//4)+')   Beat '+str(int(b)%4+1),[
  'Roll onto the left side as both arms sweep together overhead.',
  'Fold the left knee. Reach forward with the right arm.',
  'Press through the left palm. Rise onto the left hip and open the right arm.',
  'Turn a quarter to the right. Sit tall and lower both hands.',
  'Tip the pelvis back and begin to slide both hands out.',
  'Lengthen the legs as the lower back rolls to the floor.',
  'Lower the ribs and glide both arms back in a wide arc.',
  'Settle the shoulders and head. Finish with both arms in a wide V.'
 ][int(b)])
@lru_cache(None)
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/noto/NotoSans-'+('Bold' if bold else 'Regular')+'.ttf',size)
ink='#182C3E';snow='#FAFAF5';aqua='#7FE3DC';rose='#E41665'
def text(d,x,y,txt,size,fill=ink,bold=True,anchor='lm'):
 d.text((x,y),txt,font=font(size,bold),fill=fill,anchor=anchor)
def studio():
 bg=floor()
 img=Image.fromarray(bg); d=ImageDraw.Draw(img,'RGBA')
 # Project the four floor directions through the same perspective camera.
 c=np.array([131,99])*S
 for v,label in [(X,'FRONT'),(-X,'BACK'),(Y,'LEFT'),(-Y,'RIGHT')]:
  u=(proj(v*.01)-proj(0*Z))/.01/340
  r=c+u*73*S;w=norm(u);j=np.array([w[1],-w[0]])
  d.line([tuple(c),tuple(r)],fill='#384655',width=2*S)
  d.polygon([tuple(r),tuple(r-w*9*S+j*4*S),tuple(r-w*9*S-j*4*S)],fill=ink)
  x,y=r+w*29*S
  text(d,x,y,label,14*S,ink,True,'mm')
 d.ellipse((c[0]-5*S,c[1]-5*S,c[0]+5*S,c[1]+5*S),fill=ink)
 # Matched material legend.
 for x,label,col in [(704,'Left','#007E8F'),(793,'Right','#D74524')]:
  d.ellipse(((x-7)*S,32*S,(x+7)*S,46*S),fill=col)
  text(d,(x+15)*S,38*S,label,18*S)
 return np.array(img)
score=Image.open('../score.jpg').convert('RGB')
assert score.size==(1077,2000)
score=score.resize((370,687),Image.Resampling.LANCZOS)
def compose(scene,b):
 out=Image.new('RGB',(1280,720),ink);out.paste(scene,(0,0));out.paste(score,(908,16))
 d=ImageDraw.Draw(out,'RGBA')
 title,cap=phrase(b)
 # Timing rail with an expanded gap between measures.
 for i in range(8):
  x=27+105*i+15*(i>=4)
  d.rounded_rectangle((x,621,x+97,625),2,fill='#43596A')
  if b>i:d.rounded_rectangle((x,621,x+max(2,min(1,b-i)*97),625),2,fill=aqua)
 text(d,27,652,title,24,aqua)
 text(d,27,690,cap,21,snow,False)
 body_axes=0<=b<1.5 or 2.75<=b<4.1
 tx,ty=686,653
 d.rounded_rectangle([tx-20,ty-17,875,ty+17],radius=16,fill='#314A60')
 d.line([tx-9,ty,tx+9,ty],snow,2);d.line([tx,ty-9,tx,ty+9],snow,2)
 d.ellipse([tx-5,ty-5,tx+5,ty+5],fill=('#314A60' if body_axes else snow),outline=snow,width=2)
 text(d,tx+18,ty-1,'Body axes' if body_axes else 'Standard axes',17,snow)
 # Sub-pixel timing line at the original score coordinate with a transparent reading band.
 y=16+(play(b)+.5)*687/2000-.5
 d.rectangle([908,y-10,1277,y+10],fill=(248,12,100,35))
 for a in range(int(y)-2,int(y)+3):
  opacity=round(255*min(1,max(0,1.95-abs(y-a))))
  d.line([908,a,1277,a],fill=(225,6,89,opacity),width=1)
 d.polygon([(908,y-9),(923,y),(908,y+9)],fill=rose)
 d.polygon([(1277,y-9),(1262,y),(1277,y+9)],fill=rose)
 return out
def render():
 bg=studio()
 args=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','30','-i','-','-an','-c:v','libx264','-preset','medium','-crf','15','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart','-metadata','title=Labanotation • Floorwork, measures 7–8','labanotation-codex.mp4']
 process=subprocess.Popen(args,stdin=subprocess.PIPE)
 frames={}
 for i in range(330):
  b=(i-45)/30
  if b<=0 or b>=8:
   if not frames:frames[0]=body(0)[0].image(bg)
   scene=frames[0]
  else:scene=body(b)[0].image(bg)
  process.stdin.write(compose(scene,b).tobytes())
  if i%30==0:print(i,flush=True)
 process.stdin.close()
 assert process.wait()==0
if __name__=='__main__':
 if 'sample' in sys.argv:
  bg=studio()
  for b in (-1,1.33,2.6,4,5.5,7.99):
   compose(body(max(0,b))[0].image(bg),b).save('film%s.png'%b)
 else:render()
