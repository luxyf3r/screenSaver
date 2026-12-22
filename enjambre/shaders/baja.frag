#version 330 core
in vec2 uv; out vec4 o; uniform sampler2D uTex; uniform float uPrimero, uExpo;
vec4 m(vec2 p){ vec4 c=texture(uTex,p); if(uPrimero>.5){ float k=1.-exp(-c.a*uExpo); c=vec4(c.rgb/max(c.a,1e-5)*k,k); } return c; }
void main(){ vec2 d=1./vec2(textureSize(uTex,0));
  o=m(uv)*.25+(m(uv+d*vec2(1.5,.5))+m(uv+d*vec2(-.5,1.5))+m(uv+d*vec2(-1.5,-.5))+m(uv+d*vec2(.5,-1.5)))*.1875; }
