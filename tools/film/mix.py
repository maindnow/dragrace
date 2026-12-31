import numpy as np,subprocess
SR=48000;B=60/145;A='../../public/assets/audio/';rng=np.random.default_rng(4)
def dec(p,raw=False):
    c=['ffmpeg','-v','error']+(['-f','s16le','-ar','48000','-ac','2'] if raw else [])+['-i',p,'-ac','2','-ar',str(SR),'-f','f32le','-']
    return np.frombuffer(subprocess.run(c,capture_output=True,check=True).stdout,'f4').reshape(-1,2).astype('f8')
N=int(99.5*B*SR);bar=4*B
m=dec(A+'music/race_phonk.ogg');M=np.zeros((N+SR,2));xf=int(.012*SR)
for fb,tb,n in((0,11,3),(3,16,6),(9,27,5),(14,32,11)):
    s=int((.5+tb*bar)*SR);L=int(n*bar*SR);x=m[s-xf:s+L].copy();r=np.linspace(0,1,xf)[:,None]
    if fb: x[:xf]*=r
    else: x=x[xf:]
    x[-xf:]*=r[::-1];d=int(fb*bar*SR)-(xf if fb else 0);e=min(len(x),len(M)-d);M[d:d+e]+=x[:e]
M=M[:N]
# old game: crushed, narrow sound for the pixel scene
a,b=int(22*B*SR),int(26*B*SR);x=M[a:b].mean(1);F=np.abs(np.fft.rfft(m[:SR*20].mean(1)));fr=np.fft.rfftfreq(SR*20,1/SR);w=(fr>40)&(fr<110);root=fr[w][F[w].argmax()];root*=2**round(np.log2(220/root));print('root',round(root,1))
t=np.arange(b-a)/SR;st=(t/(B/4)).astype(int);arp=np.array([0,7,12,15,19,15,12,7,0,7,12,15,24,19,15,12])[st%16];lo=np.array([0,0,3,-2])[(st//4)%4]
sq=lambda f,d:np.where((np.cumsum(f)/SR)%1<d,1.,-1.);ph=(t%(B/4))/(B/4)
h=.16*sq(root*2**(arp/12),.25)*(1-.7*ph)+.16*sq(root/2*2**(lo/12),.5);h=np.repeat(h[::6],6)[:b-a];h[-600:]*=np.linspace(1,0,600);h[:600]*=np.linspace(0,1,600);M[a:b]=h[:,None]+M[a:b]*.15
env=np.ones(N)
def bt(x):return int(x*B*SR)
def duck(a,b,g):
    r=int(.08*SR);w=np.ones(N);w[bt(a):bt(b)]=g;w=np.convolve(np.pad(w,(r//2,r-r//2-1),mode='edge'),np.ones(r)/r,'valid');env[:]=np.minimum(env,w)
X=np.zeros((N,2))
def add(x,beat,g=1,fade=0):
    d=bt(beat);x=x[:max(0,N-d)].copy()
    if fade: f=min(len(x),int(fade*SR));x[-f:]*=np.linspace(1,0,f)[:,None]
    X[d:d+len(x)]+=x*g
sfx=lambda n:dec(A+f'sfx/{n}.ogg')
eng=lambda n:dec(f'a/{n}.raw',True)
def hit(g=1):
    t=np.arange(int(.9*SR))/SR;f=45+95*np.exp(-t*18);y=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*4.5)+.35*rng.normal(size=len(t))*np.exp(-t*38);return np.stack([y,y],1)*.5*g
def whoosh(d=.5):
    t=np.arange(int(d*SR))/SR;n=rng.normal(size=len(t));n=np.convolve(n,np.ones(24)/24,'same');y=n*(t/d)**3;return np.stack([y,y],1)*.9
for n,bb,g,f in(('e_hook',0,.8,.4),('e_nos',4,.7,.5),('e_pass',8,.8,.5),('e_real',26,.8,.4),('e_game',57,.55,.6),('e_rev',81,.6,.8)):add(eng(n),bb,g,f)
duck(0,4,.7);duck(4,12,.8);duck(26,29,.75);duck(57,69,.85);duck(81,91,.8)
for bb in(4,26,57,91):add(hit(),bb,.8)
for bb in(26,57,91):add(whoosh(),bb-.5/B,.5)
for n,bb,g in(('wrench_0',17,.5),('wrench_1',19.5,.5),('uiTap_0',29,.7),('uiTap_0',31,.7),('uiDeny_0',34,.5),('uiTap_1',37.5,.7),('uiTap_1',41,.7),('uiTap_1',44,.7),('uiBuy_0',50.2,.6),('uiBuy_0',52.2,.6),('uiBuy_0',54.2,.6),('uiBuy_0',56.2,.6),('uiTap_0',69,.7),('uiTap_0',71,.7),('cash_0',73,.45),('uiTap_0',75,.7),('uiTap_0',77,.7)):add(sfx(n),bb,g)
Y=M*env[:,None]*.95+X
f=int(2.6*B*SR);Y[-f:]*=(np.linspace(1,0,f)**1.5)[:,None]
Y/=np.abs(Y).max()
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','loudnorm=I=-14:TP=-1.5:LRA=9:linear=false,aresample=48000','a/mix.wav'],input=Y.astype('f4').tobytes(),check=True)
