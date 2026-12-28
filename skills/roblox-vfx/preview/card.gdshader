// Painted card or strip. Blending follows Roblox LightEmission: 0 is normal, 1 is additive.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
uniform vec3 ramp[5];
uniform float light = 0.6;
uniform float glow = 1.0;

vec3 paint(float v) {
	float x = clamp(v, 0.0, 1.0) * 4.0;
	int i = int(min(floor(x), 3.0));
	return mix(ramp[i], ramp[i + 1], x - float(i));
}

void fragment() {
	vec4 t = texture(tex, UV);
	float a = t.a * COLOR.a;
	ALBEDO = paint(t.r) * COLOR.rgb * glow * a;
	ALPHA = a * (1.0 - light);
}
