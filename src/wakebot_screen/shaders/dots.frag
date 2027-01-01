#version 330
// 64 x 37 dots. Each float holds six dots of 4 bits: 3 for brightness, 1 for red.
uniform float dots[395];
in block { vec2 uv; } inPs;
out vec4 fragColor;
void main()
{
  vec2 p = vec2(inPs.uv.x * 64.0, inPs.uv.y * 37.5 - 0.25);
  vec3 col = vec3(0.012, 0.012, 0.014);
  if (p.y >= 0.0 && p.y < 37.0)
  {
    ivec2 c = ivec2(clamp(p, vec2(0.0), vec2(63.0, 36.0)));
    int n = c.y * 64 + c.x;
    float v = floor(mod(dots[n / 6] / pow(16.0, float(n - 6 * (n / 6))) + 0.0001, 16.0));
    bool red = v >= 8.0;
    float level = (red ? v - 8.0 : v) / 7.0;
    float r = level > 0.0 ? 0.40 : 0.12;
    vec3 on = level > 0.0 ? (red ? vec3(1.0, 0.03, 0.03) : vec3(0.92)) * level * level : vec3(0.022, 0.022, 0.026);
    float d = length(fract(p) - 0.5);
    float w = max(fwidth(p.x) * 0.7, 0.02);
    col = mix(col, on, 1.0 - smoothstep(r - w, r + w, d));
  }
  fragColor = vec4(col, 1.0);  // linear: Gazebo does the brightness curve itself
}
