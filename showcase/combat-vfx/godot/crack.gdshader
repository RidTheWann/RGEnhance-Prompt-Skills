shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "energy.gdshaderinc"

uniform float cells = 1.0;
instance uniform float heat = 2.0;
instance uniform float erode = 0.0;
instance uniform float reach = 3.0;
varying vec2 p;

void vertex() { p = VERTEX.xz; }

vec2 site(vec2 i) { return vec2(hash(vec3(i, 1.7)), hash(vec3(i, 8.3))); }

float edge_distance(vec2 x) {
	vec2 n = floor(x), f = fract(x), mg, mr;
	float md = 8.0;
	for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
		vec2 g = vec2(float(i), float(j)), r = g + site(n + g) - f;
		if (dot(r, r) < md) { md = dot(r, r); mr = r; mg = g; }
	}
	md = 8.0;
	for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
		vec2 g = mg + vec2(float(i), float(j)), r = g + site(n + g) - f;
		if (dot(mr - r, mr - r) > 0.00001) md = min(md, dot(0.5 * (mr + r), normalize(r - mr)));
	}
	return md;
}

void fragment() {
	float r = length(p);
	float front = 1.0 - smoothstep(reach - 1.1, reach + 0.05, r);
	float taper = 1.0 - 0.78 * smoothstep(0.0, 4.0, r);
	float w = 0.09 * taper * front * (1.0 - erode);
	float d = edge_distance((p + vnoise(vec3(p * 1.7, 0.0)) * 0.5) * cells);
	ALBEDO = heat_color(heat * taper * (0.34 + 0.66 * (1.0 - smoothstep(0.0, 0.045, d))));
	ALPHA = (1.0 - smoothstep(w * 0.3, w + 0.0005, d)) * smoothstep(0.02, 0.2, front);
}
