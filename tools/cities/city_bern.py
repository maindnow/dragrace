"""Bern: Gerechtigkeitsgasse / Kramgasse / Marktgasse, driven west: arcades, Zytglogge, Käfigturm; Bundeshaus on the left."""
from build import *
from landmarks import *
AX=[(600,130),(513,81),(403,44),(293,26),(-37,25),(-110,20),(-198,23),(-330,51),(-480,15),(-640,-30)]
def make():
    c=City('bern',3);R=c.R;m=c.m;o,_=osm.load('bern');st=Street(AX);st.s0,_,_=st.frame((403,44))
    SS=[lin(x) for x in('#a3a08a','#989a83','#aca68e','#9fa08e','#b3ab93','#8f927e')];SH=[lin(x) for x in('#3f5a4a','#5a6a60','#6b4a36','#4a5560')]
    zs=st.frame((-45,22))[0];hole=[sbox(-20.5,zs-2,-7,zs+15),sbox(-14,772,14,790)];hu=hole[0].union(hole[1]).buffer(.5)
    for d in layout(o,st,front=(11.2,11.2),jit=(0,0)):
        q=d['poly'];h=d['h'];x,s=q.centroid.x,q.centroid.y;k=dict(seed=R.random())
        if h in(64,100,50,49) or (h==21 and d['area']>900): continue               # own landmark models
        if d['row']==1 and -75<s<870:
            if any(q.intersects(z) for z in hole): q=q.difference(hu);q=max(getattr(q,'geoms',[q]),key=lambda g:g.area)
            if q.area<25: continue
            h=R.choice([14,15,15.5,16.5,17.5]);k.update(arcade=1,hood=R.random()<.45,shutters=R.choice(SH) if R.random()<.35 else None,cornice=.8,pitch=.95,trim=mul(R.choice(SS),1.25))
            c.b.append(B(q,h,'sandstone',R.choice(SS),'row','near',**k));continue
        if h<=5: h=R.uniform(11,16) if d['area']>70 else 7
        lay='mid' if abs(x)<200 and s<880 else 'skyline'
        if h<9: continue
        c.b.append(B(q,h,'sandstone' if s<900 else 'plaster',R.choice(SS),'hip',lay,**k))
    print('  zytglogge at s',zs);zytglogge(m,-13.4,zs);kaefigturm(m,0,775);bundeshaus(m,-150,640,6,.95)
    # Bern minster: 100 m spire, left of the street, seen above the roofs
    m.layer='skyline_muenster';g=lin('#a8a58f');gothic_spire(m,-112,250,0,14,58,100,g,.55);m.cbox('Stone',(-112,0,222),22,20,44,g,0,'frlk',.3);rr=lin('#7a4231')
    m.quad('Roof',(-124,20,244),(-124,20,200),(-112,34,200),(-112,34,244),rr);m.quad('Roof',(-100,20,200),(-100,20,244),(-112,34,244),(-112,34,200),rr)
    for i,(x,s) in enumerate(((8.6,60),(-8.6,150),(8.6,235),(-8.6,330),(8.6,420),(8.6,545),(-8.6,640))): fountain(m,x,s,coat=((.45,.05,.04),(.05,.1,.4),(.05,.3,.12))[i%3])
    RB=((.5,.015,.015),(.01,.01,.012));SW=((.55,.015,.015),(.7,.7,.68),(.55,.015,.015));YB=((.75,.5,.03),(.01,.01,.012))
    for i,s in enumerate(np.arange(-30,745,15.5)):
        sd=(-1,1)[i%2]
        if not(sd<0 and zs-34<s<zs+18): flag(m,sd*11.1,float(s),10.5,sd,(RB,SW,RB,YB)[i%4],R)
    tram(m,8.95,640,32,col=lin('#b3121b'),band=lin('#b3121b'))
    c.lampcol='#ffb060';c.walk='Ground_cobblestone';c.ground((11.2,11.2));c.plain(-600,-11.1,-120,1500);c.plain(11.1,600,-120,1500);c.plain(-11.2,11.2,750,1500)
    for s in range(-45,745,24):                                                      # lamps hang on wires across the lane, as in the old town
        if abs(s-zs)<8: continue
        c.lamp(0,8.2,s,i=1.25);c.wires.append([[-11,9.2,-s],[0,8.5,-s],[11,9.2,-s]]);m.layer='near';m.rev('Metal',(0,8.18,s),[(.32,.1),(.3,.2),(.05,.42)],RAIL,10);m.cbox('LightWarm',(0,8.1,s),.34,.1,.34,(1,.72,.4),0,'frlkb')
    for s in range(-40,745,8):
        for sd in(-1,1): c.lamp(sd*12.5,2.9,s,'#ffb060',.09)                         # glow inside the arcades
    c.barriers(x=7.1)
    for x,s,n in((-10.7,95,'beiz_steinbock'),(10.7,180,'montres_quartier'),(10.7,300,'beiz_steinbock')): c.sign(x,6.2,s,math.pi/2 if x<0 else -math.pi/2,3.4,1.7,n)
    c.people(-6,70,80,8,10.4);c.people(380,425,50,8,10.4);c.fog={'color':'#1a1712','density':.0012};c.mood={'time':'warm old town night','sky':'#0a0f1c','horizon':'#2b2a33','keyColor':'#ffb060','accent':'#ffcf87','wetness':.5}
    return c
