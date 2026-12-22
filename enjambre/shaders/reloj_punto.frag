#version 330 core
in float vW; out vec4 o; void main(){ float d=length(gl_PointCoord-.5)*2.; o=vec4(vW*smoothstep(1.,.3,d)); }
