#version 330 core
uniform vec4 uRect; uniform vec2 uRes; out vec2 uv, sv; // uRect en px (x,y arriba-izquierda, w,h)
void main(){ uv=vec2(gl_VertexID&1,gl_VertexID>>1); vec2 q=(uRect.xy+uv*uRect.zw)/uRes; sv=vec2(q.x,1.-q.y); gl_Position=vec4(sv*2.-1.,0.,1.); }
