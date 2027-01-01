#version 330
in vec4 vertex;
in vec4 uv0;
uniform mat4 worldviewproj_matrix;
out gl_PerVertex { vec4 gl_Position; };
out block { vec2 uv; } outVs;
void main()
{
  gl_Position = worldviewproj_matrix * vertex;
  outVs.uv = uv0.xy;
}
