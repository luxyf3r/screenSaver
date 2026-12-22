#version 330 core
#incluye comun
// Un paso del reloj: cada píxel es una partícula (px de 1080p)
uniform sampler2D uEst;  // xy posición, zw velocidad
uniform sampler2D uDest; // xy destino, z peso, w ranura
out vec4 sal; uniform int uNacer; uniform float uT,uDt,uRafaga[5]; uniform vec4 uAudio, uRaton; uniform vec4 uOndaR[4]; uniform vec3 uSalto; uniform vec4 uOndaF;
vec2 campo(vec2 q,float t){ return vec2(sin(q.y*1.7+t)+.6*sin(q.y*3.9-q.x*1.3+t*1.7),cos(q.x*1.5-t*.8)+.6*cos(q.x*4.1+q.y*1.1-t*1.3)); }
void main(){ ivec2 tx=ivec2(gl_FragCoord.xy); uint i=uint(tx.y*ANCHO+tx.x);
  if(uNacer!=0){ sal=vec4(gauss(h3(i,70u).xy)*vec2(520,260),0,0); return; }
  vec4 s=texelFetch(uEst,tx,0), o=texelFetch(uDest,tx,0); if(!(max(max(abs(s.x),abs(s.y)),max(abs(s.z),abs(s.w)))<2e4)) s=vec4(o.xy,0,0); float h=h1(i,3u), ed=uRafaga[clamp(int(o.w),0,4)];
  float r=smoothstep(h*.8,h*.8+1.0,ed-.12); vec2 q=s.xy*uSalto.x+uSalto.yz, v=s.zw; // uSalto: el ancla cambió de lugar, las partículas no
  vec2 T=o.xy+campo(o.xy*.013,uT*.8)*(.7+2.2*uAudio.x);
  float k=mix(3.,95.,r*r), c=2.*sqrt(k)*.78;
  v+=(campo(q*.012+h,uT*1.4)*1500.+vec2(0,-260.))*exp(-ed*1.5)*(1.-r)*uDt;
  for(int j=0;j<4;j++) if(uOndaR[j].z>=0.){ vec2 d=q-uOndaR[j].xy; float l=length(d)+1.,e=uOndaR[j].z;
    v+=d/l*exp(-sq((l-e*920.)/80.))*exp(-e*1.5)*uOndaF[j]*uDt*5200.; }
  if(uRaton.z>0.){ vec2 d=q-uRaton.xy; float l=length(d)+1.; v+=(d/l*.8+vec2(-d.y,d.x)/l*.6)*exp(-l*l/9000.)*uRaton.z*uDt*30000.; }
  v=(v+(T-q)*k*uDt)/(1.+c*uDt); float m=length(v); if(m>2600.) v*=2600./m;
  q+=v*uDt; if(any(isnan(q))){ q=o.xy; v=vec2(0); } sal=vec4(q,v); }
