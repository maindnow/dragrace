"""Night preview with Cycles: python3 preview.py <city> [name:x,y,s,yaw,pitch,fov ...]"""
import bpy,sys,os,json,math,time
import numpy as np
H=os.path.dirname(os.path.abspath(__file__));A=H+'/../../public/assets/';SCR=os.environ.get('CITY_SCRATCH','/tmp/claude-0/s/299482807655/scratchpad/cities')
c=sys.argv[1];J=json.load(open(f'{A}env/cities/{c}.json'));MF=json.load(open(A+'env/manifest.json'));DBG=os.environ.get('DBG')
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.samples=int(os.environ.get('SPP',20));S.cycles.use_denoising=True;S.cycles.max_bounces=3;S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=2;S.cycles.sample_clamp_indirect=3
S.render.threads_mode='FIXED';S.render.threads=4;S.render.resolution_x,S.render.resolution_y=[int(v) for v in os.environ.get('RES','1280x592').split('x')]
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=float(os.environ.get('EXP',.9));S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=90
class N:  # tiny node expression helper
    def __init__(s,t,sock): s.t=t;s.s=sock
    def _m(s,op,b=0.,c=None):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;s.t.links.new(s.s,n.inputs[0])
        for i,v in((1,b),(2,c)):
            if v is None: continue
            if isinstance(v,N): s.t.links.new(v.s,n.inputs[i])
            else: n.inputs[i].default_value=v
        return N(s.t,n.outputs[0])
    __add__=lambda s,o:s._m('ADD',o);__sub__=lambda s,o:s._m('SUBTRACT',o);__mul__=lambda s,o:s._m('MULTIPLY',o);__truediv__=lambda s,o:s._m('DIVIDE',o);__radd__=__add__;__rmul__=__mul__
    gt=lambda s,o:s._m('GREATER_THAN',o);lt=lambda s,o:s._m('LESS_THAN',o);fl=lambda s:s._m('FLOOR');rd=lambda s:s._m('ROUND');fr=lambda s:s._m('FRACT');mx=lambda s,o:s._m('MAXIMUM',o);pw=lambda s,o:s._m('POWER',o);ab=lambda s:s._m('ABSOLUTE')
def attr(t,n,out='Fac'):
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name=n;return a.outputs[out]
def noise(t,x,y,z):
    k=t.nodes.new('ShaderNodeCombineXYZ')
    for i,v in enumerate((x,y,z)): t.links.new(v.s,k.inputs[i])
    n=t.nodes.new('ShaderNodeTexWhiteNoise');n.noise_dimensions='3D';t.links.new(k.outputs[0],n.inputs[0]);return n
def mixc(t,f,a,b,mode='MIX'):
    m=t.nodes.new('ShaderNodeMix');m.data_type='RGBA';m.blend_type=mode
    for i,v in((0,f),(6,a),(7,b)):
        if isinstance(v,N): t.links.new(v.s,m.inputs[i])
        elif hasattr(v,'node'): t.links.new(v,m.inputs[i])
        else: m.inputs[i].default_value=v if i==0 else (*v,1)
    return m.outputs[2]
def tex(t,key,ch):
    if key not in MF['textures']: return None
    T=MF['textures'][key];im=bpy.data.images.load(os.path.abspath(A+'env/'+T['maps'][ch]['path']),check_existing=True);im.colorspace_settings.name='sRGB' if ch=='color' else 'Non-Color'
    n=t.nodes.new('ShaderNodeTexImage');n.image=im;mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=tuple(1/q for q in (T['tile_m'] if isinstance(T['tile_m'],list) else [T['tile_m']]*2))+(1,);u=t.nodes.new('ShaderNodeUVMap');u.uv_map='uv';t.links.new(u.outputs[0],mp.inputs[0]);t.links.new(mp.outputs[0],n.inputs[0]);return n.outputs[0]
AVG={}
def avg(k):
    from PIL import Image
    return float((np.asarray(Image.open(A+'env/'+MF['textures'][k]['maps']['color']['path']).convert('L').resize((64,64)))/255.).mean())
