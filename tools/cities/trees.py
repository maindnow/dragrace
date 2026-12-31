"""Street trees: real branch structure + alpha-tested leaf cards (own procedural leaf texture). Writes public/assets/env/cities/trees.glb"""
import math,random,io,json,struct,os
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__));OUT=HERE+'/../../public/assets/env/cities/trees.glb'
def leaf_tex(seed=1,S=1024):
    """one card = a twig with maple/plane shaped leaves"""
    R=random.Random(seed);im=Image.new('RGBA',(S,S),(58,72,30,0));d=ImageDraw.Draw(im)
    def leaf(x,y,r,a,c):
        P=[]
        for i,(t,k) in enumerate(((-150,.35),(-125,.62),(-105,.4),(-72,.86),(-48,.5),(-25,.8),(0,1.05),(25,.8),(48,.5),(72,.86),(105,.4),(125,.62),(150,.35))): q=a+math.radians(t);P.append((x+math.cos(q)*r*k,y+math.sin(q)*r*k))
        d.polygon(P,fill=(*c,255));dk=tuple(int(v*.72) for v in c)
        for t in(-72,-25,0,25,72): q=a+math.radians(t);d.line([(x,y),(x+math.cos(q)*r*.75,y+math.sin(q)*r*.75)],fill=(*dk,255),width=2)
    def twig(x,y,a,L,w,dep):
        n=6;px,py=x,y
        for i in range(n):
            a+=R.uniform(-.18,.18);nx,ny=px+math.cos(a)*L/n,py+math.sin(a)*L/n;d.line([(px,py),(nx,ny)],fill=(52,42,30,255),width=max(2,int(w*(1-i/n))));px,py=nx,ny
            if dep and i in(1,2,3,4):
                for sg in(-1,1): twig(px,py,a+sg*R.uniform(.6,1.),L*.5,w*.6,dep-1)
            if i>0 or not dep: T.append((px,py,a))
    T=[];twig(S/2,S*.97,-math.pi/2,S*.8,12,2);R.shuffle(T)
    for i,(x,y,a) in enumerate(T):
        for _ in range(2):
            b=a+R.uniform(-1.3,1.3);r=R.uniform(34,62);k=R.uniform(.55,1.15);c=R.choice([(74,92,38),(86,98,40),(64,84,34),(104,104,44),(120,104,42)]);c=tuple(min(255,int(v*k)) for v in c)
            X,Y=x+math.cos(b)*r*.8,y+math.sin(b)*r*.8
            if r<X<S-r and r<Y<S-r: leaf(X,Y,r,b,c)
    rgb=im.convert('RGB').filter(ImageFilter.GaussianBlur(6));base=Image.composite(im.convert('RGB'),rgb,im.split()[3]);base.putalpha(im.split()[3]);return base.resize((512,512),Image.LANCZOS)
def tree(kind,seed):
    R=random.Random(seed);W=[[],[],[],[],[],[]];Lf=[[],[],[],[],[],[]]      # p n uv col ao idx
    H,tr,crown,flat=(8.6,3.1,3.1,.85) if kind=='plane' else (7.4,2.3,2.4,1.15)
    def tube(P,r,seg,col):
        o=len(W[0]);v=0
        for i,p in enumerate(P):
            d=np.array(P[min(i+1,len(P)-1)])-np.array(P[max(i-1,0)]);d/=np.linalg.norm(d);a=np.cross(d,[.3,.1,1.]);a/=np.linalg.norm(a);b=np.cross(d,a)
            if i: v+=np.linalg.norm(np.array(P[i])-np.array(P[i-1]))
            for j in range(seg+1): t=2*math.pi*j/seg;n=a*math.cos(t)+b*math.sin(t);W[0].append(np.array(p)+n*r[i]);W[1].append(n);W[2].append((j/seg*2*math.pi*r[0],v));W[3].append(col);W[4].append(min(1,.45+.5*max(0,1-p[1]/tr*.6)))
        for i in range(len(P)-1):
            for j in range(seg): q=o+i*(seg+1)+j;W[5].extend([q,q+seg+2,q+1,q,q+seg+1,q+seg+2])
    C=np.array([0,tr+(H-tr)*.52,0]);bark=(.32,.29,.22) if kind=='plane' else (.17,.14,.11)
    top=[(0,0,0),(R.uniform(-.05,.05),tr*.55,.03),(R.uniform(-.1,.1),tr,R.uniform(-.1,.1)),(R.uniform(-.25,.25),tr+(H-tr)*.5,.1)];tube(top,[.23,.17,.15,.06],7,bark);tips=[]
    n=7
    for i in range(n):
        a=2*math.pi*i/n+R.uniform(-.3,.3);k=R.uniform(.25,1);y0=tr*(.86+.5*(i%3)/3);e=np.array([math.cos(a)*crown*.72*(.7+.3*k),y0+(H-tr)*(.25+.45*R.random()),math.sin(a)*crown*.72*(.7+.3*k)]);s=np.array([0,y0,0]);m=(s+e)/2+[0,.35,0];tube([s,m,e],[.085,.055,.02],3,bark)
        for q in(.45,.75,1.):
            b=s+(e-s)*q+[0,.2,0]
            for _ in range(2):
                d=np.array([R.gauss(0,1),R.gauss(.35,.7),R.gauss(0,1)]);d/=np.linalg.norm(d);t=b+d*R.uniform(.7,1.3);tips.append((b,t))
        for b,t in tips[-6:][::2]: tube([b,t],[.022,.008],3,bark)
    def card(c,up,size,shade):
        nrm=(c-C)/np.array([crown,(H-tr)*.5,crown]);ao=min(1,.35+.65*np.linalg.norm(nrm));nn=(c-C)+[0,.6,0];nn/=np.linalg.norm(nn)
        rnd=np.array([R.gauss(0,1),R.gauss(0,.5),R.gauss(0,1)]);r=np.cross(up,rnd);r/=np.linalg.norm(r);o=len(Lf[0])
        for u,v in((-.5,0),(.5,0),(.5,1),(-.5,1)): Lf[0].append(c+r*u*size+up*(v-.35)*size);Lf[1].append(nn);Lf[2].append((u+.5,1-v));Lf[3].append((shade,shade,shade));Lf[4].append(ao*(.8+.2*v))
        Lf[5].extend([o,o+1,o+2,o,o+2,o+3])
    for b,t in tips:
        up=(t-b)/np.linalg.norm(t-b)
        for q in(.55,1.05): card(b+(t-b)*q,up,R.uniform(1.25,1.75),R.uniform(.75,1.1))
    while len(Lf[0])<4*200:  # fill the crown shell
        d=np.array([R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)]);d/=np.linalg.norm(d);r=R.uniform(.55,1.02);c=C+d*[crown*r,(H-tr)*.5*r*1.02,crown*r]
        if c[1]<tr*.85: continue
        up=d*.7+np.array([R.gauss(0,.5),.45,R.gauss(0,.5)]);up/=np.linalg.norm(up);card(c,up,R.uniform(1.2,1.8),R.uniform(.7,1.1))
    return W,Lf
