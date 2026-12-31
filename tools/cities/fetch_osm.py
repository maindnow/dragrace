"""Fetches the few z14 vector tiles around each street from OpenFreeMap (OSM data, ODbL) and caches them in data/."""
import json,os,sys,time,math,urllib.request
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')
UA={'User-Agent':'city-geometry-builder/1.0'}
# (south,west,north,east) around each street
BB={'zurich':(47.3845,8.5060,47.3935,8.5270),'geneva':(46.2045,6.1440,46.2140,6.1570),
'basel':(47.5800,7.5840,47.5900,7.6000),'bern':(46.9460,7.4400,46.9495,7.4570),'lausanne':(46.5185,6.6220,46.5240,6.6360)}
def t(lat,lon,z=14):
    n=2**z;return int((lon+180)/360*n),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
if __name__=='__main__':
    url=None
    for c in (sys.argv[1:] or BB):
        s,w,n,e=BB[c];x0,y0=t(n,w);x1,y1=t(s,e)
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                p=f'{D}/14_{x}_{y}.pbf'
                if os.path.exists(p): continue
                url=url or json.loads(get('https://tiles.openfreemap.org/planet'))['tiles'][0]
                b=get(url.format(z=14,x=x,y=y));open(p,'wb').write(b);print(c,x,y,len(b));time.sleep(1)
        print(c,x0,x1,y0,y1)
