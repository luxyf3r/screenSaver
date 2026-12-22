#version 330 core
in vec2 uv; out vec4 o; uniform sampler2D uTex; uniform float uGan;
void main(){ vec2 d=1./vec2(textureSize(uTex,0)); vec4 s=texture(uTex,uv)*4.;
  s+=(texture(uTex,uv+vec2(d.x,0))+texture(uTex,uv-vec2(d.x,0))+texture(uTex,uv+vec2(0,d.y))+texture(uTex,uv-vec2(0,d.y)))*2.;
  s+=texture(uTex,uv+d)+texture(uTex,uv-d)+texture(uTex,uv+vec2(d.x,-d.y))+texture(uTex,uv+vec2(-d.x,d.y)); o=s/16.*uGan; }
