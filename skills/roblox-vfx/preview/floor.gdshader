shader_type spatial;
render_mode unshaded, shadows_disabled, fog_disabled;
global uniform vec4 fx_light;
global uniform vec4 fx_color;
uniform float dim = 0.0;
varying vec3 wp;

float hash(vec2 p) { p = fract(p * vec2(0.1031, 0.1137)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 q = wp.xz / 4.0, f = abs(fract(q) - 0.5);
	float far = length(wp.xz - vec2(0.0, -6.0));
	float gap = smoothstep(0.478, 0.492, max(f.x, f.y)) * (1.0 - smoothstep(26.0, 46.0, far));
	float paint = vn(wp.xz * vec2(0.5, 1.6)) * 0.6 + vn(wp.xz * vec2(2.2, 5.0)) * 0.4;
	float tile = 0.75 + 0.35 * hash(floor(q)) + (floor(paint * 5.0) / 5.0 - 0.5) * 0.35;
	vec3 c = mix(vec3(0.0085, 0.0100, 0.0210) * tile, vec3(0.0020, 0.0025, 0.0060), gap);
	c = mix(c, vec3(0.0042, 0.0056, 0.0145), smoothstep(24.0, 90.0, far));
	vec3 l = fx_light.xyz - wp;
	float w = fx_light.w / (1.0 + dot(l, l) * 0.022) * (0.55 + 0.45 * normalize(l).y);
	w *= 0.80 + 0.45 * floor(paint * 5.0) / 5.0;
	c = c * (1.0 - dim * 0.75) + fx_color.rgb * w * 0.22 * (1.0 - gap * 0.75) * (0.6 + 0.4 * tile);
	ALBEDO = c;
}
