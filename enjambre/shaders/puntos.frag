#version 330 core
in vec4 vC; out vec4 o;
void main(){ float d=length(gl_PointCoord-.5)*2.; o=vC*smoothstep(1.,.25,d); }
