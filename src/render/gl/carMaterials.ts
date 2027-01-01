/** Car paint, opaque über-material (palette per vertex id) and glass. */
import * as THREE from 'three';
import { FS, VS, mat, BLACK, WHITE } from './shared';
import { tyreTexture } from './textures';
import type { CarVisual } from '../../core/types';

export const ID = {
  Trim: 0, Gloss: 1, Chrome: 2, Carbon: 3, Interior: 4, InteriorAccent: 5, Underbody: 6, Grille: 7, HeadlightEmit: 8, TailEmit: 9, SignalEmit: 10,
  Rim: 11, RimDark: 12, Caliper: 13, Tire: 14, Disc: 15, GlassDark: 16, Plate: 17, Helmet: 18, NeonTube: 19, RimChrome: 20,
  // glass mesh
  Glass: 21, HeadlightGlass: 22, TailGlass: 23,
} as const;
const N_PAL = 24;
export type MatId = (typeof ID)[keyof typeof ID];

const VSC = /* glsl */`
${VS}
attribute vec4 aMat;               // id, ao, plate uv
varying vec3 vO, vON;
#ifdef PAL
uniform vec4 uPalA[${N_PAL}]; uniform vec4 uPalB[${N_PAL}];
varying vec4 vA, vB; varying vec2 vUvP; 
#endif
varying float vAO; flat varying int vId;
void main(){
  worldVert(); vO=position; vON=normal; vAO=aMat.y/255.;
  #ifdef OFF_AO
    vAO=1.;
  #endif
  vId=int(aMat.x+.5);
  #ifdef PAL
    vA=uPalA[vId]; vB=uPalB[vId]; vUvP=aMat.zw/255.;
  #endif
}`;

/**
 * Barn finds. Only cars with rust get the define RUST, a clean car keeps its program to the letter. Everything hangs on the shared noise (uGrain).
 * One seamless mapping over the whole body: sides run along z and y, tops along z and x, and y-|x| passes the shoulder without a seam.
 */
const RUST_FN = /* glsl */`
#ifdef RUST
uniform float uRust; uniform vec4 uRW;   // amount | wheel z front, z rear, radius of the arch, height of the axle
vec2 rustUV(vec3 o){ return vec2(o.z+.6*o.x,o.y-abs(o.x)); }
float rn(float v){ return SAT((v-.5)*2.3+.5); }
const vec3 DUST=vec3(.25,.225,.185);
/** k: 0 deep, old rust .. 1 fresh orange edge */
vec3 rustCol(float k,float g){ return mix(mix(vec3(.026,.014,.010),vec3(.105,.045,.022),smoothstep(0.,.55,k)),vec3(.25,.115,.045),smoothstep(.5,1.,k))*(.55+.9*g); }
#endif
`;

/**
 * Mirror images and small surface detail of the cars, shared by paint, opaque parts, wheels and glass.
 * In a race the lamp map is black (see LightMap.bake), so a body gets the light of the street analytically: eight lamps on the base layer, both rows
 * of lamps, the house fronts and the lights of the other car in the coat. Everything travels over the body with the distance, without another pass.
 */
