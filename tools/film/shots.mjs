// cam keyframes: [time 0..1, x,y,z, lookx,looky,lookz, fov] relative to player car (x right, -z ahead)
const B=60/145;
const R=(track,car,rival,extra='')=>`scene=race&track=${track}&car=${car}&rival=${rival}&t=-3&pre=0.05&${extra}`;
const G=(car,extra='')=>`scene=garage&car=${car}&${extra}`;
const P={
 vex:'paint=c81e1e&finish=metallic&rim=3&parts=hood:2,spoiler:1,bumperF:1&plate=ZH 402',
 aka:'paint=ff6a13&finish=metallic&rim=2&parts=wide:1,spoiler:3,bumperF:2,skirt:1&neon=ff6a13&plate=ZH 402',
 kum:'paint=0b4fd6&finish=metallic&rim=2&parts=wide:1,spoiler:2,bumperF:1,skirt:1&neon=19c8ff&plate=BE 402',
 gra:'paint=0b0c10&finish=gloss&rim=5&parts=hood:1&plate=ZH 1970',
 dus:'paint=1248c4&finish=metallic&rim=4&parts=wide:1,spoiler:1,bumperF:1&plate=ZH 402',
 kag:'paint=ffc400&finish=gloss&rim=1&parts=wide:1,spoiler:2,bumperF:2&neon=39ff14&plate=BS 402'};
export const SHOTS={
 hook:{b:4,q:R('zurich','vexhammer','kumotori',`${P.vex}&rpaint=0b4fd6&rneon=19c8ff&wet=1&gap=-1`),t0:.05,rate:.8,cam:[[0,-1.9,.45,-6.6,.05,.72,0,46],[1,-2.1,.32,-5.0,.0,.6,0,48]]},
 logo1:{b:4,q:R('basel','akatombo','duskrider',`${P.aka}&rpaint=1248c4&rneon=&wet=1&gap=2&nos=4.9`),t0:4.85,rate:.7,cam:[[0,1.5,.6,6.4,.1,.7,-3,50],[1,.8,.45,5.2,.05,.72,-3,56]]},
 logo2:{b:4,q:R('geneva','kumotori','vexhammer',`${P.kum}&rpaint=c81e1e&rneon=ff2030&wet=1&gap=-2.5&nos=99`),t0:3.4,rate:.7,cam:[[0,-1.9,.5,-5.6,.1,.62,1,48],[1,-1.5,.8,-7.2,.2,.65,1,44]]},
 casual:{b:5,q:R('lausanne','kagero','none',`${P.kag}&wet=0&slip=0`),t0:-3,rate:.5,cam:[[0,2.4,2.6,8.5,.3,1.2,-5,50],[1,1.8,1.3,7.0,.3,1.0,-5,46]]},
 tune1:{b:2.5,q:G('kumotori',`${P.kum}`),cam:[[0,-3.6,.5,-5.2,-.15,.5,-.6,38],[1,-3.9,.42,-3.6,-.15,.48,-.6,38]]},
 tune2:{b:2.5,q:G('akatombo',`${P.aka}`),cam:[[0,2.0,1.3,5.8,.1,.75,1.2,40],[1,.6,1.05,5.9,.0,.75,1.2,40]]},
 pixel:{b:4,w:1080,h:810,q:R('basel','hibana','stormjaw',`paint=c81e1e&finish=gloss&plate=BS 7&rpaint=ffc400&rneon=&wet=0&gap=1.6&nos=99`),t0:1.9,rate:.8,cam:[[0,-3.9,.95,.2,.4,.72,0,66],[1,-3.9,.95,.1,.4,.72,-.1,66]]},
 real3d:{b:3,q:R('basel','hibana','stormjaw',`paint=c81e1e&finish=gloss&plate=BS 7&rpaint=ffc400&rneon=&wet=1&gap=1.6&nos=99`),t0:2.7,rate:.8,cam:[[0,-2.6,.5,-4.4,.0,.6,.0,56],[1,-1.9,.42,-5.6,.0,.6,.0,50]]},
 night:{b:8,q:G('gravelhorn',`${P.gra}&neon=ff2030`),cam:[[0,-1.9,.62,-7.0,0,.62,0,42],[1,-1.2,.5,-5.9,0,.6,0,40]]},
 in1:{b:4,q:R('zurich','duskrider','kumotori',`${P.dus}&rpaint=e8eef5&rneon=19c8ff&wet=1&gap=0`),t0:-2.6,rate:.5,cam:[[0,-3.2,1.0,-9.4,1.35,.75,0,44],[1,-2.4,.8,-9.0,1.5,.75,0,44]]},
 in2:{b:3,q:R('bern','stormjaw','kagero',`paint=2b7a3d&finish=metallic&rim=5&plate=BE 402&rpaint=ffc400&rneon=ff1fa8&wet=1&gap=1&nos=99`),t0:1.4,rate:1,cam:[[0,1.5,3.2,11,1.6,2.0,-8,52],[1,1.6,2.0,9.4,1.6,1.7,-8,54]]},
 in3:{b:3,q:G('duskrider',`${P.dus}`),cam:[[0,2.0,.75,6.2,.2,1.05,1.2,38],[1,1.2,.62,6.0,.1,1.08,1.2,36]]},
 num:{b:12,q:R('zurich','amagumo','vexhammer',`paint=b9c0c7&finish=chrome&rim=2&parts=spoiler:2,wide:1&plate=ZH 402&rpaint=5b21b6&rneon=8b3dff&wet=1&gap=3&nos=4`),t0:2.2,rate:.72,cam:[[0,.5,1.5,7.6,.45,1.0,-6,52],[.45,-1.2,.75,6.4,.5,.95,-6,58],[1,.3,.6,5.6,.3,.9,-6,62]]},
 revival:{b:10,q:R('geneva','akatombo','gravelhorn',`${P.aka}&rpaint=101216&rneon=ff2030&wet=1&gap=0&nos=99`),t0:1.2,rate:.6,cam:[[0,-3.3,.55,-7.2,1.6,.62,0,44],[1,-2.8,1.5,-10.5,1.7,.8,0,42]]},
 end:{b:8,q:G('akatombo',`${P.aka}`),cam:[[0,-3.4,.7,-6.2,.1,.55,0,42],[1,-2.6,.6,-6.8,.1,.55,0,42]]},
};
export const BEAT=B;
