#version 330 core
// Copia atenuada del cuadro anterior. No usa mezcla fija porque un NaN o infinito quedaría para siempre.
out vec4 o; uniform sampler2D uTex; uniform float uD;
void main(){ vec4 c=texelFetch(uTex,ivec2(gl_FragCoord.xy),0)*uD; o=(c.a>=0.&&c.a<3e4&&dot(c.rgb,vec3(1))<9e4)?c:vec4(0); }
