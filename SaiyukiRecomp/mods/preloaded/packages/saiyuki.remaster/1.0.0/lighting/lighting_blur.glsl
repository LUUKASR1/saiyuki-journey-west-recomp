void main(){
  vec2 d = u_dir * u_rcp;
  vec4 c = textureLod(u_tex, v_uv, 0.0) * 0.2270270;
  c += (textureLod(u_tex, v_uv + d*1.3846154, 0.0) + textureLod(u_tex, v_uv - d*1.3846154, 0.0)) * 0.3162162;
  c += (textureLod(u_tex, v_uv + d*3.2307692, 0.0) + textureLod(u_tex, v_uv - d*3.2307692, 0.0)) * 0.0702703;
  o = c;
}
