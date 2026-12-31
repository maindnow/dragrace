"""Hand-made landmark models (own work, simplified, real proportions). Work space x right, y up, s forward."""
import math,random
import numpy as np
from building import lin,mul,DARK,RAIL
W=(1,.8,.55);COPPER=lin('#6fa08a');SAND=lin('#b8b08e')
def prime_tower(m,poly,base=0,H=126):
    """36 floors; irregular octagon that grows outwards twice; green glass"""
    from shapely.geometry.polygon import orient
    m.layer='landmark_prime_tower';g=lin('#2c5a4c');c=poly.centroid;q=orient(poly.simplify(2.5),1)
    P=np.array(q.exterior.coords[:-1])-[c.x,c.y]
    ax=np.linalg.svd(P,full_matrices=False)[2][0]     # long axis
    lev=[(0,40,0,0),(40,84,5.2,0),(84,H,5.2,6.0)]
    prev=None
    for h0,h1,e1,e2 in lev:
        t=P@ax;K=P+np.outer(np.where(t>6,e1,0),ax)-np.outer(np.where(t<-6,e2,0),ax)+[c.x,c.y]
        n=len(K)
        for i in range(n):
            a,b=K[i],K[(i+1)%n];L=float(np.hypot(*(b-a)))
            if L<.5: continue
            o=np.array([(b-a)[1],-(b-a)[0]])/L*.1;fh=(H-4.2)/38;f=math.ceil((h0-4.2)/fh) if h0 else 0
            while 4.2+f*fh<h1-.3:
                y=4.2+f*fh;m.quad('Metal',(a[0]+o[0],y-.35,a[1]+o[1]),(b[0]+o[0],y-.35,b[1]+o[1]),(b[0]+o[0],y+.12,b[1]+o[1]),(a[0]+o[0],y+.12,a[1]+o[1]),mul(g,.55));f+=1
            m.quad('Facade_curtain_wall',(a[0],h0,a[1]),(b[0],h0,b[1]),(b[0],h1,b[1]),(a[0],h1,a[1]),(*g,.37),uv=[(0,h0),(L,h0),(L,h1),(0,h1)],uv1=(L,H))
        if prev is not None and not np.allclose(prev,K):
            for i in range(n):
                j=(i+1)%n;m.quad('Metal',(prev[i][0],h0,prev[i][1]),(K[i][0],h0,K[i][1]),(K[j][0],h0,K[j][1]),(prev[j][0],h0,prev[j][1]),mul(g,.5),two=True)
                if not np.allclose(prev[i],K[i]) or not np.allclose(prev[j],K[j]):
                    a,b=K[i],K[j];d=(b-a);L=np.hypot(*d) or 1;o=np.array([d[1],-d[0]])/L*.12
                    m.quad('LightWarm',(*[a[0]+o[0]],h0-.1,a[1]+o[1]),(b[0]+o[0],h0-.1,b[1]+o[1]),(b[0]+o[0],h0+.25,b[1]+o[1]),(a[0]+o[0],h0+.25,a[1]+o[1]),(.5,.85,.75))
        prev=K
    m.poly('Roof',[tuple(p) for p in K],H,DARK)
    n=len(K)
    for i in range(n):
        a,b=K[i],K[(i+1)%n];d=b-a;L=np.hypot(*d) or 1;o=np.array([d[1],-d[0]])/L*.15
        m.quad('LightWarm',(a[0]+o[0],H-.9,a[1]+o[1]),(b[0]+o[0],H-.9,b[1]+o[1]),(b[0]+o[0],H-.2,b[1]+o[1]),(a[0]+o[0],H-.2,a[1]+o[1]),(.55,.95,.85))
def deck_bridge(m,s,w,x0,x1,y,h=1.7,col=lin('#8d8b85'),name='landmark_bridge',piers=((11.5,),),lamp=True):
    """road bridge crossing the street at position s (starts there), clear height y"""
    m.layer=name
    m.cbox('Stone',((x0+x1)/2,y+.5,s+w/2),x1-x0,h-.5,w,col,0,'fktb');m.cbox('Stone',((x0+x1)/2,y,s+w/2),x1-x0,.5,w*.62,mul(col,.8),0,'fkb')
    m.cbox('Stone',((x0+x1)/2,y+h,s+.2),x1-x0,.9,.35,mul(col,1.15),0,'fkt')
    x=9.5
    while x<x1:
        for sd in(-1,1):
            if sd*x<x0: continue
            for q in(.25,.75): m.rev('Stone',(sd*x,0,s+w*q),[(.8,0),(.8,y-.7),(1.3,y)],col,12)
            m.cbox('Stone',(sd*x,y-.7,s+w/2),2.2,.8,w*.8,mul(col,.9),0,'frlkb')
        x+=26
    if lamp:
        for x in np.arange(x0+15,x1,28):
            m.cbox('Metal',(x,y+h,s+.6),.14,9,.14,RAIL,0,'frl');m.cbox('Metal',(x,y+h+9,s+1.2),.12,.1,1.6,RAIL,0,'ftb');m.cbox('LightWarm',(x,y+h+8.93,s+1.8),.35,.07,.7,(1,.78,.5),0,'fbrlk')
def viaduct(m,s,x0,x1,H=9.5,span=8.2,col=lin('#8f8672'),name='landmark_viaduct',depth=8,skip=None,lit=True):
    """stone railway viaduct with round arches and lit shops below"""
    m.layer=name;R=random.Random(5);n=int((x1-x0)/span);p=1.0
    for i in range(n):
        a=x0+i*span;b=a+span;xa,xb=a+p,b-p;r=(xb-xa)/2;cx=(a+b)/2;hs=H-2.2-r
        T=np.linspace(math.pi,0,13);A=[(cx+r*math.cos(t),hs+r*math.sin(t)) for t in T]
        for (u,v),(u2,v2) in zip(A[:-1],A[1:]):
            m.quad('Stone',(u,v,s),(u2,v2,s),(u2,H,s),(u,H,s),col,flood=.12);m.quad('Stone',(u,v,s),(u,v,s+depth),(u2,v2,s+depth),(u2,v2,s),mul(col,.8),flood=.2)
        m.quad('Stone',(a,0,s),(xa,0,s),(xa,H,s),(a,H,s),col);m.quad('Stone',(xb,0,s),(b,0,s),(b,H,s),(xb,H,s),col)
        m.quad('Stone',(xa,0,s),(xa,0,s+depth),(xa,hs,s+depth),(xa,hs,s),mul(col,.8));m.quad('Stone',(xb,0,s+depth),(xb,0,s),(xb,hs,s),(xb,hs,s+depth),mul(col,.8))
        if lit and not(skip and skip[0]<cx<skip[1]):
            m.quad('Metal',(xa,0,s+2),(xb,0,s+2),(xb,H-2.3,s+2),(xa,H-2.3,s+2),DARK)
            k=R.uniform(.25,.8);c=R.choice([(1,.75,.45),(1,.85,.65),(.8,.9,1)])
            for q in range(3): m.quad('LightWarm',(xa+.2+q*(2*r-.2)/3,.4,s+1.95),(xa+(q+1)*(2*r-.2)/3,.4,s+1.95),(xa+(q+1)*(2*r-.2)/3,3.2,s+1.95),(xa+.2+q*(2*r-.2)/3,3.2,s+1.95),tuple(k*t for t in c))
    m.box('Stone',(x0,H,s-.35),(x1-x0,0),(0,depth+.7),.5,mul(col,1.1),'ftb');m.box('Metal',(x0,H+1.4,s-.1),(x1-x0,0),(0,.05),.06,RAIL,'ftb')
