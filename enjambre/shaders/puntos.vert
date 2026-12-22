#version 330 core
#incluye comun
struct Part { vec4 pos; vec4 vel; vec4 aux; };
uniform sampler2D uPos, uVel, uAux;
uniform mat4 uVista, uProy; uniform vec3 uPal[5]; uniform sampler2D uCub;
uniform float uFoco, uApert, uTam, uPeso, uAlto, uT; uniform int uN;
out vec4 vC;
vec3 pal(float u){ u=clamp(u,0.,1.)*4.; int i=int(min(u,3.)); return mix(uPal[i],uPal[i+1],smoothstep(0.,1.,u-float(i))); }
void main(){
  uint i=uint(gl_VertexID); Part q=Part(texelFetch(uPos,TX(i),0),texelFetch(uVel,TX(i),0),texelFetch(uAux,TX(i),0)); vec4 v=uVista*vec4(q.pos.xyz,1.); gl_Position=uProy*v;
  float d=max(-v.z,.05), h=h1(i,60u);
  float base=uTam*uAlto/1080.*(2.9/d)*mix(.75+.6*h,1.5,q.aux.y), coc=abs(d-uFoco)/d*uApert*uAlto*(1.-q.aux.y);
  float s=clamp(sqrt(base*base+coc*coc),1.25,uAlto*.016);
  float w=uPeso*q.aux.x*base*base/(s*s)*smoothstep(.12,.7,d);
  float ch=h1(i,61u); if(ch<.0035) w*=1.+26.*pow(.5+.5*sin(uT*(1.+2.*h)+ch*9e3),10.)*(1.-q.aux.y); // destellos
  vec3 c=pal(q.vel.w+(h-.5)*.10);
  if(q.aux.y>.01){ float G=floor(sqrt(float(uN))); vec2 uv=(vec2(mod(float(i),G),floor(float(i)/G))+mix(vec2(.5),h3(i,5u).xy,.45))/G;
    c=mix(c,pow(textureLod(uCub,uv,0.).rgb,vec3(2.2)),smoothstep(.15,.85,q.aux.y)); }
  gl_PointSize=s; vC=vec4(c,1.)*clamp(w,0.,8.);
}
