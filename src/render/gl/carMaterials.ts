/** Car paint, opaque über-material (palette per vertex id) and glass. */
import * as THREE from 'three';
import { FS, VS, mat, BLACK, WHITE } from './shared';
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

const PAINT_FS = /* glsl */`
// show cars are photographed with extra fill: the lacquer mirrors the street a little brighter than it is
#define CARENV (uBoxMin.w>.5?1.0:2.1)
${FS}
varying vec3 vO, vON; varying float vAO; flat varying int vId;
uniform vec3 uPaint, uPaint2, uV1, uV2; uniform vec4 uPA, uPB, uBox2; uniform float uVinFlip;
uniform sampler2D uFlake, uNoise, uVinyl;
${RUST_FN}/** what a photographer puts round a car: dark floor, bright band above the horizon, darker ceiling. The edge follows the roughness. */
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
  vec3 fl=texture2D(uFlake,fuv*17.).rgb;
  vec2 tilt=(fl.rg*2.-1.);
  vec3 T = aN.y>aN.x&&aN.y>aN.z ? vec3(tilt.x,0.,tilt.y) : (aN.x>aN.z ? vec3(0.,tilt.y,tilt.x) : vec3(tilt.x,tilt.y,0.));
  float fc=length(fwidth(fuv))*1088.; float fk=uPA.x*exp(-dist*.05)/(1.+fc*fc*.35);   // flakes smaller than a pixel melt into the base roughness
  vec3 Nf=normalize(N+T*.46*fk);
  // orange peel of the clear coat (long wave)
  vec2 op=texture2D(uNoise,fuv*2.3).rg*2.-1.; vec2 op2=texture2D(uNoise,fuv*.45).rg*2.-1.; op/=1.+fc*fc*.04;
  vec3 Nc=normalize(N+(aN.x>aN.z&&aN.x>aN.y?vec3(0.,op.y,op.x):vec3(op.x,op.y*.5,op.y))*.007*uPA.z+vec3(op2.x,op2.y,op2.y)*.003*uPA.z);
  #ifdef OFF_NORMAL
    Nc=N; Nf=N;
  #endif
  // bevels of shut lines and wheel arches are thinner than a pixel: their interpolated normal may point away from the eye, SAT() made that full
  // Fresnel = a white dot. The angle is mirrored back, never exactly grazing, and the grazing gain fades with the curvature inside the pixel
  float nd=dot(N,V), var=nVar(N), nv=max(abs(nd),.05), nvc=max(abs(dot(Nc,V)),.05), gz=1./(1.+var*60.), dim=.3+.7/(1.+var*40.);   // dim: such a pixel also sees floor and gap, not only the lamp
  float nvr=sqrt(1.-(1.-nv*nv)*.44);                       // view angle inside the coat
  float metal=uPA.x, rough=aaV(var,uPA.y), crough=aaV(var,uPA.w);
  if(uPB.z<.5) col*=mix(.72,1.05,pow(nv,.8));
  if(uPB.x>0.){ col=pow(max(col,vec3(.002)),vec3(1.+uPB.x*(1.6/nvr-1.25))); }        // candy: absorption over silver
  if(uPB.y>0.){ float e=pow(1.-nv,1.6); col=mix(col,hue(col,1.15)*1.25+vec3(.02,.03,.06),e*uPB.y); }   // pearl shift
  float sh=shadowAt(vP+N*.02,1.);
  float ndl=SAT(dot(N,uKeyDir));
  vec3 lamp=lampIrr(vP,N)*(uBoxMin.w>.5?.22:1.);
  vec3 E=envDiffuse(N)*ao + (lamp*ao+uKeyCol*ndl*sh+headlights(vP,N)*.4)*.3183 + carGlow(vP,N)*.25*ao;
  vec3 dif=col*(1.-metal)*E;
  // base layer: aluminium flakes in colour
  // soft fill from the camera side, tinted by the lamps the car passes → the shape stays readable at night
  vec3 fillC=(uBoxMin.w>.5?vec3(.15):vec3(.055,.068,.095)+lampE((vP+V*2.5).xz)*.050)*uFill;
  E+=fillC*(.25+.75*SAT(dot(N,normalize(V+vec3(0.,.9,0.)))))*mix(.25,.7,SAT(N.y*.6+.5)); dif=col*(1.-metal)*E*(uBoxMin.w>.5?.85:.9);
  vec3 R=reflect(-V,Nf);
  float so=SAT(pow(nv+ao,exp2(-8.*rough-1.))-1.+ao)*dim;
  vec3 F0=col*metal+.02*(1.-metal);
  vec2 ab=envBRDF(rough,nv);
  vec3 rad=radianceAt(vP,R,rough)*(uBoxMin.w>.5?.85:1.9)+fillC*(.55+1.9*pow(SAT(dot(R,normalize(V+vec3(0.,.8,0.)))),3.))*studio(R.y,rough)*.85;
  vec3 spec=(F0*ab.x+ab.y*(1.-uPA.z))*rad*so + F0*(uKeyCol*sh*dim)*(uBoxMin.w>.5?.4*ggx(Nf,V,uKeyDir,rough):min(ggx(Nf,V,uKeyDir,rough),1.6)*mix(.3,1.,smoothstep(-.15,.5,N.y))) + F0*metal*lamp*.22*ao;
  // discrete sparkles
  float sp=step(.80,fl.b)*pow(SAT(dot(R,normalize(uKeyDir+V*.15))),14.)*9.;
  spec+=F0*uPA.x*sp*fk*(uKeyCol*sh*.7+lamp*.15);
  vec3 c=dif+spec;
  // clear coat
  if(uPA.z>0.){
    vec3 Rc=reflect(-V,Nc);
    float F=(.045+.955*pw5(1.-nvc)*gz)*uPA.z;
    vec3 cr=radianceAt(vP,Rc,crough)*CARENV+fillC*.25*studio(Rc.y,crough);
    float so2=SAT(pow(nv+ao,.35)-1.+ao)*dim;
    c=c*(1.-F)+cr*F*so2+uKeyCol*sh*ggx(Nc,V,uKeyDir,max(crough,.09))*F*(uBoxMin.w>.5?0.:.8);   // in the garage the strips are the highlight
  }
  // street lamps gliding over roof and flanks
  if(uBoxMin.w<.5){ float gr=max(crough,.13), gb=max(rough,.3); vec3 g1=vec3(0.),g2=vec3(0.),g3=vec3(0.);
    for(int i=0;i<8;i++){ if(uLs[i].w<=0.) continue; vec3 l=uLs[i].xyz-vP; float d2=dot(l,l); vec3 L=l*inversesqrt(d2), e=uLc[i]*(uLs[i].w/d2); g1+=e*min(ggx(Nc,V,L,gr),14.); g2+=e*ggx(N,V,L,gb); g3+=e*SAT(dot(N,L)); }
    float up=smoothstep(-.15,.5,N.y); g2*=.55*mix(.12,1.,up)/(1.+lum(g2)*1.6); g1*=mix(.45,1.,up)/(1.+lum(g1)*.10);   // the broad lamp highlight in the metallic base saturates early, else bumpers seem to glow by themselves
    float q=1.-nv; g3*=q*q*q*q*gz*smoothstep(.1,.5,N.y)*(1.-smoothstep(.72,.94,N.y)); c+=g3*.38/(1.+lum(g3)*3.)*ao;   // rim: the same lamps at a grazing angle draw the rounded edge of roof and shoulder, not the flat top
    c+=(g1*(.05+.95*pw5(1.-nvc)*gz)*uPA.z*.55+g2*F0*.55)*(.3+.7*ao); }
  // cool rim from the sky
  c+=pow(1.-nv,3.5)*gz*SAT(N.y*.6+.5)*textureLod(uEnv,vec3(0.,1.,0.),uEnvP.x-1.).rgb*uEnvP.y*(uBoxMin.w>.5?.05:.8)*ao;
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const OPAQUE_FS = /* glsl */`
${FS}
varying vec3 vO, vON; varying vec4 vA, vB; varying vec2 vUvP; varying float vAO; flat varying int vId;
uniform sampler2D uPlate; uniform float uRimFade;
${RUST_FN}
void main(){
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V=viewDir(vP); vec3 N0=N;
  vec3 col=vA.rgb; float rough=aaR(N0,vA.a), metal=vB.a; vec3 em=vB.rgb; float coat=0.;
  #ifdef WHEEL
    float r=length(vO.yz);
    if(uRimFade>.985 && (vId==${ID.Rim}||vId==${ID.RimDark}||vId==${ID.RimChrome}) && r<.9*uRimR && vO.x>-.02) discard;
    if(vId==${ID.Tire}){
      float q=r/uTireR;
      if(q>.965){ float g=smoothstep(.006,.004,abs(abs(vO.x)-uTireW*.17))+smoothstep(.006,.004,abs(vO.x)-.001); float a=atan(vO.z,vO.y)*22.+abs(vO.x)*26.; g=max(g,smoothstep(.42,.47,abs(fract(a)-.5))*step(uTireW*.2,abs(vO.x))); col*=1.-.75*SAT(g)*(1.-uRimFade); }
      else { float a=atan(vO.z,vO.y); float ring=smoothstep(.004,.0,abs(q-.93))+smoothstep(.004,.0,abs(q-.80)); col+=.02*ring;
        float t=step(.835,q)*step(q,.895)*step(.0,sin(a*2.+.6))*step(.35,h21(floor(vec2(a*26.,q*70.))))*smoothstep(1.2,.5,fwidth(q)*70.); col+=vec3(.10)*t*(1.-uRimFade); }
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
  vec3 lamp=lampIrr(vP,N)*(uBoxMin.w>.5?.22:1.);
  vec3 E=envDiffuse(N)*vAO+(lamp*vAO+uKeyCol*SAT(dot(N,uKeyDir))*sh+headlights(vP,N)*.4)*.3183+carGlow(vP,N)*.25*vAO;
  E+=(uBoxMin.w>.5?vec3(.08):vec3(.045,.055,.075)+lampE((vP+V*2.5).xz)*.04)*vAO*(.4+.6*SAT(dot(N,V)));
  #ifndef WHEEL
    // light that falls through the windows: the baked occlusion only knows the closed shell
    if(vId==4||vId==5) E+=(uBoxMin.w>.5?vec3(.62,.66,.72):lampE(vP.xz)*.05+.02)*(.25+.75*vAO)*(.35+.65*SAT(.45+.45*N.y-.35*N.z));
  #endif
  vec3 F0=mix(vec3(.04),col,metal);
  vec2 ab=envBRDF(rough,nv);
  float so=SAT(pow(nv+vAO,exp2(-10.*rough-1.))-1.+vAO);
  vec3 rad=radianceAt(vP,reflect(-V,N),coat>.5?aaR(N0,.05):rough)*so;
  vec3 c=col*(1.-metal)*E+(coat>.5?vec3(.045+.9*pw5(1.-nv)):F0*ab.x+ab.y)*rad+mix(F0,vec3(.05),coat)*uKeyCol*sh*ggx(N,V,uKeyDir,coat>.5?max(.12,rough*.4):max(rough,.12));
  c+=em*(.55+.45*nv);
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;

const GLASS_FS = /* glsl */`
${FS}
varying vec3 vO, vON; varying vec4 vA, vB; varying vec2 vUvP; varying float vAO; flat varying int vId;
${RUST_FN}
void main(){
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N;
  vec3 V=viewDir(vP); float nv=max(abs(dot(N,V)),.05);
  float F=.045+.955*pw5(1.-nv);
  vec3 rad=radianceAt(vP,reflect(-V,N),aaR(N,.02))*(.35+.65*vAO); 
  // the strips of the garage are far brighter than any cabin: compressed, on the side panes so far that only a sheen is left. Dim reflections and the Fresnel edge keep their strength
  if(uBoxMin.w>.5) rad/=1.+lum(rad)*(vId==${ID.Glass}?mix(.14,1.8,smoothstep(.45,.8,abs(N.x))):.14);
  float a=vA.a; vec3 c=vA.rgb*(envDiffuse(N)+lampIrr(vP,N)*.3183);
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
  const wheelU = { uRimR: { value: 0.24 }, uTireR: { value: 0.33 }, uTireW: { value: 0.23 } };
  const paint = mat({
    name: 'carPaint', vs: VSC, fs: PAINT_FS, u: {
      uPaint: { value: new THREE.Vector3() }, uPaint2: { value: new THREE.Vector3() }, uV1: { value: new THREE.Vector3() }, uV2: { value: new THREE.Vector3() },
      uPA: { value: new THREE.Vector4(0.7, 0.35, 1, 0.03) }, uPB: { value: new THREE.Vector4() }, uBox2: { value: new THREE.Vector4(2.3, 2.3, 0.95, 1.35) }, uVinFlip: { value: 0 },
      uFlake: { value: t.flake }, uNoise: { value: t.noise }, uVinyl: { value: BLACK }, ...rust,
    },
  });
  const wfs = OPAQUE_FS.replace('uniform float uRimFade;', 'uniform float uRimFade, uRimR, uTireR, uTireW;');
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