def cathedral_tower(m,c,w,h,col,flood=.5,win=True):
    m.cbox('Stone',(c[0],c[1],c[2]),w,h,w,col,0,'frlk',flood);m.cbox('Stone',(c[0],c[1]+h-.6,c[2]),w+.8,.6,w+.8,mul(col,1.1),0,'frlktb',flood)
    if win:
        for q in(.3,.55,.8):
            for u in(-.22,.22):
                for f in(-1,1):
                    m.cbox('Metal',(c[0]+u*w,c[1]+h*q,c[2]+f*w/2),w*.16,h*.12,.1,DARK,0,'fk');m.cbox('Metal',(c[0]+f*w/2,c[1]+h*q,c[2]+u*w),.1,h*.12,w*.16,DARK,0,'rl')
def grossmuenster(m,x,s,y0=0,name='skyline_grossmuenster',k=1.):
    """twin Romanesque towers with neo-gothic octagonal domes, total height 62 m"""
    m.layer=name;col=lin('#a9a488')
    for sd in(-1,1):
        X=x+sd*8.2*k;cathedral_tower(m,(X,y0,s),9.6*k,40*k,col,.55)
        for i in range(4): # gables over each side
            for f in((0,-1),(1,0),(0,1),(-1,0))[i:i+1]:
                a=(X+f[0]*4.8*k-f[1]*3*k,y0+40*k,s+f[1]*4.8*k+f[0]*3*k);b=(X+f[0]*4.8*k+f[1]*3*k,y0+40*k,s+f[1]*4.8*k-f[0]*3*k);m.tri('Stone',b,a,(X+f[0]*4.8*k,y0+45*k,s+f[1]*4.8*k),col,flood=.5);m.tri('Stone',a,b,(X+f[0]*4.8*k,y0+45*k,s+f[1]*4.8*k),col,flood=.5)
        m.rev('Stone',(X,y0+40*k,s),[(4.6*k,0),(4.4*k,8*k)],col,8,.5,math.pi/8,True)
        m.rev('Roof',(X,y0+48*k,s),[(4.9*k,0),(4.7*k,2*k),(4*k,4.2*k),(2.7*k,6.2*k),(1.2*k,7.6*k),(.9*k,9*k),(.45*k,10*k),(.12*k,14*k)],lin('#5f8576'),8,.5,math.pi/8,True)
    m.cbox('Stone',(x,y0,s+4*k),8*k,30*k,6*k,col,0,'f',.35)
    m.cbox('Stone',(x,y0,s+30*k),18*k,20*k,50*k,col,0,'frl',.3);o=(x-9*k,x+9*k,y0+20*k,s+5*k,s+55*k)
    m.quad('Roof',(o[0],o[2],o[4]),(o[0],o[2],o[3]),(x,o[2]+9*k,o[3]),(x,o[2]+9*k,o[4]),lin('#7a4231'));m.quad('Roof',(o[1],o[2],o[3]),(o[1],o[2],o[4]),(x,o[2]+9*k,o[4]),(x,o[2]+9*k,o[3]),lin('#7a4231'))
def spire_church(m,x,s,y0,h,k=1,name='skyline_church',clock=True):
    m.layer=name;w=7*k;t=h*.42;cathedral_tower(m,(x,y0,s),w,t,lin('#b3ab98'),.4,False)
    if clock: m.cbox('LightWarm',(x,y0+t*.8,s-w/2-.1),w*.4,w*.4,.1,(1,.9,.7),0,'f')
    q=w/2+.3
    for a,b in(((-q,-q),(q,-q)),((q,-q),(q,q)),((q,q),(-q,q)),((-q,q),(-q,-q))): m.tri('Roof',(x+a[0],y0+t,s+a[1]),(x+b[0],y0+t,s+b[1]),(x,y0+h,s),lin('#4d7a6b'),.25)
    m.cbox('Stone',(x,y0,s+w*1.8),w*1.6,t*.5,w*2.6,lin('#b3ab98'),0,'frl',.2)
def tv_tower(m,x,s,y0,h=187,name='skyline_uetliberg'):
    m.layer=name;m.rev('Stone',(x,y0,s),[(3.2,0),(2,h*.55),(1.6,h*.7)],lin('#9c9c9c'),8,.3);m.rev('Metal',(x,y0+h*.7,s),[(.9,0),(.4,h*.3)],lin('#c8c8c8'),6)
    for q in(.35,.45,.55): m.rev('Stone',(x,y0+h*q,s),[(3,0),(6,1.5),(6,5),(3,6)],lin('#8a8a8a'),10,.2)
    for q in(.33,.7,1.): m.cbox('LightWarm',(x,y0+h*q,s-3),4,3,1,(1,.06,.03),0,'fkrl')
