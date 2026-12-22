#version 330 core
#incluye comun
// Un paso de simulación: cada píxel es una partícula. pos.w edad · vel.w color · aux = (brillo, peso de carátula)
struct Part { vec4 pos; vec4 vel; vec4 aux; };
uniform sampler2D uPos, uVel, uAux;
layout(location=0) out vec4 oPos; layout(location=1) out vec4 oVel; layout(location=2) out vec4 oAux;
uniform int uN, uNacer; uniform float uT, uDt, uMezcla;
uniform int uEscA, uEscB; uniform vec4 uParA[2], uParB[2]; uniform float uTa, uTb;
uniform vec4 uOnda[4];            // xyz origen, w edad (<0 inactiva)
uniform vec4 uOndaF;              // fuerza de cada onda
uniform vec4 uRaton;              // xy mundo, z fuerza
uniform vec4 uAudio;              // graves, medios, agudos, golpe
uniform float uEspectro[32];
uniform vec4 uK[8], uA[8];        // campo de flujo: suma de ondas sin divergencia

struct Guia { vec3 obj; vec3 vel; bool campo; float col, lum, k, cub; };

vec3 flujo(vec3 q,float t){
  q+=.35*sin(q.yzx*1.7+t*.31); vec3 v=vec3(0);
  for(int i=0;i<8;i++) v+=uA[i].xyz*cos(dot(uK[i].xyz,q)+uK[i].w+t*uA[i].w);
  return v;
}
mat3 giro(vec3 e){ mat3 m=mat3(1); m[0].xy=vec2(1,0);
  vec3 c=cos(e),s=sin(e);
  mat3 X=mat3(1,0,0, 0,c.x,s.x, 0,-s.x,c.x), Y=mat3(c.y,0,-s.y, 0,1,0, s.y,0,c.y), Z=mat3(c.z,s.z,0, -s.z,c.z,0, 0,0,1);
  return Y*X*Z; }
float triang(float x){ return abs(fract(x)*2.-1.); }

// ── 0 · Seda: velos emitidos desde líneas que vagan, plegados por el flujo
void sedaLinea(uint i,float t,vec4 a,out vec3 c,out vec3 d,out float e){
  float n=a.x; e=floor(h1(i,3u)*n); float f=e*2.1+a.y;
  c=vec3(1.05*sin(t*.11+f*1.7),.55*sin(t*.147+f*2.3),.45*cos(t*.09+f));
  d=normalize(vec3(cos(t*.10+f),1.3*sin(t*.13+f*1.3),.7*sin(t*.08+f*2.)))*a.z;
}
vec3 sedaCampo(vec3 q,float t,vec4 a){ return flujo(q*a.w,t*.5)*.42*(1.+.7*uAudio.x)+vec3(.05*sin(t*.05),.03,0); }

// ── 2 · Atractores extraños
vec3 atr(int tipo,vec3 q){
  float x=q.x,y=q.y,z=q.z;
  if(tipo==0) return vec3(sin(y)-.19*x,sin(z)-.19*y,sin(x)-.19*z)*1.7;
  if(tipo==1) return vec3((z-.7)*x-3.5*y,3.5*x+(z-.7)*y,.6+.95*z-z*z*z/3.-(x*x+y*y)*(1.+.25*z)+.1*z*x*x*x)*1.05;
  if(tipo==2) return vec3(-1.89*x-4.*y-4.*z-y*y,-1.89*y-4.*z-4.*x-z*z,-1.89*z-4.*x-4.*y-x*x)*.16;
  if(tipo==3) return vec3(y-3.*x+2.7*y*z,1.7*y-x*z+z,2.*x*y-9.*z)*.26;
  if(tipo==5) return vec3(.2*x+y*z,.01*x-.4*y-x*z,-z-x*y)*.95;
  return vec3(10.*(y-x),x*(28.-z)-y,x*y-2.6667*z)*.14;
}
void atrEsc(int t,out float s,out vec3 c){
  if(t==0){ s=.26; c=vec3(.6); } else if(t==1){ s=.62; c=vec3(0,0,.65); }
  else if(t==2){ s=.088; c=vec3(-2.6); } else if(t==3){ s=.098; c=vec3(0); } else if(t==5){ s=.34; c=vec3(0); }
  else { s=.036; c=vec3(0,0,25); } }