const SURFACE_FN = /* glsl */`
uniform vec4 uSurf, uRow; uniform vec3 uRoadL; uniform vec2 uWind;
#ifndef RUST
uniform vec4 uRW;
#endif
/** light of the street lamps on the road at q, in units of uRoadL: the nearest lamp of either row */
vec3 roadE(vec2 q){ vec2 x=vec2(q.x+uRow.x,q.x-uRow.x), z=(fract((q.y-uRow.w-vec2(0.,uSurf.z))/uRow.z+.5)-.5)*uRow.z; float h=uRow.y*uRow.y; vec2 k=h/(x*x+z*z+h); return uRoadL*uDay.x*(.12+.62*dot(k,k)); }
/** bright things get brighter: windows, signs and lamps stand out from the facade in the lacquer */
vec3 hot(vec3 c,float k){ float f=uFog.x*60.; k*=uSurf.w/(1.+f*f); float m=max(c.r,max(c.g,c.b)); return c*(.55+k*min(m+2.5*(m-min(c.r,min(c.g,c.b))),2.8)); }   // neon counts more than white light; fog swallows the contrast
/** white balance: under sodium lamps the eye still sees a blue car blue and a red one red */
vec3 wb(vec3 l){ return mix(l,vec3(lum(l)),.52); }
/** lamps of the other car as they stand in a mirror: a pair of soft rectangles in the plane of its tail or nose */
vec3 rivalLights(vec3 P,vec3 R,float r){
  vec3 s=vec3(0.);
  for(int i=0;i<2;i++){ if(uCarP[i].w<.5) continue; vec3 q=P-uCarP[i].xyz; bool tail=R.z<0.;
    if(abs(q.x)<uCarD[i].x+.2&&q.z>-uCarD[i].y-.2&&q.z<uCarD[i].z+.2) continue;
    float t=((tail?uCarD[i].z:-uCarD[i].y)-q.z)/(abs(R.z)<1e-3?1e-3:R.z); if(t<=0.||t>60.) continue;
    vec2 h=abs(q.xy+R.xy*t-vec2(0.,.72)); float w=t*(.03+r*r*1.5)+.04;
    s+=(tail?uTail[i]*7.:uHead[i]*9.)*smoothstep(w,-w,abs(h.x-uCarD[i].x*.68)-.20)*smoothstep(w,-w,h.y-.07)*exp(-t*.04); }
  return s;
}
/** studio of the garage as the lacquer sees it: strips with a soft edge, a large soft box between them, light falling off on the floor */
vec3 rigCar(vec3 P,vec3 R,float r,float soft){
  const vec3 K=vec3(.016,.66,.80);       // softness, strip, soft box
  float k=K.x+r*r*1.5; vec3 s=vec3(0.);
  if(R.y>.02){ float t=(uRigA.y-P.y)/R.y; vec2 H=P.xz+R.xz*t, U=abs(H), w=k*t*(1.+abs(R.xz)/R.y);
    s=uRigAc*K.y*slab(U.x-uRigA.x,uRigA.z,w.x)*slab(U.y,uRigA.w,w.y+.5);
    s+=uRigAc*.105*K.z*soft*smoothstep(1.32+w.x*2.+.12,1.12-w.x*2.,U.x)*smoothstep(4.2+w.y,1.6-w.y,U.y)*(.72+.28*smoothstep(1.,-1.,H.x)); }
  #ifndef PAL
  // doors and arches are barrelled in reality, here they are flat and would mirror nothing but the floor: bend the ray by the height on the body
  R.y+=abs(R.x)*(.16+(vO.y-.50)*1.15)*smoothstep(.75,.35,abs(R.y))*smoothstep(.80,.45,abs(vON.y)); R=normalize(R);
  #else
  soft*=.12;
  #endif
  float ax=max(abs(R.x),.02), t=(uRigB.x-P.x*sign(R.x))/ax, h=P.y+R.y*t, w=k*t*(1.+abs(R.y)/ax)+.02;
  float g=SAT((h-uRigB.y)/(uRigB.z-uRigB.y)), nr=smoothstep(-1.5,1.5,cameraPosition.x*sign(R.x));
  s+=uRigBc*((.02+.97*g*g*g)*nr+slab(h-uRigB.z+.09,.09,w)*mix(1.2,1.5,nr))*smoothstep(uRigB.y-.3-w,uRigB.y+.3+w,h)*smoothstep(-1.,1.,(uRigB.z-h)/w)*slab(P.z+R.z*t,uRigB.w,2.+w);
  // broad soft box beside the car: crisp lower edge = the horizon line on the flank, fading upwards and towards the tail
  { float e=w*.6+.03; s+=uRigBc*soft*1.35*smoothstep(-e,e,h-.25)*(.10+.90*smoothstep(1.8,.25,h))*smoothstep(4.2,-2.8,P.z+R.z*t)*mix(.3,1.,nr); }
  // floor: black right beside the sill, then the light of the cards on the concrete
  if(R.y<0.){ float f=-P.y/R.y; s+=uRigBc*.024*smoothstep(.25,2.6,f)*smoothstep(-.35,.25,t-f)*SAT(1.3-f*.12); }
  return s;
}
/** both rows of street lamps as the lacquer sees them: one plane per side, lamps every uRow.z metres, drawn out along the road by the speed. Moves with the distance, no loop, no texture */
vec3 lampRows(vec3 P,vec3 R,float r){
  float t=(uRow.x-P.x*sign(R.x))/max(abs(R.x),.012); if(t<0.||t>170.) return vec3(0.);
  float c=r*r*1.5+.008, wh=.30, wz=min(.7+uSurf.y*.085,uRow.z*.30), vh=wh+t*c, vz=wz+t*c, dh=(P.y+R.y*t-uRow.y)/vh, dz=(fract((P.z+R.z*t-uRow.w-(R.x>0.?uSurf.z:0.))/uRow.z+.5)-.5)*uRow.z/vz;
  return uRoadL*uDay.x*(exp(-dh*dh-dz*dz)*30.*min(1.,(wh+t*.004)/vh)*(1.-smoothstep(90.,170.,t))*exp(-t*uFog.x*4.));
}
/** like radianceAt(), made for the car. full: clear coat and glass, else the rough base layer, which does not need wires and lamp pools */
vec3 radCar(vec3 P,vec3 R,float r,bool full,float soft){
  if(uBoxMin.w>.5){ vec3 a=(uBoxMax-P)/R, b=(uBoxMin.xyz-P)/R, m=max(a,b); float t=min(min(m.x,m.y),m.z);
    return textureLod(uEnv,rotY(P+R*t-uBoxPos),uEnvP.x*r*(2.-r)).rgb*uEnvP.y*.95+rigCar(P,R,r,soft); }
  vec3 c=textureLod(uEnv,rotY(R),uEnvP.x*r*(2.-r)).rgb*uEnvP.y;
  // real boot lids, roofs and windows are crowned, ours are flat: bend the mirror ray as the crown would, then both sides of the street run over them
  // and lift it a little: shop fronts and signs instead of asphalt
  if(full){ float ax=abs(R.x), k=1.-ax; R=normalize(vec3(R.x*(1.+.8*k)+vO.x*.75*k*k,R.y+.20*ax+.34*max(R.z,0.)*k,R.z)); }
  if(uStripUp.w>.5){
    float t=(uStripXf.w-P.x*sign(R.x))/max(abs(R.x),1e-3), cone=(r*r*2.+.012+1.5*uFog.x)*5.; vec3 H=P+R*t; float wy=H.y/uStripXf.z;
    if(full) H.z=mix(P.z,H.z,.55);      // drawn out along the road
    float inw=smoothstep(0.,16.,H.z-uStripXf.x+1./uStripXf.y)*smoothstep(0.,16.,uStripXf.x-H.z)*smoothstep(1.02,.9,wy)*smoothstep(160.,60.,t);
    vec4 w=stripA(R.x<0.?0.:1.,H.z,SAT(wy),min(log2(max(t*cone,1.)),6.)); w.rgb=mix(c,hot(w.rgb,7.),exp(-t*uFog.x*3.));
    vec3 s=uDay.y>.5?c*(1.-inw*SAT(w.a))+w.rgb*inw:mix(c,w.rgb,inw);
    if(full&&R.y>.05){ float tu=(uStripUp.x-P.y)/R.y; vec3 U=P+R*tu;
      s+=hot(stripS(2.,U.z,U.x/(2.*uStripUp.y)+.5,min(log2(max(tu*cone,1.)),6.)),7.)*step(abs(U.x),uStripUp.y)*step(tu,t+2.)*smoothstep(90.,40.,tu)*uStripUp.z; }
    if(R.y<-.001){ float tg=-P.y/R.y, bw=.04+r*1.7, gw=1.-smoothstep(t*max(1.-bw,.15),t*(1.+bw),tg);
      if(gw>0.){ vec3 Q=P+R*min(tg,t); vec3 g=(full?roadE(Q.xz):uRoadL*uDay.x)*.020*smoothstep(.05,1.5,tg);      // the road is lit, only the strip beside the sill lies in the shadow of the car
        if(full) for(int i=0;i<2;i++){ vec2 e=abs(Q.xz-uCarP[i].xz-vec2(0.,(uCarD[i].z-uCarD[i].y)*.5))-vec2(uCarD[i].x-.1,(uCarD[i].y+uCarD[i].z)*.5-.4); g+=uNeon[i]*(uCarP[i].w*.10*exp(-length(max(e,0.))*2.2)); }
        if(uWet>.5) g=mix(g,s*.9,.12+.55*pw5(1.-SAT(-R.y)));
        s=mix(s,g,gw*(1.-smoothstep(30.,110.,tg))); } }
    c=s;
  }
  if(full) c+=rivalLights(P,R,r)+lampRows(P,R,r);
  return c;
}
/** standing drops on tops, running ones on the sides. xy slope in the plane of p, z coverage */
vec4 beads(vec2 p,float px,bool side){ float s=px>.0035?(side?.024:.036):.012; vec2 q=p/s; if(side){ q.y*=.45; q.y+=uTime*(1.+3.*h11(floor(q.x)*.37))*.35; } else { q.y*=.62; q.y-=(.4+h11(floor(q.x)*.73))*uWind.x; }   // tops: the wind pushes them back
  vec2 i=floor(q), h=h22(i), f=fract(q)-.5-(h-.5)*.45; float r=.17+.25*h21(i+7.3), w=px/(s*r), d=length(f)/r, m=smoothstep(1.,.70,d)*step(.34,h.x), k=1.-smoothstep(.010,.030,px); vec2 g=f/r-vec2(-.25,-.30);
  return vec4(f/r*m,m,m*smoothstep(.34+w,.06,length(g))*.05/((.22+w)*(.22+w)))*k; }
/** surface gradient from a height in metres */
vec3 bumpN(vec3 N,float h){ vec3 a=dFdx(vP),b=dFdy(vP),u=cross(b,N),v=cross(N,a); float d=dot(a,u); return normalize(abs(d)*N-sign(d)*(dFdx(h)*u+dFdy(h)*v)); }
`;

