#version 330 core
#incluye comun
uniform sampler2D uEst, uDest;
uniform vec2 uAncla, uRes; uniform float uEsc, uPesoR, uLatido, uT; out float vW;
void main(){ uint i=uint(gl_VertexID); vec4 o=texelFetch(uDest,TX(i),0); vec2 q=uAncla+texelFetch(uEst,TX(i),0).xy*uEsc; gl_Position=vec4(q/uRes*2.-1.,0.,1.); gl_Position.y*=-1.;
  float h=h1(i,12u); gl_PointSize=max(1.7,(1.7+.8*h)*uEsc);
  vW=o.z*uPesoR*(.8+.4*h)*(o.w>3.5?uLatido:1.); }
