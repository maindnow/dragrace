/** Road, pavement, garage floor and water: PBR textures, puddles, rain rings, blurred planar reflections, analytic car light and contact shadows. */
import * as THREE from 'three';
import { BLACK, FLATN, FS, VS, WHITE, mat } from './shared';

export const REFL = { uRefl: { value: BLACK as THREE.Texture }, uReflM: { value: new THREE.Matrix4() }, uReflOn: { value: 0 } };

const REFL_FN = /* glsl */`
uniform sampler2D uRefl; uniform mat4 uReflM; uniform float uReflOn;
/** planar reflection: n = tilt of the surface, r = roughness → lod + vertical streak (long highlights on wet asphalt) */
vec3 planar(vec3 P, vec2 n, float r, float dist){
  vec4 q=uReflM*vec4(P,1.); vec2 u=q.xy/q.w;
  float att=1./(1.+dist*.05);
  u+=n*vec2(.42,.9)*att;
  float lod=min(1.2+r*7.,4.2);
  float st=(.004+r*.20)*att+r*.02, j=.35+.3*fract(ign(gl_FragCoord.xy)+uTime*17.3);
  vec3 s=vec3(0.); float w=0.;
  for(int i=0;i<RTAPS;i++){ float t=(float(i)+j)/float(RTAPS)*2.-1.; float g=exp(-t*t*2.2);
    vec2 x=u+vec2((fract(float(i)*.618)-.5)*r*.030,t*st);
    s+=textureLod(uRefl,clamp(x,.002,.998),lod).rgb*g; w+=g; }
  return s/w;
}
/** expanding rain drop rings, returns normal tilt. Two drops per cell, their random place and phase come from one texel of the noise texture */
vec2 rings(vec2 p,float t){ vec2 o=vec2(0.), q=p*3.7, c=floor(q); vec4 h=fract(texelFetch(uGrain,ivec2(mod(c*vec2(57.,83.)+c.yx*vec2(31.,17.),256.)),0)*vec4(23.7,29.3,31.1,37.9));
  for(int k=0;k<2;k++){ float ph=fract(t*(.9+.4*h.x)+h.y); vec2 d=q-c-.5-(h.zw-.5)*.5; float l=length(d); float w=sin((l-ph*.42)*70.)*smoothstep(.05,.0,abs(l-ph*.42))*(1.-ph)*smoothstep(.5,.42,max(abs(q.x-c.x-.5),abs(q.y-c.y-.5))); o+=d/(l+1e-3)*w; h=fract(h.zwyx*1.7+.31); }
  return o; }
`;

