/**
 * Shared GPU state: one set of uniforms (by reference) and one lighting library for all materials.
 * Light model (forward, cheap on Mali):
 *  - uEnv        prefiltered cube of the real scene (or HDRI): ambient + rough reflections
 *  - uLightTex   top-down irradiance map of all static lamps/signs (xz → rgb); lights road, cars, smoke, walls, fog
 *  - uStrip      side/roof panorama of the whole street; gives moving, parallax-correct neon reflections on cars
 *  - key light   nearest lamp / flood with one filtered shadow map around the cars
 *  - analytic    headlight beams, underglow, tail glow, contact shadows for two cars
 */
import * as THREE from 'three';
import { offDefines } from '../features';

const v4 = (x = 0, y = 0, z = 0, w = 0) => new THREE.Vector4(x, y, z, w);
const v3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

function dataTex(r: number, g: number, b: number, a = 255) {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1);
  t.needsUpdate = true;
  return t;
}
export const BLACK = dataTex(0, 0, 0, 0);
export const WHITE = dataTex(255, 255, 255);
export const FLATN = dataTex(128, 128, 255);

export const G = {
  uTime: { value: 0 },
  uEnv: { value: null as THREE.Texture | null },
  uEnvP: { value: v4(5, 1, 1, 0) },                       // maxLod, spec intensity, diffuse intensity, yaw
  uKeyDir: { value: v3(0.3, 0.9, 0.2) },
  uKeyCol: { value: v3(1, 1, 1) },
  uKeyOcc: { value: 0.6 },                                // how much of the lamp light the shadow removes
  uShMap: { value: null as THREE.Texture | null },
  uShMat: { value: new THREE.Matrix4() },
  uShP: { value: v4(1 / 1024, 2.0, 0, 0) },               // texel, radius, on
  uLightTex: { value: BLACK as THREE.Texture },
  uLightXf: { value: v4(-32, 80, 1 / 64, 1 / 840) },      // x0, z0, 1/w, 1/l
  uLightI: { value: 1 },
  uStrip: { value: BLACK as THREE.Texture },
  uStripXf: { value: v4(80, 1 / 840, 24, 11) },           // z0, 1/len, wall height, half width
  uStripUp: { value: v4(8, 12, 1, 0) },                   // plane y, half width, gain, on
  uBoxMin: { value: v4() }, uBoxMax: { value: v3() }, uBoxPos: { value: v3() }, // garage probe box, min.w = on
  /** garage light rig, mirrored in x: A = two strips under the ceiling (x, y, half width, half length), B = light wall on each side (x, lower edge, upper edge, half length) */
  uRigA: { value: v4(1.5, 4, 0.1, 7) }, uRigB: { value: v4(4.4, 0, 2.5, 8) }, uRigAc: { value: v3() }, uRigBc: { value: v3() },
  uCarP: { value: [v4(0, 0, 0, 0), v4(0, 0, 0, 0)] },     // x, y, z, on
  uCarD: { value: [v4(0.95, 2.2, 2.2, 1.35), v4(0.95, 2.2, 2.2, 1.35)] }, // half width, front, rear, height
  uHead: { value: [v3(), v3()] },
  uNeon: { value: [v3(), v3()] },
  uTail: { value: [v3(), v3()] },
  uFlash: { value: [v3(), v3()] },                        // exhaust / nitro flash behind the car
  uFogC: { value: v3(0.01, 0.012, 0.02) },
  uFog: { value: v4(0.004, 0.06, 0, 0.5) },               // density, height falloff, base height, lamp in-scatter
  uOrtho: { value: v4(0, 0, 0, 0) },                      // view dir + on, for orthographic bakes
  uWet: { value: 1 },
  /** weather: x share of the baked lamp light that is left (dawn), y 1 = the street panorama shows sky in its gaps, z brightness of lit lamp glass */
  uDay: { value: v4(1, 0, 1, 0) },
  /** mean light of the street lamps on the road */
  uRoadL: { value: new THREE.Vector3(1.30, 1.0, 0.72) },
  /** fog weather: glow of head lamps and tail lamps in the air, mean free path in m, on */
  uGlow: { value: v4(0, 0, 40, 0) },
  uGrain: { value: BLACK as THREE.Texture },              // the shared tileable noise (rg normal, ba two fbm), set by noiseTexture()
  /** car surfaces: x fine detail (beads and lamp cells from medium, single flakes from high), 0 on low. y speed in m/s. z offset of the right row of lamps. w gain of neon and windows in the lacquer */ uSurf: { value: v4(1, 0, 0, 1) },
  /** rows of street lamps: distance from the middle, height, spacing, z of one of them */ uRow: { value: v4(8, 9, 30, 0) },
  /** way the drops on roof and bonnet have been blown back so far: beads in cells, streaks in noise tiles. Summed up per frame, so a change of speed never makes them jump */ uWind: { value: new THREE.Vector2() },
  uFill: { value: 1 },                                    // camera side fill light on the cars
  /** eight nearest street lamps for specular highlights (xyz + power, colour) */
  uLs: { value: Array.from({ length: 8 }, () => v4(0, 9, 0, 0)) }, uLc: { value: Array.from({ length: 8 }, () => v3()) },
};
export type GUniforms = typeof G;

