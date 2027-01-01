"""The music of the film: "music-1" of the walkthrough, set anew for exactly 60 seconds, 17 bars of 4 beats at 68 a minute, so that every cut can
fall on a beat. Two bars of accompaniment, the second half of the middle part, the last part, and the two closing chords.
  python music.py FOLDER_WITH_NOTES out.wav       notes: `npm pack @audio-samples/piano-velocity8` (Salamander Grand Piano V3, CC BY 3.0), folder package/audio
"""
import glob,os,re,subprocess,sys
import numpy as np
R=44100;NOTES,OUT=sys.argv[1:3];rng=np.random.default_rng(7)
N={'C':0,'Cs':1,'Db':1,'D':2,'Ds':3,'Eb':3,'E':4,'F':5,'Fs':6,'Gb':6,'G':7,'Gs':8,'Ab':8,'A':9,'As':10,'Bb':10,'B':11}
def mid(n):
  m=re.match(r'([A-G](?:s|b)?)(\d)',n);return N[m[1]]+12*(int(m[2])+1)
def hz(m):return 440*2**((m-69)/12)
def load(f):
  x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ar',str(R),'-ac','2','-f','f32le','-'],capture_output=True).stdout,'f4').reshape(-1,2).astype('f8')
  a=np.abs(x).max(1);s=max(0,int(np.argmax(a>a.max()*.02))-int(.002*R));return x[s:]
def bank(files,tune):
  B={}
  for f in files:
    n=os.path.basename(f).split('.')[0].replace('#','s').replace('v8','');B[mid(n)]=(load(f),0)
  return B
piano=bank(glob.glob(NOTES+'/*.ogg'),False)
def lp(x,fc,order=1):
  # Zero-phase one-pole-like filter in the frequency domain.
  n=len(x);F=np.fft.rfft(x,axis=0);f=np.fft.rfftfreq(n,1/R)[:,None];return np.fft.irfft(F/np.sqrt(1+(f/fc)**(2*order)),n,axis=0)