def tram(m,x,s,L=36,col=lin('#1f4f9e'),band=lin('#d9dde0'),y=.02,roofc=lin('#7d8287')):
    """low-floor tram without logos, parked along the street; x = centre line, s = front end (towards the start line)"""
    m.layer='landmark_tram';w=2.35;n=max(3,round(L/7.2));l=(L-(n-1)*.7)/n;k=s
    for i in range(n):
        a,b=k,k+l;f0=1.1 if i==0 else 0;f1=1.1 if i==n-1 else 0
        def side(sd):
            X=x+sd*w/2
            def Q(mt,u,v,y0,y1,c,o=0.): 
                p=[(X+sd*o,y+y0,u),(X+sd*o,y+y0,v),(X+sd*o,y+y1,v),(X+sd*o,y+y1,u)];m.quad(mt,*(p if sd>0 else [p[1],p[0],p[3],p[2]]),c)
            Q('Metal',a,b,.18,1.05,col);Q('Metal',a,b,1.05,1.2,band);Q('Metal',a,b,2.45,3.05,col);Q('Metal',a,b,1.2,2.45,DARK)
            t=a+f0+.35
            while t<b-f1-1.2: Q('LightWarm',t,t+1.5,1.28,2.38,(.62,.58,.47),.01);t+=1.72
        side(1);side(-1)
        m.quad('Metal',(x-w/2,y+3.05,a),(x+w/2,y+3.05,a),(x+w/2,y+3.05,b),(x-w/2,y+3.05,b),roofc);m.cbox('Metal',(x,y+3.05,(a+b)/2),1.7,.4,l*.7,mul(roofc,.8),0,'frlkt')
        for e,sg in((a,-1),(b,1)):
            tip=(i==0 and sg<0) or (i==n-1 and sg>0)
            z0,z1=(e+sg*.55,e) if tip else (e,e)
            xa,xb=(x-w/2,x+w/2) if sg<0 else (x+w/2,x-w/2);w2=.8 if tip else 1
            q=lambda X:x+(X-x)*w2
            m.quad('Metal',(q(xa),y+.25,z0),(q(xb),y+.25,z0),(q(xb),y+1.2,z0),(q(xa),y+1.2,z0),col);m.quad('Metal',(q(xa),y+1.2,z0),(q(xb),y+1.2,z0),(xb,y+2.7,z1),(xa,y+2.7,z1),DARK);m.quad('Metal',(xa,y+2.7,z1),(xb,y+2.7,z1),(xb,y+3.05,z1),(xa,y+3.05,z1),col)
            if tip:
                for X0,X1 in((xa,q(xa)),(q(xb),xb)):
                    zz=(z1,z0) if X0==xa else (z0,z1);m.quad('Metal',(X0,y+.25,zz[0]),(X1,y+.25,zz[1]),(X1,y+1.2,zz[1]),(X0,y+1.2,zz[0]),col)
                    p=(xa,y+2.7,z1) if X0==xa else (xb,y+2.7,z1);m.tri('Metal',(X0,y+1.2,zz[0]),(X1,y+1.2,zz[1]),p,DARK)
                for u in(-.62,.62): m.cbox('LightWarm',(x+u,y+.72,z0+sg*.03),.26,.16,.06,(1,.93,.8) if sg<0 else (1,.08,.05),0,'fk')
                m.cbox('LightWarm',(x,y+2.74,z1+sg*.03),1.3,.22,.05,(1,.62,.15),0,'fk')
        if i<n-1: m.cbox('Metal',(x,y+.3,b+.35),w*.86,2.6,.72,(.02,.02,.02),0,'rlt')
        k=b+.7
def roche(m,x,s,h,w=62,steps=5,name='skyline_roche',flip=1,depth=20,y0=10):
    """white high-rise, one side stepped like a staircase, ribbon windows between white bands"""
    m.layer=name;wh=lin('#e9ebee');fl=4.4;n=int(h/fl);G=lin('#2c3a44')
    for i in range(steps):
        a=n*i//steps;b=n*(i+1)//steps;f=1-.62*i/(steps-1);W=w*f;x0=x if flip>0 else x-W;x1=x0+W;ya,yb=y0+a*fl,y0+b*fl
        for A,B_,L in(((x0,s),(x1,s),W),((x1,s),(x1,s+depth),depth),((x0,s+depth),(x0,s),depth)):
            m.quad('Facade_curtain_wall',(A[0],ya,A[1]),(B_[0],ya,B_[1]),(B_[0],yb,B_[1]),(A[0],yb,A[1]),(*G,.21+.1*flip),uv=[(0,ya-y0),(L,ya-y0),(L,yb-y0),(0,yb-y0)],uv1=(L,h))
        for j in range(a,b): m.cbox('Stone',((x0+x1)/2,y0+j*fl,s+depth/2),W+.7,1.9,depth+.7,wh,0,'frl',.42)
        m.cbox('Stone',((x0+x1)/2,yb-.2,s+depth/2),W+.7,1.6,depth+.7,wh,0,'frlt',.55)
    m.cbox('LightWarm',(x+(8 if flip>0 else -8),y0+h+3,s),2,2,1,(1,.06,.03),0,'fkrl')
def gothic_spire(m,x,s,y0,w,ht,hs,col,fl=.5,roofc=None):
    """square tower ht, octagon + open spire up to hs"""
    cathedral_tower(m,(x,y0,s),w,ht,col,fl);o=w*.42;k=(hs-ht)
    m.rev('Stone',(x,y0+ht,s),[(o,0),(o*.95,k*.28)],col,8,fl,math.pi/8,True);m.rev('Roof' if roofc else 'Stone',(x,y0+ht+k*.28,s),[(o*1.05,0),(o*.55,k*.36),(.15,k*.72)],roofc or col,8,fl*.9,math.pi/8,True)
    for a in(-1,1):
        for b in(-1,1): m.rev('Stone',(x+a*w*.44,y0+ht,s+b*w*.44),[(w*.09,0),(w*.09,k*.12),(.05,k*.3)],col,4,fl,math.pi/4,True)
def muenster_basel(m,x,s,y0=12,k=1.3):
    m.layer='skyline_muenster';c=lin('#9c7466');gothic_spire(m,x-11*k,s,y0,9*k,36*k,64*k,c,.42);gothic_spire(m,x+11*k,s,y0,9*k,34*k,62*k,c,.42)
    m.cbox('Stone',(x,y0,s+3*k),13*k,24*k,6*k,c,0,'ft',.5);m.cbox('Stone',(x,y0,s+30*k),24*k,18*k,54*k,c,0,'frl',.35)
    q=(y0+18*k,y0+32*k);rr=lin('#7a4a3a')
    m.quad('Roof',(x-12*k,q[0],s+57*k),(x-12*k,q[0],s+4*k),(x,q[1],s+4*k),(x,q[1],s+57*k),rr);m.quad('Roof',(x+12*k,q[0],s+4*k),(x+12*k,q[0],s+57*k),(x,q[1],s+57*k),(x,q[1],s+4*k),rr);m.tri('Stone',(x-12*k,q[0],s+4*k),(x+12*k,q[0],s+4*k),(x,q[1],s+4*k),c,.5)