def write():
    buf=bytearray();views=[];acc=[];nodes=[];meshes=[];meta={}
    def put(a,ct,ty,norm=False,tg=34962,mm=False):
        while len(buf)%4: buf.append(0)
        v={'buffer':0,'byteOffset':len(buf),'byteLength':a.nbytes,'target':tg}
        if tg==34962: v['byteStride']=a.strides[0]
        views.append(v);buf.extend(a.tobytes());d={'bufferView':len(views)-1,'componentType':ct,'count':len(a),'type':ty}
        if norm:d['normalized']=True
        if mm:d['min']=a.min(0).tolist();d['max']=a.max(0).tolist()
        acc.append(d);return len(acc)-1
    for nm,k,s in(('tree_plane_0','plane',1),('tree_plane_1','plane',5),('tree_maple_0','maple',3)):
        pr=[];raw=[]
        for mi,D in enumerate(tree(k,s)):
            P,N,UV,C,A=[np.array(x,np.float32) for x in D[:5]];I=np.array(D[5],np.uint32);c=np.ones((len(P),4));c[:,:3]=C;c8=(np.clip(c,0,1)*255).astype(np.uint8);a8=np.zeros((len(P),4),np.uint8);a8[:,0]=np.clip(A,0,1)*255
            pr.append({'attributes':{'POSITION':put(P,5126,'VEC3',mm=True),'NORMAL':put(N,5126,'VEC3'),'TEXCOORD_0':put(UV,5126,'VEC2'),'COLOR_0':put(c8,5121,'VEC4',True),'_AO':put(a8,5121,'SCALAR',True)},'indices':put(I,5125,'SCALAR',tg=34963),'material':mi});raw.append((P,N,UV,c,A,I))
        nodes.append({'name':nm,'mesh':len(meshes)});meshes.append({'name':nm,'primitives':pr});meta[nm]=raw;print(nm,sum(len(r[5])//3 for r in raw),'tris')
    b=io.BytesIO();T=leaf_tex();T.save(b,'WEBP',quality=88,method=6);b=b.getvalue()
    while len(buf)%4: buf.append(0)
    views.append({'buffer':0,'byteOffset':len(buf),'byteLength':len(b)});buf.extend(b)
    while len(buf)%4: buf.append(0)
    g={'asset':{'version':'2.0','generator':'neon402 tools/cities/trees.py'},'extensionsUsed':['EXT_texture_webp'],'extensionsRequired':['EXT_texture_webp'],'scene':0,'scenes':[{'nodes':[0,1,2]}],'nodes':nodes,'meshes':meshes,'accessors':acc,'bufferViews':views,
     'images':[{'bufferView':len(views)-1,'mimeType':'image/webp'}],'textures':[{'extensions':{'EXT_texture_webp':{'source':0}}}],
     'materials':[{'name':'Bark','pbrMetallicRoughness':{'roughnessFactor':.9,'metallicFactor':0}},{'name':'Leaves','doubleSided':True,'alphaMode':'MASK','alphaCutoff':.45,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'roughnessFactor':.75,'metallicFactor':0}}],'buffers':[{'byteLength':len(buf)}]}
    j=json.dumps(g).encode();j+=b' '*(-len(j)%4);open(OUT,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+buf);print(len(buf)//1024,'KB');return meta,T
if __name__=='__main__': write()[1].save('/tmp/claude-0/s/299482807655/scratchpad/cities/leaf.png')
