from film import *
import json
path='labanotation-codex.mp4'
meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=codec_name,width,height,pix_fmt,r_frame_rate,duration,nb_frames','-of','json',path]))['streams'][0]
print(meta)
assert meta==dict(width=1280,height=720,codec_name='h264',pix_fmt='yuv420p',r_frame_rate='30/1',nb_frames='330',duration='11.000000')
blob=open(path,'rb').read()
assert 0<blob.index(b'moov')<blob.index(b'mdat')
shots=[20,71,104,125,164,187,210,284]
sheet=Image.new('RGB',(1608,1824),'#172432')
proc=subprocess.Popen(['ffmpeg','-hide_banner','-v','error','-xerror','-i',path,'-pix_fmt','rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
err=[];contacts=[];arms=[];limits=[];points=[]
for i in range(330):
 pixels=proc.stdout.read(1280*720*3)
 assert len(pixels)==1280*720*3
 a=np.frombuffer(pixels,dtype='uint8').reshape((720,1280,3))
 if i in shots:
  j=shots.index(i)
  im=Image.fromarray(a)
  sheet.paste(im.resize((800,450),Image.Resampling.LANCZOS),(808*(j%2),458*(j//2)))
 b=(i-45)/30
 color=a[:,930:1270].mean(axis=1)
 mask=np.maximum(color[:,0]-color[:,1]-80,0)
 y=(np.arange(720)*mask).sum()/mask.sum()
 err.append(abs(y-(16+(play(b)+.5)*687/2000-.5)))
 if 0<=b<=8:
  mesh,st=body(b)
  if b>=4:contacts.extend([st['L hand'],st['R hand']])
  arms.extend([st['L arm error'],st['R arm error']])
  vertices=np.concatenate(mesh.v)[:,:3]
  assert vertices[:,2].min()>=0
  v=vertices-eye
  u=np.array([W/2,H/2])+(v@np.stack((rt,-up)).T)*focal/(S*(v@look[:,None]))
  limits.append([u[:,0].min(),u[:,1].min(),u[:,0].max(),u[:,1].max()])
  points.append(np.array(mesh.occ)[:,:3])
  if i in [45,80,105,125,151,165,240,285]:
   print('frame',i,'left knee',round(st['knee'],2),'spine from vertical',round(st['pitch'],2),'facing',round(st['azimuth'],2))
assert not proc.stdout.read(1) and proc.wait()==0
sheet.save('contact-sheet.png')
print('max playhead error in decoded pixels',max(err))
print('max arm length error (m)',max(arms),'max palm clearance, M8 (m)',max(contacts))
print('screen bounds',np.min(limits,axis=0)[:2],np.max(limits,axis=0)[2:])
print('largest step (m)',np.linalg.norm(np.diff(points,axis=0),axis=-1).max())
assert max(err)<1 and max(arms)<.00001 and max(contacts)<.001
assert abs(body(2.1)[1]['knee']-90)<1
assert np.allclose(points[0],points[-1])