def silo(m,x,s,n,r=4,h=38,rows=2,col=lin('#a39d92'),along=True):
    """grain silo battery with elevator tower and top gallery"""
    m.layer='landmark_silo'
    for i in range(n):
        for j in range(rows):
            p=(x+j*2*r,0,s+i*2*r) if along else (x+i*2*r,0,s+j*2*r);m.rev('Stone',p,[(r,0),(r,h)],mul(col,.95+.1*((i+j)%2)),18,.16)
    a,b=(rows,n) if along else (n,rows);cx,cz=x+(a-1)*r,s+(b-1)*r
    m.cbox('Stone',(cx,h,cz),a*2*r,.6,b*2*r,col,0,'frlktb',.12);m.cbox('Facade_corrugated',(cx,h+.6,cz),a*2*r*.7,5,b*2*r*.96,mul(col,.8),0,'frlkt',.1)
    m.cbox('Stone',(cx,0,s-r-4),9,h+13,7,mul(col,1.05),0,'frlkt',.2)
    for y in np.arange(6,h+10,4.2): m.cbox('LightWarm',(cx-3,y,s-r-7.55),.8,1.1,.05,(.9,.75,.5) if int(y)%3 else (.05,.05,.05),0,'f')
    m.cbox('LightWarm',(cx,h+13.2,s-r-4),.6,.6,.6,(1,.06,.03),0,'fkrl')
def crane(m,x,s,H=34,out=38,back=16,g=18,col=lin('#c98a1c'),sd=1):
    """ship-to-shore portal crane; boom reaches out along +x*sd"""
    m.layer='landmark_crane'
    for dz in(-7,7):
        for dx in(0,-g*sd):
            m.cbox('Metal',(x+dx,0,s+dz),1.1,H,1.1,col,0,'frlk');m.cbox('Metal',(x+dx,0,s+dz),2,1.5,3,DARK,0,'frlkt')
        m.cbox('Metal',(x-g*sd/2,H*.45,s+dz),g,1,.9,col,0,'fktb')
        L=math.hypot(g,H*.5);n=6
        for i in range(n):
            t0,t1=i/n,(i+1)/n;xa,xb=x-g*sd*t0,x-g*sd*t1;ya,yb=H*.47+H*.5*t0,H*.47+H*.5*t1
            for e in(-.3,.3): m.quad('Metal',(xa,ya-.3,s+dz+e),(xb,yb-.3,s+dz+e),(xb,yb+.3,s+dz+e),(xa,ya+.3,s+dz+e),col,two=True)
    xm=x+(out-back-g)/2*sd;W=out+back+g
    for dz in(-2.2,2.2):
        m.cbox('Metal',(xm,H,s+dz),W,.5,.6,col,0,'frlktb');m.cbox('Metal',(xm,H+2.4,s+dz),W,.35,.5,col,0,'frlktb');k=int(W/3)
        for i in range(k):
            a=xm-W/2+W*i/k;b=xm-W/2+W*(i+1)/k;u,v=(H+.4,H+2.5) if i%2 else (H+2.5,H+.4);m.quad('Metal',(a,u-.15,s+dz),(b,v-.15,s+dz),(b,v+.15,s+dz),(a,u+.15,s+dz),col,two=True)
    m.cbox('Metal',(x-4*sd,H-3,s),3,2.6,2.6,lin('#d9d9d6'),0,'frlktb');m.cbox('LightWarm',(x-4*sd,H-2.2,s-1.35),2.4,1.2,.05,(.8,.85,.9),0,'fk')
    m.cbox('Metal',(x-g*sd-6*sd,H+.4,s),9,4,5,mul(col,.85),0,'frlkt')
    for i in range(6): m.cbox('LightWarm',(xm-W/2+W*(i+.5)/6,H-.25,s),1.1,.2,.7,(1,.88,.7),0,'frlkb')
    m.cbox('LightWarm',(x+out*sd,H+3,s),.7,.7,.7,(1,.06,.03),0,'fkrl')
def containers(m,x0,s0,nx,ns,hmax,R,rot=False):
    m.layer='landmark_containers';C=[lin(c) for c in('#8c2f1e','#1f4a7a','#2f6b4a','#b07a1e','#6b6f73','#8a8f94','#5a2230','#c2bfb6')]
    for i in range(nx):
        for j in range(ns):
            for k in range(R.randint(0,hmax)):
                c=mul(R.choice(C),R.uniform(.7,1.1));x,s,y=x0+i*2.6,s0+j*12.6,k*2.6
                m.cbox('Metal',(x,y+.05,s),2.44,2.5,12.19,c,0,'frlkt')
def barge(m,x,s,L=105,w=11.4,y=-3,col=lin('#22303c'),load=True,seed=4):
    m.layer='landmark_barge';R=random.Random(seed);m.cbox('Metal',(x,y,s+L/2),w,2.6,L-12,col,0,'rltk')
    for a in(-1,1): m.quad('Metal',*( [(x,y,s-2),(x+a*w/2,y,s+6),(x+a*w/2,y+2.9,s+6),(x,y+3.6,s-3)] if a>0 else [(x-w/2,y,s+6),(x,y,s-2),(x,y+3.6,s-3),(x-w/2,y+2.9,s+6)]),col)
    m.tri('Metal',(x-w/2,y+2.9,s+6),(x,y+3.4,s-3),(x+w/2,y+2.9,s+6),mul(col,1.4))
    if load:
        C=[lin(c) for c in('#8c2f1e','#1f4a7a','#2f6b4a','#b07a1e','#8a8f94')]
        for j in range(int((L-32)/12.6)):
            for i in range(4):
                for k in range(R.randint(1,2)): m.cbox('Metal',(x-3.9+i*2.6,y+2+k*2.6,s+15+j*12.6),2.44,2.5,12.2,mul(R.choice(C),R.uniform(.6,1.)),0,'frlkt')
    e=s+L-14;m.cbox('Stone',(x,y+2.6,e),w*.8,2.6,11,(.7,.7,.7),0,'frlkt');m.cbox('Stone',(x,y+5.2,e-1),6,2.5,4.5,(.75,.75,.75),0,'frlkt')
    for u in(-1,1): m.cbox('LightWarm',(x+u*3.03,y+6,e-1),.05,1.2,3.6,(.9,.7,.4),0,'rl');m.cbox('LightWarm',(x+u*w*.405,y+3.4,e),.05,1,8,(.6,.42,.22),0,'rl')
    m.cbox('LightWarm',(x,y+6,e-3.3),5,1.2,.05,(.9,.7,.4),0,'f');m.cbox('LightWarm',(x,y+10,e-2),.4,.4,.4,(1,1,.95),0,'frlk')
