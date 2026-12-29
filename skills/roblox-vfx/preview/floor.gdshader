// Worn stone tiles with real relief, so a low flash rakes across the joints and chips.
shader_type spatial;
render_mode specular_schlick_ggx;
uniform float dim = 0.0;
uniform float bright = 1.0;
varying vec3 wp;

float hash(vec2 p) { p = fract(p * vec2(0.1031, 0.1137)); p += dot(p, p.yx + 33.33); return fract((p.x + p.y) * p.x); }
float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return vn(p) * 0.55 + vn(p * 2.1 + 4.0) * 0.28 + vn(p * 4.7 + 9.0) * 0.17; }

float relief(vec2 p, float soft) {
	vec2 q = p / 3.0 + (vec2(vn(p * 0.9), vn(p * 0.9 + 7.0)) - 0.5) * 0.035;
	vec2 f = abs(fract(q) - 0.5);
	float edge = 0.5 - max(f.x, f.y);
	float worn = fbm(p * 1.3) * 0.030;
	float h = smoothstep(0.004 + worn * 0.3, 0.030 + worn, edge);
	float tile = hash(floor(q));
	h *= 0.86 + 0.14 * tile;
	h -= smoothstep(0.60, 0.72, fbm(p * 0.8 + tile * 9.0)) * 0.35;
	return h + (fbm(p * 3.0) - 0.5) * 0.35 * soft;
}

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 p = wp.xz;
	float far = length(p - vec2(0.0, -10.0));
	float soft = 1.0 - smoothstep(24.0, 60.0, far);
	float e = 0.03 + far * 0.0012;
	float h = relief(p, soft);
	vec3 n = normalize(vec3((relief(p - vec2(e, 0.0), soft) - relief(p + vec2(e, 0.0), soft)) * 0.055 / e, 1.0, (relief(p - vec2(0.0, e), soft) - relief(p + vec2(0.0, e), soft)) * 0.055 / e));
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(vec3(0.0, 1.0, 0.0), n, soft), 0.0)).xyz);
	float tone = 0.55 + 0.45 * hash(floor(p / 3.0)) * 0.6 + (fbm(p * 1.1) - 0.5) * 0.6;
	ALBEDO = vec3(0.085, 0.092, 0.125) * bright * tone * mix(0.25, 1.0, clamp(h, 0.0, 1.0));
	ROUGHNESS = clamp(0.42 + (1.0 - h) * 0.4 + (fbm(p * 2.0) - 0.5) * 0.5, 0.18, 1.0);
	SPECULAR = 0.34;
}
