shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "energy.gdshaderinc"

instance uniform float heat = 2.0;
instance uniform float erode = 0.0;
instance uniform float age = 0.0;

void fragment() {
	float v = 1.0 - UV.y;
	vec2 c = vec2(cos(UV.x * TAU), sin(UV.x * TAU));
	float n = fbm(vec3(c * 13.0, v * 0.9 - age * 1.2));
	float gap = vnoise(vec3(c * 2.3, 5.0));
	float band = pow(v, 2.2) * (1.0 - smoothstep(0.80, 1.0, v + (n - 0.5) * 0.3));
	float val = band + (n - 0.5) * 1.5 + (gap - 0.5) * 0.9;
	float lo = 0.20 + erode * 1.1;
	ALBEDO = heat_color(heat * (0.22 + val * 0.62));
	ALPHA = smoothstep(lo, lo + 0.42, val) * 0.9;
}