def mat(name):
    M=bpy.data.materials.new(name);M.use_nodes=True;t=M.node_tree;P=t.nodes['Principled BSDF'];out=t.nodes['Material Output'];col=attr(t,'col','Color')
    if name.startswith('Light') or name.startswith('Windows'):
        e=t.nodes.new('ShaderNodeEmission');t.links.new(col,e.inputs[0]);e.inputs[1].default_value=5;t.links.new(e.outputs[0],out.inputs[0]);return M
    d=J['materials'].get(name,{});k=d.get('texture');alb=col;rough=None
    if name=='Water':
        P.inputs['Base Color'].default_value=(.01,.02,.03,1);P.inputs['Roughness'].default_value=.12;b=t.nodes.new('ShaderNodeBump');no=t.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=.6;g=t.nodes.new('ShaderNodeNewGeometry');t.links.new(g.outputs['Position'],no.inputs[0]);t.links.new(no.outputs[0],b.inputs['Height']);b.inputs['Strength'].default_value=.35;t.links.new(b.outputs[0],P.inputs['Normal']);return M
    if k and k in MF['textures']:
        x=tex(t,k,'color'); 
        g=t.nodes.new('ShaderNodeRGBToBW');t.links.new(x,g.inputs[0]);a=AVG.get(k) or avg(k);AVG[k]=a
        f=(N(t,g.outputs[0])*(1/max(a**2.2,.02)))._m('MINIMUM',1.8);q=t.nodes.new('ShaderNodeCombineColor');[t.links.new(f.s,q.inputs[i]) for i in range(3)];alb=mixc(t,.75,alb,q.outputs[0],'MULTIPLY')
        nm=t.nodes.new('ShaderNodeNormalMap');nm.uv_map='uv';t.links.new(tex(t,k,'normal'),nm.inputs[1]);t.links.new(nm.outputs[0],P.inputs['Normal'])
    ao=N(t,attr(t,'ao'));lamp=N(t,attr(t,'lamp'));P.inputs['Roughness'].default_value=.8 if name!='Metal' else .45;em=None
    if name=='Metal': P.inputs['Metallic'].default_value=.5
    if name.startswith('Facade') and d.get('kind')!='industrial':
        def uv(n):
            u=t.nodes.new('ShaderNodeUVMap');u.uv_map=n;s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(u.outputs[0],s.inputs[0]);return N(t,s.outputs[0]),N(t,s.outputs[1])
        u,v=uv('uv');L,HH=uv('uv1');kd=d['kind'];seed=N(t,attr(t,'col','Alpha'))
        nb=(L*(1/2.8)).rd().mx(1.);nf=((HH-4.2)*(1/3.2)).rd().mx(1.);cu=u/L*nb;fh=(HH-4.2)/nf;cf=(v-4.2)/fh;up=v.gt(4.2);fx=cu.fr();fy=cf.fr()*fh
        w,y0,y1={'glass':(.48,.1,3.0),'sandstone':(.19,.8,2.7)}.get(kd,(.225,.9,2.5))
        rn=noise(t,cu.fl()+seed*97,cf.fl(),seed*31);r=N(t,rn.outputs[0]);sc=t.nodes.new('ShaderNodeSeparateColor');t.links.new(rn.outputs[1],sc.inputs[0]);r2,r3,r4=[N(t,sc.outputs[i]) for i in(0,1,2)]
        ok=L.gt(2)*HH.gt(5.5)
        if kd=='glass': rf=noise(t,(cu*.17).fl(),cf.fl()+seed*13,seed);r=r*.3+N(t,rf.outputs[0])*.7     # lit floors form horizontal runs
        win=(fx-.5).ab().lt(w)*fy.gt(y0)*fy.lt(y1)*up*(cf.lt(nf))*ok
        shop=(fx-.5).ab().lt(.43)*v.gt(.5)*v.lt(3.3)*ok if kd!='sandstone' else win*0.
        AT={'glass':('win_office',8,4,.04,.95,.258,.97),'sandstone':('win_oldtown',4,4,.31,.69,.2,.86)}.get(kd,('win_apartment',4,4,.14,.86,.24,.81));an,ac,ar,ax0,ax1,ay0,ay1=AT
        lx=((fx-.5)*(1/(2*w))+.5);ly=(fy-y0)*(1/(y1-y0))
        cx=((r3*ac).fl()+(lx*(ax1-ax0)+ax0))*(1/ac);cy=((r4*ar).fl()+(ly*(ay1-ay0)+ay0))*(1/ar);cc=t.nodes.new('ShaderNodeCombineXYZ');t.links.new(cx.s,cc.inputs[0]);t.links.new(cy.s,cc.inputs[1])
        def ati(ch):
            im=bpy.data.images.load(os.path.abspath(A+'env/'+MF['windows'][an]['maps'][ch]['path']),check_existing=True);i=t.nodes.new('ShaderNodeTexImage');i.image=im;t.links.new(cc.outputs[0],i.inputs[0]);return i.outputs[0]
        lit=r.lt(.52 if kd!='glass' else .42);sh=noise(t,(cu*.5).fl(),seed*51,seed*7);sr=N(t,sh.outputs[0]);item=noise(t,(cu*7.).fl(),(v*3.2).fl(),seed);it=N(t,item.outputs[0])
        sb=shop*sr.lt(.62)*((v-.5)*.36+.06)*(it*.55+.45)*(sr*.9+.35)*(1.+(fx-.5).ab()*-.9)
        ec=mixc(t,shop,ati('emissive'),(1,.72,.45));br=win*lit*(r2*.9+.35)+sb
        g=(win+shop)._m('MINIMUM',1.);alb=mixc(t,win,alb,ati('color'));alb=mixc(t,shop,alb,(.012,.014,.017));P.inputs['Specular IOR Level'].default_value=.7
        rr=(g*-.72)+.8;t.links.new(rr.s,P.inputs['Roughness']);em=(ec,br*1.1);lamp=lamp*(g*-.95+1.)
    ab=mixc(t,1.,alb,(1,1,1),'MULTIPLY')
    aoc=t.nodes.new('ShaderNodeCombineColor');[t.links.new(ao.s,aoc.inputs[i]) for i in range(3)];ab=mixc(t,1.,alb,aoc.outputs[0],'MULTIPLY');t.links.new(ab,P.inputs['Base Color'])
    e1=t.nodes.new('ShaderNodeEmission');t.links.new(mixc(t,1.,ab,(1,.74,.5),'MULTIPLY'),e1.inputs[0]);t.links.new((lamp*1.15).s,e1.inputs[1]);ad=t.nodes.new('ShaderNodeAddShader');t.links.new(P.outputs[0],ad.inputs[0]);t.links.new(e1.outputs[0],ad.inputs[1]);res=ad.outputs[0]
    if em:
        e2=t.nodes.new('ShaderNodeEmission');t.links.new(em[0],e2.inputs[0]);t.links.new(em[1].s,e2.inputs[1]);a2=t.nodes.new('ShaderNodeAddShader');t.links.new(res,a2.inputs[0]);t.links.new(e2.outputs[0],a2.inputs[1]);res=a2.outputs[0]
    if DBG:
        ge=t.nodes.new('ShaderNodeNewGeometry');mg=t.nodes.new('ShaderNodeEmission');mg.inputs[0].default_value=(1,0,1,1);mg.inputs[1].default_value=4;mx=t.nodes.new('ShaderNodeMixShader');t.links.new(ge.outputs['Backfacing'],mx.inputs[0]);t.links.new(res,mx.inputs[1]);t.links.new(mg.outputs[0],mx.inputs[2]);res=mx.outputs[0]
    t.links.new(res,out.inputs[0]);return M
