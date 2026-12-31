"""Mesh collector + GLB writer. Work space: (x right, y up, s forward along the street); written as (x, y, -s)."""
import json,struct,math
import numpy as np
from collections import defaultdict
CH={'Facade':200,'Stone':200,'Ground':400,'Roof':400,'Metal':400,'Foliage':400}   # section length in metres per material family (100 m sections would break the 40 draw call budget)
class Mesh:
    def __init__(s): s.b=defaultdict(lambda:defaultdict(list)); s.layer='near'; s.flood=0.; s.occl=True
    def _add(s,mat,P,N,UV,UV1,C,I,flood=None,layer=None):
        """arrays for one convex-ish patch"""
        P=np.asarray(P,float);layer=layer or s.layer;fam=mat.split('_')[0]
        c=P.mean(0)
        if layer=='near':
            if fam in CH:
                w=CH[fam]; k=int(min(max((c[2]+0)//w,0),(799)//w))*w
                key=f'near_{k:03d}'
            else: key='near_all'
        elif fam=='Light' or mat=='LightWarm': key='near_all'
        elif layer.startswith('landmark'): key='landmark_all'
        elif layer.startswith('skyline'): key='skyline_all'
        else: key='mid_all'
        n=len(P);d=s.b[(key,mat)]
        t=d['tot'][0] if d['tot'] else 0
        d['i'].append(np.asarray(I,np.int64)+t);d['tot']=[t+n]
        d['p'].append(P);d['nr'].append(np.broadcast_to(np.asarray(N,float),(n,3)))
        d['uv'].append(np.asarray(UV,float));d['uv1'].append(np.broadcast_to(np.asarray(UV1,float),(n,2)))
        C=np.asarray(C,float); C=np.append(C,1.) if C.ndim==1 and len(C)==3 else C
        d['c'].append(np.broadcast_to(C,(n,4)))
        f=s.flood if flood is None else flood
        d['f'].append(np.broadcast_to(np.asarray(f,float),(n,)))
    def quad(s,mat,a,b,c,d,col,uv=None,uv1=(0,0),flood=None,two=False):
        P=np.array([a,b,c,d],float); u=P[1]-P[0]; v=P[3]-P[0]
        n=np.cross(P[2]-P[0],P[3]-P[1]); n=-n  # (x,y,s) is left handed relative to (x,y,-s)
        L=np.linalg.norm(n); 
        if L<1e-9: return
        n/=L
        if uv is None:
            U=u/(np.linalg.norm(u) or 1); W=v-U*v.dot(U); W/=(np.linalg.norm(W) or 1); uv=[((p-P[0])@U,(p-P[0])@W) for p in P]
        if mat.startswith('Facade') and uv1==(0,0): uv1=(float(np.linalg.norm(u)),float(np.linalg.norm(v)))
        s._add(mat,P,n,uv,uv1,col,[0,1,2,0,2,3],flood)
        if two: s._add(mat,P,-n,uv,uv1,col,[0,2,1,0,3,2],flood)
    def tri(s,mat,a,b,c,col,flood=None):
        P=np.array([a,b,c],float);n=-np.cross(P[1]-P[0],P[2]-P[0]);L=np.linalg.norm(n)
        if L<1e-9:return
        n/=L;U=(P[1]-P[0]);U=U/np.linalg.norm(U);W=np.cross(U,n)
        s._add(mat,P,n,[((p-P[0])@U,(p-P[0])@W) for p in P],(0,0),col,[0,1,2],flood)
    # box spanned by origin o (corner), edge vectors ex (right), ez (into depth); height h. seen from -ez side ex is to the right
    def box(s,mat,o,ex,ez,h,col,faces='frltb',flood=None):
        o=np.array(o,float);ex=np.array([ex[0],0,ex[1]],float);ez=np.array([ez[0],0,ez[1]],float);y=np.array([0,h,0.])
        a,b,c,d=o,o+ex,o+ex+ez,o+ez
        if 'f' in faces: s.quad(mat,a,b,b+y,a+y,col,flood=flood)
        if 'r' in faces: s.quad(mat,b,c,c+y,b+y,col,flood=flood)
        if 'k' in faces: s.quad(mat,c,d,d+y,c+y,col,flood=flood)
        if 'l' in faces: s.quad(mat,d,a,a+y,d+y,col,flood=flood)
        if 't' in faces: s.quad(mat,a+y,b+y,c+y,d+y,col,flood=flood)
        if 'b' in faces: s.quad(mat,d,c,b,a,col,flood=flood)
    def cbox(s,mat,c,w,h,d,col,rot=0,faces='frlktb',flood=None):
        """centred box, c = bottom centre (x,y,s); w along local x, d along local s"""
        cr,sr=math.cos(rot),math.sin(rot);ex=(w*cr,w*sr);ez=(-d*sr,d*cr)
        s.box(mat,(c[0]-ex[0]/2-ez[0]/2,c[1],c[2]-ex[1]/2-ez[1]/2),ex,ez,h,col,faces,flood)
    def rev(s,mat,c,prof,col,seg=16,flood=None,a0=0,flat=False,arc=2*math.pi,sx=1,sz=1):
        """surface of revolution, prof=[(r,y)...] bottom to top"""
        A=np.linspace(a0,a0+arc,seg+1)
        for (r0,y0),(r1,y1) in zip(prof[:-1],prof[1:]):
            if flat:
                for i in range(seg):
                    q=lambda r,y,t:(c[0]+r*math.cos(t)*sx,c[1]+y,c[2]+r*math.sin(t)*sz)
                    s.quad(mat,q(r0,y0,A[i]),q(r0,y0,A[i+1]),q(r1,y1,A[i+1]),q(r1,y1,A[i]),col,flood=flood)
                continue
            co,si=np.cos(A),np.sin(A);sl=math.hypot(r1-r0,y1-y0) or 1
            nr,ny=(y1-y0)/sl,(r0-r1)/sl
            P=np.concatenate([np.stack([c[0]+r*co*sx,np.full(seg+1,c[1]+y),c[2]+r*si*sz],1) for r,y in((r0,y0),(r1,y1))])
            N=np.tile(np.stack([nr*co,np.full(seg+1,ny),nr*si],1),(2,1))
            R=max(r0,r1);UV=np.concatenate([np.stack([A*R,np.full(seg+1,v)],1) for v in(0,sl)])
            I=[]
            for i in range(seg): I+=[i,i+1,seg+2+i,i,seg+2+i,seg+1+i]
            s._add(mat,P,N,UV,(0,0),col,I,flood)
    def poly(s,mat,pts2,y,col,up=True,flood=None):
        """flat polygon (list of (x,s)) at height y (or per-vertex heights)"""
        import mapbox_earcut as ec
        V=np.array(pts2,float); I=ec.triangulate_float64(V,np.array([len(V)],np.uint32)).reshape(-1,3)
        s._flat(mat,V,np.full(len(V),y,float),I,col,up,flood)
    def _flat(s,mat,V,Y,I,col,up,flood=None):
        P=np.stack([V[:,0],Y,V[:,1]],1);I=np.asarray(I)
        a=(V[I[:,1]]-V[I[:,0]]);b=(V[I[:,2]]-V[I[:,0]]);cr=a[:,0]*b[:,1]-a[:,1]*b[:,0]
        J=I.copy(); w=cr<0 if up else cr>0; J[w]=I[w][:,::-1]
        s._add(mat,P,(0,1 if up else -1,0),V,(0,0),col,J.ravel(),flood)
    # ---- finishing
    def final(s):
        out={}
        for k,d in s.b.items():
            out[k]={'p':np.concatenate(d['p']),'n':np.concatenate(d['nr']),'uv':np.concatenate(d['uv']),'uv1':np.concatenate(d['uv1']),'c':np.concatenate(d['c']),'f':np.concatenate(d['f']),'i':np.concatenate(d['i'])}
            q=out[k];I=q['i'].reshape(-1,3);a,b,c=(q['p'][I[:,j]] for j in range(3));q['i']=I[np.linalg.norm(np.cross(b-a,c-a),axis=1)>2e-5].ravel()   # no zero-area triangles
        return out
MATS={'Stone':(.6,.0),'Roof':(.8,.0),'Metal':(.4,.8),'Water':(.05,.0),'Foliage':(.9,0),'GlassTower':(.08,.6)}
def write_glb(path,meshes,extras=None):
    names=sorted({m for _,m in meshes});buf=bytearray();views=[];acc=[];nodes=[];gm=[];prim=defaultdict(list)
    def put(a,ct,ty,norm=False,target=34962,mm=False):
        a=np.ascontiguousarray(a)          # broadcast + concatenate can yield Fortran order, which breaks the stride
        while len(buf)%4: buf.append(0)
        v={'buffer':0,'byteOffset':len(buf),'byteLength':a.nbytes,'target':target}
        if target==34962: v['byteStride']=a.strides[0]
        views.append(v);buf.extend(a.tobytes())
        d={'bufferView':len(views)-1,'componentType':ct,'count':len(a),'type':ty}
        if norm:d['normalized']=True
        if mm:d['min']=a.min(0).tolist();d['max']=a.max(0).tolist()
        acc.append(d);return len(acc)-1
    def u8(a):
        a=(np.clip(a,0,1)*255+.5).astype(np.uint8)
        if a.ndim==1: b=np.zeros((len(a),4),np.uint8);b[:,0]=a;return b
        return a
    for (k,m),d in sorted(meshes.items()):
        P=d['p'].astype(np.float32).copy();P[:,2]*=-1;N=d['n'].astype(np.float32).copy();N[:,2]*=-1
        a={'POSITION':put(P,5126,'VEC3',mm=True),'NORMAL':put(N,5126,'VEC3'),'TEXCOORD_0':put(d['uv'].astype(np.float32),5126,'VEC2'),
           'COLOR_0':put(u8(d['c']),5121,'VEC4',True)}
        if m.startswith('Facade'): a['TEXCOORD_1']=put(d['uv1'].astype(np.float32),5126,'VEC2')
        if not m.startswith('Light'):
            for q,key in(('_AO','ao'),('_LAMP','lamp')):
                a[q]=put(u8(d[key]),5121,'SCALAR',True)
        prim[k].append({'attributes':a,'indices':put(d['i'].astype(np.uint32),5125,'SCALAR',target=34963),'material':names.index(m)})
    for k in sorted(prim): nodes.append({'name':k,'mesh':len(gm)});gm.append({'name':k,'primitives':prim[k]})
    mats=[]
    for m in names:
        r,me=MATS.get(m,(.8,0));e={'name':m,'pbrMetallicRoughness':{'roughnessFactor':r,'metallicFactor':me}}
        if m.startswith('Light') or m.startswith('Windows'): e['emissiveFactor']=[1,.8,.55] if m!='LightCold' else [.7,.85,1]
        mats.append(e)
    while len(buf)%4: buf.append(0)
    g={'asset':{'version':'2.0','generator':'neon402 tools/cities','copyright':'© OpenStreetMap contributors (ODbL)'},'scene':0,'scenes':[{'nodes':list(range(len(nodes)))}],'nodes':nodes,'meshes':gm,'materials':mats,'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(buf)}]}
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    with open(path,'wb') as f: f.write(struct.pack('<III',0x46546C67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(buf),0x004E4942)+buf)
