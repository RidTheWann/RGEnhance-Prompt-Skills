shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;
instance uniform float amount = 1.0;

void fragment() {
	ALBEDO = vec3(0.0);
	ALPHA = clamp(pow(abs(dot(NORMAL, VIEW)), 2.2) * amount, 0.0, 1.0);
}
