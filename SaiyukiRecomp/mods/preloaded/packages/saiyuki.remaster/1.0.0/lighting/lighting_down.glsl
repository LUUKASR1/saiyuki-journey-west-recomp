void main(){
  float m = textureLod(u_mask, v_uv, 0.0).r;
  vec3 c = textureLod(u_tex, v_uv, 0.0).rgb;
  o = vec4(c * m, m);
}
