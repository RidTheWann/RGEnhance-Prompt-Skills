// Modelled piece wearing paint: three light steps, a pale bevel and a hot flash that cools.
shader_type spatial;
render_mode unshaded, cull_back, shadows_disabled, fog_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
uniform bool has_tex = false;
uniform bool has_edge = false;
uniform vec3 ramp[5];
uniform float base = 0.5;
uniform float ambient = 0.55;
uniform float line_value = 0.94;
uniform float depth = 1.0;
uniform float crack = 0.0;
instance uniform float heat = 0.0;
global uniform vec4 fx_light;
global uniform vec4 fx_color;
varying vec3 wn;
varying vec3 wp;

vec3 paint(float v) {
	float x = clamp(v, 0.0, 1.0) * 4.0;
	int i = int(min(floor(x), 3.0));
	return mix(ramp[i], ramp[i + 1], x - float(i));
}

void vertex() {
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = normalize(cross(dFdy(wp), dFdx(wp)));
	vec3 v = normalize(INV_VIEW_MATRIX[3].xyz - wp);
	n = dot(n, v) < 0.0 ? -n : n;
	float key = floor((dot(n, normalize(vec3(0.20, 0.62, 0.76))) * 0.5 + 0.5) * 4.0 + 0.5) / 4.0;
	float t = has_tex ? texture(tex, vec2(UV.x, UV.y)).r : base;
	bool line = has_edge && UV.x > 0.9;
	// On rock, paint below `crack` glows. Shading must not push plain faces down into that range.
	float shaded = max(t * mix(0.02, 1.45, key * key) * depth, crack > 0.0 ? 0.25 : 0.0);
	float value = line ? line_value : (t < crack ? t : shaded);
	vec3 l = fx_light.xyz - wp;
	float fall = fx_light.w / (1.0 + dot(l, l) * 0.035);
	float wash = floor(clamp(dot(n, normalize(l)) * 0.5 + 0.5, 0.0, 1.0) * 3.0 + 0.5) / 3.0 * fall;
	vec3 c = paint(value) * ambient;
	c += paint(value) * fx_color.rgb * wash * 0.75;
	ALBEDO = mix(c, ramp[4] * 1.15, clamp(heat, 0.0, 1.0)) * (line && line_value > 0.9 ? 1.2 : 1.0);
}
