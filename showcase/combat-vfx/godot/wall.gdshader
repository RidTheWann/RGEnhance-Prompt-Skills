// Energy wall and flame card. Streaks scroll up, erosion eats the shape from the top.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "energy.gdshaderinc"

uniform bool is_ring = true;
uniform float streak = 8.5;
uniform float scroll = 2.7;
uniform float height_var = 0.55;
instance uniform float heat = 2.0;
instance uniform float erode = 0.0;
instance uniform float age = 0.0;
instance uniform float seed = 0.0;

void fragment() {
	float u = UV.x, v = 1.0 - UV.y;
	vec2 c = is_ring ? vec2(cos(u * TAU), sin(u * TAU)) : vec2(u, 0.37);
	float fine = fbm(vec3(c * streak + seed, v * 1.15 - age * scroll));
	float low = vnoise(vec3(c * streak * 0.33 + seed + 9.0, age * 0.9));
	float crest = 1.0 - height_var + smoothstep(0.25, 0.75, low) * height_var;
	float fall = 1.0 - v / crest;
	float body = fall * 1.05 + (fine - 0.5) * 1.7;
	float lo = erode * 1.55;
	float a = smoothstep(lo + 0.02, lo + 0.50, body) * smoothstep(0.0, 0.02, v);
	if (!is_ring) {
		a *= smoothstep(0.12, 0.55, u * (1.0 - u) * 4.0 + (fine - 0.5) * 0.8);
	}
	ALBEDO = heat_color(heat * (0.34 + pow(clamp(fall, 0.0, 1.0), 1.7) * 0.72 + (fine - 0.5) * 0.75));
	ALPHA = a * 0.93;
}
