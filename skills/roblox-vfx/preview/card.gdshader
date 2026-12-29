// Painted card or strip. Blending follows Roblox LightEmission: 0 is normal, 1 is additive.
// Flipbook cells arrive in the custom data: x is the frame, y is how far the next frame has faded in.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_enable;
uniform vec3 ramp[5];
uniform float light = 0.6;
uniform float glow = 1.0;
uniform float grid = 1.0;
uniform float cool = 0.0;      // every pixel loses value with age, see bake_kit.py
varying flat vec2 cell;

vec3 paint(float v) {
	float x = clamp(v, 0.0, 1.0) * 4.0;
	int i = int(min(floor(x), 3.0));
	return mix(ramp[i], ramp[i + 1], x - float(i));
}

vec4 pick(vec2 uv, float frame) {
	vec2 c = vec2(mod(frame, grid), floor(frame / grid));
	return textureLod(tex, (c + clamp(uv, 0.004, 0.996)) / grid, 0.0);
}

void vertex() { cell = INSTANCE_CUSTOM.xy; }

void fragment() {
	vec4 t;
	if (grid > 1.5) {
		t = pick(UV, cell.x);
		if (cell.y > 0.01) { t = mix(t, pick(UV, min(cell.x + 1.0, grid * grid - 1.0)), cell.y); }
	} else {
		t = texture(tex, UV);
	}
	if (grid > 1.5) { t.r = clamp(t.r - cool * pow(cell.x / (grid * grid - 1.0), 1.2), 0.0, 1.0); }
	float a = t.a * COLOR.a;
	ALBEDO = paint(t.r) * COLOR.rgb * glow * a;
	ALPHA = a * (1.0 - light);
}
