#define PI 3.14159265
#define ANCHO 1024 // la partícula i vive en el téxel (i%ANCHO, i/ANCHO)
#define TX(i) ivec2(int(i)%ANCHO,int(i)/ANCHO)
#define TAU 6.2831853
float sq(float x){ return x*x; }
uint pcg(uint v){ uint s=v*747796405u+2891336453u; uint w=((s>>((s>>28u)+4u))^s)*277803737u; return (w>>22u)^w; }
float h1(uint i,uint sal){ return float(pcg(i^(sal*0x9E3779B9u))>>8)/16777216.0; }
vec3 h3(uint i,uint sal){ return vec3(h1(i,sal),h1(i,sal+17u),h1(i,sal+31u)); }
vec2 gauss(vec2 u){ float r=sqrt(-2.*log(max(u.x,1e-6))); return r*vec2(cos(TAU*u.y),sin(TAU*u.y)); }
mat2 rot(float a){ float c=cos(a),s=sin(a); return mat2(c,s,-s,c); }

float hash2(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
float ruido(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*f*(f*(f*6.-15.)+10.);
  return mix(mix(hash2(i),hash2(i+vec2(1,0)),f.x),mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float s=0.,a=.5; mat2 m=mat2(1.6,1.2,-1.2,1.6); for(int i=0;i<5;i++){ s+=a*ruido(p); p=m*p+7.3; a*=.5; } return s; }

vec3 aOklab(vec3 c){ vec3 l=mat3(.4122214708,.2119034982,.0883024619,.5363325363,.6806995451,.2817188376,.0514459929,.1073969566,.6299787005)*max(c,0.);
  l=pow(l,vec3(1./3.)); return mat3(.2104542553,1.9779984951,.0259040371,.7936177850,-2.4285922050,.7827717662,-.0040720468,.4505937099,-.8086757660)*l; }
vec3 deOklab(vec3 c){ vec3 l=mat3(1.,1.,1.,.3963377774,-.1055613458,-.0894841775,.2158037573,-.0638541728,-1.2914855480)*c;
  l=l*l*l; return mat3(4.0767416621,-1.2684380046,-.0041960863,-3.3077115913,2.6097574011,-.7034186147,.2309699292,-.3413193965,1.7076147010)*l; }
vec3 aSrgb(vec3 c){ c=clamp(c,0.,1.); return mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)); }

// Frontera orgánica entre el mundo oscuro (0) y el claro (1): la luz se derrama como tinta.
uniform float uProg, uDesde, uHacia; uniform vec2 uOrigen; uniform float uAsp;
float mascara(vec2 uv){
  if(uProg>=1.) return uHacia; if(uProg<=0.) return uDesde;
  vec2 q=(uv-uOrigen)*vec2(uAsp,1.);
  float f=length(q)+.75*(fbm(q*2.2+uOrigen*40.)-.5)+.12*(fbm(q*9.)-.5);
  return mix(uDesde,uHacia,smoothstep(.05,-.05,f-(uProg*2.9-.35)));
}