import subprocess                                    # the preview shows the shipped, compressed file, not the generator's arrays
subprocess.run(['node',H+'/dump.mjs',f'{A}env/cities/{c}.glb',f'{SCR}/{c}.bin',f'{SCR}/{c}_dump.json'],check=True);raw=np.fromfile(f'{SCR}/{c}.bin',np.float32);D={}
for e in json.load(open(f'{SCR}/{c}_dump.json')):
    d={k:raw[o//4:o//4+n].reshape(-1,w) if w>1 else raw[o//4:o//4+n].copy() for k,(o,n,w) in e['a'].items()};n=len(d['p']);d['p']=d['p']*[1,1,-1];d['n']=d['n']*[1,1,-1];d['i']=d['i'].astype(int)
    for k,w in(('uv1',2),('ao',0),('lamp',0)): d.setdefault(k,np.ones((n,w)) if w else np.ones(n))
    D[(e['node'],e['mat'])]=d
def add(name,m,d,material):   # work (x,y,s) → blender (x, s, y)
    me=bpy.data.meshes.new(name);P=d['p'][:,[0,2,1]];I=d['i'].reshape(-1,3);I=I[(I[:,0]!=I[:,1])&(I[:,1]!=I[:,2])&(I[:,0]!=I[:,2])];n=len(P);me.vertices.add(n);me.vertices.foreach_set('co',P.astype(np.float32).ravel());me.loops.add(I.size);me.loops.foreach_set('vertex_index',I.astype(np.int32).ravel());me.polygons.add(len(I));me.polygons.foreach_set('loop_start',np.arange(len(I))*3)
    me.update(calc_edges=True);R=I.ravel()
    for q in('uv','uv1'): l=me.uv_layers.new(name=q);l.data.foreach_set('uv',d[q][R].astype(np.float32).ravel())
    a=me.attributes.new('col','FLOAT_COLOR','POINT');a.data.foreach_set('color',d['c'].astype(np.float32).ravel())
    for q in('ao','lamp'): a=me.attributes.new(q,'FLOAT','POINT');a.data.foreach_set('value',d[q].astype(np.float32))
    me.normals_split_custom_set_from_vertices(d['n'][:,[0,2,1]].tolist());me.materials.append(material);o=bpy.data.objects.new(name,me);S.collection.objects.link(o);return o
MM={}
for (a,m),d in D.items(): MM[m]=MM.get(m) or mat(m);add(a+m,m,d,MM[m])
# road (renderer owns it; simplified here)
xs=np.linspace(-6.5,6.5,9);ss=np.arange(-60,755,4.);X,Y=np.meshgrid(xs,ss);P=np.stack([X.ravel(),np.zeros(X.size),Y.ravel()],1);E=np.full(len(P),.05)
for l in J['lamps']:
    r=np.array([l['pos'][0],l['pos'][1],-l['pos'][2]])-P;d2=(r**2).sum(1)+1;E+=l['intensity']*55*r[:,1]/d2**1.5
nx=len(xs);I=[];
for j in range(len(ss)-1):
    for i in range(nx-1): a=j*nx+i;I+=[a,a+1,a+nx+1,a,a+nx+1,a+nx]
J['materials']['Road']={'texture':'road'}
rm=mat('Road');p=rm.node_tree.nodes['Principled BSDF'];p.inputs['Roughness'].default_value=.28;p.inputs['Specular IOR Level'].default_value=.6
for l in list(rm.node_tree.links):
    if l.to_node.type=='NORMAL_MAP': l.to_node.inputs[0].default_value=.4
n=len(P);add('road','Road',{'p':P,'n':np.tile([0,1.,0],(n,1)),'uv':P[:,[0,2]],'uv1':np.zeros((n,2)),'c':np.tile([.11,.11,.115,1],(n,1)),'ao':np.ones(n),'lamp':1-np.exp(-1.3*E),'i':np.array(I)},rm)
def simple(name,col,e=0,rough=.7):
    M=bpy.data.materials.new(name);M.use_nodes=True;b=M.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=e;return M
def boxm(n,dims,mm): 
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=dims;o.data.materials.append(mm);return o
mk=simple('mark',(.7,.7,.7),.12)
for x in(-6.2,0,6.2): 
    o=boxm('l',(.13,810,.01),mk);o.location=(x,345,.006)
for s in(0,402.3): o=boxm('l',(13,.5,.012),mk);o.location=(0,s,.007)
# instances: simplified stand-ins, only to judge density
pole=simple('pole',(.04,.045,.05),0,.5);bulb=simple('bulb',(1,.72,.42),18);conc=simple('conc',(.3,.29,.27),.03);tr=simple('tree',(.018,.022,.01),0.35,.9);dark=simple('crowd',(.05,.045,.05),.1);br=simple('bark',(.05,.04,.03),.1)
def inst(me_o,locs):
    for l,r,k in locs: o=bpy.data.objects.new('i',me_o.data);o.location=l;o.rotation_euler=(0,0,r);o.scale=[a*b for a,b in zip(me_o.scale,k)];S.collection.objects.link(o)
    me_o.hide_render=True
by={}
for p in J['props']: by.setdefault(p['prop'],[]).append(p)
for n,dm,mm in(('tram_pole',(.18,.18,8),pole),('shipping_container',(2.44,6.06,2.59),simple('cont',(.25,.08,.05),.05))):
    if n in by: inst(boxm('p',dm,mm),[((p['pos'][0],-p['pos'][2],p['pos'][1]+dm[2]/2),p['rotY']+(math.pi/2 if n=='x' else 0),(p['scale'],)*3) for p in by[n]])
if J['trees']:
    import trees;meta,T=trees.write();T.save(SCR+'/leaf.png');im=bpy.data.images.load(SCR+'/leaf.png');objs={}
    lm=bpy.data.materials.new('leaves');lm.use_nodes=True;t=lm.node_tree;P=t.nodes['Principled BSDF'];i=t.nodes.new('ShaderNodeTexImage');i.image=im;t.links.new(mixc(t,1.,i.outputs[0],attr(t,'col','Color'),'MULTIPLY'),P.inputs['Base Color']);t.links.new(N(t,i.outputs[1]).gt(.45).s,P.inputs['Alpha']);P.inputs['Emission Strength'].default_value=.22;t.links.new(i.outputs[0],P.inputs['Emission Color'])
    bm=simple('bark',(.16,.14,.11),.05,.9)
    for nm,raw in meta.items():
        for mi,(p,n_,uv,cl,ao,ix) in enumerate(raw):
            q=lambda a:a[:,[0,1,2]]*[1,1,-1];uv=uv.copy();uv[:,1]=1-uv[:,1];ob=add(nm+str(mi),'x',{'p':q(p),'n':q(n_),'uv':uv,'uv1':uv*0,'c':cl*[[1,1,1,1]]*ao[:,None]**[[1,1,1,0]],'ao':ao,'lamp':ao,'i':ix.astype(int)},(bm,lm)[mi]);objs.setdefault(nm.split('_')[1],[[],[]])[mi].append(ob)
    for mi in(0,1):
        for k_,ob in objs.items():
            for vi,o in enumerate(ob[mi]): inst(o,[((p['pos'][0],-p['pos'][2],p['pos'][1]),p['rotY'],(p['scale'],)*3) for ti,p in enumerate(J['trees']) if p['kind']==k_ and ti%len(ob[mi])==vi])
for w in J['wires']:
    cu=bpy.data.curves.new('w','CURVE');cu.dimensions='3D';cu.bevel_depth=.02;s=cu.splines.new('POLY');s.points.add(len(w)-1)
    for q,v in zip(s.points,w): q.co=(v[0],-v[2],v[1],1)
    cu.materials.append(pole);S.collection.objects.link(bpy.data.objects.new('w',cu))
for g in J['signs']:
    M=bpy.data.materials.new('sg');M.use_nodes=True;t=M.node_tree;e=t.nodes.new('ShaderNodeEmission');e.inputs[1].default_value=3
    if g.get('image') in MF['signs']:
        i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(A+'env/'+MF['signs'][g['image']]['path']),check_existing=True);t.links.new(i.outputs[0],e.inputs[0])
    t.links.new(e.outputs[0],t.nodes['Material Output'].inputs[0]);bpy.ops.mesh.primitive_plane_add(size=1);o=bpy.context.object;o.scale=(g['w'],g['h'],1);o.rotation_euler=(math.pi/2,0,g['rotY']);o.location=(g['pos'][0],-g['pos'][2],g['pos'][1]);o.data.materials.append(M)
W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;t=W.node_tree;b=t.nodes['Background'];tc=t.nodes.new('ShaderNodeTexCoord');sp=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(tc.outputs['Generated'],sp.inputs[0]);cr=t.nodes.new('ShaderNodeValToRGB');t.links.new(sp.outputs[2],cr.inputs[0])
cr.color_ramp.elements[0].color=(.035,.04,.06,1);cr.color_ramp.elements[1].color=(.004,.007,.018,1);cr.color_ramp.elements[1].position=.45;x=cr.color_ramp.elements.new(.08);x.color=(.022,.032,.06,1);t.links.new(cr.outputs[0],b.inputs[0]);b.inputs[1].default_value=1.
cam=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cam);S.collection.objects.link(co);S.camera=co;cam.clip_end=5000;cam.sensor_fit='HORIZONTAL'
V=[v for v in sys.argv[2:]] or ['start:-2.2,1.7,-6,0,2,78','200m:-2.2,1.7,200,0,2,78','finish:-2.2,1.7,395,0,2,78']
for v in V:
    n,q=v.split(':');x,y,s,yaw,pi_,fov=map(float,q.split(','));co.location=(x,s,y);co.rotation_euler=(math.radians(90+pi_),0,math.radians(-yaw));cam.angle=math.radians(fov);t0=time.time()
    od=os.environ.get('POUT',H+'/previews');S.render.filepath=f'{od}/{c}_{n}.jpg';bpy.ops.render.render(write_still=True);print(n,'%.0fs'%(time.time()-t0),flush=True)
