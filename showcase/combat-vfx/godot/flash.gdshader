// Star card, always facing the camera, full size on its first frame.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled;
#include "energy.gdshaderinc"

instance uniform float heat = 2.0;
instance uniform float erode = 0.0;
instance uniform float seed = 0.0;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * length(MODEL_MATRIX[0].xyz), INV_VIEW_MATRIX[1] * length(MODEL_MATRIX[1].xyz), INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 q = UV * 2.0 - 1.0;
	float a = atan(q.y, q.x);
	float spike = vnoise(vec3(cos(a) * 5.6, sin(a) * 5.6, seed)) * 0.65 + vnoise(vec3(cos(a) * 11.0, sin(a) * 11.0, seed)) * 0.35;
	float reach = 0.10 + pow(smoothstep(0.34, 0.76, spike), 1.6) * 0.88;
	float body = 1.0 - length(q) / reach;
	ALBEDO = heat_color(heat * (0.30 + clamp(body, 0.0, 1.0) * 1.15));
	ALPHA = smoothstep(erode * 0.9, erode * 0.9 + 0.30, body);
}
