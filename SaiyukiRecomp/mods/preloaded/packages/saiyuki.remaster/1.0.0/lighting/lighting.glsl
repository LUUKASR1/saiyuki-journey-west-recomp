float L(vec3 c){ return dot(c, vec3(0.299, 0.587, 0.114)); }
vec3 tap(ivec2 p){ return texelFetch(u_src, clamp(p, ivec2(0), ivec2(u_size) - 1), 0).rgb; }
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy) - u_org;
  vec3 c = tap(p);
  float m = texelFetch(u_mask, p, 0).r;
  if (m < 0.5 || u_amount <= 0.0) { o = vec4(c, 1.0); return; }
  vec4 b = textureLod(u_avg, v_uv, 0.0);
  vec3 avg = b.a > 0.02 ? b.rgb / b.a : c;
  float l = L(c), la = L(avg);
  /* relevo: gradiente de brilho na escala de um texel do jogo, luz de cima/esquerda */
  int d = max(1, int(u_size.y / 240.0 + 0.5));
  float gx = L(tap(p + ivec2(d, 0))) - L(tap(p - ivec2(d, 0)));
  float gy = L(tap(p + ivec2(0, d))) - L(tap(p - ivec2(0, d)));
  float relief = clamp((gy - gx) * 0.7071, -0.35, 0.35);
  vec3 col = c * (1.0 + u_relief * relief);
  /* contraste local: frestas e cantos mais escuros que a vizinhança escurecem (oclusão aparente) */
  col *= 1.0 + u_clarity * clamp((l - la) / max(la, 0.08), -0.5, 0.5);
  /* luz do sol: quente nas partes claras, frio nas sombras */
  float t = smoothstep(0.12, 0.8, la);
  col *= mix(vec3(1.0), mix(vec3(0.93, 0.97, 1.07), vec3(1.07, 1.02, 0.92), t), u_grade);
  float g = L(col);
  col = mix(vec3(g), col, u_sat);
  /* brilho suave do que já é claro */
  col += u_glow * max(avg - vec3(0.5), vec3(0.0));
  /* vinheta leve */
  vec2 q = v_uv - 0.5;
  col *= 1.0 - u_vignette * dot(q, q) * 1.6;
  /* intensidade: 0 desliga, 1 normal, 2 dobro */
  o = vec4(clamp(c + (col - c) * clamp(u_amount, 0.0, 2.0), 0.0, 1.0), 1.0);
}