const ROAD_FS = /* glsl */`
${FS}
${REFL_FN}
uniform sampler2D uCol, uNor, uOrm, uPav, uPavN, uPud, uRub, uRip; uniform vec4 uTile; uniform vec4 uRoad; uniform vec3 uRoadL; // tile: road, pave, puddle, - | half width, finish z, rain, pavement kind
float line(float d,float w,float px){ return SAT((w*.5-abs(d))/px+.5); }
void main(){
  vec3 V=viewDir(vP); float dist=length(cameraPosition-vP); vec2 p=vP.xz;
  float ax=abs(p.x), px=max(length(fwidth(p)),.002);
  float side=smoothstep(uRoad.x+.10,uRoad.x+.16,ax);
  vec4 nz=texture2D(uGrain,p*.021); vec4 nz2=texture2D(uGrain,p.yx*.0043+.3);
  vec2 uv=p/uTile.x;
  // the same asphalt a second time, turned by 37 degrees and shifted: large noise decides which one lies on top → no visible 2 m tile
  vec3 col=texture2D(uCol,uv).rgb; vec2 n=texture2D(uNor,uv).rg*2.-1.;
  #if RTAPS>1
    const mat2 RO=mat2(.696,.522,-.522,.696); vec2 uv2=RO*uv+vec2(.37,.61);
    vec3 a2=texture2D(uCol,uv2).rgb; float sw=smoothstep(.40,.60,nz.b+(lum(a2)-lum(col))*.6);
    col=mix(col,a2,sw);
    #if RTAPS>4
      n=mix(n,(texture2D(uNor,uv2).rg*2.-1.)*mat2(.8,.6,-.6,.8),sw);
    #endif
  #endif
  vec3 orm=texture2D(uOrm,uv).rgb; float ao=orm.r, rough=clamp(orm.g,.45,1.);
  // hairline cracks and drag scratches (blue of the ORM), only in worn zones
  float cr=orm.b*smoothstep(.50,.66,nz.a)*(1.-side)*exp(-dist*.05); col*=1.-.5*cr; rough=mix(rough,.95,cr*.6);
  vec4 pd=texture2D(uPud,p/uTile.z);
  #ifdef OFF_NOISE
    pd=vec4(.42,.5,.5,1.);   // the puddle and wear mask is procedural noise: without it the road is evenly damp
  #endif
  // tar repairs and seams
  float seam=line(abs(p.x)-4.35+.05*sin(p.y*.7)+.1*(nz.a-.5),.03,px)*step(.45,nz2.b)+line(mod(p.y+40.*nz2.a,61.)-30.,.04,px)*step(ax,4.4);
  col*=1.-.55*seam; rough=mix(rough,.5,seam);
  col*=.72+.56*nz2.b*nz.b*2.;                                      // sun, traffic and patches: slow changes over 5 .. 100 m
  // drag rubber: twin dark tracks in both lanes, strongest near the start
  float lx=ax-2.2; vec3 rb=texture2D(uRub,vec2(lx/3.+.5,p.y/12.)).rgb;
  float rz=smoothstep(26.,4.,p.y)*(.35+.65*smoothstep(uRoad.y*.82,-10.,p.y));
  float rub=SAT(rb.r*1.3+.35*rb.g)*rz*step(abs(lx),1.5);
  col=mix(col,vec3(.012,.012,.013),rub*.82); rough=mix(rough,.42,rub*.7);
  // markings
  float wear=.55+.45*smoothstep(.25,.6,pd.b*.6+nz.b*.6); wear*=1.-.75*rub;
  float mk=line(ax-uRoad.x+.32,.13,px)+line(p.x,.12,px)*max(step(-40.,p.y)*step(p.y,60.),step(fract(p.y/9.),.5));
  mk+=line(p.y,.10,px)*step(.35,ax)*step(ax,4.6)+line(p.y-.45,.05,px)*step(.35,ax)*step(ax,4.6);
  mk+=(line(ax-.42,.07,px)+line(ax-4.35,.07,px))*step(0.,p.y)*step(p.y,9.);
  mk+=line(p.y+18.288,.08,px)*step(3.6,ax)*step(ax,uRoad.x-.3)+line(p.y+201.168,.14,px)*step(3.2,ax)*step(ax,uRoad.x-.3)*step(uRoad.y,-300.)+line(p.y+402.336,.14,px)*step(3.2,ax)*step(ax,uRoad.x-.3)*step(uRoad.y,-500.);
  float fz=p.y-uRoad.y; float ck=step(abs(fz+.6),.6)*step(ax,uRoad.x-.32); mk=mix(mk,mod(floor(p.x/.4)+floor(p.y/.4),2.),ck);
  mk=SAT(mk)*wear*(1.-side); col=mix(col,vec3(.62,.62,.58),mk); rough=mix(rough,.5,mk);
  // pavement
  if(side>0.){ vec2 pv=p/uTile.y; vec3 pc=texture2D(uPav,pv).rgb*(.55+.5*nz.b); vec2 pn=texture2D(uPavN,pv).rg*2.-1.; col=mix(col,pc,side); n=mix(n,pn*1.2,side); rough=mix(rough,.72,side); ao=mix(ao,1.,side); }
  float fade=exp(-dist*.035); n*=fade;
  n*=1.9;
  #ifdef OFF_NORMAL
    n=vec2(0.);
  #endif
  // wetness: film everywhere, puddles in the ruts and along the kerb
  float pud=0.;
  if(uWet>.01){
    float h=pd.r+.22*smoothstep(uRoad.x-2.2,uRoad.x-.2,ax)*(1.-side)+.10*(nz2.b-.5)-.35*side;
    // drying: few puddles survive in the deepest spots, the rest leaves dark, damp patches
    h-=(1.-uWet)*(.75-nz.b); float lv=mix(1.,.40,uWet); pud=smoothstep(lv,lv+.22,h)*smoothstep(.05,.45,uWet);
    float damp=max(uWet*(.72+.28*pd.g),smoothstep(lv-.22,lv+.05,h)*min(uWet*2.2,1.));
    n*=1.-wetSurface(col,rough,mix(mix(.86,.75,side),.15,mk*.8),damp,pud);
    if(uRoad.z>0.&&dist<22.){ vec2 rg=rings(p,uTime*1.3); n+=rg*(.10*pud+.03)*uRoad.z*smoothstep(22.,8.,dist); }
    vec2 rp=texture2D(uRip,p*.31+uTime*vec2(.021,.013)).rg*2.-1.; n+=rp*.018*pud;
  }
  #ifdef OFF_ROUGH
    rough=.5;
  #endif
  // uv = xz, so green (+v) points to +z
  vec3 N=normalize(vec3(n.x*.8,1.,n.y*.8)); float nv=max(dot(N,V),.012);
  float car=carAO(vP), sh=shadowAt(vP,1.6);
  vec3 lamp=lampE(p)*mix(1.,sh,uKeyOcc)*mix(3.4,1.8,uWet)+uRoadL*uDay.x*mix(1.,.30,uWet)*car*mix(1.,sh,uKeyOcc*.85);
  vec3 E=(lamp*(.6+.4*ao)*.3183+envDiffuse(vec3(0.,1.,0.))*(1.+uDay.w)*ao)*car+headlights(vP,N)*.3183*(.35+.65*car)+carGlow(vP,N)*.3183;
  vec3 c=col*E+carGlow(vP,N)*(.012+.03*pud);
  // specular
  vec3 R=reflect(-V,normalize(vec3(N.x,N.y,N.z)));
  float rd=mix(rough,1.,.12*(1.-pud));
  vec2 ab=envBRDF(max(rd,.05),nv); float F=(.028*ab.x+ab.y)*mix(1.,1.35,uWet)*mix(1.,.6,side*.6);
  vec3 rf;
  #ifdef PLANAR
    rf = uReflOn>.5&&uOrtho.w<.5 ? planar(vP,n,rough,dist) : radianceAt(vP,R,rough);
    rf = mix(rf, radianceAt(vP,vec3(R.x,abs(R.y),R.z),rough), smoothstep(.5,.95,rough)*.6);
  #else
    rf = radianceAt(vP,vec3(R.x,abs(R.y)+.02,R.z),rough);
  #endif
  c+=rf*F*mix(.45+.55*car,1.,pud);
  // direct lamp and head light glints on wet asphalt grain
  c+=(lamp*.10*car+headlights(vP,vec3(0.,1.,0.))*.05)*F*(1.-pud)*(.4+1.6*pd.b);
  if(uOrtho.w<.5){ vec3 gl=vec3(0.); float gr=max(rough,.17);
    for(int i=0;i<8;i++){ if(uLs[i].w<=0.) continue; vec3 l=uLs[i].xyz-vP; float d2=dot(l,l); vec3 L=l*inversesqrt(d2); gl+=uLc[i]*(uLs[i].w/d2)*min(ggx(N,V,L,gr),9.); }
    c+=gl*.028*(.35+.65*car)*(.5+.9*uWet); }
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const FLOOR_FS = /* glsl */`
${FS}
${REFL_FN}
uniform sampler2D uCol, uNor, uOrm; uniform vec4 uTile; uniform vec3 uAccent;
float line(float d,float w,float px){ return SAT((w*.5-abs(d))/px+.5); }
void main(){
  vec3 V=viewDir(vP); float dist=length(cameraPosition-vP); vec2 p=vP.xz; float px=max(length(fwidth(p)),.001);
  vec2 uv=p/uTile.x; vec4 nz=texture2D(uGrain,p*.06), nz2=texture2D(uGrain,p.yx*.21+.4);
  vec3 col=texture2D(uCol,uv).rgb*texture2D(uCol,uv.yx*.31+.2).rgb*1.9; col*=.55+.5*nz.b; vec2 n=(texture2D(uNor,uv).rg*2.-1.)*exp(-dist*.08);
  float rough=mix(.07,.30,smoothstep(.30,.75,nz.b*.65+nz2.a*.4)); 
  // saw-cut joints, bay markings, tyre marks
  vec2 g=abs(fract(p/3.2+.5)-.5)*3.2; float j=max(line(g.x-0.,.012,px),line(g.y-0.,.012,px)); col*=1.-.7*j; rough=mix(rough,.8,j);
  vec2 b=abs(p); float bay=max(line(b.x-1.72,.07,px)*step(b.y,3.3),line(b.y-3.265,.07,px)*step(b.x,1.755)); float corner=step(1.0,b.x)+step(2.3,b.y); bay*=step(.5,corner);
  float wr=.55+.45*smoothstep(.3,.6,nz2.b); col=mix(col,vec3(.55,.53,.48),bay*wr*.8); rough=mix(rough,.33,bay);
  float tm=(line(abs(p.x+.08*sin(p.y*.5))-.78,.2,.05))*smoothstep(-1.5,4.,p.y)*(.35+.65*nz2.b); col*=1.-.5*tm; rough=mix(rough,.4,tm*.6);
  #ifdef OFF_NORMAL
    n=vec2(0.);
  #endif
  #ifdef OFF_ROUGH
    rough=.24;
  #endif
  vec3 N=normalize(vec3(n.x*.18,1.,n.y*.18));
  float nv=max(dot(N,V),.02), car=carAO(vP), sh=shadowAt(vP,2.2);
  float rao=1.; if(uBoxMin.w>.5){ vec2 e=min(vP.xz-uBoxMin.xz,uBoxMax.xz-vP.xz); rao=(1.-.45*exp(-e.x*1.6))*(1.-.45*exp(-e.y*1.6)); }
  vec3 lamp=lampE(p)*mix(1.,sh,uKeyOcc);
  vec3 c=col*((lamp*.3183+envDiffuse(vec3(0.,1.,0.)))*car*rao+carGlow(vP,N)*.3183+headlights(vP,N)*.3183*.4)+carGlow(vP,N)*.05;
  vec2 ab=envBRDF(max(rough,.06),nv); float F=.045*ab.x+ab.y;
  vec3 R=reflect(-V,N), rf;
  #ifdef PLANAR
    rf = uReflOn>.5&&uOrtho.w<.5 ? planar(vP,n*.12+(nz2.rg*2.-1.)*.012,rough,dist) : radianceAt(vP,R,rough);
  #else
    rf = radianceAt(vP,vec3(R.x,abs(R.y),R.z),rough);
  #endif
  c+=rf*F*(.35+.65*car)*1.25;
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const WATER_FS = /* glsl */`
${FS}
${REFL_FN}
uniform sampler2D uRip; uniform vec3 uDeep;
void main(){
  vec3 V=viewDir(vP); float dist=length(cameraPosition-vP); vec2 p=vP.xz;
  vec2 n=(texture2D(uRip,p*.055+uTime*vec2(.012,.02)).rg*2.-1.)+(texture2D(uRip,p.yx*.017-uTime*vec2(.006,.004)).rg*2.-1.)*.8+(texture2D(uRip,p*.21+uTime*vec2(-.03,.02)).rg*2.-1.)*.5*exp(-dist*.03);
  n*=.16;
  #ifdef OFF_NORMAL
    n=vec2(0.);
  #endif
  vec3 N=normalize(vec3(n.x,1.,n.y)); float nv=max(dot(N,V),.02);
  vec3 R=reflect(-V,N); R.y=abs(R.y); float F=.02+.98*pw5(1.-nv);
  vec3 rf=radianceAt(vP,R,.12);
  #ifdef PLANAR
    if(uReflOn>.5&&uOrtho.w<.5) rf=planar(vP,n*2.2,.32,dist*.6);
  #endif
  vec3 c=uDeep*(envDiffuse(vec3(0.,1.,0.))+lampE(p)*.12)+rf*mix(F,.55,.25);
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

export interface GroundTex { col: THREE.Texture | null; nor: THREE.Texture | null; orm: THREE.Texture | null }
const t = (x: THREE.Texture | null | undefined, d: THREE.Texture = WHITE) => ({ value: x ?? d });
export function roadMaterial(o: { road: GroundTex; pave: GroundTex; puddle: THREE.Texture | null; rubber: THREE.Texture | null; ripple: THREE.Texture | null; noise: THREE.Texture; tile: [number, number, number]; halfWidth: number; finish: number; rain: number; taps: number; planar: boolean }) {
  return mat({
    name: 'road', vs: `${VS} void main(){ worldVert(); }`, fs: ROAD_FS, defines: { RTAPS: o.taps, ...(o.planar ? { PLANAR: 1 } : {}) }, u: {
      ...REFL, uCol: t(o.road.col), uNor: t(o.road.nor, FLATN), uOrm: t(o.road.orm), uPav: t(o.pave.col), uPavN: t(o.pave.nor, FLATN), uPud: t(o.puddle, BLACK), uRub: t(o.rubber, BLACK), uRip: t(o.ripple, FLATN), uGrain: t(o.noise),
      uTile: { value: new THREE.Vector4(...o.tile, 0) }, uRoad: { value: new THREE.Vector4(o.halfWidth, o.finish, o.rain, 0) },
    },
  });
}
export function floorMaterial(o: { floor: GroundTex; noise: THREE.Texture; tile: number; taps: number; planar: boolean }) {
  return mat({ name: 'floor', vs: `${VS} void main(){ worldVert(); }`, fs: FLOOR_FS, defines: { RTAPS: o.taps, ...(o.planar ? { PLANAR: 1 } : {}) }, u: { ...REFL, uCol: t(o.floor.col), uNor: t(o.floor.nor, FLATN), uOrm: t(o.floor.orm), uGrain: t(o.noise), uTile: { value: new THREE.Vector4(o.tile, 0, 0, 0) }, uAccent: { value: new THREE.Vector3() } } });
}
export function waterMaterial(o: { ripple: THREE.Texture | null; deep: THREE.Vector3; taps: number; planar: boolean }) {
  return mat({ name: 'water', vs: `${VS} void main(){ worldVert(); }`, fs: WATER_FS, defines: { RTAPS: Math.max(o.taps, 1), ...(o.planar ? { PLANAR: 1 } : {}) }, u: { ...REFL, uRip: t(o.ripple, FLATN), uDeep: { value: o.deep } } });
}