def steamer(m,x,s,L=66,y=-1.2):
    """white Belle-Époque paddle steamer"""
    m.layer='landmark_steamer';wh=(.8,.8,.78);w=8
    m.cbox('Stone',(x,y,s+L/2),w,2.2,L-16,wh,0,'rl',.25)
    for e,sg in((s+8,-1),(s+L-8,1)):
        for a in(-1,1):
            p=[(x+a*w/2,y,e),(x,y,e+sg*9),(x,y+2.8,e+sg*10),(x+a*w/2,y+2.2,e)];m.quad('Stone',*(p if a*sg>0 else [p[1],p[0],p[3],p[2]]),wh,flood=.25)
    m.cbox('Stone',(x,y+2.2,s+L/2),w,.15,L-12,(.35,.25,.16),0,'frlkt',.2);m.cbox('Stone',(x,y+2.3,s+L/2),w*.72,2.5,L*.62,wh,0,'frlk',.35);m.cbox('Stone',(x,y+4.8,s+L/2),w*1.02,.15,L*.72,wh,0,'frlktb',.35);m.cbox('Stone',(x,y+4.95,s+L*.42),w*.55,2.3,L*.3,wh,0,'frlkt',.35)
    for u in(-1,1):
        m.rev('Stone',(x+u*w*.52,y+.3,s+L/2),[(4.4,0),(4.4,.1)],wh,14)
        for i in range(16): m.cbox('LightWarm',(x+u*(w*.36+.02),y+3,s+L*.21+i*L*.6/16),.04,1.1,1.5,(1,.74,.42),0,'rl')
        for i in range(30): m.cbox('LightWarm',(x+u*w*.5,y+4.72,s+L*.15+i*L*.7/30),.14,.14,.14,(1,.8,.5),0,'frlk')
    m.rev('Metal',(x,y+5,s+L*.5),[(.95,0),(.85,7.5)],(.75,.72,.6),12);m.rev('Metal',(x,y+11,s+L*.5),[(.93,0),(.9,1.6)],DARK,12)
    for t in(.2,.8): m.cbox('Metal',(x,y+2,s+L*t),.16,15,.16,(.4,.3,.2),0,'frlk')
def boat(m,x,s,L=11,y=-1.2,R=random,rot=0):
    m.layer='landmark_boats';w=L*.3;c,sn=math.cos(rot),math.sin(rot);T=lambda a,b,h:(x+a*c-b*sn,y+h,s+a*sn+b*c);wh=(.6,.61,.62)
    for a in(-1,1):
        for (b0,w0),(b1,w1) in(((-L/2,.0),(-L*.15,w/2)),((-L*.15,w/2),(L/2,w*.42))):
            p=[T(a*w0*.7,b0,0),T(a*w1*.7,b1,0),T(a*w1,b1,1.1),T(a*w0,b0,1.35)];m.quad('Stone',*(p if a>0 else [p[1],p[0],p[3],p[2]]),wh,flood=.12)
    m.tri('Stone',T(-w/2,-L*.15,1.1),T(0,-L/2,1.3),T(w/2,-L*.15,1.1),wh);m.quad('Stone',T(-w/2,-L*.15,1.1),T(w/2,-L*.15,1.1),T(w*.42,L/2,1.1),T(-w*.42,L/2,1.1),(.3,.24,.17));m.cbox('Stone',T(0,L*.05,1.1),w*.55,.6,L*.35,wh,rot,'frlkt')
    h=L*1.35;m.cbox('Metal',T(0,-L*.08,1),.11,h,.11,(.55,.56,.58),rot,'frlk');m.cbox('Metal',T(0,L*.16,2.3),.16,.2,L*.46,(.12,.16,.3),rot,'frlkt')
    if R.random()<.35:m.cbox('LightWarm',T(0,-L*.08,1+h),.2,.2,.2,(1,.95,.85),0,'frlk')
def st_pierre(m,x,s,y0,k=1.2):
    m.layer='skyline_stpierre';c=lin('#a7a28f')
    for a in(-1,1): cathedral_tower(m,(x+a*13*k,y0,s),10*k,38*k,c,.45)
    m.rev('Roof',(x+4*k,y0+30*k,s+8*k),[(3*k,0),(2.2*k,8*k),(.2,34*k)],lin('#5f8a78'),8,.5,0,True);m.cbox('Stone',(x,y0,s+20*k),18*k,24*k,50*k,c,0,'frlt',.35)
def zytglogge(m,x,s,k=1.):
    """square tower ~11 m, 54.5 m with spire; steep hipped roof with skirt, golden dial, astronomical clock"""
    m.layer='landmark_zytglogge';c=lin('#b7b29a');w=10.8;h=23.5;gold=(1,.72,.25)
    # gate passage: two piers and an arch, tower body above
    for a in(-1,1): m.cbox('Stone',(x+a*(w/2-1.45),0,s+w/2),2.9,6.8,w,mul(c,.9),0,'frlk',.35)
    m.cbox('Stone',(x,6.0,s+w/2),w,h-6.,w,c,0,'frlkb',.5)
    T=np.linspace(math.pi,0,11);r=w/2-2.9
    for t0,t1 in zip(T[:-1],T[1:]): m.quad('Stone',(x+r*math.cos(t0),3.4+r*math.sin(t0),s-.02),(x+r*math.cos(t1),3.4+r*math.sin(t1),s-.02),(x+r*math.cos(t1),6.3,s-.02),(x+r*math.cos(t0),6.3,s-.02),mul(c,.95),flood=.45)
    for y,d in((6.6,.35),(h-.8,.6)): m.cbox('Stone',(x,y,s+w/2),w+d*2,.6,w+d*2,mul(c,1.12),0,'frlktb',.5)
    for a in(-1,1):
        for b in(-1,1): m.cbox('Stone',(x+a*(w/2-.5),7.2,s+w/2+b*(w/2-.5)),1.3,h-8,1.3,mul(c,1.1),0,'frlk',.5)
    # dials on the four sides
    def dial(yc,R0,side):
        cz=s+w/2
        def Q(u,v,o): return {0:(x+u,yc+v,s-o),1:(x+w/2+o,yc+v,cz+u),2:(x-u,yc+v,s+w+o),3:(x-w/2-o,yc+v,cz-u)}[side]
        n=28
        def disc(r0,r1,o,mt,col,fl=.6):
            for i in range(n):
                a,b=2*math.pi*i/n,2*math.pi*(i+1)/n
                m.quad(mt,Q(r0*math.cos(a),r0*math.sin(a),o),Q(r1*math.cos(a),r1*math.sin(a),o),Q(r1*math.cos(b),r1*math.sin(b),o),Q(r0*math.cos(b),r0*math.sin(b),o),col,flood=fl)
        disc(0,R0,.08,'Stone',(.03,.03,.035),.3);disc(R0*.72,R0*.97,.1,'Stone',(.02,.05,.13),.6);disc(R0*.97,R0*1.06,.14,'LightWarm',tuple(.35*q for q in gold));disc(R0*.68,R0*.72,.12,'LightWarm',tuple(.35*q for q in gold));disc(0,R0*.3,.12,'LightWarm',(.35,.22,.07))
        for i in range(12):
            a=math.pi*i/6;u,v=math.cos(a),math.sin(a);q=lambda r,t:Q(u*r-v*t,v*r+u*t,.16);m.quad('LightWarm',q(R0*.75,-.09*R0/2.4),q(R0*.94,-.09*R0/2.4),q(R0*.94,.09*R0/2.4),q(R0*.75,.09*R0/2.4),tuple(.6*g for g in gold))
        for a,L,t in((math.radians(60),.55,.12),(math.radians(-50),.85,.08)):
            u,v=math.cos(a),math.sin(a);q=lambda r,z:Q(u*r-v*z,v*r+u*z,.2);m.quad('LightWarm',q(-.1*R0,-t),q(L*R0,-t),q(L*R0,t),q(-.1*R0,t),tuple(.75*g for g in gold))
    for sd in(0,1,3): dial(17.4,2.75,sd)
    dial(9.4,1.75,0)
    # painted frieze + roof
    rf=lin('#8a4a34');cz=s+w/2;q=w/2+1.5;lv=[(q,h-.2),(w/2-.2,h+4.2),(w/2-2.4,h+13.5),(1.9,h+16)]
    for (a,ya),(b,yb) in zip(lv[:-1],lv[1:]):
        for (ux,uz,vx,vz) in((-1,-1,1,-1),(1,-1,1,1),(1,1,-1,1),(-1,1,-1,-1)): m.quad('Roof',(x+ux*a,ya,cz+uz*a),(x+vx*a,ya,cz+vz*a),(x+vx*b,yb,cz+vz*b),(x+ux*b,yb,cz+uz*b),rf,flood=.3)
    m.rev('Stone',(x,h+16,cz),[(1.5,0),(1.5,4.2)],c,8,.5,math.pi/8,True);m.rev('Roof',(x,h+20.2,cz),[(2.,0),(1.1,2.2),(.3,6),(.05,10.8)],lin('#4d7a6b'),8,.4,math.pi/8,True);m.cbox('LightWarm',(x,h+17,s+w/2-1.45),1.1,2,.1,(.9,.6,.3),0,'f')
