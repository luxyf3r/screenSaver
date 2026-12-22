#version 330 core
#incluye comun
in vec2 uv; out vec4 o;
uniform sampler2D uAcum, uBrillo, uFondo, uReloj;
uniform vec3 uOscA,uOscB,uClaA,uClaB,uNeb,uAcento; uniform float uExpo,uT,uReal,uGolpe,uVelo,uHayReloj;
vec3 tinta(vec3 c){ vec3 l=aOklab(c); l.x=.24+.40*l.x; l.yz*=1.22; return max(deOklab(l),0.); }
void main(){
  vec4 f=texture(uFondo,uv), d=texture(uAcum,uv), b=texture(uBrillo,uv);
  float rk=0., halo=0.;
  if(uHayReloj>.5){ rk=1.-exp(-texture(uReloj,uv).r*7.);
    vec2 px=48./vec2(textureSize(uReloj,0)); for(int i=0;i<4;i++){ vec2 q=vec2(i&1,i>>1)*2.-1.; halo+=textureLod(uReloj,uv+q*px*.6,6.).r*.25; }
    halo=1.-exp(-halo*2.6); }
  float sil=1.-.80*halo; d.a*=sil; b*=mix(1.,sil,.75);
  vec3 C=d.rgb*sil/max(d.a,1e-5); float k=1.-exp(-d.a*uExpo);
  vec2 q=(uv-.5)*vec2(uAsp,1.); float vi=dot(q,q), m=mascara(uv);
  vec3 osc=vec3(0), cla=vec3(0); float gr=hash2(gl_FragCoord.xy+fract(uT)*91.);
  if(m<1.){ // luz
    osc=mix(uOscA,uOscB,f.x)+uNeb*f.y*f.y*.055; osc*=1.-.42*smoothstep(.15,1.1,vi);
    vec3 nuc=mix(C,vec3(dot(C,vec3(.3,.5,.2)))*.35+.65,.42*pow(k,4.)*(1.-uReal));
    osc=osc*(1.-k*mix(.5,1.,uReal))+nuc*k*mix(1.05,1.,uReal)+b.rgb*(.62+.35*uGolpe)*(1.-.75*uReal);
    osc=mix(osc,1.-exp(-osc*1.25),(1.-uReal*.8));
    vec3 cr=mix(vec3(1),uAcento,.10); osc=mix(osc,cr*.96,rk)+uAcento*halo*.045; }
  if(m>0.){ // tinta sobre papel
    cla=mix(uClaA,uClaB,f.x); cla=mix(cla,cla*mix(vec3(1),uNeb,.22),f.y); cla*=1.-.05*smoothstep(.2,1.2,vi);
    cla*=1.-.022*(ruido(gl_FragCoord.xy*.55)+.5*ruido(gl_FragCoord.xy*.21)-.75);
    vec3 cb=b.rgb/max(b.a,1e-4); float kb=1.-exp(-b.a*.55);
    cla=mix(cla,cla*mix(vec3(1),cb,.60),kb*.75*(1.-uReal*.7));
    vec3 ti=mix(tinta(C),C,uReal); cla=mix(cla,ti,k*mix(.90,1.,uReal));
    cla=mix(cla,uAcento,rk*.97); }
  vec3 c=mix(osc,cla,m); float bor=4.*m*(1.-m); c+=uNeb*bor*.35;
  c=aSrgb(c*uVelo); o=vec4(c+(gr-.5)/200.,1.);
}