/* ───────── vertex library ───────── */
export const VS = /* glsl */`
varying vec3 vP; varying vec3 vN;
mat4 objMat(){
  #ifdef USE_INSTANCING
    return modelMatrix * instanceMatrix;
  #else
    return modelMatrix;
  #endif
}
void worldVert(){
  mat4 m = objMat();
  vec4 w = m * vec4(position,1.0);
  vP = w.xyz;
  vN = mat3(m) * normal;
  gl_Position = projectionMatrix * viewMatrix * w;
}
`;

/* ───────── noise ───────── */
export const NOISE = /* glsl */`
#ifdef OFF_NOISE
#define vnoise(p) .5
#define fbm(p) .47
#endif
float h11(float p){ p=fract(p*.1031); p*=p+33.33; p*=p+p; return fract(p); }
float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
vec2 h22(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
vec3 h31(float p){ vec3 q=fract(vec3(p)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xxy+q.yzz)*q.zyx); }
#ifndef OFF_NOISE
float vnoise(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+17.1; a*=.5; } return s; }
#endif
float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }
`;

/* ───────── fragment lighting library ───────── */
export const FS = /* glsl */`
varying vec3 vP; varying vec3 vN;
uniform float uTime, uKeyOcc, uLightI, uWet, uFill;
uniform samplerCube uEnv; uniform vec4 uEnvP;
uniform vec3 uKeyDir, uKeyCol;
uniform highp sampler2DShadow uShMap; uniform mat4 uShMat; uniform vec4 uShP;
uniform sampler2D uLightTex; uniform vec4 uLightXf;
uniform sampler2D uStrip; uniform vec4 uStripXf, uStripUp; uniform sampler2D uGrain;
uniform vec4 uBoxMin, uRigA, uRigB; uniform vec3 uBoxMax, uBoxPos, uRigAc, uRigBc;
uniform vec4 uCarP[2]; uniform vec4 uCarD[2];
uniform vec3 uHead[2], uNeon[2], uTail[2], uFlash[2];
uniform vec4 uLs[8]; uniform vec3 uLc[8];
uniform vec3 uFogC; uniform vec4 uFog, uOrtho, uDay, uGlow;
${NOISE}
#define SAT(x) clamp(x,0.,1.)
float pw5(float x){ float y=x*x; return y*y*x; }
float lum(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); }
vec3 viewDir(vec3 P){ return uOrtho.w>.5 ? uOrtho.xyz : normalize(cameraPosition-P); }
vec3 rotY(vec3 d){ float c=cos(uEnvP.w), s=sin(uEnvP.w); return vec3(c*d.x+s*d.z,d.y,-s*d.x+c*d.z); }

vec3 envDiffuse(vec3 N){ return textureLod(uEnv, rotY(N), uEnvP.x).rgb*uEnvP.z; }           // = E/pi
vec3 lampE(vec2 xz){                                                                          // irradiance from lamps
  vec2 uv=vec2((xz.x-uLightXf.x)*uLightXf.z, (uLightXf.y-xz.y)*uLightXf.w);
  return texture2D(uLightTex,uv).rgb*uLightI;
}
vec4 stripA(float row, float z, float h, float lod){
  float k = exp2(max(lod-1.,0.))/128.;
  float x=(uStripXf.x-z)*uStripXf.y; if(row==1.) x=1.-x;            // right wall is baked looking the other way
  vec2 uv=vec2(x, (row+clamp(h,k,1.-k))/3.);
  return textureLod(uStrip,uv,lod);
}
vec3 stripS(float row, float z, float h, float lod){ return stripA(row,z,h,lod).rgb; }
/**
 * The studio lights of the garage as exact rectangles instead of probe texels: ray against plane, edges softened by the roughness and the
 * distance, energy kept. A lacquer therefore shows one ruler-straight line where the 256 px probe drew stairs.
 */
float slab(float x,float hw,float w){ return smoothstep(-1.,1.,(x+hw)/w)-smoothstep(-1.,1.,(x-hw)/w); }
vec3 rig(vec3 P, vec3 R, float r){
  float k=.004+r*r*1.5; vec3 s=vec3(0.);
  if(R.y>.02){ float t=(uRigA.y-P.y)/R.y; vec2 U=abs(P.xz+R.xz*t), w=k*t*(1.+abs(R.xz)/R.y);
    s=uRigAc*slab(U.x-uRigA.x,uRigA.z,w.x)*slab(U.y,uRigA.w,w.y+.5); }
  float t=(uRigB.x-P.x*sign(R.x))/max(abs(R.x),.02), h=P.y+R.y*t, w=k*t*(1.+abs(R.y)/max(abs(R.x),.02))+.02;
  // dark at the floor, brightest right below the upper edge: soft gradient on the flank, crisp end on the shoulder
  float g=SAT((h-uRigB.y)/(uRigB.z-uRigB.y)), nr=smoothstep(-1.5,1.5,cameraPosition.x*sign(R.x));   // full card on the side of the camera, only its bright upper edge beyond the car: a line across bonnet and roof
  s+=uRigBc*(mix(0.,.04+.96*g*g*g,nr)+slab(h-uRigB.z+.09,.09,w)*mix(1.2,1.6,nr))*smoothstep(uRigB.y-.3-w,uRigB.y+.3+w,h)*smoothstep(-1.,1.,(uRigB.z-h)/w)*slab(P.z+R.z*t,uRigB.w,2.+w);
  return s;
}
/** reflected radiance along R from P: probe cube, plus street panorama with correct parallax */
vec3 radianceAt(vec3 P, vec3 R, float r){
  vec3 D=R;
  if(uBoxMin.w>.5){
    vec3 a=(uBoxMax-P)/R, b=(uBoxMin.xyz-P)/R, m=max(a,b);
    float t=min(min(m.x,m.y),m.z);
    D=P+R*t-uBoxPos;
  }
  vec3 c=textureLod(uEnv, rotY(D), uEnvP.x*r*(2.-r)).rgb*uEnvP.y;
  if(uBoxMin.w>.5) c+=rig(P,R,r);
  if(uStripUp.w>.5){
    float px=max(abs(R.x),1e-3);
    float t=(uStripXf.w-P.x*sign(R.x))/px; vec3 H=P+R*t;
    float inz=smoothstep(0.,16.,H.z-uStripXf.x+1./uStripXf.y)*smoothstep(0.,16.,uStripXf.x-H.z);
    float lod=log2(max(t*(r*r*2.+.012)*5.,1.));
    float wy=H.y/uStripXf.z;
    // walls
    float inw=inz*smoothstep(1.02,.9,wy)*smoothstep(160.,60.,t);
    vec4 w=stripA(R.x<0.?0.:1., H.z, SAT(wy), min(lod,6.));
    vec3 s=uDay.y>.5?c*(1.-inw*SAT(w.a))+w.rgb*inw:mix(c,w.rgb,inw);      // bright sky: gaps between the houses show it
    // overhead lamps, wires, signs
    if(R.y>.05){
      float tu=(uStripUp.x-P.y)/R.y; vec3 U=P+R*tu;
      float iu=step(abs(U.x),uStripUp.y)*step(tu,t+2.)*smoothstep(90.,40.,tu);
      float lu=log2(max(tu*(r*r*2.+.012)*5.,1.));
      s+=stripS(2., U.z, U.x/(2.*uStripUp.y)+.5, min(lu,6.))*iu*uStripUp.z;
    }
    if(R.y<-.001){
      float tg=-P.y/R.y;
      float bw=.04+r*1.7, gw=1.-smoothstep(t*max(1.-bw,.15),t*(1.+bw),tg);   // the kerb line blurs with the roughness of the lacquer
      if(gw>0.){ vec3 Q=P+R*min(tg,t); vec3 e=lampE(Q.xz);
        float under=1.; 
        vec3 g=e*.035;                                     // asphalt albedo / pi
        if(uWet>.5) g=mix(g,s*.8,.10+.5*pw5(1.-SAT(-R.y)));
        s=mix(s,g,gw*(1.-smoothstep(20.,90.,tg))); }
    }
    c=s;
  }
  return c;
}
/** geometric specular anti-aliasing: tight bevels get rougher instead of sparkling */
float nVar(vec3 N){ vec3 a=dFdx(N),b=dFdy(N); return min((dot(a,a)+dot(b,b))*.5,.25); }
float aaV(float v,float r){ return sqrt(sqrt(min(r*r*r*r+v*.6,1.))); }
float aaR(vec3 N,float r){ return aaV(nVar(N),r); }
/**
 * One wet surface for everything. por: porosity 0 (metal, car paint, glass, glazed tile) .. 1 (raw concrete, mortar),
 * asphalt .85, pavers and sandstone .75, granite and roof tiles .5. film: damp 0..1, pool: standing water 0..1.
 * Water in the pores traps light: up to 60 % darker and a little more saturated. The film fills the grain (roughness .35 -> .2),
 * standing water is a mirror (.05). Returns how much of the micro normal disappears under the water plane:
 *   n *= 1.-wetSurface(...)   or   N = normalize(mix(N, geometricNormal, wetSurface(...)))
 */
float wetSurface(inout vec3 col, inout float rough, float por, float film, float pool){
  float soak=por*max(film,pool);
  col=max(mix(vec3(lum(col)),col,1.+.25*soak),0.)*(1.-.6*soak)*(1.-.12*pool);
  rough=mix(rough,min(rough,mix(.35,.20,smoothstep(.7,1.,film))),film);
  rough=mix(rough,.05,pool);
  return 1.-(1.-.3*film)*(1.-pool);
}
/**
 * Restrained wear for bare surfaces without own maps (barriers, kerbs, railings, posts): hairline scratches, pores, a few stress cracks
 * in mineral materials, bare metal on scratched steel. Reads the shared 256 px noise texture (3 samples, only close to the camera),
 * no procedural noise. P world position, N normal, metal 0 mineral .. 1 steel. Call before wetSurface().
 */
void microWear(vec3 P, vec3 N, float metal, inout vec3 col, inout float rough){
  float px=length(fwidth(P)); vec3 a=abs(N); vec2 q=a.y>.6?P.xz:a.x>a.z?P.zy:P.xy;
  float k=1.-smoothstep(.006,.03,px); if(k<=0.) return;
  vec4 m=textureLod(uGrain,q*.31+.17,0.), g=textureLod(uGrain,q*2.3,max(0.,log2(px*590.)));       // blotches, pores
  float s=smoothstep(.60,.74,textureLod(uGrain,vec2(q.x*.23+q.y*.06,q.y*3.1),max(0.,log2(px*400.))).a)*smoothstep(.44,.60,m.a);   // scuffs along the traffic
  float c=(1.-smoothstep(.004,.014,abs(m.b+(g.b-.5)*.10-.5)))*smoothstep(.50,.60,m.a)*(1.-metal);   // contour of the noise = crack
  col*=1.+k*((g.b-.5)*mix(.7,.25,metal)-.5*c+s*mix(.25,.6,metal));
  rough=clamp(rough+k*((g.b-.5)*.25+.1*c-s*.18*metal+(m.b-.5)*.15),.04,1.);
}
/** env BRDF, analytic (Karis) */
vec2 envBRDF(float r,float nv){ const vec4 c0=vec4(-1,-.0275,-.572,.022),c1=vec4(1,.0425,1.04,-.04);
  vec4 q=r*c0+c1; float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y; return vec2(-1.04,1.04)*a+q.zw; }
float ggx(vec3 N,vec3 V,vec3 L,float r){ vec3 H=normalize(V+L); float a=max(r*r,.0025),a2=a*a;
  float nh=SAT(dot(N,H)),nl=SAT(dot(N,L)),nv=abs(dot(N,V))+1e-4; float d=nh*nh*(a2-1.)+1.;
  float D=a2/(3.14159*d*d); float k=a*.5; float Vis=.25/((nl*(1.-k)+k)*(nv*(1.-k)+k)); return min(D*Vis,400.)*nl; }

/** filtered soft shadow, 1 = lit. Rotated 5-tap disk + hardware PCF */
float shadowAt(vec3 P, float rad){
  #ifdef OFF_SHADOW
    return 1.;
  #endif
  if(uShP.z<.5) return 1.;
  vec4 s=uShMat*vec4(P,1.); s.xyz/=s.w;
  if(any(lessThan(s.xyz,vec3(0.)))||any(greaterThan(s.xyz,vec3(1.)))) return 1.;
  float a=ign(gl_FragCoord.xy)*6.2832; vec2 d=vec2(cos(a),sin(a))*uShP.x*uShP.y*rad;
  float v=texture(uShMap,vec3(s.xy,s.z))
    +texture(uShMap,vec3(s.xy+d,s.z))+texture(uShMap,vec3(s.xy-d,s.z))
    +texture(uShMap,vec3(s.xy+vec2(-d.y,d.x)*.6,s.z))+texture(uShMap,vec3(s.xy+vec2(d.y,-d.x)*.6,s.z));
  vec2 e=smoothstep(vec2(.5),vec2(.42),abs(s.xy-.5));
  return mix(1.,v*.2,e.x*e.y);
}
/** low-beam headlights of both cars at P (irradiance, before N·L) */
vec3 headlights(vec3 P, vec3 N){
  vec3 s=vec3(0.);
  for(int i=0;i<2;i++){
    if(uCarP[i].w<.5) continue;
    vec3 q=P-uCarP[i].xyz; q.z=-(q.z+uCarD[i].y); q.y-=.62;
    if(q.z<.05) continue;
    float w=uCarD[i].x*.72, dl=abs(abs(q.x)-w*step(q.z,14.)*(1.-q.z/14.));
    float sp=.38*q.z+.18;
    float a=exp(-dl*dl/(sp*sp)*2.2);
    float cut=smoothstep(.10,-.02,q.y/(q.z+.6)-.015*step(0.,q.x));
    float d2=q.x*q.x+q.y*q.y+q.z*q.z;
    float I=a*(cut+.02)*7./(1.+d2*.028)*smoothstep(.0,1.2,q.z);
    vec3 L=normalize(vec3(-q.x*.5,.62-q.y,q.z)); // towards the lamp
    s+=uHead[i]*I*SAT(dot(N,vec3(L.x,L.y+.12,L.z))*1.25+.03);
  }
  return s;
}
/** underglow, tail light and exhaust flash as seen by surfaces near the cars */
vec3 carGlow(vec3 P, vec3 N){
  vec3 s=vec3(0.);
  for(int i=0;i<2;i++){
    if(uCarP[i].w<.5) continue;
    vec3 q=P-uCarP[i].xyz;
    float lc=(uCarD[i].z-uCarD[i].y)*.5, hl=(uCarD[i].y+uCarD[i].z)*.5;
    vec2 e=abs(vec2(q.x,q.z-lc))-vec2(uCarD[i].x-.12,hl-.45);
    float sd=length(max(e,0.))+min(max(e.x,e.y),0.);
    float g=exp(-max(sd,0.)*2.6)*(1.-.55*smoothstep(0.,-.7,sd))+.10*exp(-max(sd,0.)*.8);
    s+=uNeon[i]*g*exp(-max(q.y,0.)*3.)*(.35+.65*SAT(N.y));
    vec3 b=vec3(q.x,q.y-.7,q.z-uCarD[i].z); float bz=max(b.z,0.);
    float db=b.x*b.x*.35+b.y*b.y+b.z*b.z;
    s+=(uTail[i]*.45/(.5+db)+uFlash[i]*3./(.35+db))*smoothstep(-.25,.35+abs(b.x)*.9,b.z)*SAT(.25+.75*dot(N,normalize(vec3(-b.x,-b.y+.3,-bz-.1))));
  }
  return s;
}
/** contact shadow / ambient occlusion of the car bodies on flat ground */
float carAO(vec3 P){
  float o=1.;
  #if defined(OFF_AO)
    return o;
  #endif
  for(int i=0;i<2;i++){
    if(uCarP[i].w<.5) continue;
    vec3 q=P-uCarP[i].xyz;
    float lc=(uCarD[i].z-uCarD[i].y)*.5, hl=(uCarD[i].y+uCarD[i].z)*.5;
    vec2 e=abs(vec2(q.x,q.z-lc))-vec2(uCarD[i].x-.25,hl-.3);
    float sd=length(max(e,0.))+min(max(e.x,e.y),0.);
    o*=1.-.93*smoothstep(.55,-.35,sd);
  }
  return o;
}
/** lamp irradiance for arbitrary normals; lamps hang above, so upward faces get it all, walls less */
vec3 lampIrr(vec3 P, vec3 N){
  vec3 a=lampE(P.xz+N.xz*(1.6+.25*P.y));
  float hy=1./(1.+max(P.y-6.,0.)*.16);
  return a*(.55+.45*N.y)*hy;
}
/** light of a lamp scattered towards the eye along the ray o + d t, t < L (closed form of the inverse square integral), e = size of the source */
float inScat(vec3 q, vec3 d, float L, float e){ float b=dot(q,d), h=sqrt(max(dot(q,q)-b*b,0.)+e); return (atan((L-b)/h)+atan(b/h))/h; }
vec3 fogGlow(vec3 d, float L){
  vec3 s=vec3(0.);
  for(int i=0;i<2;i++){ if(uCarP[i].w<.5) continue; vec3 q=uCarP[i].xyz-cameraPosition;
    s+=uHead[i]*uGlow.x*(inScat(q+vec3(0.,.55,-uCarD[i].y-2.6),d,L,1.1)+1.5*inScat(q+vec3(0.,.7,-uCarD[i].y-10.),d,L,14.));
    s+=uTail[i]*uGlow.y*inScat(q+vec3(0.,.72,uCarD[i].z+.25),d,L,.22); }
  return s;
}
/** colour of dense fog in direction d: the lamps of the street light it from inside */
vec3 fogColor(vec3 d, float l){
  vec3 X=cameraPosition+d*min(l*.6,uGlow.z); vec2 uv=vec2((X.x-uLightXf.x)*uLightXf.z,(uLightXf.y-X.z)*uLightXf.w);
  return uFogC*(1.-.45*SAT(d.y*1.4))+textureLod(uLightTex,uv,0.).rgb*uFog.w*exp(-max(X.y-5.,0.)*.16);
}
vec3 applyFog(vec3 c, vec3 P){
  if(uOrtho.w>.5) return c;
  vec3 d=P-cameraPosition; float l=length(d);
  float hf=uFog.y; float dy=d.y; float k=abs(dy)<.05?1.:(1.-exp(-clamp(hf*dy,-12.,12.)))/(hf*dy);
  float od=uFog.x*l*exp(-max(cameraPosition.y-uFog.z,0.)*hf)*k;
  float f=1.-exp(-max(od,0.));
  if(uGlow.w>.5){ d/=l; f=1.-exp(-max(od,0.)*(1.-.75*exp(-l*.07))); return mix(c,fogColor(d,l),f)+fogGlow(d,l); }   // thinner right in front of the camera: the own car keeps its colours
  vec3 m=lampE(cameraPosition.xz+d.xz*.6);
  return mix(c, uFogC+m*uFog.w*exp(-max(P.y-9.,0.)*.12), min(f,.985));
}
/** bright boards: in dense fog their light reaches the eye from much further away than that of a wall */
vec3 applyFogLit(vec3 c, vec3 P){
  if(uGlow.w<.5||uOrtho.w>.5) return applyFog(c,P);
  float l=distance(P,cameraPosition); return applyFog(vec3(0.),P)+c*exp(-l*uFog.x*.34);
}
`;

