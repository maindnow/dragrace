"""Straightens a real street: every footprint is moved rigidly (rotation + translation) from the curved axis onto x=0."""
import math
import numpy as np
from shapely.geometry import Polygon,LineString,Point,MultiPolygon
from shapely import affinity
class Street:
    def __init__(s,axis,start=0.):
        s.l=LineString(axis);s.s0=start   # arc length on the axis that becomes z=0
    def frame(s,p):
        L=s.l.length;q=s.l.project(Point(p));a=s.l.interpolate(max(0,q-12));b=s.l.interpolate(min(L,q+12))
        d=np.array([b.x-a.x,b.y-a.y]);d/=np.linalg.norm(d);c=s.l.interpolate(q);r=np.array([p[0]-c.x,p[1]-c.y])
        e=r@d if q<=0 or q>=L else 0
        return q-s.s0+e,r@np.array([d[1],-d[0]]),d
    def place(s,poly):
        c=poly.centroid;q,x,d=s.frame((c.x,c.y));ang=math.pi/2-math.atan2(d[1],d[0])
        g=affinity.translate(poly,-c.x,-c.y);g=affinity.rotate(g,math.degrees(ang),origin=(0,0));return affinity.translate(g,x,q)
def layout(o,street,front=(10,10),near_d=40,maxd=1300,cap=(-75,860),jit=(.25,6)):
    """returns list of dict(poly,h,name,row) – first row is pulled to the wanted building line"""
    out=[]
    for g,p in o['building']:
        if g.geom_type!='Polygon' or g.area<25: continue
        g=Polygon(g.exterior)
        q=street.place(g);x0,s0,x1,s1=q.bounds
        if s0>maxd or s1<-420 or min(abs(x0),abs(x1))>900: continue
        out.append({'poly':q,'h':float(p.get('render_height') or 5),'area':g.area,'src':(g.centroid.x,g.centroid.y)})
    sh={}
    for sd in(-1,1):
        near=[]
        for b in out:
            x0,s0,x1,s1=b['poly'].bounds;m=x0 if sd>0 else -x1
            if (b['poly'].centroid.x>0)==(sd>0): b['side']=sd;b['d']=m;near.append(b)
        # first row: nothing else between it and the street
        F=front[0] if sd<0 else front[1]
        first=[]
        for b in near:
            x0,s0,x1,s1=b['poly'].bounds
            if b['d']<near_d and s1>cap[0] and s0<cap[1]:
                bl=[c for c in near if c is not b and c['d']<b['d']-4 and min(c['poly'].bounds[3],s1)-max(c['poly'].bounds[1],s0)>.5*(s1-s0)]
                if not bl: first.append(b)
        ds=[b['d'] for b in first];med=float(np.median(ds)) if ds else F
        for b in near:
            if b in first: t=F+min(max((b['d']-med)*jit[0],-.6*(jit[0]>0)),jit[1])-b['d'];b['row']=1
            else:
                y=b['poly'].centroid.y;nb=[f for f in first if abs(f['poly'].centroid.y-y)<60]
                t=F-(float(np.median([f['d'] for f in nb])) if nb else med);b['row']=2 if b['d']<140 else 3
                if b['d']+t<F+3: t=F+3-b['d']
            b['poly']=affinity.translate(b['poly'],sd*t,0);b['d']+=t
    return out
