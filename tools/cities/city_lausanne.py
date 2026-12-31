"""Lausanne: Rue de Genève – covered section under Chauderon, then the open Flon district; cathedral on the hill ahead."""
from build import *
from landmarks import *
AX=[(-700,250),(-560,222),(-347,180),(-215,125),(-90,83),(7,49),(62,21),(125,-49),(200,-140)]
TE=190
def make():
    c=City('lausanne',9);R=c.R;m=c.m;o,_=osm.load('lausanne');st=Street(AX);st.s0,_,_=st.frame((-560,222))
    FL=[('brick','#a84a34'),('plaster','#d08a2c'),('plaster','#3f7f8c'),('plaster','#b5443a'),('concrete_wall','#a9a59a'),('plaster','#d9c25a'),('brick','#8a5a48'),('plaster','#5f8a5a'),('plaster','#cfc8b8'),('plaster','#7a5a8c')];PL=[lin(x) for x in('#cfc3a8','#c2b79f','#d6cdbb','#b8a98e','#c7b2a0')];i=0;rt=[lin('#7a4231'),lin('#6f4336'),lin('#5a4a44')]
    HX,HS=-14,1010;PF=[(196,0),(150,18),(104,36),(72,46.2),(0,46.2)]
    def hill(x,s):
        a=abs(x);r=math.hypot(x-HX,s-HS);k=float(np.interp(r,[p[0] for p in PF[::-1]],[p[1] for p in PF[::-1]]));return max(k,min(26,max(0,(a-34)*.30)) if x<0 else min(16,max(0,(a-150)*.12)))
    for d in layout(o,st,front=(10.8,10.8),jit=(.12,2)):
        q=d['poly'];h=d['h'];x,s=q.centroid.x,q.centroid.y;k=dict(seed=R.random())
        if math.hypot(x-HX,s-HS)<78: continue
        if q.bounds[3]<TE+4 or s>1300 or abs(x)>800: continue
        if d['row']==1 and s<850:
            if q.bounds[1]<TE+2: q=q.intersection(sbox(-300,TE+2,300,2000))
            if q.geom_type!='Polygon' or q.area<40: continue
            kd,cl=FL[i%len(FL)];i+=1;h=h if 12<h<30 else R.uniform(13,20);k.update(balcony=R.choice([0,0,.3]),cornice=.35)
            c.b.append(B(q,h,kd,tuple(.62*v+.38*w for v,w in zip(lin(cl),(.36,.32,.27))),'flat' if R.random()<.7 else 'hip','near',roofcol=R.choice(rt),**k));continue
        if h<=5: h=R.uniform(12,19) if d['area']>100 else 8
        lay='mid' if abs(x)<170 and s<860 else 'skyline'
        if d['area']<70: continue
        c.b.append(B(q,h+4,'plaster',R.choice(PL),'hip' if d['area']<900 else 'flat',lay,y0=max(0,hill(x,s)-4),roofcol=R.choice(rt),**k))
    tunnel(m,-60,TE);m.layer='near';con=lin('#8b877d')                                # portal towards the Flon
    m.box('Stone',(-40,6.3,TE-1),(80,0),(0,1.2),5,con,'kt');m.box('Stone',(7.7,0,TE-1),(30,0),(0,1.2),6.3,con,'k');m.box('Stone',(-37.7,0,TE-1),(30,0),(0,1.2),6.3,con,'k')
    m.flood=.3;deck_bridge(m,768,14,-170,170,7.4,name='landmark_grandpont',col=lin('#a39b86'));m.flood=0.
    cathedral_lausanne(m,HX,HS-42,46,1.35);m.layer='landmark_hill';m.rev('Foliage',(HX,0,HS),PF,lin('#1a2016'),24)
    for _ in range(170):                                                             # lit windows and lanterns of the old town on the slope
        a=-math.pi/2+R.uniform(-1.25,1.25);r=R.uniform(80,192);y=float(np.interp(r,[p[0] for p in PF[::-1]],[p[1] for p in PF[::-1]]))+R.uniform(1.5,6);q=R.uniform(.5,1.0);k=R.uniform(.25,.9);x_,s_=HX+r*math.cos(a),HS+r*math.sin(a)-3
        m.quad('LightWarm',(x_-q/2,y,s_),(x_+q/2,y,s_),(x_+q/2,y+q*1.4,s_),(x_-q/2,y+q*1.4,s_),tuple(k*t for t in R.choice([(1,.7,.4),(1,.8,.55),(1,.62,.3)])))
    spire_church(m,150,930,14,58,1.1,'skyline_francois')
    c.lampcol='#ffbf80';c.ground((10.8,10.8),lo=TE);c.ground((7.72,7.72),lo=-60,hi=TE);c.plain(-600,-10.7,TE,1500);c.plain(10.7,600,TE,1500);c.plain(-10.8,10.8,750,1500)
    c.street_lamps(8.5,8.2,30,lo=TE+12,hi=735)
    for s in range(-57,TE,6):
        for x in(-3.3,3.3): c.lamp(x,6.05,s+3,'#ffe9c8',.9)
    c.barriers(lo=TE+4);furnish(c,9.3,TE+8,745,R,.42)
    for s in np.arange(TE+20,740,17):
        for sd in(-1,1):
            if R.random()<.4: c.trees.append({'pos':[sd*9.8,.14,-round(float(s),2)],'rotY':1.,'scale':round(R.uniform(.65,.9),2),'kind':'maple'})
    for x,s,n in((-10.5,225,'klub_foehn'),(10.5,268,'neon402'),(-10.5,330,'garage_du_lac'),(10.5,385,'ramen_kebab'),(-10.5,470,'alpenkick')): c.sign(x,6.8,s,math.pi/2 if x<0 else -math.pi/2,5,2.5,n)
    c.people(TE+5,TE+60,40);c.people(380,425,50);c.extra['tunnel']={'z0':60,'z1':-TE,'halfWidth':7.7,'height':6.3}
    c.fog={'color':'#17171f','density':.001};c.mood={'time':'club night','sky':'#0b0f1e','horizon':'#38304a','keyColor':'#ffbf80','accent':'#ff4fa0','wetness':.45}
    return c
