"""python3 build.py <city> – builds public/assets/env/cities/<city>.glb + .json"""
import sys,os,json,math,random,subprocess,time,importlib
import numpy as np,bpy
from shapely.geometry import Polygon,Point,box as sbox
from shapely import affinity
from shapely.strtree import STRtree
import osm,building
from mesh import Mesh,write_glb
from building import B,Ctx,build,lin,mul,edges,seen
from street import Street,layout
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get("CITY_OUT",os.path.join(HERE,"../../public/assets/env/cities"));SCR=os.environ.get("CITY_SCRATCH","/tmp/claude-0/s/299482807655/scratchpad/cities")
MAPS={'Facade_plaster':('plaster','plaster','win_apartment'),'Facade_sandstone':('sandstone','sandstone','win_oldtown'),'Facade_brick':('brick','brick','win_apartment'),'Facade_corrugated':('corrugated','industrial',None),
'Facade_concrete_wall':('concrete_wall','concrete','win_apartment'),'Facade_curtain_wall':('curtain_wall','glass','win_office'),'Stone':('concrete_wall',None,None),'Roof':('roof_tiles',None,None),'Metal':(None,None,None),'Foliage':(None,None,None),
'Ground_pavers':('pavers',None,None),'Ground_asphalt_city':('asphalt_city',None,None),'Ground_cobblestone':('cobblestone',None,None),'LightWarm':(None,'emitter',None),'Water':(None,'water',None),'Tunnel_tunnel_tiles':('tunnel_tiles',None,None)}
class City:
    def __init__(c,name,seed=1):
        c.name=name;building.CITY=name;c.m=Mesh();c.R=random.Random(seed);c.b=[];c.lamps=[];c.props=[];c.signs=[];c.trees=[];c.wires=[];c.water=[];c.crowd=[];c.extra={}
        c.fog={'color':'#141a26','density':.0011};c.mood={};c.lampcol='#ffb36b';c.walk='Ground_pavers';c.width=(10,10)
    def prop(c,n,x,y,s,r=0,k=1): c.props.append({'prop':n,'pos':[round(x,2),round(y,2),round(-s,2)],'rotY':round(r,3),'scale':k})
    def sign(c,x,y,s,r,w,h,img=None,text='',color='#ffffff'): c.signs.append({'pos':[round(x,2),round(y,2),round(-s,2)],'rotY':round(r,3),'w':w,'h':h,'image':img,'text':text,'color':color})
    def lamp(c,x,y,s,col=None,i=1.,prop=None): c.lamps.append({'pos':[round(x,2),round(y,2),round(-s,2)],'color':col or c.lampcol,'intensity':i,'prop':prop})
    def street_lamps(c,x=8.4,y=8.,step=30,lo=-50,hi=750,style='modern',sides=(-1,1),skip=None,arm=1.3):
        """bulbs go to the JSON, the masts are part of the GLB (the scanned prop has 2600 triangles)"""
        m=c.m;s=lo;K=(.055,.06,.065);w=tuple(((int(c.lampcol[i:i+2],16)/255)**1.6) for i in(1,3,5))
        while s<=hi:
            for sd in sides:
                if skip and skip(sd,s): continue
                q=s+(step/2 if sd>0 else 0);m.layer='near'
                if style=='classic':
                    c.lamp(sd*x,5.1,q);m.rev('Metal',(sd*x,.14,q),[(.24,0),(.22,.6),(.09,.8),(.07,4.45)],(.05,.06,.055),6)
                    for t in(-1,0,1):
                        z=q+t*.62;h=4.75 if t else 5.15
                        if t: m.cbox('Metal',(sd*x,4.45,q+t*.31),.06,.06,.62,(.05,.06,.055),0,'rl');m.cbox('Metal',(sd*x,4.45,z),.06,h-4.4,.06,(.05,.06,.055),0,'frl')
                        m.rev('LightWarm',(sd*x,h,z),[(.1,0),(.23,.13),(.23,.29),(.06,.45)],w,8)
                else:
                    c.lamp(sd*(x-arm),y,q);m.rev('Metal',(sd*x,.14,q),[(.13,0),(.12,1.),(.055,y)],K,5)
                    m.cbox('Metal',(sd*(x-arm/2),y+.04,q),arm+.1,.07,.08,K,0,'frlktb');m.cbox('Metal',(sd*(x-arm),y,q),.75,.09,.3,K,0,'frlkt');m.quad('LightWarm',(sd*(x-arm)-.32,y-.01,q+.12),(sd*(x-arm)+.32,y-.01,q+.12),(sd*(x-arm)+.32,y-.01,q-.12),(sd*(x-arm)-.32,y-.01,q-.12),w)
            s+=step
    def ground(c,wall=(12,12),lo=-60,hi=750,step=6,skip=None,mat=None):
        """kerbs, pavements and the ground around"""
        m=c.m;m.layer='near';mat=mat or c.walk
        for sd in(-1,1):
            W=wall[0] if sd<0 else wall[1]
            xs=[6.5,6.78]+list(np.linspace(6.78,W,3)[1:])
            for s in np.arange(lo,hi,step):
                if skip and skip(sd,s): continue
                def q(a,b,ya,yb,mt,col): 
                    A,B_,C,D=(sd*a,ya,s),(sd*b,yb,s),(sd*b,yb,s+step),(sd*a,ya,s+step)
                    uv=[(abs(p[0]),p[2]) for p in(A,B_,C,D)]
                    if sd>0: m.quad(mt,A,B_,C,D,col,uv=uv)
                    else: m.quad(mt,B_,A,D,C,col,uv=[uv[1],uv[0],uv[3],uv[2]])
                if sd>0: m.quad('Stone',(6.5,0,s+step),(6.5,0,s),(6.5,.14,s),(6.5,.14,s+step),(.38,.37,.35))
                else: m.quad('Stone',(-6.5,0,s),(-6.5,0,s+step),(-6.5,.14,s+step),(-6.5,.14,s),(.38,.37,.35))
                q(6.5,6.78,.14,.14,'Stone',(.42,.41,.39))
                for a,b in zip(xs[1:-1],xs[2:]): q(a,b,.14,.14,mat,(.36,.36,.36))
    def plain(c,x0,x1,s0,s1,col=(.1,.105,.11),y=0.,mat='Ground_asphalt_city',layer='mid'):
        c.m.layer=layer;n=max(1,int((s1-s0)/200))
        for i in range(n): a,b=s0+(s1-s0)*i/n,s0+(s1-s0)*(i+1)/n;c.m.quad(mat,(x0,y,a),(x1,y,a),(x1,y,b),(x0,y,b),col,uv=[(x0,a),(x1,a),(x1,b),(x0,b)])
    def barriers(c,lo=-24,hi=480,x=7.12,L=3.,gap=None):
        """concrete safety barrier (New Jersey profile) as geometry; red and white around start and finish"""
        m=c.m;m.layer='near';PR=[(-.3,0),(-.3,.08),(-.13,.33),(-.08,.86),(.08,.86),(.13,.33),(.3,.08),(.3,0)]
        for sd in(-1,1):
            for i,s in enumerate(np.arange(lo,hi,L)):
                if gap and gap(sd,s): continue
                k=c.R.uniform(.85,1.1);col=(.36*k,.35*k,.33*k)
                if -14<s<30 or 380<s<425: col=(.5,.03,.025) if i%2 else (.62,.61,.59)
                e=s+L-.05
                for (a,ya),(b,yb) in (zip(PR[3:-1],PR[4:]) if sd<0 else zip(PR[:4],PR[1:5])):      # only the faces towards the lane
                    A,B_=(sd*x+a,.14+ya),(sd*x+b,.14+yb);m.quad('Stone',(A[0],A[1],e),(A[0],A[1],s),(B_[0],B_[1],s),(B_[0],B_[1],e),col)
                for f,z in((1,s),):
                    P=[(sd*x+a,.14+y,z) for a,y in((-.3,0),(.3,0),(.08,.86),(-.08,.86))];m.quad('Stone',*(P if f>0 else [P[1],P[0],P[3],P[2]]),col)
    def proplen(c,n,d):
        try: p=json.load(open(HERE+'/../../public/assets/env/manifest.json'))['props'][n];z=p.get('size_m') or p.get('dims');return max(z[0],z[2])+.05
        except Exception: return d
    def people(c,s0,s1,n,x0=8,x1=10,sides=(-1,1)):
        for _ in range(n):
            sd=c.R.choice(sides);x=c.R.uniform(x0,x1);c.crowd.append({'pos':[round(sd*x,2),.14,round(-c.R.uniform(s0,s1),2)],'rotY':round(-sd*math.pi/2+c.R.uniform(-.5,.5),2)})
    # ------------------------------------------------ finishing
    def dedupe(c):
        """map tiles overlap at their edges and some houses contain a second outline: two walls in one plane flicker. Keep the larger footprint"""
        T=STRtree([b.poly for b in c.b]);out=set()
        for i,b in sorted(enumerate(c.b),key=lambda q:q[1].poly.area):
            for j in T.query(b.poly):
                if j==i or j in out or c.b[j].poly.area<b.poly.area or b.o.get('keep'): continue
                if b.poly.intersection(c.b[j].poly).area>.55*b.poly.area and b.y0+b.h<c.b[j].y0+c.b[j].h+6: out.add(i);break
        print('  duplicates',len(out));c.b=[b for i,b in enumerate(c.b) if i not in out]
    def cull(c):
        """drop far buildings that no viewpoint on the street can see"""
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        V=[];F=[];own=[]
        for i,b in enumerate(c.b):
            q=list(b.poly.exterior.coords)[:-1];n=len(q);o=len(V);V+=[(x,b.y0,y) for x,y in q]+[(x,b.y0+b.h,y) for x,y in q]
            for k in range(n): F.append((o+k,o+(k+1)%n,o+n+(k+1)%n,o+n+k));own.append(i)
            F.append(tuple(o+n+k for k in range(n)));own.append(i)
        T=BVHTree.FromPolygons(V,F);eyes=[Vector((x,y,s)) for s in(-45,0,60,130,200,270,340,400,480,560,640,740) for x,y in((0,2.2),(-4,5),(4,5))];keep=[]
        for i,b in enumerate(c.b):
            if b.layer=='near' or b.o.get('keep'): keep.append(b);continue
            q=list(b.poly.exterior.coords)[:-1];P=[(x,b.y0+b.h*f,y) for x,y in q[::max(1,len(q)//6)] for f in(.98,.6)];ok=False
            rh=4 if b.roof!='flat' else 0
            for p in P:
                p=Vector((p[0],p[1]+rh,p[2]))
                for e in eyes:
                    d=p-e;L=d.length;h=T.ray_cast(e,d/L,L-1.)
                    if h[0] is None or own[h[2]]==i: ok=True;break
                if ok: break
            if ok: keep.append(b)
        print('  cull',len(c.b),'→',len(keep));c.b=keep
    def prune(c,M):
        """drop every triangle that no camera on the straight can see: turned away from all of them, or hidden behind others.
        Cameras stay within |x| < 6, below 3 m, from 30 m before the start to 250 m after the finish."""
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        V=[];F=[];o=0
        for (k,m),d in M.items():
            if m in('Water','Foliage') or m.startswith('Light'): continue
            V.append(d['p']);F.append(d['i'].reshape(-1,3)+o);o+=len(d['p'])
        T=BVHTree.FromPolygons(np.concatenate(V).tolist(),np.concatenate(F).tolist());ey=np.array([(x,y,s) for s in np.arange(-40,660,14.) for x,y in((-5.8,.6),(5.8,1.7),(-2,1.5),(0,2.6))]);n0=n1=0
        for (k,m),d in M.items():
            I=d['i'].reshape(-1,3);n0+=len(I)
            if m.startswith('Ground') or m in('Water','LightWarm') and not k.startswith('near'): n1+=len(I);continue
            P=d['p'][I];ce=P.mean(1);N=np.cross(P[:,2]-P[:,0],P[:,1]-P[:,0]);L=np.linalg.norm(N,axis=1);N/=np.maximum(L,1e-12)[:,None];N*=np.sign((N*d['n'][I].mean(1)).sum(1))[:,None];keep=np.zeros(len(I),bool);two=m=='Foliage' or m.startswith('Light')
            for t in range(len(I)):
                f=((ey-ce[t])@N[t]);w=np.arange(len(ey)) if two else np.nonzero(f>.02)[0]
                if not len(w): continue
                dd=np.linalg.norm(ey[w]-ce[t],axis=1);w=w[np.argsort(dd-6*np.abs(f[w])/np.maximum(dd,.1))];w=np.concatenate([w[:60],w[60::3]]) if dd.min()<150 else w[np.random.default_rng(1).permutation(len(w))]
                for q in(ce[t],ce[t]*.25+P[t,0]*.75,ce[t]*.25+P[t,1]*.75,ce[t]*.25+P[t,2]*.75):
                    q=q+N[t]*.02;hit=False
                    for e in w:
                        r=ey[e]-q;l=math.sqrt(r@r)
                        if T.ray_cast(Vector(q),Vector(r/l),l)[0] is None: hit=True;break
                    if hit: keep[t]=True;break
            d['i']=I[keep].ravel();n1+=int(keep.sum())
        for q in [q for q,d in M.items() if not len(d['i'])]: del M[q]
        for d in M.values():                                          # unused vertices go as well
            u,i=np.unique(d['i'],return_inverse=True);d['i']=i.ravel()
            for a in('p','n','uv','uv1','c','f','ao','lamp'): d[a]=d[a][u]
        print('  prune',n0,'→',n1)
    def bake(c,meshes):
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector
        LP=np.array([[l['pos'][0],l['pos'][1],-l['pos'][2],l['intensity']] for l in c.lamps]) if c.lamps else np.zeros((0,4))
        V=[];F=[];o=0
        for (k,m),d in meshes.items():
            if k.startswith('skyline') or m.startswith('Light'): continue
            V.append(d['p']);F.append(d['i'].reshape(-1,3)+o);o+=len(d['p'])
        V=np.concatenate(V);F=np.concatenate(F);T=BVHTree.FromPolygons(V.tolist(),F.tolist())
        rg=np.random.default_rng(3);nr=20;u=(np.arange(nr)+.5)/nr;ph=np.arange(nr)*2.39996;rr=np.sqrt(u);D=np.stack([rr*np.cos(ph),np.sqrt(1-u),rr*np.sin(ph)],1)
        for (k,m),d in meshes.items():
            P,N=d['p'],d['n'];E=np.zeros(len(P))
            if not k.startswith('skyline'):
                for x,y,s,i in LP:
                    w=np.abs(P[:,2]-s)<45
                    if not w.any(): continue
                    r=np.array([x,y,s])-P[w];d2=(r**2).sum(1)+1.;dd=np.sqrt(d2);co=np.clip((r*N[w]).sum(1)/dd*.9+.1,0,1);em=np.clip(r[:,1]/dd+.35,0.05,1)**.8
                    E[w]+=i*62*co*em/d2
                E+=.05*np.exp(-np.maximum(P[:,1],0)/7)
            d['lamp']=np.clip(np.maximum(1-np.exp(-1.3*E),d['f']),0,1)
            if k.startswith('skyline') or k.startswith('mid') or m.startswith('Light'): d['ao']=np.clip(1-.35*np.exp(-np.maximum(P[:,1],0)/4),0,1);continue
            K=np.round(np.concatenate([P*20,N*4],1)).astype(np.int64);_,ix,inv=np.unique(K,axis=0,return_index=True,return_inverse=True);A=np.ones(len(ix))
            for j,q in enumerate(ix):
                n=N[q];t=np.array([0,0,1.]) if abs(n[1])>.8 else np.array([0,1.,0]);a=np.cross(t,n);a/=np.linalg.norm(a) or 1;b=np.cross(n,a)
                W=D[:,:1]*a+D[:,1:2]*n+D[:,2:]*b;o_=Vector(P[q]+n*(.4 if m.startswith('Facade') else .06));h=0.   # wall corners sit under bands and pilasters: sample in front of the relief
                for w in W:
                    r=T.ray_cast(o_,w,5.)
                    if r[0] is not None: h+=1-r[3]/5*.6
                g=1 if P[q][1]>.2 or n[1]>.5 else .85
                A[j]=(1-h/nr)**1.1*g
            d['ao']=np.clip(A[inv.ravel()],.5 if m.startswith('Facade') else .12,1)
    def finish(c):
        t=time.time();c.dedupe();c.cull();ctx=Ctx(c.m,c.b)
        for b in c.b: build(ctx,b)
        for p in ctx.lights: c.lamp(p[0],p[1],p[2],'#ffdca8',.22)
        M=c.m.final()
        for d in M.values(): d['ao']=d['lamp']=np.ones(len(d['p']))
        write_glb(f'{SCR}/{c.name}_occluders.glb',M);c.prune(M);c.bake(M);tr={}
        for (k,m),d in M.items(): q=k.split('_')[0];tr[q]=tr.get(q,0)+len(d['i'])//3
        print('  tris',tr,sum(tr.values()),'prims',len(M),'%.0fs'%(time.time()-t));os.makedirs(OUT,exist_ok=True);raw=f'{SCR}/{c.name}_raw.glb'
        write_glb(raw,M)
        J={'id':c.name,'attribution':'Buildings: © OpenStreetMap contributors (ODbL), OpenFreeMap © OpenMapTiles','far':c.extra.pop('far',2600),'lamps':c.lamps,'signs':c.signs,'props':c.props,'crowd':c.crowd,'trees':c.trees,'wires':c.wires,'water':c.water,'fog':c.fog,'mood':c.mood,
           'materials':{m:dict(zip(('texture','kind','windows'),MAPS.get(m,(None,None,None)))) for m in sorted({m for _,m in M})},**c.extra}
        json.dump(J,open(f'{OUT}/{c.name}.json','w'),separators=(',',':'))
        subprocess.run(['node',HERE+'/pack.mjs',raw,f'{OUT}/{c.name}.glb'],check=True)
        print('  size',os.path.getsize(f'{OUT}/{c.name}.glb')//1024,'KB',os.path.getsize(f'{OUT}/{c.name}.json')//1024,'KB json')
if __name__=='__main__':
    for n in sys.argv[1:]: print(n);importlib.import_module('city_'+n).make().finish()
