#version 330 core
#incluye comun
in vec2 uv, sv; out vec4 o; uniform sampler2D uTex; uniform int uTipo; uniform float uAlfa, uAvance, uRadio; uniform vec4 uRect;
uniform vec3 uAcento, uOscA, uClaA;
float caja(vec2 p,vec2 b,float r){ vec2 q=abs(p)-b+r; return length(max(q,0.))+min(max(q.x,q.y),0.)-r; }
void main(){ float m=mascara(sv); vec3 tin=aSrgb(mix(mix(vec3(1),uAcento,.10)*.93,uAcento,m)), fon=aSrgb(mix(uOscA,uClaA,m));
  if(uTipo==0){ vec2 t=texture(uTex,uv).rg; float a=t.r, h=t.g*.74*(1.-a); o=vec4(tin*a+fon*h,a+h)*uAlfa; }
  else if(uTipo==1){ float d=caja((uv-.5)*uRect.zw,uRect.zw*.5,uRadio); o=vec4(texture(uTex,uv).rgb,1.)*smoothstep(.7,-.7,d)*uAlfa; }
  else { vec2 q=(uv-.5)*uRect.zw; float d=caja(q,uRect.zw*.5,uRect.w*.5), a=smoothstep(.7,-.7,d); a*=mix(.22,.95,step(uv.x,uAvance)); o=vec4(tin*a,a)*uAlfa; } }
