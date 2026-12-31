"""Buildings from footprints. Footprint = shapely polygon in street space (x, s)."""
import math,random
import wfc
import numpy as np
from shapely.geometry import Polygon,Point,box as sbox
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree
GF=4.2;CITY=''   # CITY picks the facade rules, set by build.py
def grid(L,H,kind='plaster'):
    return max(1,round(L/2.8)),max(1,round((H-GF)/3.2))
def lin(h): h=h.lstrip('#');return tuple(((int(h[i:i+2],16)/255)**2.2) for i in(0,2,4))
def mul(c,k): return tuple(min(1,x*k) for x in c[:3])
STONE=lin('#b9b2a4');DARK=lin('#2a2c2e');WHITE=lin('#d9d6cf');RAIL=lin('#3a3d40')
ROOFT=[lin('#8a4a34'),lin('#7a4231'),lin('#6f4336'),lin('#94553c')]
class B:
    def __init__(s,poly,h,kind='plaster',col=None,roof='flat',layer='near',y0=0.,**k):
        s.poly=orient(poly.simplify(.25),1);s.h=h;s.kind=kind;s.col=col or WHITE;s.roof=roof;s.layer=layer;s.y0=y0
        s.seed=k.pop('seed',random.random());s.o=k          # options: balcony, shutters, arcade, awning, crown, name
class Ctx:
    def __init__(s,mesh,blds):
        s.m=mesh;s.b=blds;s.t=STRtree([b.poly for b in blds]);s.lights=[]
    def cover(s,me,x,q):
        """height of a neighbour that covers point (x,q)"""
        r=0
        for i in s.t.query(Point(x,q)):
            b=s.b[i]
            if b is not me and b.poly.contains(Point(x,q)): r=max(r,b.y0+b.h)
        return r
def edges(poly):
    c=list(poly.exterior.coords)
    for a,b in zip(c[:-1],c[1:]):
        L=math.hypot(b[0]-a[0],b[1]-a[1])
        if L>.3: yield a,b,L
def seen(a,b,n,lo=-60,hi=750,w=6):
    m=((a[0]+b[0])/2,(a[1]+b[1])/2)
    return any(n[0]*(x-m[0])+n[1]*(v-m[1])>0.02 for x in(-w,w) for v in(lo,hi))