cache={}
def note(kind,m,dur,vel):
  B=piano
  k=min(B,key=lambda q:abs(q-m));x,c=B[k]
  rate=2**((m-k-c/100)/12);rel=.55;L=min(int((dur+rel)*R),int((len(x)-4)/rate))
  key=(kind,m)
  if key not in cache:
    t=np.arange(int((len(x)-4)/rate))*rate;i=t.astype(int);fr=(t-i)[:,None]
    # cubic interpolation keeps the highs clean
    a,b_,c_,d=x[np.maximum(i-1,0)],x[i],x[i+1],x[i+2]
    y=b_+.5*fr*(c_-a+fr*(2*a-5*b_+4*c_-d+fr*(3*(b_-c_)+d-a)));e=np.sqrt((y[:int(.4*R)]**2).mean());y=y/e*.1
    cache[key]=y
  y=cache[key][:L].copy()
  if len(y)<R*.02:return y
  y=lp(y,2000+7500*vel) # softer touch, darker tone
  r=min(int(rel*R),len(y)//2);y[-r:]*=(np.cos(np.linspace(0,np.pi,r))*.5+.5)[:,None]**1.5
  if len(y)<int((dur+rel)*R)-10: pass
  y[:44]*=np.linspace(0,1,44)[:,None];return y*vel
class Mix:
  def __init__(s,sec):s.dry=np.zeros((int(sec*R),2));s.pad=np.zeros((int(sec*R),2))
  def add(s,kind,m,t,dur,vel,pan=0,human=.009):
    t=max(0,t+rng.normal(0,human));v=vel*(1+rng.normal(0,.05));y=note(kind,m,dur,v)
    if kind=='g':y=y*[1-max(0,pan),1+min(0,pan)]
    i=int(t*R);y=y[:len(s.dry)-i];s.dry[i:i+len(y)]+=y
  def chordpad(s,ms,t,dur,vel):
    # Warm detuned voices that swell and leave slowly.
    a,r=1.6,2.4;L=int((dur+r)*R);tt=np.arange(L)/R;env=np.clip(tt/a,0,1);env=np.sin(env*np.pi/2)**2*np.where(tt>dur,np.cos(np.clip((tt-dur)/r,0,1)*np.pi/2)**2,1)
    for m in ms:
      for ch in(0,1):
        y=0
        for d in(-5,3,7):
          f=hz(m)*2**((d*(1 if ch else -1))/1200);ph=rng.random()*6.28
          for h,g in((1,1),(2,.3),(3,.12),(4,.05)):y=y+g*np.sin(6.2832*f*h*tt+ph*h+.6*np.sin(6.2832*.11*tt+ph))
        i=int(t*R);z=(y*env*vel*.012)[:len(s.pad)-i];s.pad[i:i+len(z),ch]+=z
def reverb(x,sec,bright,wet,pre=.02):
  n=int(sec*R);h=rng.normal(0,1,(n,2))*np.exp(-6.9*np.arange(n)/n)[:,None];h[:int(.012*R)]*=np.linspace(0,1,int(.012*R))[:,None]
  h=lp(h,bright);h/=np.sqrt((h**2).sum(0));h=np.vstack([np.zeros((int(pre*R),2)),h]);L=len(x)+len(h);F=1<<int(np.ceil(np.log2(L)))
  w=np.fft.irfft(np.fft.rfft(lp(x,5000),F,axis=0)*np.fft.rfft(h,F,axis=0),F,axis=0)[:len(x)];return x+w*wet
def melody(mx,bars,t0,beat,bpb,kind,vel,shift=0,swell=None):
  for b,ns in enumerate(bars):
    t=t0+b*bpb*beat;p=0
    for n in ns.split():
      q,l=n.split(':');l=float(l)
      if q!='r':
        v=vel*(1.06 if p==0 else .94)*(1+.12*np.sin(np.pi*(b%8+.5)/8))
        mx.add(kind,mid(q)+shift,t+p*beat+.012,l*beat*1.05+.25,v)
      p+=l
    assert abs(p-bpb)<1e-6,(b,ns,p)
def C(s):return [[mid(n) for n in c.split()] for c in s.split('|')]

def story():
  beat=60/68;bar=4*beat
  A=C('G2 D3 G3 A3 B3|Fs2 D3 A3 D4 E4|E2 B2 G3 B3 D4|C3 G3 B3 D4 E4|B2 G3 B3 D4 G4|A2 E3 G3 C4 E4|D3 A3 C4 E4 Fs4|G2 D3 G3 B3 D4')
  B=C('A2 E3 G3 C4 E4|E2 B2 G3 B3 E4|C3 G3 C4 D4 E4|D3 A3 C4 D4 A4')
  a=['B4:1.5 D5:.5 G5:2','Fs5:1.5 E5:.5 D5:2','B4:1 D5:1 E5:1 G5:1','E5:3 D5:1','D5:1.5 G5:.5 B5:2','A5:1.5 G5:.5 E5:2','A5:1.5 Fs5:.5 D5:2','G5:4'];b=['C5:1.5 E5:.5 A5:2','G5:2 B4:2','E5:1 G5:1 E5:1 D5:1','A5:2 Fs5:2']
  sec=[(A[:2],['r:4']*2,.5,0),(B,b,.76,.35),(A,a,.86,.8)];mx=Mix(66);t=.0;pat=[0,1,2,3,4,3,2,1]
  for ch,me,v,pad in sec:
    melody(mx,me,t,beat,4,'p',v)
    if v>.8:melody(mx,me,t,beat,4,'p',v*.3,shift=12)    # the last part an octave higher as well, softly
    for c in ch:
      if pad:mx.chordpad(c[1:],t,bar-.4,pad)
      for i,p in enumerate(pat):mx.add('p',c[p],t+i*beat/2,(8-i)*beat/2,(.46 if i==0 else .27+.03*(p==4))*(.9+.2*v))
      t+=bar
  for i,m in enumerate(C('C3 G3 D4 E4 B4|G2 D3 B3 D4 G4')):
    mx.chordpad(m[1:],t,bar*(1+i*.3),.7)
    for j,n in enumerate(m):mx.add('p',n,t+j*beat*(.5+.08*i),bar*2-j*beat*.5+i*3,.42-.03*j)
    t+=bar
  mx.add('p',mid('D5'),t+3*beat,5,.3);mx.add('p',mid('G5'),t+4*beat,5,.26)
  x=reverb(mx.dry+mx.pad,2.6,4500,.36);M=x.mean(1,keepdims=True);x=M+(x-M)*.7
  F=np.fft.rfft(x,axis=0);f=np.fft.rfftfreq(len(x),1/R)[:,None];x=np.fft.irfft(F*(f/35)**2/(1+(f/35)**2),len(x),axis=0)[:60*R]
  k=int(2.2*R);x[-k:]*=(np.cos(np.linspace(0,np.pi,k))*.5+.5)[:,None];x*=.5/np.abs(x).max()
  subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(R),'-ac','2','-i','-','-ar','48000','-c:a','pcm_s24le',OUT],input=x.astype('f4').tobytes(),check=True)
story()