const PAINT_FS = /* glsl */`
${FS}
varying vec3 vO, vON; varying float vAO; flat varying int vId;
uniform vec3 uPaint, uPaint2, uV1, uV2; uniform vec4 uPA, uPB, uBox2; uniform float uVinFlip;
uniform sampler2D uFlake, uNoise, uVinyl;
${SURFACE_FN}${RUST_FN}/** what a photographer puts round a car: dark floor, bright band above the horizon, darker ceiling. The edge follows the roughness. */
float studio(float y,float r){ float w=.05+r*.8; return mix(.07,1.,smoothstep(-w*.8,w*1.5,y))*mix(1.,.42,smoothstep(.25,.95,y)); }
vec3 hue(vec3 c,float a){ const vec3 k=vec3(.57735); float s=sin(a),q=cos(a); return c*q+cross(k,c)*s+k*dot(k,c)*(1.-q); }
void main(){
  vec3 N=normalize(vN), V=viewDir(vP), oN=normalize(vON), aN=abs(oN);
  // object-space planar mapping along the dominant axis
  vec2 fuv = aN.y>aN.x&&aN.y>aN.z ? vO.xz : (aN.x>aN.z ? vO.zy : vO.xy);
  vec3 col = vId==1 ? uPaint2 : uPaint;
  float ao = vAO;
  // vinyl: distance field, analytic anti-aliasing
  if(uPB.w>.5 && vId==0){
    float px=length(fwidth(vO))*.5;
    float u=(vO.z+uBox2.x)/(uBox2.x+uBox2.y);
    bool side = aN.x>.5 && oN.y<.66;
    if(side && uVinFlip>.5 && vO.x>0. && u>.27 && u<.605) u=.871-u;
    vec2 q = side ? vec2(u, clamp(vO.y/1.5,.002,.998)*.5) : vec2(u, .5+clamp(vO.x/2.+.5,.002,.998)*.5);
    vec2 d=textureLod(uVinyl,q,clamp(log2(px/.0047),0.,4.)).rg;
    float w=max(px/.0047*.039,.012);
    vec2 a=SAT((d-.5)/w+.5);
    col=mix(col,uV1,a.x); col=mix(col,uV2,a.y);
  }
  #ifdef RUST
    vec4 rPA=uPA, rPB=uPB;
    #define uPA rPA
    #define uPB rPB
    {
    vec2 ru=rustUV(vO); vec4 g1=texture2D(uGrain,ru*.55), g2=texture2D(uGrain,ru*2.9+.37), g3=texture2D(uGrain,ru*11.+.71); float n=rn(g1.b*.45+g2.b*.37+g3.b*.18), old=smoothstep(0.,.55,uRust), up=SAT(oN.y);
    // where real cars rot: sills and lower doors, arch lips, gaps and folded edges, front edge of the bonnet, then the sun side
    float side=smoothstep(.25,.6,abs(vO.x)/uBox2.z), da=min(length(vec2(vO.z-uRW.x,vO.y-uRW.w)),length(vec2(vO.z-uRW.y,vO.y-uRW.w)))-uRW.z;
    float bend=smoothstep(14.,90.,length(fwidth(N))/max(length(fwidth(vO)),1e-4));
    float where=.50*(1.-smoothstep(.17,.56,vO.y))+.50*(1.-smoothstep(.01,.17,da))*side+.50*(1.-smoothstep(.35,.88,ao))+.30*bend+.26*up*(1.-smoothstep(.0,.6,vO.z+uBox2.x))+.17*up;
    float v=min(where,.62)+(n-.5)*1.05, t=mix(1.02,.43,smoothstep(.15,1.,uRust)), rust=smoothstep(t,t+.045,v), halo=smoothstep(t-.24,t+.02,v);
    // the sun takes saturation and gloss, most of all from above; the lacquer peels off in flakes
    float peel=smoothstep(.56,.60,rn(g1.a*.6+g2.a*.4)+.16*up-.1)*up*old; col=mix(col,(mix(vec3(lum(col)),col,.40)*.95+.040)*vec3(1.,.965,.89),old*SAT(.50+.35*up+(n-.5)*.5)); col=mix(col,col*1.25+.035,peel);
    // brown water runs down from every rust spot
    float run=texture2D(uGrain,vec2(ru.x*4.3,ru.y*.33)).b; col=mix(col,col*vec3(.62,.40,.26)+vec3(.020,.007,.002),old*halo*smoothstep(.38,.62,run)*.75);
    // the body shop: patch by patch the rust gives way to filler and primer, the paint job covers them
    float pt=mix(.98,.46,smoothstep(.08,.45,uRust)), patch_=smoothstep(pt-.03,pt+.03,v-(g3.b-.5)*.1+.06), won=uRust>.84?0.:smoothstep(-.06,.06,1.1-1.25*smoothstep(.36,.84,uRust)-rn(g1.a)); rust*=1.-won; float prim=patch_*won;
    col=mix(col,mix(vec3(.155,.16,.17),vec3(.15,.045,.03),step(.74,rn(g1.a*.5+g1.b*.5)))*(.85+.3*g2.b),prim); col=mix(col,vec3(.42,.36,.22),prim*smoothstep(.27,.31,v-pt)*.7);
    col=mix(col,rustCol(SAT(1.-(v-t)*2.4+(g2.a-.5)*1.3),g3.b*.5+g3.a*.5),rust);
    float hole=rust*smoothstep(.50,.53,v-t)*smoothstep(.7,1.,uRust)*side; col*=1.-.93*hole;
    // dust lies on top, dried mud is thrown up from below
    float dust=old*SAT((.10+.42*up*up+.45*(1.-smoothstep(.12,.50,vO.y))*side)*(.45+1.1*g2.b))*mix(.45,1.,smoothstep(.45,.95,uRust)); dust*=1.-.55*rust; col=mix(col,DUST*(.8+.4*g3.b),dust);
    float bare=max(rust,prim), film=(1.-.85*old)*(1.-dust)*(1.-bare)*(1.-peel);
    rPA=vec4(uPA.x*(1.-.8*old)*(1.-bare)*(1.-dust),mix(mix(max(uPA.y,.02),.55,old),.88,max(bare,dust)),uPA.z*film,mix(uPA.w,.35,old)); rPB.xyz*=(1.-old)*(1.-bare);
    vec2 bp=(g2.rg-.5)*1.1+(g3.rg-.5)*1.5; N=normalize(N+(aN.y>aN.x&&aN.y>aN.z?vec3(bp.x,0.,bp.y):aN.x>aN.z?vec3(0.,bp.y,bp.x):vec3(bp.x,bp.y,0.))*(.55*rust+.10*old*halo));
    }
  #endif
  float dist=length(cameraPosition-vP);
  vec3 fl=texture2D(uFlake,fuv*9.).rgb;
  vec2 tilt=(fl.rg*2.-1.);
  vec3 T = aN.y>aN.x&&aN.y>aN.z ? vec3(tilt.x,0.,tilt.y) : (aN.x>aN.z ? vec3(0.,tilt.y,tilt.x) : vec3(tilt.x,tilt.y,0.));
  float fc=length(fwidth(fuv))*576.; float fk=uPA.x*exp(-dist*.05)/(1.+fc*fc*.35);   // flakes smaller than a pixel melt into the base roughness
  vec3 Nf=normalize(N+T*.46*fk);
  // orange peel of the clear coat (long wave)
  vec4 n1=texture2D(uNoise,fuv*4.6), n2=texture2D(uNoise,fuv*.45); vec2 op=(n1.rg*2.-1.)*1.1, op2=(n2.rg*2.-1.)*.35; op/=1.+fc*fc*.06;
  vec3 Nc=normalize(N+(aN.x>aN.z&&aN.x>aN.y?vec3(0.,op.y,op.x):vec3(op.x,op.y*.5,op.y))*.007*uPA.z+vec3(op2.x,op2.y,op2.y)*.003*uPA.z);
  bool gar=uBoxMin.w>.5; float wetB=0., beadS=0., wind=0.;
  if(uWet>.9&&!gar&&uSurf.x>.5){ bool sd=aN.y<.62; vec2 su=vec2(vO.x*5.3,vO.z*.33), sx=dFdx(su), sy=dFdy(su), fw=fwidth(fuv); vec4 bd=beads(fuv,sd?length(fw):min(fw.x,fw.y)*1.4,sd&&aN.x>aN.z); wetB=bd.z*(sd?.2:1.); beadS=bd.w*(sd?.07:.8); bd.xy*=sd?.16:.45;
    if(!sd){ float st=textureGrad(uNoise,su-vec2(0.,uWind.y),sx,sy).b; st=smoothstep(.56,.70,st); wind=st; bd.xy*=1.-.6*st; bd.x+=(st*(1.-st))*.5; } Nc=normalize(Nc+(aN.y>aN.x&&aN.y>aN.z?vec3(bd.x,0.,bd.y):aN.x>aN.z?vec3(0.,bd.y,bd.x):vec3(bd.x,bd.y,0.))); }
  #ifdef OFF_NORMAL
    Nc=N; Nf=N;
  #endif
  // bevels of shut lines and wheel arches are thinner than a pixel: their interpolated normal may point away from the eye, SAT() made that full
  // Fresnel = a white dot. The angle is mirrored back, never exactly grazing, and the grazing gain fades with the curvature inside the pixel
  float nd=dot(N,V), var=nVar(N), nv=clamp(abs(nd),.05,1.), nvc=clamp(abs(dot(Nc,V)),.05,1.), gz=1./(1.+var*60.), dim=.3+.7/(1.+var*40.);   // dim: such a pixel also sees floor and gap, not only the lamp
  float nvr=sqrt(1.-(1.-nv*nv)*.44);                       // view angle inside the coat
  float metal=uPA.x, rough=aaV(var,uPA.y), crough=aaV(var,uPA.w);
  // dust of the road on sills, arch lips and the tail: takes colour and gloss
  float dust=0.;
  { float ar=min(length(vec2(vO.z-uRW.x,vO.y-uRW.w)),length(vec2(vO.z-uRW.y,vO.y-uRW.w)))-uRW.z;
    dust=SAT(.70*(1.-smoothstep(.12,.34,vO.y))+.55*(1.-smoothstep(.0,.13,ar))*step(.5,aN.x)+.25*smoothstep(uBox2.y-.35,uBox2.y,vO.z)*(1.-smoothstep(.3,.95,vO.y)))*(.25+.95*n2.b)*(.6+.8*n1.b)*(gar?.40:uWet>.9?.25:.75);
    col=mix(col,vec3(.20,.175,.145),dust); metal*=1.-dust; rough=mix(rough,.8,dust); }
  #ifdef RUST
  float pg=1.-smoothstep(0.,.55,uRust);      // old paint is chalk
  #else
  const float pg=1.;
  #endif
  // flop: bright where the flakes face the eye, deep where one looks along them. The gap itself is black
  if(uPB.z<.5) col*=mix(mix(.72,.34,metal),mix(1.05,1.2,metal),pow(nv,mix(.8,1.25,metal)))*smoothstep(.02,.38,ao);
  if(uPB.z<.5){ float L=lum(col), m=max(col.r,max(col.g,col.b)), d=max(m-min(col.r,min(col.g,col.b)),1e-4); col=(m-(m-col)*min(mix(1.,1.65,pg),m/d))*mix(mix(1.-.5*pg,1.,smoothstep(.10,.42,L)),1.08,smoothstep(.12,.85,vO.y)); }   // rich pigment of the same hue, darker towards the road; white stays white
  if(uPB.x>0.){ col=pow(max(col,vec3(.002)),vec3(1.+uPB.x*(1.6/nvr-1.25))); }        // candy: absorption over silver
  if(uPB.y>0.){ float e=pow(1.-nv,1.6);
    float red=smoothstep(.2,.7,(col.r-max(col.g,col.b))/max(col.r,.01)); col=mix(col,hue(col,mix(1.15,mix(-.45,.15,SAT((col.g-col.b)/max(col.r,.01)*8.)),red))*1.25+vec3(.02,.03,.06),e*uPB.y*.65); }   // pearl shift: red turns to crimson, not to orange
  float sh=shadowAt(vP+N*.02,1.);
  float ndl=SAT(dot(N,uKeyDir));
  vec3 wash=vec3(0.), bounce=gar?vec3(0.):uRoadL*uDay.x*.17*(.62-.38*N.y)*smoothstep(.05,.7,vP.y+.25);   // the lit road lights the flanks from below
  if(!gar&&uStripUp.w>.5){ wash=hot(stripS(N.x<0.?0.:1.,vP.z+N.z*6.,.13,3.6),3.)*(N.x*N.x+.12)*smoothstep(.1,1.1,vP.y+.2); bounce=wb(bounce)+wash*1.3; }   // shop windows and neon wash over the side that passes them
  vec3 lamp=gar?lampIrr(vP,N)*.19:bounce;
  vec3 keyC=wb(uKeyCol), E=envDiffuse(N)*ao + (lamp*ao+keyC*ndl*sh+headlights(vP,N)*.4)*.3183 + carGlow(vP,N)*.25*ao;
  // base layer: aluminium flakes in colour
  // soft fill from the camera side, tinted by the lamps the car passes → the shape stays readable at night
  vec3 fillC=(gar?vec3(.15):vec3(.055,.068,.095))*uFill*.8;

  E+=fillC*(.25+.75*SAT(dot(N,normalize(V+vec3(0.,.9,0.)))))*mix(.25,.7,SAT(N.y*.6+.5));
  bool chr=uPB.z>.5; vec3 dif=col*(1.-metal*(chr?.94:gar?.72:.45))*E*(gar?mix(.66,.98,smoothstep(.30,.65,lum(col))):.84);   // flakes lie in all directions: a lamp beside the mirror angle still lights the metallic base
  // pale paint hides its own reflections: it gets its shape from grey gradients, tops light, sides and tucks darker
  float palec=smoothstep(.30,.65,lum(col))*(1.-metal*.6);
  if(gar) dif*=mix(vec3(1.),mix(.78,1.22,smoothstep(-.35,.95,N.y+.22*SAT(-N.z)+.16*(vP.y-.6)))*mix(vec3(1.),vec3(.94,1.01,1.11),palec),palec);
  vec3 R=reflect(-V,Nf);
  float so=SAT(pow(nv+ao,exp2(-8.*rough-1.))-1.+ao)*dim;
  vec3 F0=col*metal+.02*(1.-metal);
  vec2 ab=envBRDF(rough,nv);
  vec3 rad=radCar(vP,R,rough,chr,chr?.8:.18)*(gar?.85:1.7); float tame=SAT(var*30.)*(gar?.3:3.); rad/=1.+lum(rad)*tame; rad+=(chr?.5:1.)*fillC*(.55+1.9*pow(SAT(dot(R,normalize(V+vec3(0.,.8,0.)))),3.))*studio(R.y,rough)*.85;
  vec3 spec=(F0*ab.x+ab.y*(1.-uPA.z))*rad*so + F0*(keyC*sh*dim)*(uBoxMin.w>.5?.4*ggx(Nf,V,uKeyDir,rough):min(ggx(Nf,V,uKeyDir,rough),1.6)*mix(.3,1.,smoothstep(-.15,.5,N.y))) + F0*metal*lamp*.22*ao;
  // discrete sparkles
  float sp=step(.80,fl.b)*pow(SAT(dot(R,normalize(uKeyDir+V*.15))),14.)*9.;
  // single flakes: each one flashes at its own angle and goes out with the next step of the eye
  if(uSurf.x>.8){ float tw=fract(fl.b*17.+dot(V.xz+V.yy,tilt)*5.), gl=smoothstep(.86,.99,tw)*4.5; float fn=smoothstep(.15,.55,fk)*metal; gl*=fn; spec*=1.+gl-.3*fn; dif*=1.+gl*.4; }
  spec+=F0*uPA.x*sp*fk*(uKeyCol*sh*.7+lamp*.15);
  vec3 c=dif+spec;
  // clear coat
  if(uPA.z>0.){
    vec3 Rc=reflect(-V,Nc);
    float F0c=gar?.055:.095, F=(F0c+(1.-F0c)*pw5(1.-nvc)*gz)*uPA.z*(1.-.85*dust);
    vec3 cr=radCar(vP,Rc,crough,true,1.)*(gar?1.:3.2); cr/=1.+lum(cr)*tame; cr+=fillC*.25*studio(Rc.y,crough); cr*=(1.+wetB*.5)*(1.+wind*.9); cr+=uRoadL*uDay.x*beadS*10.;
    if(gar) c*=mix(1.,.84+.50*SAT(lum(cr)*1.5),palec);      // on white the dark half of the reflection is what one sees
    cr*=mix(gar?.42:.60,1.15,smoothstep(.0,gar?1.4:.8,lum(cr)));   // dark core, clear lights: a weak reflection must not lie over the colour like a veil
    float so2=SAT(pow(nv+ao,.35)-1.+ao)*dim;
    so2*=smoothstep(.06,.42,ao); c+=vec3(.9,.95,1.)*(gar?.12:.012)*SAT(var*22.-.05)*smoothstep(.35,.75,ao);      // shut line: black gap, thin light on its rolled edge
    c=c*(1.-F)+cr*F*so2+uKeyCol*sh*ggx(Nc,V,uKeyDir,max(crough,.09))*F*(uBoxMin.w>.5?0.:.8);   // in the garage the strips are the highlight
  }
  vec3 sky=textureLod(uEnv,vec3(0.,1.,0.),uEnvP.x-1.).rgb*uEnvP.y;
  // street lamps on the base layer; their mirror image in the coat comes from lampRows()
  if(!gar){ float gb=max(rough,.3); vec3 g2=vec3(0.),g3=vec3(0.),Lm=vec3(0.);
    for(int i=0;i<8;i++){ vec3 l=uLs[i].xyz-vP; float d2=dot(l,l), w=uLs[i].w/d2, d=SAT(dot(N,l)*inversesqrt(d2)); vec3 e=uLc[i]*w; g3+=e*d; w*=d*d+.02; g2+=e*(d*d+.02); Lm+=l*w/sqrt(d2); }
    g2*=ggx(N,V,normalize(Lm+vec3(0.,1e-4,0.)),gb);
    g2=wb(g2); g3=wb(g3); float up=smoothstep(-.15,.5,N.y); g2*=.55*mix(.12,1.,up)/(1.+lum(g2)*(1.6+tame*3.));
    c+=col*g3*(1.-(chr?.9:.5)*metal)*ao*.030;                                                // all lamps of the street, not only the nearest
    c+=g2*F0*.5*(.3+.7*ao);
    c+=wash*(.04+.4*pow(1.-nv,3.)*gz)*uPA.z*(1.-dust)*ao;   // shop signs also lie as a soft sheen on the lacquer, whatever the angle
    { float rq=smoothstep(.40,.95,1.-nv)*(.16+.22*SAT(var*12.)); c+=(uRoadL*uRoadL*uDay.x*SAT(N.x*sign(vO.x)+.1)*.8+(sky*1.5+vec3(.010,.045,.085))*SAT(N.y*1.2))*rq*mix(gz,1.,.6)*.30*ao*(.12+.88*uPA.z); }   // thin edge of light: the lamps of the street on the flanks, the sky on top
  }
  if(gar){ float rq=smoothstep(.42,.97,1.-nv)*(.06+1.1*SAT(var*40.)); c+=vec3(.55,.75,1.)*(SAT(N.y*.9+.1)+.6*SAT(N.z))*rq*mix(gz,1.,.6)*.16*ao*(.12+.88*uPA.z); }
  // cool rim from the sky
  c+=pow(1.-nv,3.5)*gz*SAT(N.y*.6+.5)*sky*(gar?.05:.8)*ao;
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const OPAQUE_FS = /* glsl */`
${FS}
varying vec3 vO, vON; varying vec4 vA, vB; varying vec2 vUvP; varying float vAO; flat varying int vId;
uniform sampler2D uPlate; uniform float uRimFade;
${SURFACE_FN}${RUST_FN}
uniform sampler2D uTyreTx;
void main(){
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V=viewDir(vP); vec3 N0=N;
  vec3 col=vA.rgb; float rough=aaR(N0,vA.a), metal=vB.a; vec3 em=vB.rgb; float coat=0.;
  #ifdef WHEEL
    float r=length(vO.yz);
    if(uRimFade>.985 && uWhite.x==0. && (vId==${ID.Rim}||vId==${ID.RimDark}||vId==${ID.RimChrome}) && r<.9*uRimR && vO.x>-.02) discard;
    float hB=0.; bool gar=uBoxMin.w>.5;
    if(vId==${ID.Tire}){
      float q=r/uTireR, a=atan(vO.z,vO.y), px=fwidth(r)/uTireR;
      if(q>.965){ float g=smoothstep(.006,.004,abs(abs(vO.x)-uTireW*.17))+smoothstep(.006,.004,abs(vO.x)-.001), b=a*22.+abs(vO.x)*26.; g=max(g,smoothstep(.42,.47,abs(fract(b)-.5))*step(uTireW*.2,abs(vO.x))); col*=1.-.75*SAT(g)*(1.-uRimFade); }
      else { // side wall: fine ribs round the bead, raised lettering, a scuffed shoulder
        float fd=1.-smoothstep(.004,.012,px), rib=(.5+.5*cos(q*520.))*smoothstep(.76,.775,q)*smoothstep(.815,.80,q)+smoothstep(.006,.0,abs(q-.925))+smoothstep(.006,.0,abs(q-.825));
        float u=a/6.28318*3.; vec2 tuv=vec2(vO.x>0.?-u:u,(q-.84)/.07); float tx=tuv.y>0.&&tuv.y<1.?textureLod(uTyreTx,tuv,clamp(log2(px*900.),0.,5.)).r*(1.-uRimFade)*step(uWhite.y,0.)*step(-.5,uWhite.x):0.;
        float hR=(rib*.0006+tx*.0013)*fd*(1.-uRimFade); col*=1.5; col=mix(col,vec3(.20,.20,.20),tx*.8); { float sb=step(.5,fract(a*11.))*smoothstep(.930,.934,q)*smoothstep(.962,.958,q); hB=hR+sb*.0016*fd*(1.-uRimFade); col*=1.+.35*sb*(1.-uRimFade); } rough-=.16*tx; col*=.82+.36*smoothstep(.86,.96,q); }
      float wht=0.; if(uWhite.y>0.&&vO.x>0.){ float w=max(px,.003); wht=smoothstep(uWhite.x-w,uWhite.x+w,q)*(1.-smoothstep(uWhite.y-w,uWhite.y+w,q)); col=mix(col,vec3(.62,.61,.57),wht); hB*=1.-wht; }   // whitewalls of the classics
        col=mix(col,vec3(.075,.068,.06),(.35+.5*texture2D(uGrain,vO.yz*2.).b)*(uWet>.9?.15:gar?.35:.6)*smoothstep(.70,1.,q)*(1.-.8*wht));
      if(uWet>.9&&!gar){ rough*=.45; col*=mix(.7,.92,wht); }
    }
    if(vId==${ID.Rim}||vId==${ID.RimDark}||vId==${ID.RimChrome}){
      col*=mix(.30,1.,smoothstep(-.06,.05,vO.x))*(vId==${ID.RimChrome}?1.:.92+.08*sin(r*1900.)*step(.1,metal));      // depth of the barrel, turning marks
        float bd=(.30+.75*texture2D(uGrain,vO.yz*3.1).b)*mix(.85,.25,smoothstep(.25,.95,r/uRimR))*(gar?.30:.55)*(uWhite.x==0.?1.:.25); col=mix(col,vec3(.050,.036,.027),bd); metal*=1.-.8*bd; rough=mix(rough,.62,bd);   // brake dust sits round the hub
    }
    if(vId==${ID.Disc}){ float a=atan(vO.z,vO.y); col*=.75+.25*sin(r*900.); float ho=length(vec2(fract(a*3.82)-.5,(r/uTireR-.42)*9.+(fract(a*1.91)-.5)*2.)); col*=smoothstep(.10,.16,ho); }
  #else
    if(vId==${ID.Carbon}){ vec3 aN=abs(vON); vec2 q=(aN.y>aN.x&&aN.y>aN.z?vO.xz:(aN.x>aN.z?vO.zy:vO.xy))*160.; vec2 f=fract(q)-.5; float tw=mod(floor(q.x)+floor(q.y),4.); float w=step(tw,1.5);
      float fade=exp(-length(cameraPosition-vP)*.22), fw=max(length(dFdx(q)),length(dFdy(q))); fade*=smoothstep(1.8,.9,fw);   // the twill fades out before it aliases
      // the weave lies under a smooth coat: it must not break up the reflection. Each thread shines across its own direction
      float an=1.-abs(dot(w>.5?vec3(1.,0.,0.):vec3(0.,0.,1.),normalize(V+vec3(0.,.8,0.)))); col=mix(vec3(.017),vec3((w>.5?.040:.006)*(.35+.9*an)),fade); coat=1.; }
    if(vId==${ID.Plate}){ col=texture2D(uPlate,vUvP).rgb*.75; em=col*.10*step(.5,1.); }
    if(vId==${ID.Grille}){ vec2 q=vO.xy*vec2(70.,80.); q.x+=.5*mod(floor(q.y),2.); vec2 f=abs(fract(q)-.5); float m=smoothstep(.30,.36,max(f.x,f.y)); col=mix(vec3(.001),col,mix(.5,m,exp(-length(cameraPosition-vP)*.12))); }
    if(vId==${ID.Gloss}||vId==${ID.GlassDark}||vId==${ID.Helmet}) coat=1.;
    bool gar=uBoxMin.w>.5; float px=length(fwidth(vO.xy));
    if(vId==${ID.Chrome}) { rough=aaR(N0,.035); col=vec3(.86,.88,.90); }
      if(vId==${ID.Trim}||vId==${ID.Underbody}){ vec3 aT=abs(vON); vec2 tq=aT.y>aT.x&&aT.y>aT.z?vO.xz:aT.x>aT.z?vO.zy:vO.xy; float gr=texture2D(uGrain,tq*9.).b; col*=.62+.55*gr; rough=aaR(N0,mix(.40,.72,gr)); }   // grained plastic: matt, with a sheen along the edge
      if(vId==${ID.HeadlightEmit}||vId==${ID.TailEmit}||vId==${ID.SignalEmit}){
        // depth without geometry: the light sits behind the lens, its cells slide against the edge when the eye moves
        vec2 e=abs(vUvP*2.-1.), pr=V.xy/max(abs(V.z),.35); float rim=1.-pow(SAT(max(e.x,e.y)),5.); vec2 c0=vUvP*2.-1.+pr*.28; bool hd=vId==${ID.HeadlightEmit};
        vec2 q=(vO.xy-pr*(hd?.030:.016))/(hd?vec2(.017):vec2(.021,.013)), f=fract(q)-.5; float cell=mix(.45,exp(-dot(f,f)*(hd?11.:7.))*1.25,uSurf.x*(1.-smoothstep(.003,.009,px)));
        if(hd){ float core=exp(-dot(c0,c0)*5.5); em*=rim*(.12+.50*cell*(1.-.5*dot(c0,c0))+2.4*core)*mix(.5,1.,SAT(dot(N,V))); }
        else { em*=(.16+.95*cell)*(.35+.65*rim); if(vId==${ID.TailEmit}) em.gb*=.35; coat=1.; }
      }
  #endif
  #ifdef WHEEL
    N=bumpN(N,hB);
  #endif
  #ifdef RUST
  { vec2 ru=rustUV(vO); vec4 g=texture2D(uGrain,ru*1.7+.2), h=texture2D(uGrain,ru*9.); float n=rn(g.b*.6+h.b*.4), old=smoothstep(0.,.55,uRust);
    #ifdef WHEEL
      float rq=r/uTireR;
      if(vId==${ID.Tire}){ float mud=old*SAT(.30+.75*n); col=mix(col,DUST*(.45+.35*h.b),mud*(1.-.45*smoothstep(.95,.97,rq))); col*=1.-.5*old*smoothstep(.57,.61,rn(h.a*.5+g.a*.5)); rough=mix(rough,.95,old); }
      else if(vId==${ID.Disc}){ float k=smoothstep(.1,.7,uRust); col=mix(col,rustCol(.35+.6*n,h.b),k); metal*=1.-.9*k; rough=mix(rough,.85,k); }
      else { float t=mix(1.05,.50,smoothstep(.1,1.,uRust)), rs=smoothstep(t,t+.06,n+.30*smoothstep(.50,.68,rq)*old), mu=old*(.28+.5*h.b); col=mix(mix(col*(1.-.45*old),DUST*.55,mu),rustCol(n,h.b),rs); metal*=(1.-rs)*(1.-mu); rough=mix(rough,.72,max(rs,old*.8)); }
    #else
      if(vId==${ID.Chrome}){ float t=mix(1.05,.48,smoothstep(.1,1.,uRust)), rs=smoothstep(t,t+.07,n); col=mix(col*(1.-.52*old),rustCol(.3+.6*n,h.b),rs); metal*=1.-rs; rough=mix(mix(rough,.34+.3*h.a,old),.9,rs); }
      if(vId==${ID.Trim}) col=mix(col,vec3(.085,.084,.08),old*(.35+.4*n));
      if(vId==${ID.Underbody}) col=mix(col,rustCol(.4*n,h.b),old*.7);
      if(vId==${ID.InteriorAccent}) col=mix(col,vec3(lum(col))*1.2,old*.45);
      if(vId==${ID.HeadlightEmit}){ col*=1.-.55*old; rough=mix(rough,.5,old); if(uRust>.5&&vO.x>0.) em=vec3(0.); }   // at most one lamp still burns
      float d=old*SAT(.14+.55*SAT(N.y)+.25*(1.-smoothstep(.12,.5,vO.y)))*(.4+1.2*g.b); if(vId==${ID.Plate}) d*=.8; if(vId==${ID.Helmet}) d=0.;
      col=mix(col,DUST*(.8+.4*h.b),SAT(d)); metal*=1.-SAT(d); rough=mix(rough,.9,SAT(d)); if(old>.4&&vId!=${ID.Helmet}) { coat=0.; rough=max(rough,.42); }
    #endif
  }
  #endif
  float nv=SAT(dot(N,V))+1e-3;
  float sh=shadowAt(vP+N*.02,1.);
  vec3 lamp=gar?lampIrr(vP,N)*.22:uRoadL*uDay.x*.28*(.62-.38*N.y)*smoothstep(.0,.7,vP.y+.15);
  vec3 E=envDiffuse(N)*vAO+(lamp*vAO+uKeyCol*SAT(dot(N,uKeyDir))*sh+headlights(vP,N)*.4)*.3183+carGlow(vP,N)*.25*vAO;
  E+=(gar?vec3(.064):vec3(.036,.044,.060))*vAO*(.4+.6*SAT(dot(N,V)));
  #ifndef WHEEL
    // light that falls through the windows: the baked occlusion only knows the closed shell
    if(vId==4||vId==5) E+=(uBoxMin.w>.5?vec3(.62,.66,.72):roadE(vP.xz)*.03+.02)*(.25+.75*vAO)*(.35+.65*SAT(.45+.45*N.y-.35*N.z));
  #endif
  vec3 F0=mix(vec3(.04),col,metal);
  vec2 ab=envBRDF(rough,nv);
  float so=SAT(pow(nv+vAO,exp2(-10.*rough-1.))-1.+vAO);
  vec3 rad=radCar(vP,reflect(-V,N),coat>.5?aaR(N0,.05):rough,rough<.3||coat>.5,1.)*so*(gar?1.:metal>.5?1.5:1.25)*(metal>.5?smoothstep(-.1,.75,vAO):1.);
  float var=nVar(N0); rad/=1.+lum(rad)*SAT(var*30.)*(gar?.3:2.);   // an edge thinner than a pixel must not sparkle
  vec3 c=col*(1.-metal)*E+(coat>.5?vec3(.045+.9*pw5(1.-nv)):F0*ab.x+ab.y)*rad+mix(F0,vec3(.05),coat)*uKeyCol*sh*ggx(N,V,uKeyDir,coat>.5?max(.12,rough*.4):max(rough,.12))
    /(1.+var*80.);
  c+=em*(.55+.45*nv);
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const GLASS_FS = /* glsl */`
${FS}
varying vec3 vO, vON; varying vec4 vA, vB; varying vec2 vUvP; varying float vAO; flat varying int vId;
${SURFACE_FN}${RUST_FN}
void main(){
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V=viewDir(vP); float nv=clamp(abs(dot(N,V)),.05,1.);
  float F=.045+.955*pw5(1.-nv);
  bool gar=uBoxMin.w>.5; float drop=0., dropS=0.; vec3 Ng=N;
  if(uWet>.9&&!gar&&uSurf.x>.5){ vec3 aT=abs(vON); bool sd=aT.y<.5; vec2 gp=aT.x>aT.z&&sd?vO.zy:vO.xz; vec2 fw=fwidth(gp); vec4 b=beads(gp,sd?length(fw):min(fw.x,fw.y)*1.4,sd); drop=b.z; dropS=b.w; Ng=normalize(N+(aT.x>aT.z&&sd?vec3(0.,b.y,b.x):vec3(b.x,0.,b.y))*.6); }
  vec3 rad=radCar(vP,reflect(-V,Ng),aaR(N,.02),true,.22)*(.35+.65*vAO)*(gar?1.:1.5)*(1.+drop);
  // the strips of the garage are far brighter than any cabin: compressed, on the side panes so far that only a sheen is left. Dim reflections and the Fresnel edge keep their strength
  if(uBoxMin.w>.5) rad/=1.+lum(rad)*(vId==${ID.Glass}?mix(.14,1.8,smoothstep(.45,.8,abs(N.x))):.14);
  float a=vA.a; vec3 c=vA.rgb*(envDiffuse(N)+(gar?lampIrr(vP,N):uRoadL*.3)*.3183);
  if(vId==${ID.Glass}){ c+=vec3(.0015,.0030,.0026); a=mix(a,1.,.5*pw5(1.-nv)+.05*(1.-smoothstep(.78,1.,vO.y))); }   // green body of the pane, seen along its edge
  if(vId==${ID.TailGlass}){
    // coloured polycarbonate: light scatters inside the lens and leaves on all sides (subsurface translucency)
    #ifndef OFF_SSS
    vec3 back=envDiffuse(-V)+lampIrr(vP-N*.1,-V)*.3183;
    float wrap=SAT((dot(N,uKeyDir)+.6)/1.6);
    c+=vA.rgb*(back*.7+uKeyCol*wrap*.25);
    #endif
    c+=vB.rgb*(.18+.82*pow(nv,1.5))*(.8+.2*sin(vO.y*420.)*exp(-length(cameraPosition-vP)*.3));
  } else c+=vB.rgb*(.3+.7*nv);
  a=mix(a,1.,F);
  rad+=uRoadL*uDay.x*dropS*11.; F=max(F,drop*.10);
  vec3 o=c*a+rad*F+uKeyCol*shadowAt(vP,1.)*ggx(N,V,uKeyDir,.08)*F;
  #ifdef RUST
  { vec2 ru=rustUV(vO); vec4 g=texture2D(uGrain,ru*1.1+.4), h=texture2D(uGrain,vec2(ru.x*6.,ru.y*1.3)), i=texture2D(uGrain,ru*17.); float old=smoothstep(.1,1.,uRust);   // film of dust, rain has drawn streaks through it
    float D=vId==${ID.Glass}?.22+.34*rn(g.b)-.22*smoothstep(.52,.66,h.b)+.22*(1.-smoothstep(.78,1.02,vO.y)):.34+.3*rn(g.b); D=SAT(D*(.8+.4*i.b)+.14*SAT(N.y))*old*.92;
    vec3 dc=vId==${ID.Glass}?DUST:vId==${ID.TailGlass}?vec3(.16,.07,.05):vec3(.30,.25,.13);
    o=mix(o*(1.-.35*old),dc*(envDiffuse(N)+(lampIrr(vP,N)*(uBoxMin.w>.5?.22:1.)+uKeyCol*SAT(dot(N,uKeyDir))*shadowAt(vP+N*.02,1.))*.3183),D); a=mix(a,1.,D); }
  #endif
  // premultiplied: fog only on the glass share
  vec3 f=applyFog(vec3(0.),vP);
  gl_FragColor=vec4(o+f*a*.5,a);
}`;

export interface CarMaterials {
  paint: THREE.ShaderMaterial; opaque: THREE.ShaderMaterial; wheel: THREE.ShaderMaterial; glass: THREE.ShaderMaterial;
  palA: THREE.Vector4[]; palB: THREE.Vector4[]; rimFade: THREE.IUniform<number>;
  /** barn find: amount, and wheel z front, z rear, radius of the arches, height of the axles */
  rust: THREE.IUniform<number>; arch: THREE.Vector4;
}
export interface CarTextures { flake: THREE.Texture; noise: THREE.Texture }

const col = new THREE.Color();
function setA(v: THREE.Vector4, hex: string | number, rough: number) { col.set(hex as string); v.set(col.r, col.g, col.b, rough); }

export function createCarMaterials(t: CarTextures): CarMaterials {
  const palA = Array.from({ length: N_PAL }, () => new THREE.Vector4(0.02, 0.02, 0.02, 0.6)), palB = Array.from({ length: N_PAL }, () => new THREE.Vector4(0, 0, 0, 0));
  const P = (id: number, hex: string, rough: number, metal: number) => { setA(palA[id], hex, rough); palB[id].w = metal; };
  P(ID.Trim, '#26282c', 0.52, 0); P(ID.Gloss, '#050506', 0.1, 0); P(ID.Chrome, '#e6e8ea', 0.07, 1); P(ID.Carbon, '#202022', 0.3, 0);
  P(ID.Interior, '#1b1c1f', 0.75, 0); P(ID.InteriorAccent, '#7a1218', 0.6, 0); P(ID.Underbody, '#0b0b0c', 0.85, 0); P(ID.Grille, '#121315', 0.45, 0.3);
  P(ID.HeadlightEmit, '#d8dde2', 0.12, 0.8); P(ID.TailEmit, '#5a0a0a', 0.3, 0); P(ID.SignalEmit, '#6b3208', 0.3, 0);
  P(ID.RimDark, '#101113', 0.38, 0.7); P(ID.Tire, '#141415', 0.82, 0); P(ID.Disc, '#8d8f92', 0.32, 0.95); P(ID.GlassDark, '#030304', 0.05, 0);
  P(ID.Plate, '#ffffff', 0.45, 0); P(ID.Helmet, '#c9ccd2', 0.15, 0); P(ID.NeonTube, '#ffffff', 0.4, 0); P(ID.RimChrome, '#e0e3e6', 0.08, 1);
  P(ID.Glass, '#05070a', 0.4, 0); P(ID.HeadlightGlass, '#0b0d11', 0.30, 0); P(ID.TailGlass, '#3c0304', 0.50, 0);
  const pal = { uPalA: { value: palA }, uPalB: { value: palB }, uPlate: { value: WHITE as THREE.Texture }, uRimFade: { value: 0 } }, rust = { uRust: { value: 0 }, uRW: { value: new THREE.Vector4(-1.3, 1.3, 0.37, 0.33) } };
  Object.assign(pal, rust);
  const wheelU = { uTyreTx: { value: tyreTexture() }, uRimR: { value: 0.24 }, uTireR: { value: 0.33 }, uTireW: { value: 0.23 }, uWhite: { value: new THREE.Vector2(0, 0) } };
  const paint = mat({
    name: 'carPaint', vs: VSC, fs: PAINT_FS, u: {
      uPaint: { value: new THREE.Vector3() }, uPaint2: { value: new THREE.Vector3() }, uV1: { value: new THREE.Vector3() }, uV2: { value: new THREE.Vector3() },
      uPA: { value: new THREE.Vector4(0.7, 0.35, 1, 0.03) }, uPB: { value: new THREE.Vector4() }, uBox2: { value: new THREE.Vector4(2.3, 2.3, 0.95, 1.35) }, uVinFlip: { value: 0 },
      uFlake: { value: t.flake }, uNoise: { value: t.noise }, uVinyl: { value: BLACK }, ...rust,
    },
  });
  const wfs = OPAQUE_FS.replace('uniform float uRimFade;', 'uniform float uRimFade, uRimR, uTireR, uTireW; uniform vec2 uWhite;');
  const opaque = mat({ name: 'carOpaque', vs: VSC, fs: OPAQUE_FS, u: pal, defines: { PAL: 1 }, side: THREE.DoubleSide });
  const wheel = mat({ name: 'carWheel', vs: VSC, fs: wfs, u: { ...pal, ...wheelU }, defines: { PAL: 1, WHEEL: 1 }, side: THREE.DoubleSide });
  const glass = mat({ name: 'carGlass', vs: VSC, fs: GLASS_FS, u: pal, defines: { PAL: 1 }, blend: 'premul', side: THREE.FrontSide });
  return { paint, opaque, wheel, glass, palA, palB, rimFade: pal.uRimFade, rust: rust.uRust, arch: rust.uRW.value };
}

/** flake amount, base roughness, coat, coat roughness | candy, pearl, chrome */
const FINISH: Record<CarVisual['paint']['finish'], [number, number, number, number, number, number, number]> = {
  gloss: [0.0, 0.5, 1, 0.02, 0, 0, 0], metallic: [0.72, 0.36, 1, 0.025, 0, 0, 0], pearl: [0.62, 0.33, 1, 0.025, 0, 1, 0],
  candy: [0.9, 0.27, 1, 0.015, 0.75, 0, 0], matte: [0.3, 0.52, 0, 0.5, 0, 0, 0], chrome: [1, 0.045, 0, 0.03, 0, 0, 1],
};
const tmp = new THREE.Vector3();
/** the car on show in the garage: the air round a barn find is full of dust */
export const BARN = { dust: 0 };
export function applyVisual(m: CarMaterials, v: CarVisual) {
  const r = v.rust ?? 0; m.rust.value = r;
  for (const x of [m.paint, m.opaque, m.wheel, m.glass]) if (r > 0 !== 'RUST' in x.defines) { if (r > 0) x.defines.RUST = 1; else delete x.defines.RUST; x.needsUpdate = true; }
  const u = m.paint.uniforms, f = FINISH[v.paint.finish] ?? FINISH.gloss;
  const set = (t: THREE.Vector3, hex: string) => { col.set(hex); t.set(col.r, col.g, col.b); };
  set(u.uPaint.value, v.paint.color); set(u.uPaint2.value, v.paint.secondary); set(u.uV1.value, v.vinyl.color); set(u.uV2.value, v.vinyl.color2);
  // white metallic is mica over white pigment, not a silver mirror: the lighter and greyer the paint, the less the flakes may replace it
  const p = u.uPaint.value as THREE.Vector3, pale = f[6] ? 0 : THREE.MathUtils.smoothstep(Math.min(p.x, p.y, p.z), 0.6, 0.82);
  if (f[6]) for (const c of [u.uPaint.value, u.uPaint2.value] as THREE.Vector3[]) c.multiplyScalar(0.8).addScalar(0.14);
  u.uPA.value.set(f[0] * (1 - 0.72 * pale), f[1], f[2], f[3]); u.uPB.value.set(f[4], f[5], f[6], v.vinyl.id === 'none' ? 0 : 1); u.uVinFlip.value = v.vinyl.id === 'kanji' ? 1 : 0;
  const rc = col.set(v.rim.color), dark = Math.max(rc.r, rc.g, rc.b) < 0.05;
  m.palA[ID.Rim].set(rc.r, rc.g, rc.b, dark ? 0.24 : 0.2); m.palB[ID.Rim].w = dark ? 0.3 : 0.85;
  m.palA[ID.RimDark].set(rc.r * 0.25 + 0.01, rc.g * 0.25 + 0.01, rc.b * 0.25 + 0.01, 0.38);
  set(tmp, v.caliper); m.palA[ID.Caliper].set(tmp.x, tmp.y, tmp.z, 0.28);
  m.palA[ID.Glass].w = 0.08 + 0.89 * Math.pow(v.tint, 1.5);   // eye response: stock 0.2 lets 84 % through, 1 stays almost black
  setA(m.palA[ID.NeonTube], v.neon ? '#ffffff' : '#0b0b0c', 0.6);   // without neon the tube disappears into the underbody
  const tubes = m.palB[ID.NeonTube]; if (v.neon) { set(tmp, v.neon); tubes.set(tmp.x * 9, tmp.y * 9, tmp.z * 9, 0); } else tubes.set(0, 0, 0, 0);
}
