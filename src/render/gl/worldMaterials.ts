/** City materials: facades with procedural windows + interior mapping, textured PBR, emitters, signs, sky, foliage, people, light cones. */
import * as THREE from 'three';
import { BLACK, FLATN, FS, NOISE, VS, WHITE, mat } from './shared';
import { SKY_GLSL } from '../sky';

const val = (x: THREE.Texture | null | undefined, d: THREE.Texture = WHITE) => ({ value: x ?? d });

export type FacadeKind = 'plaster' | 'sandstone' | 'brick' | 'concrete' | 'glass' | 'industrial';
const KIND: Record<FacadeKind, number> = { plaster: 0, sandstone: 1, brick: 2, concrete: 3, glass: 4, industrial: 5 };

const FACADE_VS = /* glsl */`
${VS}
#ifndef USE_UV1_ATTR
attribute vec2 uv1;
#endif
#ifdef HAS_AO
attribute float _ao;
#endif
#ifdef HAS_LAMP
attribute float _lamp;
#endif
#ifdef HAS_COL
attribute vec4 color;
#endif
varying vec2 vU; flat varying vec2 vWH; flat varying vec4 vC; varying vec2 vBk;
void main(){ worldVert(); vU=uv; vWH=uv1;
  vC=vec4(1.,1.,1.,.5); vBk=vec2(1.,0.);
  #ifdef HAS_COL
    vC=color;
  #endif
  #ifdef HAS_AO
    vBk.x=_ao;
  #endif
  #ifdef HAS_LAMP
    vBk.y=_lamp;
  #endif
}`;
const FACADE_FS = /* glsl */`
${FS}
varying vec2 vU; flat varying vec2 vWH; flat varying vec4 vC; varying vec2 vBk;
uniform sampler2D uCol, uNor; uniform vec2 uTile; uniform vec4 uLit; uniform vec3 uWarm;  // lit share, brightness, shop brightness, cool share
#ifdef WFC
uniform sampler2D uMod; uniform int uRow;               // facade modules from tools/cities/wfc.py
#endif
float box(vec2 p, vec2 b, float px){ vec2 d=abs(p)-b; return SAT(.5-max(d.x,d.y)/px); }
vec3 roomLight(float r){ return r<uLit.w*.5 ? vec3(.62,.80,1.) : r<uLit.w ? vec3(.95,.97,1.) : r<.93 ? mix(vec3(1.,.62,.30),vec3(1.,.78,.50),fract(r*13.)) : r<.965 ? vec3(.35,.45,1.) : vec3(1.,.30,.55); }
/** parallax room behind the glass. q: position on the pane in the cell (m), c: cell size, d: ray (right, up, inwards) */
vec3 room(vec2 q, vec2 c, vec3 d, float dep, float s, bool shop){
  vec3 inv=1./max(abs(d),vec3(1e-3));
  float tx=(d.x>0.?c.x-q.x:q.x)*inv.x, ty=(d.y>0.?c.y-q.y:q.y)*inv.y, tz=dep*inv.z;
  float t=min(tx,min(ty,tz)); vec3 h=vec3(q,0.)+d*t;
  vec3 lc=roomLight(h11(s*91.7)); float fall=1./(1.+h.z*h.z*.10);
  vec3 w=mix(vec3(.55,.50,.44),vec3(.45,.5,.55),h11(s*7.3));
  vec3 o;
  if(t==tz){ // back wall with pictures, shelves, people
    float k=h21(floor(h.xy*vec2(1.7,2.2))+s*40.); o=w*(.55+.45*step(.35,k)); 
    if(shop){ vec2 g=fract(h.xy*vec2(3.1,2.4)); vec3 it=h31(floor(h.x*3.1)+floor(h.y*2.4)*17.+s*99.); o=mix(o,it*it*1.3,step(.16,g.x)*step(.22,g.y)*step(h.y,2.5)); }
    float px=c.x*(.25+.5*h11(s*3.1)); float man=smoothstep(.24,.18,length((h.xy-vec2(px,1.05))*vec2(1.,.38)))+smoothstep(.15,.11,length(h.xy-vec2(px,1.62))); o*=1.-.8*SAT(man)*step(.62,h11(s*17.));
  } else if(t==ty){ o = d.y>0. ? vec3(.8)+ (step(.3,fract(h.z*.6))*step(abs(h.x-c.x*.5),c.x*.22))*vec3(3.2) : vec3(.20,.16,.13); }
  else o=w*.62*(.8+.2*step(.5,fract(h.z*.8)));
  return o*lc*fall;
}
void main(){
  vec3 N=normalize(vN), V=viewDir(vP); vec3 T=normalize(cross(vec3(0.,1.,0.),N)+vec3(1e-5,0.,0.));
  float dist=length(cameraPosition-vP); vec2 fw=fwidth(vU); float px=max(max(fw.x,fw.y),1e-3);
  float seed=vC.a*97.+floor(vWH.x)*.37;
  vec2 uv=vU/uTile; vec3 tx=texture2D(uCol,uv).rgb; vec2 nt=texture2D(uNor,uv).rg*2.-1.;
  #ifdef OFF_NORMAL
    nt=vec2(0.);
  #endif
  vec3 wall=tx*vC.rgb; float rough=.8;
  // large scale dirt: streaks under the roof line and splash zone
  float dirt=fbm(vec2(vU.x*.35+seed,vU.y*.08))*.5+.5*fbm(vec2(vU.x*1.7,vU.y*.22+seed)); wall*=.62+.62*dirt; wall*=1.-.35*smoothstep(1.4,0.,vU.y);
  float rail=0.,over=0.; vec3 overC=vec3(0.); float L=vWH.x,H=vWH.y; vec3 c=vec3(0.); float win=0.; vec3 inside=vec3(0.); float rec=1.; vec3 Nw=N; float fr=0.;
  bool has = H>=5.5&&L>=2.;
  vec3 dr=vec3(dot(-V,T),-V.y,max(dot(V,N),.02));
  #if KIND==5
    if(has){ float b0=.75*H,b1=.88*H; float cw=2.4; float i=floor(vU.x/cw); vec2 q=vec2(vU.x-(i+.5)*cw,vU.y-(b0+b1)*.5); win=box(q,vec2(cw*.47,(b1-b0)*.5),px); float r=h21(vec2(i,seed)); inside=vec3(.75,.88,1.)*step(.35,r)*(.4+.6*h11(r*9.))*.8; }
  #else
  if(has){
    float m=max(1.,floor(L/2.8+.5)), cw=L/m; float n=max(1.,floor((H-4.2)/3.2+.5)), ch=(H-4.2)/n;
    float cx=floor(clamp(vU.x/cw,0.,m-.01)); float lx=vU.x-(cx+.5)*cw; 
    bool gf=vU.y<4.2;
    float fy=gf?-1.:floor((vU.y-4.2)/ch); float ly=gf?vU.y:vU.y-4.2-fy*ch;
    vec2 hb; float yc;
    #if KIND==4
      hb=vec2(cw*.48,(ch-.25)*.5); yc=.1+hb.y; if(gf){ hb.y=1.9; yc=2.05; }
    #elif KIND==1
      hb=vec2(cw*.19,.95); yc=1.75; if(gf){ hb=vec2(0.); }
    #else
      hb=vec2(cw*.225,.8); yc=1.7; if(gf){ hb=vec2(cw*.43,1.4); yc=1.9; }
    #endif
    int md=1;
    #ifdef WFC
      if(!gf){ int sb=int(vC.a*255.+.5); ivec2 k=ivec2(int(cx)+sb*37+int(floor(L+.01))*5,int(fy)+sb*11)&63; md=int(texelFetch(uMod,ivec2(k.x,k.y+uRow*64),0).r*255.+.5); }
      #if KIND==4
        if(md==10){ hb=vec2(0.); over=box(vec2(lx,ly-ch*.5),vec2(cw*.47,ch*.47),px); overC=wall*.55+.012; }
        else if(md==11){ over=box(vec2(lx,ly-ch*.5),vec2(cw*.46,ch*.45),px)*(.45+.4*smoothstep(.06,.0,px)*step(.5,fract(ly*5.))); overC=vec3(.05,.055,.06); }
      #else
        if(md==0) hb=vec2(0.);                                                        // blank bay
        else if(md==4){ hb.y=1.14; yc=1.30; }                                          // french window with a railing
        else if(md==5) hb.x=cw*.40;                                                   // band window / loggia
        else if(md==6){ hb=vec2(.36,.62); yc=ch*.5; }                                  // stairwell
        else if(md==9) hb.x=cw*.105;                                                  // two narrow sashes
      #endif
    #endif
    vec2 q=vec2(lx,ly-yc);
    if(md==9) q.x=abs(lx)-cw*.17;
    if(hb.x>0.){
      win=box(q,hb,px); float fo=box(q,hb+.11,px); fr=fo-win;
      float s=h21(vec2(cx,fy)+seed*3.17); bool shop=gf;
      float rs=h11(s*53.3+.1);
      #if KIND==4
        rs=shop?rs:h21(vec2(floor(cx/(2.+4.*h11(fy*3.7+seed))),fy)+seed)*.8+.2*rs;
      #endif
      float lit=step(1.-(shop?.72:uLit.x),rs); if(md==6) lit=step(.25,h21(vec2(cx,seed))); else if(md==3) lit=0.;
      // mullions
      float mu=0.; if(!gf){ mu=1.-smoothstep(.022,.022+px,abs(q.x)); mu=max(mu,1.-smoothstep(.02,.02+px,abs(q.y-hb.y*.35))); }
      #if KIND==4
        mu=max(1.-smoothstep(.02,.02+px,abs(abs(q.x)-cw*.24)),1.-smoothstep(.02,.02+px,abs(q.y-.35)))*.8;
      #endif
      float lod=smoothstep(.10,.55,px);
      vec3 far=roomLight(h11(s*91.7))*(shop?.22:.30);
      vec3 rm=far;
      #ifdef INTERIOR
        if(lod<.99&&lit>.5){ rm=mix(room(vec2(lx+cw*.5,ly),vec2(cw,gf?4.2:ch),dr,shop?6.:3.6+2.*h11(s*5.),s,shop),far,lod); }
      #endif
      // curtains / blinds, translucent
      float cu=h11(s*23.9); if(!shop){ float side=smoothstep(hb.x*(.15+.8*cu),hb.x*(.15+.8*cu)+.05,abs(q.x)); float bl=(md==7?1.:step(.72,cu))*step(hb.y*(1.-2.*fract(cu*7.)),q.y);
        vec3 cloth=roomLight(h11(s*91.7))*(.30+.12*sin(q.x*60.)*(1.-lod)); rm=mix(rm,cloth,max(side*step(.3,cu),bl)*.85); }
      inside=rm*lit*(shop?uLit.z*(.15+.85*h11(s*31.))*mix(.25,1.,smoothstep(.3,3.2,ly)):uLit.y*(.18+1.1*pow(h11(s*31.),1.6)))+vec3(.004,.005,.008);
      inside*=1.-mu*.92; if(md==6) inside=vec3(.80,.90,.78)*lit*uLit.y*.20*(1.-mu*.9);
      #if defined(WFC) && KIND!=4
      if(!gf){
        float pc=h11(seed*1.7+3.); vec3 sc=pc<.3?vec3(.045,.085,.060):pc<.5?vec3(.10,.045,.025):pc<.7?vec3(.05,.065,.085):pc<.85?vec3(.17,.15,.12):vec3(.085,.030,.028); float slat=mix(.62+.38*step(.35,fract(q.y*8.)),.86,smoothstep(.03,.09,px));
        if(md==2){ float w=min(hb.x*.95,cw*.5-hb.x-.10); over=box(vec2(abs(q.x)-hb.x-.07-w*.5,q.y),vec2(w*.5,hb.y+.05),px); overC=sc*slat; }
        else if(md==3){ over=box(q,hb+vec2(.03,.05),px)*(1.-(1.-smoothstep(.012,.012+px,abs(q.x)))*.8); overC=sc*slat; }
        else if(md==7){ float y1=hb.y*(1.-1.6*h11(s*77.)); over=box(vec2(q.x,q.y-(hb.y+y1)*.5),vec2(hb.x,(hb.y-y1)*.5),px)*.9; overC=vec3(.20,.19,.17)*mix(.75+.25*step(.3,fract(q.y*12.)),.92,smoothstep(.02,.07,px)); }
        else if(md==8){ float g=h11(seed*5.+cx); vec2 b=vec2(g<.5?hb.x*.95:.42,g<.5?.13:.30); over=box(vec2(q.x,q.y+hb.y+.20),b,px); overC=g<.5?mix(vec3(.05,.10,.03),vec3(.35,.05,.05),step(.6,vnoise(vU*9.)))*1.2:vec3(.34)*(.7+.3*step(.5,fract(q.y*14.))); }
        else if(md==4){ float bx=cw*.44, bar=mix(1.-smoothstep(.016,.016+px,abs(fract(lx*7.)-.5)/7.),.26,smoothstep(.02,.07,px)); float a=box(vec2(lx,ly-.55),vec2(bx,.50),px); rail=a*max(bar,max(1.-smoothstep(.035,.035+px,abs(ly-1.02)),1.-smoothstep(.03,.03+px,abs(ly-.12)))); over=box(vec2(lx,ly-.02),vec2(bx+.06,.09),px); overC=wall*1.5+.02; }
      }
      #endif
      // recess shadow
      rec=1.-.6*fo*(1.-win); inside*=.55+.45*smoothstep(0.,.25,hb.y-q.y);
      // every pane sits slightly crooked → broken reflections
      vec2 j=(h22(vec2(cx,fy)+seed)-.5)*(KIND==4?.018:.03); Nw=normalize(N+T*j.x+vec3(0.,j.y,0.));
      if(gf){ float band=box(vec2(lx,ly-3.72),vec2(cw*.5,.30),px); float bs=h21(vec2(floor(cx/3.),seed)); if(bs>.35&&KIND!=1){ vec3 bc=.5+.5*cos(6.283*(bs*3.+vec3(0.,.33,.67))); wall=mix(wall,bc*.25,band); c+=band*bc*bc*1.1*smoothstep(.31,.0,abs(ly-3.72))*step(.6,bs); } }
    }
    // slab lines / cornices catch light
    float sl=1.-smoothstep(.10,.10+px,abs(ly-.05)); if(!gf&&KIND!=4) wall*=1.+.25*sl;
  }
  #endif
  fr*=1.-over; win*=(1.-over)*(1.-rail);
  #if KIND==1
    wall=mix(wall,wall*1.45+.02,fr);
  #else
    wall=mix(wall,vec3(.09),fr*.7);
  #endif
  wall=mix(mix(wall,overC,over),vec3(.012),rail);
  vec3 Nt=normalize(N+(T*nt.x+vec3(0.,nt.y,0.))*1.7*exp(-dist*.02));
  // lamps: light comes from below above the lamp height and from above below it
  float dirl=SAT(1.+(dot(Nt,vec3(0.,1.,0.)))*clamp((6.5-vP.y)*.35,-1.,1.)*1.6);
  vec3 E=(lampIrr(vP,N)*dirl*1.15+vBk.y*uWarm*uDay.x+headlights(vP,Nt))*.3183+envDiffuse(Nt)*(1.+4.*uDay.w)+carGlow(vP,N)*.3183;
  float fao=vBk.x;
  #ifdef OFF_AO
    fao=1.;
  #endif
  c+=wall*E*fao*rec*(1.-win);
  // glass
  vec3 R=reflect(-V,Nw); float nv=max(dot(Nw,V),.02); float F=.05+.95*pw5(1.-nv); 
  #if KIND==4
    F=max(F,.22+2.2*uDay.w);   // curtain walls mirror the morning sky
  #else
    F=max(F,uDay.w);
  #endif
  vec3 rf=textureLod(uEnv,rotY(vec3(R.x,R.y+.06,R.z)),1.2).rgb*uEnvP.y; rf+=lampE(vP.xz+R.xz*9.)*.05*smoothstep(-.4,.3,-R.y+.2);
  c+=win*(inside*(1.-F)+rf*F);
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;
export interface FacadeOpts { kind: FacadeKind; col: THREE.Texture | null; nor: THREE.Texture | null; tile: [number, number]; lit?: number; bright?: number; shop?: number; cool?: number; interior: boolean; warm: THREE.Vector3; /** module map (tools/cities/wfc.py) and its row */ mod?: THREE.Texture | null; row?: number }
/** which optional vertex attributes a geometry has */
export function attrDefines(g: THREE.BufferGeometry): Record<string, number> { const a = g.attributes, d: Record<string, number> = {}; if (a.color) d.HAS_COL = 1; if (a._ao) d.HAS_AO = 1; if (a._lamp) d.HAS_LAMP = 1; if (a.uv) d.HAS_UV = 1; return d; }
export function facadeMaterial(o: FacadeOpts, attrs: Record<string, number>) {
  return mat({ name: 'facade_' + o.kind, vs: FACADE_VS, fs: FACADE_FS, defines: { ...attrs, KIND: KIND[o.kind], ...(o.interior ? { INTERIOR: 1 } : {}), ...(o.mod ? { WFC: 1 } : {}) }, u: { uMod: val(o.mod), uRow: { value: o.row ?? 0 }, uCol: val(o.col), uNor: val(o.nor, FLATN), uTile: { value: new THREE.Vector2(...o.tile) }, uLit: { value: new THREE.Vector4(o.lit ?? 0.34, o.bright ?? 1.5, o.shop ?? 2.2, o.cool ?? 0.3) }, uWarm: { value: o.warm } } });
}

/* ───────── generic textured PBR ───────── */
const STD_VS = /* glsl */`
${VS}
#ifdef HAS_COL
attribute vec4 color;
#endif
#ifdef HAS_AO
attribute float _ao;
#endif
#ifdef HAS_LAMP
attribute float _lamp;
#endif
varying vec2 vU; varying vec4 vC; varying vec2 vBk;
void main(){ worldVert(); vU=vec2(0.); vC=vec4(1.); vBk=vec2(1.,0.);
  #ifdef HAS_UV
    vU=uv;
  #endif
  #ifdef HAS_COL
    vC=color;
  #endif
  #ifdef USE_INSTANCING_COLOR
    vC.rgb*=instanceColor;
  #endif
  #ifdef HAS_AO
    vBk.x=_ao;
  #endif
  #ifdef HAS_LAMP
    vBk.y=_lamp;
  #endif
}`;
const STD_FS = /* glsl */`
${FS}
varying vec2 vU; varying vec4 vC; varying vec2 vBk;
uniform sampler2D uCol,uNor,uOrm,uEmi; uniform vec4 uBase, uPar; uniform vec3 uEm, uWarm; uniform vec2 uTile; uniform float uSss;
void main(){
  vec4 t=texture2D(uCol,vU/uTile); float al=t.a*uBase.a;
  #ifdef CUT
    if(al<.45) discard;
  #endif
  vec3 N=normalize(vN); if(!gl_FrontFacing) N=-N; vec3 V=viewDir(vP); float dist=length(cameraPosition-vP);
  vec3 col=t.rgb*uBase.rgb*vC.rgb;
  #ifdef GREY
    // raw concrete: neutral, darker towards the ground, water stains
    col=vec3(lum(t.rgb))*uBase.rgb*(.35+lum(vC.rgb)); col*=mix(.45,1.,smoothstep(0.,2.6,vP.y))*(.72+.5*vnoise(vec2((vP.x+vP.z)*2.3,vP.y*.22)));
  #endif
  vec3 orm=texture2D(uOrm,vU/uTile).rgb; float rough=clamp(orm.g*uPar.x,.04,1.), metal=orm.b*uPar.y;
  #if defined(NMAP) && !defined(OFF_NORMAL)
    vec2 n2=(texture2D(uNor,vU/uTile).rg*2.-1.)*uPar.z*exp(-dist*(uBoxMin.w>.5?.10:.02));
    vec3 q0=dFdx(vP),q1=dFdy(vP); vec2 s0=dFdx(vU),s1=dFdy(vU); vec3 q1p=cross(q1,N),q0p=cross(N,q0); vec3 T=q1p*s0.x+q0p*s1.x,B=q1p*s0.y+q0p*s1.y; float de=max(dot(T,T),dot(B,B)); float sc=de==0.?0.:inversesqrt(de); N=normalize(N+(T*n2.x+B*n2.y)*sc);
  #endif
  float ao=vBk.x*orm.r, sh=shadowAt(vP+N*.03,1.);
  #ifdef OFF_AO
    ao=1.;
  #endif
  #ifdef OFF_ROUGH
    rough=.6;
  #endif
  float nv=max(dot(N,V),.02);
  vec3 lamp=lampIrr(vP,N);
  #if !defined(CUT) && !defined(NMAP)
    microWear(vP,N,metal,col,rough);
  #endif
  float up=smoothstep(.3,.8,N.y); if(uWet>.01&&up>0.) N=normalize(mix(N,gl_FrontFacing?normalize(vN):-normalize(vN),wetSurface(col,rough,.75*(1.-metal)*smoothstep(.2,.55,rough),uWet*up,0.)));
  vec3 E=(lamp*ao+vBk.y*uWarm*uDay.x+headlights(vP,N)+uKeyCol*SAT(dot(N,uKeyDir))*sh)*.3183+envDiffuse(N)*(1.+3.*uDay.w)*ao+carGlow(vP,N)*.3183;
  // wrap + back-light transmission for leaves, cloth, skin
  #ifndef OFF_SSS
  if(uSss>0.) E+=uSss*vec3(1.35,1.1,.6)*(lampIrr(vP+N*.4,-N)*.95*ao+envDiffuse(-N)*.8+headlights(vP,-N)*.3183);
  #ifdef CUT
    // leaves: lamp light passes through the blade, strongest when the lamp stands behind it
    vec3 tr=vec3(0.); for(int i=0;i<8;i++){ if(uLs[i].w<=0.) continue; vec3 l=uLs[i].xyz-vP; float d2=dot(l,l)+4.; float b=SAT(-dot(l,V)*inversesqrt(d2)); tr+=uLc[i]*(uLs[i].w/d2)*(.25+1.5*b*b*b); }
    E+=uSss*vec3(1.3,1.05,.45)*tr*.14*ao;
  #endif
  #endif
  vec3 F0=mix(vec3(.04),col,metal); vec2 ab=envBRDF(rough,nv);
  vec3 R=reflect(-V,N); vec3 rf=textureLod(uEnv,rotY(R),uEnvP.x*rough*(2.-rough)).rgb*uEnvP.y+lampE(vP.xz+R.xz*2.5)*.06*(1.-rough*.6);
  vec3 c=col*(1.-metal)*E+(F0*ab.x+ab.y)*rf*ao+F0*uKeyCol*sh*ggx(N,V,uKeyDir,max(rough,.15));
  #ifdef GLOSS
    // glazed tiles: every light strip leaves its own highlight, plus the mirrored street panorama
    vec3 gl=vec3(0.); for(int i=0;i<8;i++){ if(uLs[i].w<=0.) continue; vec3 l=uLs[i].xyz-vP; float d2=dot(l,l); gl+=uLc[i]*(uLs[i].w/d2)*min(ggx(N,V,l*inversesqrt(d2),.20),12.); }
    c+=gl*.13+radianceAt(vP,R,.12)*(.06+.9*pw5(1.-nv));
  #endif
  c+=uEm*texture2D(uEmi,vU/uTile).rgb;
  gl_FragColor=vec4(applyFog(c,vP),1.);
}`;
export interface StdOpts { col?: THREE.Texture | null; nor?: THREE.Texture | null; orm?: THREE.Texture | null; emi?: THREE.Texture | null; tile?: [number, number]; base?: THREE.Vector3; rough?: number; metal?: number; bump?: number; em?: THREE.Vector3; sss?: number; cut?: boolean; two?: boolean; warm?: THREE.Vector3; name?: string; gloss?: boolean; flat?: boolean }
const WARM = new THREE.Vector3(1, 0.7, 0.42);
export function stdMaterial(o: StdOpts, attrs: Record<string, number>) {
  const b = o.base ?? new THREE.Vector3(1, 1, 1);
  return mat({ name: o.name ?? 'std', vs: STD_VS, fs: STD_FS, side: o.two || o.cut ? THREE.DoubleSide : THREE.FrontSide, defines: { ...attrs, ...(o.nor ? { NMAP: 1 } : {}), ...(o.cut ? { CUT: 1 } : {}), ...(o.gloss ? { GLOSS: 1 } : {}), ...(o.flat ? { GREY: 1 } : {}) }, u: { uCol: val(o.col), uNor: val(o.nor, FLATN), uOrm: val(o.orm), uEmi: val(o.emi), uBase: { value: new THREE.Vector4(b.x, b.y, b.z, 1) }, uPar: { value: new THREE.Vector4(o.rough ?? 0.8, o.metal ?? 0, o.bump ?? 1, 0) }, uEm: { value: o.em ?? new THREE.Vector3() }, uWarm: { value: o.warm ?? WARM }, uTile: { value: new THREE.Vector2(...(o.tile ?? [1, 1])) }, uSss: { value: o.sss ?? 0 } } });
}
/** water marks on a wall: a dark transparent film that still mirrors the lamps */
export function stainMaterial(t: THREE.Texture, warm: THREE.Vector3, attrs: Record<string, number>) {
  return mat({ name: 'stain', blend: 'alpha', side: THREE.DoubleSide, vs: STD_VS, defines: attrs, u: { uCol: val(t), uWarm: { value: warm }, uTile: { value: new THREE.Vector2(1, 1) } },
    fs: `${FS} varying vec2 vU; varying vec4 vC; varying vec2 vBk; uniform sampler2D uCol; uniform vec3 uWarm; void main(){ float a=texture2D(uCol,vU).a; if(a<.01) discard; vec3 N=normalize(vN),V=viewDir(vP); if(dot(N,V)<0.) N=-N;
      vec3 c=vec3(.035,.032,.028)*(vBk.y*uWarm*uDay.x*.3183+envDiffuse(N)); for(int i=0;i<8;i++){ if(uLs[i].w<=0.) continue; vec3 l=uLs[i].xyz-vP; float d2=dot(l,l); c+=uLc[i]*(uLs[i].w/d2)*min(ggx(N,V,l*inversesqrt(d2),.28),8.)*.05; }
      gl_FragColor=vec4(applyFog(c,vP),min(1.,a*1.25)); }` });
}
/** convert the materials of a prop GLB to ours */
export function adoptMaterial(m: THREE.Material, g: THREE.BufferGeometry): THREE.ShaderMaterial {
  const s = m as THREE.MeshStandardMaterial; const c = s.color ?? new THREE.Color(1, 1, 1), e = s.emissive ?? new THREE.Color(0, 0, 0), ei = (s.emissiveIntensity ?? 1) * 3;
  const cut = s.alphaTest > 0 || s.transparent, leaf = /leaf|leaves|foliage|tree|branch/i.test(m.name);
  return stdMaterial({ name: 'prop', col: s.map, nor: s.normalMap, orm: s.roughnessMap ?? s.metalnessMap, emi: s.emissiveMap, base: new THREE.Vector3(c.r, c.g, c.b), rough: s.roughness ?? 0.8, metal: s.metalness ?? 0, em: new THREE.Vector3(e.r * ei, e.g * ei, e.b * ei), cut, sss: leaf ? 0.8 : 0, two: s.side === THREE.DoubleSide }, attrDefines(g));
}

/* ───────── emitters, window atlases, signs ───────── */
export function emitterMaterial(color: THREE.Vector3, attrs: Record<string, number>) {
  return mat({ name: 'emitter', vs: STD_VS, fs: `${FS} varying vec2 vU; varying vec4 vC; varying vec2 vBk; uniform vec3 uE; void main(){ float f=abs(dot(normalize(vN),viewDir(vP))); gl_FragColor=vec4(applyFog(uE*vC.rgb*(.45+.55*f)*uDay.z,vP),1.); }`, defines: attrs, u: { uE: { value: color } }, side: THREE.DoubleSide });
}
export function windowAtlasMaterial(col: THREE.Texture | null, emi: THREE.Texture | null, tile: [number, number], gain: number, attrs: Record<string, number>) {
  return mat({ name: 'winAtlas', vs: STD_VS, defines: attrs, u: { uCol: val(col), uEmi: val(emi), uTile: { value: new THREE.Vector2(...tile) }, uGain: { value: gain } },
    fs: `${FS} varying vec2 vU; varying vec4 vC; varying vec2 vBk; uniform sampler2D uCol,uEmi; uniform vec2 uTile; uniform float uGain; void main(){ vec3 N=normalize(vN),V=viewDir(vP); vec3 a=texture2D(uCol,vU/uTile).rgb*vC.rgb; float F=.05+.95*pw5(1.-max(dot(N,V),0.)); vec3 c=a*(lampIrr(vP,N)*.3183+envDiffuse(N))+texture2D(uEmi,vU/uTile).rgb*uGain+textureLod(uEnv,rotY(reflect(-V,N)),1.).rgb*uEnvP.y*F; gl_FragColor=vec4(applyFog(c,vP),1.); }` });
}
export function signMaterial(t: THREE.Texture, gain: number, flicker = 0) {
  return mat({ name: 'sign', vs: `${VS} varying vec2 vU; void main(){ worldVert(); vU=uv; }`, u: { uT: { value: t }, uGain: { value: gain }, uFl: { value: flicker } }, side: THREE.DoubleSide,
    fs: `${FS} varying vec2 vU; uniform sampler2D uT; uniform float uGain,uFl; void main(){ vec2 u=vU; if(!gl_FrontFacing) u.x=1.-u.x; vec4 t=texture2D(uT,u); vec3 e=t.rgb*t.rgb*uGain+t.rgb*uGain*.25; float f=1.-uFl*step(.82,h11(floor(uTime*17.)))*step(.6,sin(uTime*.7)); vec3 c=e*f+vec3(.006)+envDiffuse(normalize(vN))*.05; gl_FragColor=vec4(applyFog(c,vP),1.); }` });
}

/* ───────── sky ───────── */
export function skyMaterial(o: { tex: THREE.Texture | null; gain: number; horizon: THREE.Vector3; zenith: THREE.Vector3; tint: THREE.Vector3; yaw: number; hdrOnlyTop: number; win: number; lut: THREE.Texture | null; noise: THREE.Texture; moon: THREE.Vector3; moonCol: THREE.Vector3; foggy?: boolean }) {
  return mat({
    name: 'sky', side: THREE.BackSide, depthWrite: false, defines: { ...(o.lut ? { LUT: 1 } : {}), ...(o.foggy ? { FOGGY: 1 } : {}) }, vs: `varying vec3 vD; ${o.foggy ? 'varying vec3 vP; varying vec3 vN; ' : ''}void main(){ vD=position; ${o.foggy ? 'vP=vN=position; ' : ''} vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`,
    u: { uT: { value: o.tex ?? BLACK }, uGain: { value: o.gain }, uHor: { value: o.horizon }, uZen: { value: o.zenith }, uYaw: { value: o.yaw }, uTint: { value: o.tint }, uTop: { value: o.hdrOnlyTop }, uWin: { value: o.win }, uHasT: { value: o.tex ? 1 : 0 }, uSky: { value: o.lut }, uNoise: { value: o.noise }, uMoon: { value: o.moon }, uMoonC: { value: o.moonCol } },
    fs: `varying vec3 vD; uniform sampler2D uT, uNoise; uniform float uGain,uYaw,uTop,uHasT,uWin; uniform vec3 uHor,uZen,uTint,uMoon,uMoonC;
    ${o.foggy ? FS : 'uniform float uTime; uniform vec3 uFogC; uniform vec4 uOrtho;'}
    ${SKY_GLSL}
    void main(){ if(uOrtho.w>.5) discard; vec3 d=normalize(vD); float h=max(d.y,0.);
      #ifdef FOGGY
        // the same air as in front of the houses, seen to the end: a house that is gone leaves no outline
        float fo=1.-exp(-uFog.x*exp(-cameraPosition.y*uFog.y)/max(uFog.y*d.y,1e-4)); gl_FragColor=vec4(mix(uZen,fogColor(d,1e4),d.y<=0.?1.:fo)+fogGlow(d,1e4),1.); return;
      #endif
      #ifdef LUT
        vec3 c=skyL(d), hz=c;                       // Rayleigh + Mie + ozone; the clouds take the light of the sky behind them
      #else
        vec3 c=mix(uHor,uZen,1.-exp(-h*3.2)), hz=uHor;
      #endif
      vec2 q=d.xz/(h+.18); float cl=textureLod(uNoise,q*.27+uTime*.001,0.).b*.65+.35*textureLod(uNoise,q.yx*.74-uTime*.0015,0.).a; cl=smoothstep(.42,.85,cl)*smoothstep(.02,.25,h); c+=hz*cl*.9*exp(-h*1.4);
      if(uHasT>.5){ vec2 u=vec2(atan(d.z,d.x)/6.28318+.5+uYaw, asin(clamp(d.y,-1.,1.))/3.14159+.5); vec3 t=texture2DLodEXT(uT,u,0.).rgb*uGain; t=mix(vec3(dot(t,vec3(.3,.5,.2))),t,.45)*uTint; t=t/(1.+t*.8); c=c*.7+t*smoothstep(uTop,uTop+.22,d.y)*smoothstep(uWin,uWin+.3,-d.z/max(length(d.xz),1e-3)); }
      #ifdef LUT
        float mo=dot(d,uMoon); c+=uMoonC*(smoothstep(.99955,.99970,mo)*(1.-.8*cl)*(.75+.5*textureLod(uNoise,d.xy*9.,0.).a)+.035*exp((mo-1.)*900.));   // the moon itself: same direction as the light on the mountains
      #endif
      c=mix(c,uFogC,smoothstep(0.,-.004,d.y)*.85);   // below the horizon there is ground, not sky
      gl_FragColor=vec4(c,1.); }`.replace('texture2DLodEXT', 'textureLod'),
  });
}

/* ───────── volumetric light cones ───────── */
export function coneMaterial(gain: number) {
  return mat({
    name: 'cone', blend: 'add', side: THREE.DoubleSide, u: { uG: { value: gain } },
    vs: `attribute vec4 iA; attribute vec4 iB; varying vec3 vP; varying vec3 vN; varying vec3 vC; varying float vH; // iA pos+height, iB colour+radius
      void main(){ float k=1.-position.y; vec3 p=vec3(position.x*mix(.05,iB.w,k),-k*iA.w,position.z*mix(.05,iB.w,k))+iA.xyz; vP=p; vN=normalize(vec3(position.x,iB.w/iA.w,position.z)); vC=iB.rgb; vH=k; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.); }`,
    fs: `varying vec3 vP; varying vec3 vN; varying vec3 vC; varying float vH; uniform float uTime,uG; uniform vec4 uOrtho; ${NOISE}
      void main(){ if(uOrtho.w>.5) discard; vec3 V=normalize(cameraPosition-vP); float e=abs(dot(normalize(vN),V)); float n=.55+.9*vnoise(vP.xz*.9+vec2(uTime*.35,vP.y*.8-uTime*.12)); float d=length(cameraPosition-vP);
      float a=pow(e,3.)*pow(1.-vH,2.2)*.62*n/(.8+vH*2.2)*smoothstep(1.5,7.,d)*exp(-d*.012); gl_FragColor=vec4(vC*a*uG,1.); }`,
  });
}
/** headlight beam: unit cone along -Z */
export function beamMaterial() {
  return mat({
    name: 'beam', blend: 'add', side: THREE.DoubleSide, u: { uC: { value: new THREE.Vector3() } },
    vs: `varying vec3 vP; varying vec3 vN; varying float vH; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; vN=mat3(modelMatrix)*normal; vH=uv.y; gl_Position=projectionMatrix*viewMatrix*w; }`,
    fs: `varying vec3 vP; varying vec3 vN; varying float vH; uniform vec3 uC; uniform float uTime; ${NOISE} void main(){ vec3 V=normalize(cameraPosition-vP); float e=abs(dot(normalize(vN),V)); float n=.5+vnoise(vP.xz*1.6+vec2(0.,uTime*.8)+vP.y*2.); float a=pow(e,2.)*exp(-vH*4.2)*n*smoothstep(0.,.03,vH)*smoothstep(.8,3.5,length(cameraPosition-vP))*(.012+.988*smoothstep(.3,.95,1.-abs(V.z))); gl_FragColor=vec4(uC*a,1.); }`,
  });
}
/** people: dark clothes, strong rim, light bleeding through edges (sss), phone screens */
/** lift: brighter clothes for places with a lot of light */
export function crowdMaterial(lift = 1) {
  return mat({
    name: 'crowd', side: THREE.FrontSide, vs: `${VS} attribute vec2 aLimb; attribute vec4 iSeed; varying vec4 vS; varying float vId; uniform float uTime, uCheer;
      void main(){ vec3 p=position; float ph=iSeed.x*6.283; float w=sin(uTime*(2.2+iSeed.y*2.5)+ph)*.5+.5; float pose=iSeed.z; float up=step(.84,pose), ph1=step(.58,pose)*(1.-up), sway=.5+.5*sin(uTime*.7+ph*3.);
        if((aLimb.x>.5&&aLimb.x<2.5)||aLimb.x>4.5){ float s=(aLimb.x<1.5||aLimb.x>4.5)?1.:-1.; float lead=(s>0.)?1.:step(.6,iSeed.y); float a=.10+.12*iSeed.y+up*lead*(1.7+.9*iSeed.x+.4*w)*(.6+.4*uCheer)+ph1*(s>0.?.95+.1*sway:.15); float b=.25+.35*iSeed.w+up*lead*(.5+.5*w)+ph1*(s>0.?1.25:.2)+(1.-up)*(1.-ph1)*step(.5,iSeed.x)*1.1;
          vec3 o=vec3(.19*s,1.38,0.); vec3 q=p-o; float low=-.30-q.y; if(low>0.){ float c2=cos(b),d2=sin(b); q=vec3(q.x-s*low*.18*step(.5,iSeed.x),-.30-low*c2,q.z+low*d2+(q.z)*(c2-1.)); } float c=cos(a),d=sin(a); p=vec3(q.x,q.y*c+q.z*d,q.z*c-q.y*d)+o; }
        else if(aLimb.x>3.5||p.y>1.5){ float t=(iSeed.y-.5)*1.1+.25*sin(uTime*.5+ph); float c=cos(t),d=sin(t); p.xz=vec2(p.x*c+p.z*d,p.z*c-p.x*d); }
        p.x+=(iSeed.w-.5)*.10*smoothstep(1.1,.2,p.y)*sign(p.x); p.xz*=.92+.22*iSeed.x;
        p.y+=w*.05*uCheer*step(.5,p.y); p.x+=sin(uTime*.9+ph)*.02*p.y; p*=.94+.12*iSeed.w; mat4 m=objMat(); vec4 W=m*vec4(p,1.); vP=W.xyz; vN=mat3(m)*normal; vS=iSeed; vId=aLimb.x; gl_Position=projectionMatrix*viewMatrix*W; }`,
    u: { uCheer: { value: 0.6 }, uLift: { value: lift } },
    fs: `${FS}