let nid = 0;
export interface MatOpts {
  name?: string; vs: string; fs: string; u?: Record<string, THREE.IUniform>; defines?: Record<string, string | number>;
  blend?: 'add' | 'premul' | 'alpha'; side?: THREE.Side; depthWrite?: boolean; depthTest?: boolean; offset?: number;
}
/** ShaderMaterial bound to the global uniforms */
export function mat(o: MatOpts): THREE.ShaderMaterial {
  const m = new THREE.ShaderMaterial({
    name: o.name ?? 'm' + nid++, uniforms: { ...(G as unknown as Record<string, THREE.IUniform>), ...(o.u ?? {}) },
    vertexShader: o.vs, fragmentShader: o.fs, defines: { ...(o.defines ?? {}), ...offDefines() }, side: o.side ?? THREE.FrontSide,
    toneMapped: false, fog: false, lights: false,
  });
  if (o.blend) {
    m.transparent = true; m.depthWrite = o.depthWrite ?? false; m.blending = THREE.CustomBlending;
    m.blendEquation = THREE.AddEquation; m.blendEquationAlpha = THREE.AddEquation;
    m.blendSrcAlpha = THREE.ZeroFactor; m.blendDstAlpha = THREE.OneFactor;
    m.blendSrc = o.blend === 'alpha' ? THREE.SrcAlphaFactor : THREE.OneFactor;
    m.blendDst = o.blend === 'add' ? THREE.OneFactor : THREE.OneMinusSrcAlphaFactor;
  } else if (o.depthWrite !== undefined) m.depthWrite = o.depthWrite;
  if (o.depthTest !== undefined) m.depthTest = o.depthTest;
  if (o.offset) { m.polygonOffset = true; m.polygonOffsetFactor = o.offset; m.polygonOffsetUnits = o.offset; }
  return m;
}
export const L_MAIN = 0, L_SHADOW = 1, L_REFLECT = 2, L_BAKE = 3;
export function lin(hex: string, out = new THREE.Vector3()): THREE.Vector3 {
  const c = _c.set(hex); return out.set(c.r, c.g, c.b);
}
const _c = new THREE.Color();