vec3 atrCampo(int tipo,vec3 q,mat3 R){ float s; vec3 c; atrEsc(tipo,s,c);
  vec3 v=R*atr(tipo,(transpose(R)*q)/s+c)*s; float m=length(v); return v*min(1.,3.2/max(m,1e-4)); }

Guia guia(int e,vec4 a,vec4 b,float t,uint i,vec3 pos,float edad){
  Guia g; g.obj=vec3(0); g.vel=vec3(0); g.campo=false; g.col=.5; g.lum=1.; g.k=26.; g.cub=0.;
  vec3 h=h3(i,5u); float h4=h1(i,91u);
  if(e==0){ g.campo=true; vec3 c,d; float n; sedaLinea(i,uT,a,c,d,n);
    g.vel=sedaCampo(pos,uT,a); g.col=fract(n/a.x*.8+(h.y-.5)*.34+.12+b.x); g.col=1.-abs(g.col*2.-1.);
    g.lum=1.1; }
  else if(e==1){ // Galaxia: discos de densidad
    float r=pow(h.x,.62)*1.55+.03, w=.62/(r+.28), th=h.y*TAU+w*t;
    float ph=a.x*(th-a.y*log(r+.12)-.10*t); th-=.80*sin(ph)/a.x; float br=.5+.5*cos(ph);
    vec2 n=gauss(vec2(h.z,h4)); float gro=.022+.10*exp(-r*5.);
    vec3 q=vec3(r*cos(th),n.x*gro+.07*r*sin(th*2.-t*.35+r*3.),r*sin(th));
    q+=vec3(n.y,n.x,n.y*n.x)*.012; q*=1.+.08*uAudio.x*sin(r*9.-t*5.);
    q.yz=rot(a.z)*q.yz; q.xy=rot(a.w)*q.xy; g.obj=q;
    g.col=clamp(r/1.45+.10*n.y,0.,1.); g.lum=.45+1.0*br; }
  else if(e==2){ g.campo=true; int tp=int(a.x); mat3 R=giro(vec3(a.y,t*.13+a.z,.25*sin(t*.09)));
    g.vel=atrCampo(tp,pos,R)*(1.+.5*uAudio.x)+cross(vec3(0,.13,0),pos);
    float s; vec3 c; atrEsc(tp,s,c); vec3 q=transpose(R)*pos;
    g.col=.5+.5*sin(q.x*2.1+q.y*1.6+b.x*TAU+length(g.vel)*.5); g.lum=.8; }
  else if(e==3){ // Organismo: capas topográficas que respiran
    float capa=floor(h4*3.99); float y=h.x*2.-1.; float anillos=54.-capa*9.;
    if(h.z<.72) y=(floor((y*.5+.5)*anillos)+.5)/anillos*2.-1.+(h.z-.36)*.004;
    float th=h.y*TAU, s=sqrt(max(0.,1.-y*y)); vec3 d=vec3(s*cos(th),y,s*sin(th));
    float f=t*.45-capa*.35;
    float o=sin(d.x*a.x+f+1.9*sin(d.y*a.y+f*.6))*sin(d.z*a.z-f*.8+1.4*sin(d.x*a.w+f*.5));
    float R=(.86-.17*capa)*(1.+.30*o+.16*uAudio.x*sin(y*7.-uT*6.));
    vec3 q=d*R; q.xz=rot(t*.11)*q.xz; q.xy=rot(.35*sin(t*.07)+b.x)*q.xy; g.obj=q*.84;
    g.col=clamp(.5+.55*o+.14*(capa-1.5),0.,1.); g.lum=.55+.55*smoothstep(-.6,.9,o); }
  else if(e==4){ // Mar: oleaje, con el espectro de la música como cordillera
    float z=1.5-6.6*pow(h.y,1.35), x=(h.x*2.-1.)*(2.2+.95*(1.5-z)); 
    if(h.z<.6){ float fil=.055+.035*(1.5-z)*.3; z=(floor(z/fil)+.5)*fil; }
    float y=0.; vec2 q=vec2(x,z); float am=.105;
    for(int j=0;j<5;j++){ float an=a.x+float(j)*1.9; vec2 dr=vec2(cos(an),sin(an)); float fr=1.1+.95*float(j);
      float f=dot(dr,q)*fr+t*(.55+.17*float(j)); y+=am*sin(f+.6*sin(f*.5+t*.2)); x-=dr.x*am*.5*cos(f); am*=.66; }
    int bn=int(clamp(abs(x)*5.,0.,31.)); y+=uEspectro[bn]*.55*exp(-sq((z+1.3)/.75));
    g.obj=vec3(x,y*1.35-.42,z); g.col=clamp(.48+y*1.75,0.,1.);
    g.lum=(.35+1.5*smoothstep(-.12,.26,y))*smoothstep(-5.4,-2.5,z)*1.3; }
  else if(e==5){ // Nudo toroidal trenzado
    float u=h.x*TAU+t*.05, P=a.x,Q=a.y;
    #define CUR(w) vec3((.80+.34*cos(Q*(w)))*cos(P*(w)),(.80+.34*cos(Q*(w)))*sin(P*(w)),.42*sin(Q*(w)))
    vec3 c=CUR(u), T=normalize(CUR(u+.01)-c), N=normalize(cross(T,vec3(.13,.21,1.))), Bn=cross(T,N);
    float he=a.z, ph=TAU*floor(h.y*he)/he+u*a.w+t*.35; vec2 n=gauss(vec2(h.z,h4));
    float ro=.10*(1.+.45*sin(u*3.+t*.6))*(1.+.8*uAudio.x)+n.x*.006;
    if(h1(i,44u)<.18) { ro*=1.+abs(n.y)*.9; ph+=n.x; }
    vec3 q=c+(N*cos(ph)+Bn*sin(ph))*ro; q.yz=rot(.5*sin(t*.10)+b.x)*q.yz; q.xz=rot(t*.14)*q.xz;
    g.obj=q*.82; g.col=triang(u/TAU*2.+floor(h.y*he)/he*.35); g.lum=.85; }
  else if(e==6){ // Mandala: filotaxis cuyo ángulo deriva
    float S=a.x, s=float(i%uint(S)), r=sqrt((s+.5)/S), ga=2.39996323+a.y*sin(t*.045+b.x*TAU);
    float th=s*ga+t*.03; float pul=.5+.5*sin(r*11.-t*1.3+uAudio.x*3.);
    float ro=(.008+.021*r)*(.35+.9*pul); float f=h.y*TAU;
    vec2 pe=vec2(cos(f)*1.5,sin(f)*.75)*ro*(h.z<.55?1.:sqrt(h.x)); pe=rot(th+a.z)*pe;
    vec2 q=1.0*r*vec2(cos(th),sin(th))+pe;
    float z=.34*cos(r*3.)+.09*sin(r*11.-t*1.3)+.15*uAudio.x*sin(r*8.-uT*5.);
    vec3 w=vec3(q,z-.1); w.yz=rot(-.62+.25*sin(t*.08))*w.yz; w.xz=rot(.3*sin(t*.06))*w.xz;
    g.obj=w; g.col=clamp(r*.85+.22*sin(th*a.w)+.05,0.,1.); g.lum=.45+.8*pul; }
  else { // Carátula: cada partícula es un punto del disco que suena
    float G=floor(sqrt(float(uN))); vec2 uv=(vec2(mod(float(i),G),floor(float(i)/G))+mix(vec2(.5),h.xy,.45))/G;
    vec2 c=(uv-.5)*1.42; float z=.035*sin(c.x*5.+t*1.3)+.03*sin(c.y*6.-t)+.10*uAudio.x*sin(length(c)*9.-uT*7.);
    vec3 q=vec3(c.x,-c.y,z); q.xz=rot(.30*sin(t*.38))*q.xz; q.yz=rot(.10*sin(t*.3))*q.yz;
    g.obj=uv.y>1.?vec3(gauss(h.xy)*.9,-.6):q; g.cub=uv.y>1.?0.:1.; g.lum=1.; g.k=34.; }
  return g;
}

