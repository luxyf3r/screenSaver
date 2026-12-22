#version 330 core
#incluye comun
in vec2 uv; out vec4 o; uniform float uT;
void main(){ vec2 q=uv*vec2(uAsp,1.); float t=uT*.018;
  vec2 w=vec2(fbm(q*.9+t),fbm(q*.9+vec2(5.2,1.3)-t*.8));
  float a=fbm(q*.8+2.1*w+t*.6), b=fbm(q*1.3+2.8*vec2(a,w.x)-t*.5+9.);
  o=vec4(smoothstep(.25,.75,mix(uv.y,a,.62)),smoothstep(.42,.80,b),w.x,a); }
