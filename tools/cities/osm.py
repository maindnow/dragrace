"""Vector tile reader → local metric coordinates (x east, y north) around a reference point."""
import glob,gzip,math,os
import mapbox_vector_tile as mvt
from shapely.geometry import shape
from shapely.ops import transform
from fetch_osm import BB,t,D
def proj(lat0,lon0):
    kx=111320*math.cos(math.radians(lat0));ky=111195
    return lambda lat,lon:((lon-lon0)*kx,(lat-lat0)*ky)
def load(city):
    s,w,n,e=BB[city];x0,y0=t(n,w);x1,y1=t(s,e);P=proj((s+n)/2,(w+e)/2);N=2**14
    out={}
    for X in range(x0,x1+1):
        for Y in range(y0,y1+1):
            b=open(f'{D}/14_{X}_{Y}.pbf','rb').read()
            if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
            T=mvt.decode(b)   # y up, 0..4096
            def f(px,py,z=None):
                def one(a,b):
                    lon=(X+a/4096)/N*360-180;lat=math.degrees(math.atan(math.sinh(math.pi*(1-2*(Y+1-b/4096)/N))));return P(lat,lon)
                r=[one(a,b) for a,b in zip(px,py)];return [q[0] for q in r],[q[1] for q in r]
            for L in ('building','transportation','transportation_name','water','waterway','landcover','landuse','poi'):
                for q in T.get(L,{}).get('features',[]):
                    g=transform(f,shape(q['geometry']))
                    for h in getattr(g,'geoms',[g]): out.setdefault(L,[]).append((h if h.geom_type!='Polygon' or h.is_valid else h.buffer(0),q['properties']))
    return out,P
