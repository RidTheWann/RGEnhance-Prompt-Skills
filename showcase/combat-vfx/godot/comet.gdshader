// Spark mesh for GPUParticles3D. UV.x is 0 at the tail and 1 at the head; COLOR.a carries heat over life.
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
#include "energy.gdshaderinc"

void fragment() {
	float k = UV.x;
	ALBEDO = heat_color(COLOR.a * 2.0 * (0.26 + pow(k, 2.6)));
	ALPHA = pow(k, 0.9) * smoothstep(0.0, 0.18, COLOR.a);
}
