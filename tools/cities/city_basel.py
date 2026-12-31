"""Basel: Westquaistrasse in the Rhine harbour Kleinhüningen, driven south; Rhine on the right, harbour on the left."""
from build import *
from landmarks import *
AX=[(-175,430),(-217,269),(-269,139),(-351,-95),(-368,-182),(-433,-390),(-460,-470),(-475,-640)]
def make():
    c=City('basel',5);R=c.R;m=c.m;o,_=osm.load('basel');st=Street(AX);st.s0,_,_=st.frame((-217,269))
    IND=[lin(x) for x in('#7c868c','#6d7f8a','#8f8a7c','#5e6a70','#93705a','#87918c')];CW=[lin(x) for x in('#a39d92','#8f8b82','#b0a998')];BR=[lin(x) for x in('#8c4f3c','#7b4234')];PL=[lin(x) for x in('#cfc6b0','#bfae92','#c9c9c0','#b58f74')]
    for d in layout(o,st,front=(12,13)):
        q=d['poly'];h=d['h'];x,s=q.centroid.x,q.centroid.y;k=dict(seed=R.random())
        if x>0 and s<720 and d['row']<3 and x<240: continue                       # river side: cranes and containers instead
        if d['row']==1 and s<840:
            if d['area']<60: continue
            h=max(h if h>5 else 0,R.uniform(10,18) if d['area']>250 else R.uniform(6,10));kd=R.choices(['corrugated','concrete_wall','brick'],(4,2,2))[0]
            c.b.append(B(q,h,kd,R.choice({'corrugated':IND,'concrete_wall':CW,'brick':BR}[kd]),'flat','near',shops=False,**k));continue
        if h<=5: h=R.uniform(11,20) if d['area']>400 else R.uniform(8,13)
        lay='mid' if abs(x)<300 and s<860 else 'skyline'
        if d['area']<90: continue
        c.b.append(B(q,h,'corrugated' if d['area']>1200 else 'plaster',R.choice(IND if d['area']>1200 else PL),'flat' if d['area']>700 else 'hip',lay,**k))
    # own infill along the harbour basin (open storage in reality)
    silo(m,-24,92,6,4.2,40);silo(m,-26,330,5,4.6,34,col=lin('#b3aa98'));silo(m,-25,560,6,4.,42)
    occ=[sbox(-60,75,-15,150),sbox(-60,312,-15,382),sbox(-60,544,-15,612)];c.b=[b for b in c.b if not any(b.poly.intersects(z) for z in occ)]
    near=[b.poly for b in c.b if b.layer=='near']+occ;s=-55
    while s<800:
        z=sbox(-42,s,-12.5,s+38)
        if not any(z.buffer(2).intersects(p) for p in near):
            if R.random()<.55:
                kd=R.choice(['corrugated','brick','corrugated']);c.b.append(B(sbox(-12.5-R.uniform(16,26),s+2,-12.5,s+36),R.uniform(9,17),kd,R.choice(IND if kd=='corrugated' else BR),'flat','near',shops=False,seed=R.random()))
            else: containers(m,-21.5,s+6,4,3,4,R)
        s+=40
    for s in(45,235,430,640): crane(m,33,s,sd=1,col=lin('#c98a1c') if s%2 else lin('#2f6da3'))
    for s in(76,135,170,262,300,340,460,505,560,670): containers(m,17,s,5,2,3,R)
    barge(m,62,20);barge(m,84,300,110,seed=9);barge(m,60,520,90,load=False)
    roche(m,-300,1480,178,62,6,flip=1);roche(m,-62,1540,205,58,7,flip=1,depth=22);muenster_basel(m,46,1330);spire_church(m,135,1290,10,66,1.2,'skyline_martin')
    c.water=[{'x0':42,'x1':238,'z0':-1150,'z1':350,'y':-3},{'x0':-150,'x1':-62,'z0':-470,'z1':300,'y':-3}];m.layer='mid'
    for w in c.water: m.quad('Water',(w['x0'],-3,-w['z1']),(w['x1'],-3,-w['z1']),(w['x1'],-3,-w['z0']),(w['x0'],-3,-w['z0']),(.01,.02,.03))
    m.quad('Stone',(42,-3.2,-350),(42,-3.2,1150),(42,0,1150),(42,0,-350),(.25,.24,.22))
    c.ground((12,13),mat='Ground_asphalt_city')
    c.plain(-62,-11.9,-120,1500);c.plain(-700,-150,-120,1500);c.plain(-150,-62,470,1500);c.plain(12.9,42,-120,1500);c.plain(238,700,-120,1500);c.plain(-12,13,750,1500)
    m.layer='mid'
    for x in(14.6,16.04): m.cbox('Metal',(x,.0,340),.09,.12,800,(.35,.33,.3),0,'rlt')
    c.lampcol='#ffc48a';c.street_lamps(8.6,9,33,hi=740);c.barriers();furnish(c,9.9,-50,745,R,.3)
    for s in np.arange(-30,740,70): c.lamp(33,30,float(s)+15,'#fff0d8',5);c.prop('flood_light',14,.0,float(s)+15,-math.pi/2)
    for x,s,n in((-11.7,60,'turbo_baer'),(-11.7,215,'neon402'),(-11.7,400,'ramen_kebab')): c.sign(x,6.5,s,math.pi/2,6,3,n)
    for s in np.arange(-20,740,46): c.prop(R.choice(['wooden_crate','barrel','old_tyre','utility_box','recycling_container']),R.choice([-10.6,10.9]),.14,float(s),R.uniform(0,3))
    c.people(-6,60,60);c.people(385,420,35);c.fog={'color':'#171d26','density':.0013};c.mood={'time':'hazy harbour night','sky':'#0c121c','horizon':'#3a3a3c','keyColor':'#ffc48a','accent':'#ff8a3c','wetness':.55}
    return c