#ifdef OFF_SSS
#define SSS 0.
#else
#define SSS 1.
#endif
varying vec4 vS; varying float vId; uniform float uLift; void main(){ vec3 N=normalize(vN),V=viewDir(vP); float nv=max(dot(N,V),0.);
      if(vId>4.5){ if(vS.z<.58) discard; gl_FragColor=vec4(applyFog(vec3(.75,.88,1.)*4.,vP),1.); return; }
      vec3 cl=vId>3.5?vec3(.16,.09,.06):mix(vec3(.018,.020,.028),h31(vS.x*77.)*vec3(.16,.12,.14),step(.45,vS.y))*(vId>2.5?vec3(.55,.62,.8):vec3(1.)); if(uDay.y>.5) cl=mix(vec3(lum(cl)),cl,vId>3.5?1.:.45)*.7; cl*=uLift;   // by daylight the clothes would look like sweets
       vec3 l=lampIrr(vP,N), lb=lampIrr(vP-N*.6,-N);
      float rim=pow(1.-nv,3.); vec3 c=cl*(l*.3183+envDiffuse(N)+headlights(vP,N)*.3183+carGlow(vP,N)*.3183)+(vId>3.5?vec3(.25,.07,.03):vec3(.05))*lb*.10*(1.-nv)*SSS; c+=rim*(lampE(vP.xz-V.xz*1.5)*.11+envDiffuse(-V)*.5)*(.4+.6*SAT(N.y+.6)); gl_FragColor=vec4(applyFog(c,vP),1.); }`,
  });
}
