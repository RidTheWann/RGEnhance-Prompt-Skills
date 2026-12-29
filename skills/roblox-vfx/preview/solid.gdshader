// Modelled piece wearing paint. Real lights in three steps, a pale bevel and a hot flash that cools.
shader_type spatial;
render_mode cull_back, specular_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
uniform bool has_tex = false;
uniform bool has_edge = false;
uniform vec3 ramp[5];
uniform float base = 0.5;
uniform float ambient = 0.55;
uniform float line_value = 0.94;
uniform float depth = 1.0;
uniform float lit = 1.0;
uniform float crack = 0.0;
instance uniform float heat = 0.0;
instance uniform float flat_tone = -1.0;
varying vec3 wp;

vec3 paint(float v) {
	float x = clamp(v, 0.0, 1.0) * 4.0;
	int i = int(min(floor(x), 3.0));
	return mix(ramp[i], ramp[i + 1], x - float(i));
}

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec3 n = normalize(cross(dFdy(wp), dFdx(wp)));
	vec3 v = normalize(INV_VIEW_MATRIX[3].xyz - wp);
	n = dot(n, v) < 0.0 ? -n : n;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	// The key light sits above the viewer's shoulder, so a side camera never looks at the dark half of everything.
	vec3 sun = normalize(INV_VIEW_MATRIX[0].xyz * -0.45 + vec3(0.0, 0.62, 0.0) + INV_VIEW_MATRIX[2].xyz * 0.62);
	float key = floor((dot(n, sun) * 0.5 + 0.5) * 4.0 + 0.5) / 4.0;
	float t = has_tex ? texture(tex, UV).r : base;
	bool line = has_edge && UV.x > 0.9;
	// On rock, paint below `crack` glows. Shading must not push plain faces down into that range.
	float shaded = max(t * mix(0.02, 1.45, key * key) * depth, crack > 0.0 ? 0.25 : 0.0);
	bool vein = line && UV.y > 0.9 && crack > 0.0;      // the lower end of the strip is molten
	bool glows = vein || (!line && t < crack);
	vec3 c = vein ? ramp[0] : paint(line ? line_value : (glows ? t : shaded));
	ALBEDO = clamp(lit < 1.0 ? c : paint(line ? line_value : max(t * depth, crack > 0.0 ? 0.3 : 0.0)), 0.0, 1.0) * lit;
	// Molten rock heats up along its pale grain first, so a warm piece keeps its texture.
	float hot = crack > 0.0 ? clamp(heat * 2.2 - (1.0 - t) * 1.2 * (1.0 - heat), 0.0, 1.0) : clamp(heat, 0.0, 1.0);
	EMISSION = mix(c * (vein ? 2.6 : (glows ? 1.6 : ambient)), (crack > 0.0 ? ramp[0] : ramp[4]) * 1.6, hot) * (line && line_value > 0.9 ? 1.2 : 1.0);
	ROUGHNESS = 1.0;
	if (flat_tone >= 0.0) {
		ALBEDO = vec3(0.0);
		EMISSION = vec3(flat_tone * 1.2);
	}
}

void light() {
	float w = dot(NORMAL, LIGHT);
	// Pieces standing in the middle of a flash must keep their colour, so each light is compressed on its own.
	vec3 e = ATTENUATION * LIGHT_COLOR / PI;
	e /= 1.0 + max(e.r, max(e.g, e.b)) / 1.3;
	DIFFUSE_LIGHT += (step(0.05, w) * 0.45 + step(0.45, w) * 0.35 + step(0.8, w) * 0.2) * e;
}
