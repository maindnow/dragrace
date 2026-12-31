"""Zürich-West: Pfingstweidstrasse, driven towards Hardbrücke; Prime Tower on the right."""
from build import *
from landmarks import *
AX=[(-640,220),(-484,152),(-325,83),(-147,35),(-26,-24),(182,-177),(420,-350)]
def make():
    c=City('zurich',7);R=c.R;o,_=osm.load('zurich')
    st=Street(AX);p,_,_=st.frame((-470,146));st.s0=p
    L=layout(o,st,front=(11.4,11.4));KG=['curtain_wall','concrete_wall','brick']
    G=[lin(x) for x in('#4a5f63','#50646e','#5f6a66','#3f5058')];CW=[lin(x) for x in('#9a978f','#a8a49a','#85847f','#b5afa3')];BR=[lin(x) for x in('#8c5a45','#7b5142','#96705a')];PL=[lin(x) for x in('#c9c0ad','#b9b4a8','#c4ab8b','#a9b0b0','#d0cabb')]
    prime=None
    for d in L:
        q=d['poly'];h=d['h'];x,s=q.centroid.x,q.centroid.y;k=dict(seed=R.random())
        if h==126:
            if prime is None or q.area>prime.area: prime=q
            continue
        if 0<x<75 and q.bounds[3]>398 and q.bounds[1]<530: continue      # open plaza in front of the Prime Tower
        if s>735 and abs(x)<45: continue                      # Hardbrücke / viaduct take over
        if h<=5: h=R.uniform(13,21) if d['area']>400 else (R.uniform(8,14) if d['area']>120 else 4)
        if d['row']==1: h=max(h,15 if d['area']>300 else 10)
        lay='near' if d['row']==1 and -75<s<850 else('mid' if abs(x)<230 and s<900 else 'skyline')
        if lay!='near' and h<7: continue
        if h>38: kd='curtain_wall'
        elif lay=='near': kd=R.choices(KG,(3,4,2))[0] if h>12 else 'brick'
        else: kd=R.choices(['curtain_wall','plaster'],(1,3))[0] if d['area']>600 else 'plaster'
        col=R.choice({'curtain_wall':G,'concrete_wall':CW,'brick':BR,'plaster':PL}[kd])
        if lay=='near' and kd!='curtain_wall': k['balcony']=R.choice([0,.7,.3]) if kd=='concrete_wall' else 0
        if lay=='near': k['flood']=R.choice([0,0,.1,.22])
        rf='hip' if lay!='near' and d['area']<500 and h<24 else 'flat'
        c.b.append(B(q,h,kd,col,rf,lay,**k))
    # Prime Tower: real footprint, brought a little closer to the street
    x0,y0,x1,y1=prime.bounds;print('  prime at x',prime.centroid.x,'s',prime.centroid.y)
    prime_tower(c.m,affinity.translate(prime,31-x0,462-prime.centroid.y))
    c.b=[b for b in c.b if b.layer=='near' or not b.poly.intersects(affinity.translate(prime,31-x0,462-prime.centroid.y).buffer(12))]
    deck_bridge(c.m,755,19,-170,170,6.6,name='landmark_hardbruecke')
    viaduct(c.m,842,-230,230,H=10.5,name='landmark_viadukt',skip=(-7,7))
    tram(c.m,-9.35,118);tram(c.m,9.35,436)
    grossmuenster(c.m,-46,1180,14,k=1.25);spire_church(c.m,30,1240,12,72,1.2,'skyline_grossmuenster')
    tv_tower(c.m,760,2140,285,150)
    c.ground((11.4,11.4));c.plain(-600,-11.3,-120,1500);c.plain(11.3,600,-120,1500);c.plain(-12.5,12.5,750,1500)
    c.street_lamps(8.4,8.5,28,hi=740);tr=lambda sd,s:(sd<0 and 112<s<160) or (sd>0 and 425<s<480);furnish(c,9.35,-50,745,R,.5,skip=tr);c.barriers()
    # tram poles and contact wires over both pavements (line 4 runs along the street)
    for s in range(-40,745,36):
        for sd in(-1,1): c.prop('tram_pole',sd*10.9,.14,s,-sd*math.pi/2)
        c.wires.append([[-10.9,7.4,-s],[10.9,7.4,-s]])
    for x in(-9.2,9.2): c.wires.append([[x,6.6,50],[x,6.6,-745]])
    for s in range(-30,740,19):
        for sd in(-1,1):
            if R.random()<.5 and not(sd<0 and 105<s<165) and not(sd>0 and 395<s<490): c.trees.append({'pos':[sd*10,.14,-(s+R.uniform(-3,3))],'rotY':round(R.uniform(0,6),2),'scale':round(R.uniform(.62,.85),2),'kind':'plane'})
    for i,(x,s,n) in enumerate(((-11.1,40,'neon402'),(11.1,95,'ramen_kebab'),(-11.1,190,'klub_foehn'),(11.1,260,'turbo_baer'),(-11.1,330,'alpenkick'),(11.1,385,'neon402'))): c.sign(x,7.2,s,math.pi/2 if x<0 else -math.pi/2,6,3,n)
    c.people(-6,60,70);c.people(385,420,40)
    for s in(70,150,310,470,560): c.prop('recycling_container' if s%4 else 'utility_box',R.choice([-10.8,10.8]),.14,s,0)
    c.prop('tram_stop',-10.6,.14,232,math.pi/2)
    c.fog={'color':'#10182a','density':.0009};c.mood={'time':'late blue hour','sky':'#0b1426','horizon':'#2a3550','keyColor':'#ffb36b','accent':'#5fe0c0','wetness':.35}
    return c
