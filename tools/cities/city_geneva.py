"""Genf: Quai Wilson / Quai du Mont-Blanc towards Pont du Mont-Blanc; lake and Jet d'Eau on the left, grand hotels on the right."""
from build import *
from landmarks import *
AX=[(95,720),(121,550),(147,381),(172,279),(172,257),(147,205),(88,117),(37,44),(-44,-48),(-121,-139),(-202,-246)]
def make():
    c=City('geneva',11);R=c.R;m=c.m;o,_=osm.load('geneva');st=Street(AX);st.s0,_,_=st.frame((147,381))
    CR=[lin(x) for x in('#d8ccb2','#cfc6b4','#e0d8c6','#c8b99b','#d5c7b8','#bfb8aa')];ZN=[lin(x) for x in('#4a5158','#555a5e','#3f464e')]
    for d in layout(o,st,front=(12,12.2),jit=(.1,2)):
        q=d['poly'];h=d['h'];x,s=q.centroid.x,q.centroid.y;k=dict(seed=R.random())
        if x<0 and s<815: continue
        if h<=5: h=R.uniform(17,24) if d['area']>130 else R.uniform(6,12)
        if d['row']==1 and s<860 and x>0:
            if d['area']<90: continue
            h=max(h,21)+R.uniform(0,2);hotel=d['area']>500
            k.update(bar=1.4,balcony=R.choice([.7,.7,.3]),hood=1,quoin=not hotel,pilaster=2 if hotel else 0,cornice=.75,pitch=1.5,inset=3.2,roofcol=R.choice(ZN),flood=R.choice([.0,.12,.3,.42]),trim=lin('#e6dfce'))
            c.b.append(B(q,h,'plaster',R.choice(CR),'hip','near',**k));continue
        lay='mid' if abs(x)<260 and s<860 else 'skyline'
        if h<8 or abs(x)>850 or s>1250: continue
        c.b.append(B(q,h,'plaster',R.choice(CR),'hip' if d['area']<900 else 'flat',lay,roofcol=R.choice(ZN+[lin('#6f4336')]),pitch=1.,**k))
    # the Jet d'Eau is moved into the driver's view (artistic shift), true height 140 m
    c.extra['jet']={'pos':[-190,-1,-610],'height':140,'wind':[26,0,-10]};steamer(m,-62,300);steamer(m,-150,520,60)
    for s in np.arange(-40,250,9.5):
        for r in range(2):
            if R.random()<.8: boat(m,-22-r*17+R.uniform(-1,1),s+R.uniform(-1,1),R.uniform(8,13),R=R,rot=math.pi/2+R.uniform(-.06,.06))
    for s in np.arange(395,700,13):
        if R.random()<.6: boat(m,-24-R.uniform(0,20),s,R.uniform(7,11),R=R,rot=R.uniform(-.4,.4))
    m.layer='landmark_pier'
    for s in(-46,40,130,215): m.cbox('Stone',(-32,-1.1,s),38,.5,2,(.32,.26,.19),0,'frlkt')
    m.layer='landmark_bridge';br=lin('#a9a69b');m.cbox('Stone',(-172,.2,790),320,1.1,18,br,0,'fkt',.12)   # Pont du Mont-Blanc
    for x in range(-320,-12,27): m.cbox('Stone',(x,-1.3,790),4,1.6,17,mul(br,.8),0,'frlk',.08);m.cbox('Metal',(x,1.3,781.6),.14,6.2,.14,RAIL,0,'frl');m.cbox('LightWarm',(x,7.5,781.6),.5,.6,.5,(1,.8,.55),0,'frlktb')
    for x in np.arange(-330,-12,1.7): m.quad('Metal',(x,1.3,781.2),(x+.12,1.3,781.2),(x+.12,2.3,781.2),(x,2.3,781.2),RAIL)
    m.cbox('Metal',(-172,2.3,781.2),320,.1,.1,RAIL,0,'ftb')
    st_pierre(m,-215,1230,26,1.25)
    m.layer='near'                                                                                            # quay wall and railing
    for s in np.arange(-60,750,6): m.quad('Stone',(-13.2,-1.4,s),(-13.2,-1.4,s+6),(-13.2,.14,s+6),(-13.2,.14,s),(.33,.32,.3))
    for s in np.arange(-60,750,2.4): m.cbox('Metal',(-13,.14,s),.1,1.05,.1,(.08,.1,.09),0,'fr')
    for y,h in((.5,.05),(.85,.05),(1.15,.08)):
        for s in range(-60,750,90): m.cbox('Metal',(-13,y,s+45),.1,h,90,(.08,.1,.09),0,'rt')
    c.water=[{'x0':-1300,'x1':-13.2,'z0':-835,'z1':320,'y':-1.2}];m.layer='mid';m.quad('Water',(-1300,-1.2,-320),(-13.2,-1.2,-320),(-13.2,-1.2,835),(-1300,-1.2,835),(.01,.02,.03))
    for x in range(-1300,-100,300): m.quad('Stone',(x,-1.4,834.9),(x+300,-1.4,834.9),(x+300,.02,834.9),(x,.02,834.9),(.12,.13,.14))   # far bank
    m.quad('Stone',(-100,-1.4,834.9),(-13.2,-1.4,834.9),(-13.2,.02,834.9),(-100,.02,834.9),(.12,.13,.14));c.ground((13.2,12.2));c.plain(12.1,650,-120,1500);c.plain(-12,12.1,750,1500);c.plain(-1300,-12,835,1500)
    c.street_lamps(8.7,8.5,27,hi=740,style='classic');c.barriers();furnish(c,9.9,-50,745,R,.4,sides=(1,));furnish(c,9.9,-50,745,R,0,sides=(-1,))
    for s in list(np.arange(-46,-8,13))+[72,128,196,262,330,372,452,520,575,620,665,705,740]: c.trees.append({'pos':[-11.4,.14,-round(float(s),2)],'rotY':round(R.uniform(0,6),2),'scale':round(R.uniform(.55,.7),2),'kind':'plane'})   # wide gaps keep the lake and the Jet d'Eau in view
    for s in np.arange(-40,745,22):
        if R.random()<.55: c.trees.append({'pos':[10.4,.14,-round(float(s),2)],'rotY':1.,'scale':.8,'kind':'plane'})
    for s in np.arange(-45,745,15): c.lamp(-12.9,3.4,float(s),'#ffd9a0',.35)
    for x,s,n in((12.3,55,'montres_quartier'),(12.3,170,'garage_du_lac'),(12.3,350,'montres_quartier')): c.sign(x-.3,7,s,-math.pi/2,5,2.5,n)
    for i,s in enumerate(np.arange(30,740,55)): flag(m,12.1,float(s),9.5,1,[((.55,.02,.02),(.75,.75,.72)),((.7,.45,.02),(.55,.02,.02))][i%2],R)
    c.people(-6,70,70);c.people(380,420,45);c.fog={'color':'#121d30','density':.0007};c.mood={'time':'clear night over the lake','sky':'#0a1530','horizon':'#2c3d5c','keyColor':'#ffc890','accent':'#9fd0ff','wetness':.2}
    return c