def kaefigturm(m,x,s):
    m.layer='landmark_kaefigturm';c=lin('#a9a58d');w=9.5;h=26
    for a in(-1,1): m.cbox('Stone',(x+a*(w/2-1.3),0,s+w/2),2.6,7,w,c,0,'frlk',.3)
    m.cbox('Stone',(x,5.8,s+w/2),w,h-5.8,w,c,0,'frlkb',.45);m.cbox('Stone',(x,h-.7,s+w/2),w+1.2,.7,w+1.2,mul(c,1.1),0,'frlktb',.45)
    cz=s+w/2;rf=lin('#7a4231');q=w/2+.9
    for (a,ya),(b,yb) in(((q,h),(w/2-.6,h+3.5)),((w/2-.6,h+3.5),(1.6,h+13))):
        for (ux,uz,vx,vz) in((-1,-1,1,-1),(1,-1,1,1),(1,1,-1,1),(-1,1,-1,-1)): m.quad('Roof',(x+ux*a,ya,cz+uz*a),(x+vx*a,ya,cz+vz*a),(x+vx*b,yb,cz+vz*b),(x+ux*b,yb,cz+uz*b),rf,flood=.25)
    m.rev('Stone',(x,h+13,cz),[(1.2,0),(1.2,3)],c,8,.4,0,True);m.rev('Roof',(x,h+16,cz),[(1.7,0),(.8,1.8),(.05,7)],lin('#4d7a6b'),8,.3,0,True)
    m.cbox('LightWarm',(x,17,s-.06),3.2,3.2,.05,(.5,.36,.16),0,'f');m.cbox('Stone',(x,17.3,s-.1),2.6,2.6,.06,(.04,.04,.05),0,'f',.2)
def bundeshaus(m,x,s,y0=0,k=1.):
    """parliament: sandstone centre with green copper dome (64 m), two wings with smaller domes"""
    m.layer='landmark_bundeshaus';c=lin('#a3a88f');cu=lin('#6aa58c');m.cbox('Stone',(x,y0,s+20*k),42*k,25*k,40*k,c,0,'frlkt',.45)
    for i in range(7): m.rev('Stone',(x-15*k+i*5*k,y0+8*k,s-.8*k),[(.9*k,0),(.8*k,12*k)],mul(c,1.15),10,.65)
    m.quad('Stone',(x-18*k,y0+22*k,s-1.6*k),(x+18*k,y0+22*k,s-1.6*k),(x+18*k,y0+25*k,s-1.6*k),(x-18*k,y0+25*k,s-1.6*k),mul(c,1.15),flood=.6);m.tri('Stone',(x-18*k,y0+25*k,s-1.6*k),(x+18*k,y0+25*k,s-1.6*k),(x,y0+31*k,s-1.6*k),mul(c,1.1),.6)
    m.rev('Stone',(x,y0+25*k,s+20*k),[(11.5*k,0),(11*k,9*k)],c,8,.55,math.pi/8,True)
    dome=lambda X,Y,r,h,kk:m.rev('Roof',(X,Y,s+20*k),[(r*1.06,0)]+[(r*math.cos(t),h*math.sin(t)) for t in np.linspace(0,1.32,7)],cu,8 if r>8 else 12,.55,math.pi/8,r>8)
    dome(x,y0+34*k,11*k,17*k,1);m.rev('Stone',(x,y0+50.5*k,s+20*k),[(2.4*k,0),(2.3*k,5*k)],c,8,.6);m.rev('Roof',(x,y0+55.5*k,s+20*k),[(2.7*k,0),(1.2*k,2.4*k),(.1,8.5*k)],cu,8,.5)
    for a in(-1,1):
        X=x+a*62*k;m.cbox('Stone',(x+a*42*k,y0,s+18*k),44*k,18*k,22*k,c,0,'frlkt',.3);m.cbox('Stone',(X,y0,s+18*k),20*k,23*k,26*k,c,0,'frlkt',.4);dome(X,y0+23*k,6*k,8*k,1)
        for r in range(3):
            for i in range(8): m.cbox('LightWarm',(x+a*(24+i*4.6)*k,y0+(2.5+5.3*r)*k,s+6.95*k),1.5*k,2.9*k,.06,(.55,.38,.2) if (i*7+r*3)%4 else (.05,.04,.03),0,'f')