void main(){
  ivec2 tx=ivec2(gl_FragCoord.xy); uint i=uint(tx.y*ANCHO+tx.x);
  if(uNacer!=0){ vec2 g=gauss(h3(i,70u).xy); oPos=vec4(g*.55,gauss(h3(i,71u).xy).x*.55,-1.); oVel=oAux=vec4(0); return; }
  Part P=Part(texelFetch(uPos,tx,0),texelFetch(uVel,tx,0),texelFetch(uAux,tx,0));
  vec4 sano=abs(P.pos)+abs(P.vel)+abs(P.aux); // memoria corrupta (NaN, infinito, absurdo): renace
  if(!(max(max(sano.x,sano.y),max(sano.z,sano.w))<1e3)) P=Part(vec4(h3(i,9u)-.5,-1.),vec4(0),vec4(0)); vec3 x=P.pos.xyz, v=P.vel.xyz; float edad=P.pos.w+uDt, dt=uDt;
  float hd=h1(i,77u), ti=clamp((uMezcla*1.9-hd*.9),0.,1.);
  bool enB=ti>0.||uMezcla>=1.; int e=enB?uEscB:uEscA; if(!enB) ti=1.;
  vec4 a=enB?uParB[0]:uParA[0], b=enB?uParB[1]:uParA[1]; float t=enB?uTb:uTa;
  float vida=8.5, brillo=1.;

  if(e==0){ // renacer sobre la línea emisora (con desfase subcuadro para que el velo sea continuo)
    if(edad>vida||edad<0.){ vec3 c,d; float n; edad=hd*1e-3; if(P.pos.w<0.) edad=hd*vida;
      float jt=h1(i,uint(uT*977.)); sedaLinea(i,uT-jt*uDt,a,c,d,n); float s=h1(i,5u+17u)-.5;
      x=c+d*s*2.+vec3(gauss(h3(i,8u).xy),0.)*.0025; v=sedaCampo(x,uT,a); dt*=jt; }
    float f=edad/vida; brillo=smoothstep(0.,.10,f)*smoothstep(1.,.55,f); }
  else edad=mod(edad,vida);

  Guia g=guia(e,a,b,t,i,x,edad); float r=smoothstep(0.,1.,ti);
  if(g.campo){
    if(e==2){ vec3 m=x+g.vel*dt*.5; mat3 R=giro(vec3(a.y,t*.13+a.z,.25*sin(t*.09)));
      g.vel=atrCampo(int(a.x),m,R)*(1.+.5*uAudio.x)+cross(vec3(0,.13,0),m);
      if(dot(x,x)>9.||any(isnan(x))){ x=(h3(i,uint(uT*61.))-.5)*.5; v=vec3(0); } }
    v=mix(v,g.vel,1.-exp(-dt*(.8+11.*r+(e==2?90.*r*r*r*r:0.))));
  } else {
    float k=mix(1.7,g.k,r*r*r), c=2.*sqrt(k)*.82;
    v+=flujo(x*1.7,uT*.8)*(1.-r)*1.9*dt;
    v=(v+(g.obj-x)*k*dt)/(1.+c*dt);
  }
  for(int j=0;j<4;j++) if(uOnda[j].w>=0.){ vec3 d=x-uOnda[j].xyz; float l=length(d)+1e-3, ed=uOnda[j].w;
    float f=exp(-sq((l-ed*1.7)/.16))*exp(-ed*1.5)*uOndaF[j]; v+=d/l*f*dt*26.; }
  if(uRaton.z>0.){ vec2 d=x.xy-uRaton.xy; float l=length(d)+1e-3, f=exp(-l*l*14.)*uRaton.z;
    v.xy+=(d/l*.55+vec2(-d.y,d.x)/l*.85)*f*dt*26.; v.z+=f*dt*6.*(hd-.5); }
  float m=length(v); if(m>5.) v*=5./m;
  x+=v*dt; if(any(isnan(x))||dot(x,x)>90.){ x=(h3(i,9u)-.5); v=vec3(0); }
  float s=1.-exp(-dt*2.2);
  oPos=vec4(x,edad); oVel=vec4(v,mix(P.vel.w,g.col,s));
  oAux=vec4(mix(P.aux.x,g.lum*brillo,e==0?1.-exp(-dt*9.):s),mix(P.aux.y,g.cub,1.-exp(-dt*5.)),0.,1.);
}