def build(ctx,b):
    m=ctx.m;m.layer=b.layer;near=b.layer=='near';R=random.Random(int(b.seed*1e9));mat='Facade_'+b.kind;y0=b.y0;H=b.h
    col=(*b.col,b.seed);stone=b.o.get('trim',mul(b.col,1.25) if b.kind in('sandstone','plaster') else STONE);old=b.roof!='flat'
    fl=b.o.get('flood',0)
    for a,c,L in edges(b.poly):
        d=((c[0]-a[0])/L,(c[1]-a[1])/L);n=(d[1],-d[0])
        if not seen(a,c,n): continue
        cov=min(ctx.cover(b,a[0]+d[0]*L*t+n[0]*.6,a[1]+d[1]*L*t+n[1]*.6) for t in(.15,.5,.85))
        if cov>=y0+H-.5: continue
        base=max(0,cov-y0-.3) if cov else 0
        P=lambda u,v,o=0.:(a[0]+d[0]*u+n[0]*o,y0+v,a[1]+d[1]*u+n[1]*o)
        fr0=n[0]*(-math.copysign(1,(a[0]+c[0])/2))>.45 and min(abs(a[0]),abs(c[0]))<30
        nu=max(1,round(L/(5.8 if fr0 else 14))) if near else 1
        vs=([0.,.6,GF] if fr0 else [0.,GF]) if near and H>6 else [0.,H]
        if near and H>6:
            k=max(1,round((H-GF)/(6 if fr0 else 12)));vs+=[GF+(H-GF)*i/k for i in range(1,k+1)]
        vs=[v for v in vs if v>base+.2]
        if base or not vs or vs[0]>base: vs=[base]+vs
        us=[L*i/nu for i in range(nu+1)]
        arc=b.o.get('arcade') and base==0 and L>4 and abs(n[0])>.75 and min(abs(a[0]),abs(c[0]))<16
        for v0,v1 in zip(vs[:-1],vs[1:]):
            if arc and v1<=GF+.01: continue
            for u0,u1 in zip(us[:-1],us[1:]):
                m.quad(mat,P(u0,v0),P(u1,v0),P(u1,v1),P(u0,v1),col,uv=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)],uv1=(L,H),flood=fl)
        if not near or L<2: continue
        front=n[0]*(-math.copysign(1,(a[0]+c[0])/2))>.45 and min(abs(a[0]),abs(c[0]))<30
        nb,nf=grid(L,H);bw=L/nb;fh=(H-GF)/nf
        end=lambda: 'ftb'
        def strip(u0,u1,v,h,o,colr=stone,mt='Stone',faces='frltb',dz=0): # protruding box on the wall
            p=P(u0,v,o);m.box(mt,p,(d[0]*(u1-u0),d[1]*(u1-u0)),(-n[0]*(o-dz),-n[1]*(o-dz)),h,colr,faces,flood=fl)
        if b.kind=='curtain_wall':
            if base==0: strip(0,L,GF-.35,.35,.12,DARK,'Metal','ftb')
            strip(0,L,H-.6,.9,.15,mul(b.col,.6),'Metal','frlt')
            st=b.o.get('fin',2)
            if front or L>12:
                for i in range(0,nb+1,st): 
                    u=min(max(i*bw,.06),L-.06);m.quad('Metal',P(u,base or GF,.22),P(u,base or GF,0),P(u,H,0),P(u,H,.22),mul(b.col,.8));m.quad('Metal',P(u,base or GF,0),P(u,base or GF,.22),P(u,H,.22),P(u,H,0),mul(b.col,.8))
            continue
        if b.kind=='corrugated':
            strip(0,L,H-.35,.55,.12,DARK,'Metal','frltb')
            if base==0:
                strip(0,L,0,.9,.1,STONE,'Stone','frlt')
                if front:
                    k=max(1,int(L//11))
                    for i in range(k):
                        u=(i+.5)*L/k
                        if R.random()<.7: # roller door with canopy and lamp
                            strip(u-2.1,u+2.1,0,4.3,.06,mul(lin(R.choice(['#7d8790','#5d6d75','#8a8375','#3d5568'])),1),'Metal','frt')
                            strip(u-2.6,u+2.6,4.6,.18,1.6,DARK,'Metal','frltb')
                            m.box('LightWarm',P(u-.5,4.45,.9),(d[0],d[1]),(-n[0]*.15,-n[1]*.15),.1,(1,.86,.66),'fb');ctx.lights.append(P(u,4.35,1.25))
                for u in np.arange(6,L-3,18): strip(u-.08,u+.08,0,H,.2,mul(b.col,.7),'Metal','frl')
            continue
        # ----- masonry
        if base==0 and not arc: strip(0,L,0,.55,.07,mul(stone,.7),'Stone','frlt')
        if base<GF and not arc: strip(0,L,GF-.28,.28,.14,stone,'Stone','frltb')
        # cornice
        co=b.o.get('cornice',.55 if old else .25)
        strip(-.0,L,H-.45,.25,co*.5,stone,'Stone','fb' if fr0 else 'f');strip(0,L,H-.2,.28 if old else .55,co,stone,'Stone','frlb' if fr0 else 'fb')
        if (front or L>8) and base<GF+1:
            sw,s0=(.38,.8) if b.kind=='sandstone' else (.45,.9); s1=2.7 if b.kind=='sandstone' else 2.5
            bal=b.o.get('balcony',0) if front else 0
            # what stands in which axis comes from the wave function collapse map, the shader draws windows, shutters and stairwells from the same cells
            for f in range(nf):
                v=GF+f*fh
                if b.kind=='sandstone' and f==0: strip(0,L,v-.02,.2,.2,stone,'Stone','frltb')
                T_=[wfc.module(CITY,b.kind,b.seed,L,i,f) for i in range(nb)] if front else [wfc.BLANK]*nb;i=-1
                while i+1<nb:
                    i+=1;t=T_[i];u=(i+.5)*bw;w=(.80 if t==wfc.WIDE else .56 if t==wfc.PAIR else sw)*bw/2;fw=t==wfc.BALC
                    if t in(wfc.BLANK,wfc.STAIR): continue
                    if not fw: strip(u-w-.12,u+w+.12,v+s0-.14,.14,.16,stone,'Stone','fb')   # tops are above eye level, never seen
                    if b.o.get('hood') and f in(0,1) and t!=wfc.WIDE: strip(u-w-.2,u+w+.2,v+s1+.12,.2,.26,stone,'Stone','frlb' if f<1 else 'fb')
                    if fw and bal and (bal>.6 or (i+f//2)%2==0):
                        i0=i
                        while bal>.6 and i+1<nb and i-i0<3 and T_[i+1]==wfc.BALC: i+=1     # neighbours share one long balcony
                        dp=.95;solid=b.o.get('balsolid')
                        u0,u1=i0*bw+.05,(i+1)*bw-.05
                        strip(u0,u1,v-.12,.16,dp,stone,'Stone','frlb')
                        rc=mul(stone,.95) if solid else RAIL;mt='Stone' if solid else 'Metal'
                        if solid:strip(u0,u1,v+.04,.95,dp,rc,mt,'frl')
                        else:
                            strip(u0,u1,v+.98,.06,dp,rc,mt,'f',dz=dp-.05);strip(u0,u1,v+.98,.06,dp,rc,mt,'rl')
                            k=max(2,int((u1-u0)/b.o.get('bar',1.1)))
                            for j in range(k+1):
                                uu=u0+(u1-u0)*j/k;m.quad(mt,P(uu-.02,v+.04,dp-.02),P(uu+.02,v+.04,dp-.02),P(uu+.02,v+1,dp-.02),P(uu-.02,v+1,dp-.02),rc,two=False)
            if b.o.get('pilaster') and front:
                for i in range(0,nb+1,b.o['pilaster']):
                    u=min(max(i*bw,.25),L-.25);strip(u-.22,u+.22,GF,H-GF-.45,.13,stone,'Stone','frl')
            if b.o.get('quoin') and front:
                for u in(.3,L-.3): strip(u-.3,u+.3,GF,H-GF-.45,.1,stone,'Stone','frl')
        if front and base==0 and not arc and b.o.get('shops',True):
            i=0
            for j in range(nb): # shop front relief: frames, mullions, door leaf, shutters (some half down)
                a0,a1=j*bw+.07*bw,(j+1)*bw-.07*bw;q=R.random()
                strip(a0-.06,a0+.05,.5,2.8,.05,DARK,'Metal','f');strip(a1-.05,a1+.06,.5,2.8,.05,DARK,'Metal','f');strip(a0,a1,2.62,.07,.05,DARK,'Metal','f')
                if q<.55: strip((a0+a1)/2-.03,(a0+a1)/2+.03,.5,2.15,.05,DARK,'Metal','f')
                if q>.74: # roller shutter
                    y=.5 if q>.88 else R.uniform(1.3,2.2);g=mul(lin(R.choice(['#7f8488','#6d7276','#8b867a'])),.8)
                    n_=max(2,int((3.3-y)/.5))
                    for t in range(n_): v0=y+(3.3-y)*t/n_;m.quad('Metal',P(a0,v0,.09),P(a1,v0,.09),P(a1,v0+(3.3-y)/n_,.05),P(a0,v0+(3.3-y)/n_,.05),g)
                    strip(a0,a1,3.2,.2,.18,DARK,'Metal','fb')
            while i<nb: # awnings, canopies, illuminated fascia
                k=min(R.choice([1,2,2,3]),nb-i);t=R.random();u0,u1=i*bw+.15,(i+k)*bw-.15
                if t<.4:
                    c0=lin(R.choice(['#7c1f1f','#1f3a5a','#25452f','#8a7a5a','#30302f','#a0522d','#c9c2b0']))
                    m.quad('Stone',P(u0,2.75,1.35),P(u1,2.75,1.35),P(u1,3.6,.05),P(u0,3.6,.05),c0,two=True);m.quad('Stone',P(u0,2.5,1.35),P(u1,2.5,1.35),P(u1,2.75,1.35),P(u0,2.75,1.35),mul(c0,1.3),two=True)
                elif t<.68:
                    strip(u0,u1,3.36,.5,.16,DARK,'Metal','frltb');q=R.choice([(1,.78,.5),(1,.9,.75),(.55,.8,1),(1,.35,.25),(.4,1,.6),(1,.6,.2)])
                    m.box('LightWarm',P(u0+.15,3.5,.17),(d[0]*(u1-u0-.3),d[1]*(u1-u0-.3)),(-n[0]*.02,-n[1]*.02),.2,mul(q,.75),'f')
                elif t<.8: strip(u0,u1,3.45,.12,1.5,DARK,'Metal','frltb')
                i+=k
        if arc: arcade(m,P,L,d,n,H,stone,R)
    roof(ctx,b,R)
def arcade(m,P,L,d,n,H,stone,R):
    """Bernese Laube: arches in front plane; the wall behind is dark ground floor (depth is faked by a recessed glowing back wall)"""
    nb=max(1,round(L/3.7));w=L/nb;dp=.5;out=2.9 # arcade projects over the pavement line: facade plane = +0, arcade front = +0.35
    hA=3.5;hs=2.0
    f=.38;z=-2.6
    m.quad('Stone',P(0,0,z),P(L,0,z),P(L,GF,z),P(0,GF,z),mul(stone,.55))
    m.quad('Stone',P(0,GF-.35,z),P(L,GF-.35,z),P(L,GF-.35,f),P(0,GF-.35,f),mul(stone,.8))
    m.quad('Stone',P(0,.02,f),P(L,.02,f),P(L,.02,z),P(0,.02,z),mul(stone,.45))
    for i in range(nb):
        u0,u1=i*w,(i+1)*w;p=.42;x0,x1=u0+p,u1-p;r=(x1-x0)/2;cx=(x0+x1)/2;ry=hA-hs
        # shop glow behind the arch
        g=R.choice([(1,.72,.42),(1,.8,.55),(.95,.85,.7),(1,.66,.35)]);k=R.uniform(.03,.2)
        for e,(v0,v1,f0) in enumerate(((.55,1.5,.5),(1.5,2.75,1.1))):      # shop window: brighter towards the top, with mullions
            for a0,a1,kk in((x0-.1,cx-.04,R.uniform(.45,.9)),(cx+.04,x1+.1,R.uniform(.45,.9))): m.quad('LightWarm',P(a0,v0,-2.58),P(a1,v0,-2.58),P(a1,v1,-2.58),P(a0,v1,-2.58),tuple(k*f0*q*kk for q in g))
        if R.random()<.5: m.box('LightWarm',P(cx-.9,3.0,-2.5),(d[0]*1.8,d[1]*1.8),(-n[0]*.05,-n[1]*.05),.3,tuple(.35*q for q in R.choice([(1,.75,.4),(1,.35,.2),(.6,.9,.7),(1,.85,.6)])),'f')
        T=np.linspace(math.pi,0,7);A=[(cx+r*math.cos(t),hs+ry*math.sin(t)) for t in T]
        # front spandrel
        for (ua,va),(ub,vb) in zip(A[:-1],A[1:]):
            m.quad('Stone',P(ua,va,f),P(ub,vb,f),P(ub,GF-.2,f),P(ua,GF-.2,f),stone)
            m.quad('Stone',P(ua,va,f),P(ua,va,-.3),P(ub,vb,-.3),P(ub,vb,f),mul(stone,.8))
        for a,b in((u0,x0),(x1,u1)): m.quad('Stone',P(a,0,f),P(b,0,f),P(b,GF-.2,f),P(a,GF-.2,f),stone)
        m.quad('Stone',P(x0,0,f),P(x0,0,-.3),P(x0,hs,-.3),P(x0,hs,f),mul(stone,.8));m.quad('Stone',P(x1,0,-.3),P(x1,0,f),P(x1,hs,f),P(x1,hs,-.3),mul(stone,.8))
        # buttress (sloped pier foot, typical for Bern)
        for uu in ([u0] if i else []):
            m.quad('Stone',P(uu-.36,0,f+.75),P(uu+.36,0,f+.75),P(uu+.36,2.9,f+.02),P(uu-.36,2.9,f+.02),mul(stone,.95))
            m.tri('Stone',P(uu+.36,0,f+.75),P(uu+.36,0,f),P(uu+.36,2.9,f+.02),mul(stone,.85));m.tri('Stone',P(uu-.36,0,f),P(uu-.36,0,f+.75),P(uu-.36,2.9,f+.02),mul(stone,.85))
    m.box('Stone',P(0,GF-.2,f+.12),(d[0]*L,d[1]*L),(-n[0]*(f+.12),-n[1]*(f+.12)),.25,stone,'ftb')
def ring(p,h0,dist,rise): 
    q=p.buffer(-dist,join_style=2)
    return q
def roof(ctx,b,R):
    m=ctx.m;near=b.layer=='near';p=b.poly;H=b.y0+b.h
    if b.roof=='flat':
        if near or b.o.get('roofvis'):
            m.poly('Roof',list(p.exterior.coords)[:-1],H-.05,lin('#3c3d3f'))
            A=p.area
            for _ in range(min(5,int(A/350))):
                for _t in range(6):
                    x0,y0,x1,y1=p.bounds;x,y=R.uniform(x0,x1),R.uniform(y0,y1);w,dp,h=R.uniform(2,5),R.uniform(2,5),R.uniform(1.2,2.8)
                    if p.buffer(-4).contains(Point(x,y)): m.cbox('Metal',(x,H,y),w,h,dp,lin('#6f7376'),0,'frlkt');break
        return
    mrr=p.minimum_rotated_rectangle;rc=b.o.get('roofcol') or R.choice(ROOFT);pitch=b.o.get('pitch',.85)
    simple=mrr.area>0 and p.area/mrr.area>.8
    ov=.55 if near else 0
    if b.roof=='row':
        c=sorted(mrr.exterior.coords[:-1],key=lambda q:abs(q[0]))[:2];ok=simple and abs(c[0][0]-c[1][0])<.22*abs(c[0][1]-c[1][1])   # front edge must run along the street
    if b.roof=='row' and ok: # ridge parallel to street, eaves towards the street
        x0,y0,x1,y1=p.bounds;sg=1 if x0+x1>0 else -1;dep=min(x1-x0,15)
        c=[q for q in mrr.exterior.coords[:-1]];c.sort(key=lambda q:abs(q[0]));f=sorted(c[:2],key=lambda q:q[1]);k=sorted(c[2:],key=lambda q:q[1])
        def L(a,c,t): return (a[0]+(c[0]-a[0])*t,a[1]+(c[1]-a[1])*t)
        fd=math.hypot(k[0][0]-f[0][0],k[0][1]-f[0][1]) or 1;t=min(.5,7/fd);rh=t*fd*pitch
        o0=L(f[0],k[0],-ov/fd);o1=L(f[1],k[1],-ov/fd);r0=L(f[0],k[0],t);r1=L(f[1],k[1],t);e0=L(f[0],k[0],2*t);e1=L(f[1],k[1],2*t)
        V=lambda q,y:(q[0],y,q[1]); lo=H-ov*pitch*.4
        A=(V(o0,lo),V(o1,lo),V(r1,H+rh),V(r0,H+rh)); A=A if sg>0 and False else A
        # winding: seen from the street
        if sg>0: m.quad('Roof',A[1],A[0],A[3],A[2],rc);m.quad('Roof',V(e0,H),V(e1,H),V(r1,H+rh),V(r0,H+rh),rc)
        else: m.quad('Roof',*A,rc);m.quad('Roof',V(e1,H),V(e0,H),V(r0,H+rh),V(r1,H+rh),rc)
        for (o,r,e,s) in((o0,r0,e0,-1),(o1,r1,e1,1)): # gable ends
            a,c=(o,e) if (s<0)!=(sg<0) else (e,o)
            m.tri('Stone',V(a,lo if a is o else H),V(c,lo if c is o else H),V(r,H+rh),b.col)
        W=math.hypot(f[1][0]-f[0][0],f[1][1]-f[0][1])
        if near:
            nd=max(1,round(W/3.6));ax=((f[1][0]-f[0][0])/W,(f[1][1]-f[0][1])/W);inn=((k[0][0]-f[0][0])/fd,(k[0][1]-f[0][1])/fd)
            for i in range(nd): dormer(m,L(f[0],f[1],(i+.5)/nd),ax,inn,H,pitch,b,rc,R,sg)
            for i in range(R.choice([1,1,2])):
                q=L(r0,r1,R.uniform(.12,.88));m.cbox('Stone',(q[0]+inn[0],H+rh-1.6,q[1]+inn[1]),.7,2.9,1.1,mul(b.col,.6),0,'frlkt')
        return
    # hip via inset ring (any footprint)
    p2=p.buffer(ov,join_style=2) if ov else p
    p2=orient(p2.simplify(.3),1);mn=math.sqrt(p.area)
    D=b.o.get('inset') or min(5.5,.42*min(math.dist(mrr.exterior.coords[0],mrr.exterior.coords[1]),math.dist(mrr.exterior.coords[1],mrr.exterior.coords[2])))
    q=p2.buffer(-(D+ov),join_style=2,mitre_limit=8)
    if q.is_empty or q.geom_type!='Polygon' or len(p2.interiors): 
        m.poly('Roof',list(p2.exterior.coords)[:-1],H,rc);return
    q=orient(q,1);import mapbox_earcut as ec
    O=np.array(p2.exterior.coords[:-1]);I=np.array(q.exterior.coords[:-1]);V=np.concatenate([O,I[::-1]])
    T=ec.triangulate_float64(V,np.array([len(O),len(V)],np.uint32)).reshape(-1,3);Y=np.concatenate([np.full(len(O),H-ov*pitch*.5),np.full(len(I),H+D*pitch)])
    for t in T:
        a,b1,c=t
        if (V[b1]-V[a])[0]*(V[c]-V[a])[1]-(V[b1]-V[a])[1]*(V[c]-V[a])[0]<0: b1,c=c,b1
        m.tri('Roof',*[(V[k][0],Y[k],V[k][1]) for k in(a,b1,c)],rc)
    m.poly('Roof',I,H+D*pitch,mul(rc,.8))
    if near:
        for a,c,L in edges(b.poly):
            d=((c[0]-a[0])/L,(c[1]-a[1])/L);n=(d[1],-d[0])
            if L<6 or not seen(a,c,n) or n[0]*(-math.copysign(1,(a[0]+c[0])/2))<.3: continue
            nd=max(1,round(L/4.2))
            for i in range(nd):
                t=(i+.5)/nd
                if .08<t<.92: dormer(m,(a[0]+d[0]*L*t,a[1]+d[1]*L*t),d,(-n[0],-n[1]),H,pitch,b,rc,R,None)
        for _ in range(3):
            g=q.exterior.interpolate(R.random(),normalized=True);m.cbox('Stone',(g.x,H+D*pitch-1.5,g.y),.7,2.8,1.2,mul(b.col,.6),0,'frlkt')
def dormer(m,p,ax,inn,H,pitch,b,rc,R,sg):
    """p on the wall top line, ax along the wall, inn into the building"""
    if sg==1: ax=(-ax[0],-ax[1])          # ax must point right as seen from the street
    w,h=1.25,1.35;off=.9
    f=lambda u,v,dd:(p[0]+ax[0]*u+inn[0]*dd,H+v,p[1]+ax[1]*u+inn[1]*dd)
    v0=off*pitch;v1=v0+h;dk=v1/pitch;dt=(v1+.5)/pitch
    m.quad('Stone',f(-w/2,v0,off),f(w/2,v0,off),f(w/2,v1,off),f(-w/2,v1,off),b.col)
    m.tri('Stone',f(-w/2-.12,v1,off),f(w/2+.12,v1,off),f(0,v1+.55,off),b.col)
    lit=R.random();c=R.choice([(1,.72,.42),(1,.8,.55),(1,.62,.32)]);k=R.uniform(.25,.7) if lit<.35 else .004
    m.quad('LightWarm',f(-w*.36,v0+.2,off-.02),f(w*.36,v0+.2,off-.02),f(w*.36,v1-.08,off-.02),f(-w*.36,v1-.08,off-.02),tuple(k*q for q in c))
    m.tri('Stone',f(w/2,v0,off),f(w/2,v1,dk),f(w/2,v1,off),mul(b.col,.9));m.tri('Stone',f(-w/2,v0,off),f(-w/2,v1,off),f(-w/2,v1,dk),mul(b.col,.9))
    m.quad('Roof',f(w/2+.15,v1-.06,off-.2),f(w/2+.15,v1-.06,dk),f(0,v1+.6,dt),f(0,v1+.6,off-.2),rc);m.quad('Roof',f(0,v1+.6,off-.2),f(0,v1+.6,dt),f(-w/2-.15,v1-.06,dk),f(-w/2-.15,v1-.06,off-.2),rc)