def fountain(m,x,s,col=lin('#9a968a'),coat=(.45,.05,.04),r=1.15):
    m.layer='landmark_fountain';m.rev('Stone',(x,.14,s),[(r,0),(r,.85),(r-.14,.85),(r-.14,.6)],col,8,None,math.pi/8,True);m.rev('Stone',(x,.74,s),[(r-.14,0),(.05,.0)],(.05,.09,.11),8)
    m.rev('Stone',(x,.14,s),[(.3,0),(.3,1.2),(.42,1.3),(.24,1.5),(.21,3.9),(.42,4.2),(.42,4.4),(.05,4.4)],mul(col,1.1),10,.35);m.rev('Stone',(x,4.5,s),[(.24,0),(.27,.5),(.2,.75)],coat,8,.5);m.rev('Stone',(x,5.25,s),[(.2,0),(.26,.35),(.1,.5),(.14,.62),(.12,.8),(.01,.86)],lin('#b8902f'),8,.5);m.cbox('Metal',(x+.3,4.5,s),.05,2.1,.05,lin('#b8902f'),0,'frlk')
def flag(m,x,s,y,sd,cols,R,h=3.2,w=1.5):
    """banner hanging from a pole on the facade, plain colour fields only"""
    m.layer='landmark_flags';L=1.9;n=len(cols);xa=x;m.cbox('Metal',(x-sd*L/2,y,s),L,.06,.06,(.6,.5,.2),0,'frlktb')
    for i,c in enumerate(cols):
        for j in range(3):
            f=lambda u,v:(x-sd*(.3+u*w),y-.05-v*h,s+.12*math.sin(u*5+v*3+s));u0,u1=i/n,(i+1)/n;v0,v1=j/3,(j+1)/3
            m.quad('Stone',f(u0,v1),f(u1,v1),f(u1,v0),f(u0,v0),c,two=True,flood=.18)
def cathedral_lausanne(m,x,s,y0,k=1.25):
    m.layer='landmark_cathedral';c=lin('#b3ab93');rr=lin('#7d4a38')
    m.cbox('Stone',(x,y0,s+30*k),16*k,22*k,64*k,c,0,'frlk',.4);q=(y0+22*k,y0+33*k)
    m.quad('Roof',(x-9*k,q[0],s+62*k),(x-9*k,q[0],s-2*k),(x,q[1],s-2*k),(x,q[1],s+62*k),rr,flood=.2);m.quad('Roof',(x+9*k,q[0],s-2*k),(x+9*k,q[0],s+62*k),(x,q[1],s+62*k),(x,q[1],s-2*k),rr,flood=.2);m.tri('Stone',(x-9*k,q[0],s-2*k),(x+9*k,q[0],s-2*k),(x,q[1],s-2*k),c,.5)
    # belfry (south-west), broad with pinnacles and short spire; lantern tower over the crossing
    X=x+13*k;cathedral_tower(m,(X,y0,s+4*k),13*k,48*k,c,.6)
    for a in(-1,1):
        for b in(-1,1): m.rev('Stone',(X+a*5.6*k,y0+48*k,s+4*k+b*5.6*k),[(1.3*k,0),(1.3*k,5*k),(.05,12*k)],c,8,.55,0,True)
    m.rev('Roof',(X,y0+48*k,s+4*k),[(5.4*k,0),(3.8*k,6*k),(.1,24*k)],lin('#7d5a42'),8,.45,math.pi/8,True)
    cathedral_tower(m,(x,y0,s+42*k),10.5*k,42*k,c,.55)
    for a in(-1,1):
        for b in(-1,1): m.rev('Stone',(x+a*4.6*k,y0+42*k,s+42*k+b*4.6*k),[(.9*k,0),(.05,8*k)],c,6,.5,0,True)
    m.rev('Roof',(x,y0+42*k,s+42*k),[(4.8*k,0),(2.2*k,12*k),(.1,34*k)],lin('#5f8576'),8,.45,math.pi/8,True)
    for i in range(20):
        a,b=2*math.pi*i/20,2*math.pi*(i+1)/20;R0=4*k;Y=y0+14*k;m.tri('LightWarm',(x,Y,s-2.2*k),(x+R0*math.cos(a),Y+R0*math.sin(a),s-2.2*k),(x+R0*math.cos(b),Y+R0*math.sin(b),s-2.2*k),((.5,.12,.08),(.08,.16,.5),(.5,.36,.1))[i%3])
def tunnel(m,a,b,w=7.7,h=6.3,step=6):
    """rectangular cut-and-cover tunnel with tiled walls, concrete ribs and light strips"""
    m.layer='near';tile=lin('#c9c6b8');con=lin('#77746d')
    s=a
    while s<b-.1:
        e=min(s+step,b)
        for sd in(-1,1):
            X=sd*w
            def Q(mt,y0,y1,c,x0=X,x1=X):
                p=[(x0,y0,s),(x0,y0,e),(x1,y1,e),(x1,y1,s)];p=p if sd<0 else [p[1],p[0],p[3],p[2]]
                m.quad(mt,*p,c,uv=[(q[2],q[1]) for q in p])
            Q('Stone',.0,.9,mul(con,.7));Q('Tunnel_tunnel_tiles',.9,3.6,tile);Q('Stone',3.6,h-.9,con);Q('Stone',h-.9,h,con,X,X-sd*1.1)
            Q('LightWarm',.98,1.06,(.2,.75,1.) if sd<0 else (1.,.3,.12),X-sd*.03,X-sd*.03)
            # rib
            r0=X-sd*.38;xx=sorted((r0,X));m.box('Stone',(xx[0],0,s-.3),(xx[1]-xx[0],0),(0,.6),h-.1,mul(con,1.15),'fkrl')
        x0,x1=-w+1.1,w-1.1
        m.quad('Stone',(x0,h,e),(x1,h,e),(x1,h,s),(x0,h,s),mul(con,.9));m.cbox('Stone',(0,h-.45,s),2*w-.6,.5,.6,mul(con,1.15),0,'fkb')
        for x in(-3.3,3.3):
            m.cbox('Metal',(x,h-.2,(s+e)/2),.5,.16,step*.72,DARK,0,'frlkb');m.quad('LightWarm',(x-.16,h-.21,e-step*.17),(x+.16,h-.21,e-step*.17),(x+.16,h-.21,s+step*.17),(x-.16,h-.21,s+step*.17),(1,.9,.74))
        s+=step
def parked_car(m,x,s,col,sg=1,kind=0):
    """anonymous parked car (~150 triangles), sg=1: nose points forward"""
    m.layer='near';L,Wd,H=((4.4,1.78,1.45),(4.2,1.8,1.62),(4.75,1.84,1.44))[kind%3];y=.14;w=Wd/2
    low=[(-.5,.32),(-.5,.62),(-.485,.82),(-.27,.93),(.30,.93),(.47,.84),(.5,.6),(.49,.3)];top=[(-.27,.93),(-.13,H),(.17,H),(.36,.93)] if kind%3!=1 else [(-.27,.93),(-.14,H),(.33,H),(.47,.9)]
    F=lambda a,h,t:(x+t,y+h,s-sg*a*L)          # a<0 = nose, on the far side for sg=1
    def side(P,t0,t1,mt,c):                      # skin between consecutive profile points
        for (a,h),(b,g) in zip(P[:-1],P[1:]):
            q=[F(a,h,-t0(h)),F(b,g,-t0(g)),F(b,g,t0(g)),F(a,h,t0(h))];m.quad(mt,*(q if sg>0 else [q[1],q[0],q[3],q[2]]),c)
    wl=lambda h:w*(1-.05*max(0,(h-.6)));side(low,wl,None,'Stone',col)
    for sd in((-1,) if x>0 else (1,)):          # only the side towards the lane
        P=[F(a,h,sd*wl(h)) for a,h in low];A=np.array([(p[2],p[1]) for p in P]);import mapbox_earcut as ec
        I=ec.triangulate_float64(A,np.array([len(A)],np.uint32)).reshape(-1,3)
        for t in I:
            a,b,c=[P[i] for i in t];n=np.cross(np.subtract(b,a),np.subtract(c,a));m.tri('Stone',*((a,b,c) if -n[0]*sd>0 else (a,c,b)),mul(col,.9))
        wt=w*.8;G=[F(top[0][0],.93,sd*wl(.93)),F(top[1][0],H,sd*wt*.93),F(top[2][0],H,sd*wt*.93),F(top[3][0],top[3][1],sd*wl(.93))]
        n=np.cross(np.subtract(G[1],G[0]),np.subtract(G[3],G[0]));m.quad('Metal',*(G if -n[0]*sd>0 else G[::-1]),(.012,.014,.017))
        for a in(-.31,.29):
            c=F(a,.32,sd*(w-.02));T=[2*math.pi*i/8 for i in range(9)]
            for r,cc,o in((.33,(.012,.012,.013),0.),(.21,(.2,.2,.21),.012)):
                for i in range(8):
                    p=[(c[0]+sd*(.03+o),c[1],c[2]),(c[0]+sd*(.03+o),c[1]+r*math.sin(T[i]),c[2]+r*math.cos(T[i])),(c[0]+sd*(.03+o),c[1]+r*math.sin(T[i+1]),c[2]+r*math.cos(T[i+1]))];n=np.cross(np.subtract(p[1],p[0]),np.subtract(p[2],p[0]));m.tri('Metal',*(p if -n[0]*sd>0 else [p[0],p[2],p[1]]),cc)
    tw=lambda h:wl(.93) if h<1 else w*.8*.93
    for (a,h),(b,g),c in((top[0],top[1],(.012,.014,.017)),(top[1],top[2],col),(top[2],top[3],(.012,.014,.017))):
        q=[F(a,h,-tw(h)),F(b,g,-tw(g)),F(b,g,tw(g)),F(a,h,tw(h))];m.quad('Stone' if c is col else 'Metal',*(q if sg>0 else [q[1],q[0],q[3],q[2]]),c)
    for sd in(-1,1): m.cbox('Metal',F(.492,.62,sd*w*.72),.3,.14,.06,(.16,.008,.006),0,'fkrl');m.cbox('Metal',F(-.49,.6,sd*w*.7),.36,.13,.08,(.5,.5,.5),0,'fkrl')
def bollards(m,x,s0,s1,step=2.2):
    m.layer='near'
    for s in np.arange(s0,s1,step): m.rev('Metal',(x,.14,s),[(.07,0),(.06,.9)],(.08,.085,.09),5)
def ad_column(m,x,s,R):
    m.layer='near';m.rev('Stone',(x,.14,s),[(.72,0),(.72,.35),(.6,.4)],(.2,.2,.2),14);m.rev('Stone',(x,.54,s),[(.6,0),(.6,2.5)],R.choice([(.5,.42,.2),(.15,.3,.42),(.45,.14,.12)]),14,.35);m.rev('LightWarm',(x,3.04,s),[(.6,0),(.6,.12)],(.8,.7,.5),14);m.rev('Metal',(x,3.16,s),[(.74,0),(.74,.1),(.1,.45)],(.05,.08,.07),14)
def bench(m,x,s):
    m.layer='near'
    for d in(-.2,0,.2): m.cbox('Stone',(x+d,.56,s),.15,.05,1.8,(.2,.12,.06),0,'frlkt')
    for d in(-.7,.7): m.cbox('Metal',(x,.14,s+d),.5,.42,.07,(.05,.05,.05),0,'frlk')
def planter(m,x,s,R,L=2.4):
    m.layer='near';m.cbox('Stone',(x,.14,s),.8,.6,L,(.24,.23,.21),0,'frlkt')
    for i in range(int(L/.5)): m.rev('Foliage',(x+R.uniform(-.08,.08),.7,s-L/2+.28+i*.5),[(.34*R.uniform(.8,1.1),.0),(.36*R.uniform(.7,1.1),.28),(.03,R.uniform(.5,.8))],tuple(v*R.uniform(.7,1.3) for v in(.045,.07,.022)),5,None,R.uniform(0,2))
def furnish(c,x,lo,hi,R,cars=.5,sides=(-1,1),skip=None,dens=1.):
    """fills the pavement between barrier and facade; no two objects overlap"""
    m=c.m;CC=[(.05,.052,.058),(.5,.51,.53),(.26,.27,.29),(.75,.75,.73),(.06,.13,.34),(.5,.04,.03),(.16,.2,.17),(.36,.38,.42),(.62,.6,.55)]
    for sd in sides:
        s=lo+R.uniform(0,6)
        while s<hi:
            t=R.random()
            if skip and skip(sd,s): s+=4;continue
            if t<cars:
                for k in range(R.randint(1,4)):
                    if not(skip and skip(sd,s)): parked_car(m,sd*(x+.05),s+2.4,R.choice(CC),R.choice([1,1,1,-1]),R.randrange(3))
                    s+=5.7
            elif t<cars+.12: planter(m,sd*x,s+1.5,R);s+=4
            elif t<cars+.2: bench(m,sd*(x+.5),s+1);s+=3
            elif t<cars+.24: ad_column(m,sd*(x+.3),s+1,R);s+=3
            elif t<cars+.32: bollards(m,sd*(x-.6),s,s+9);s+=10
            else: s+=R.uniform(3,9)/dens
