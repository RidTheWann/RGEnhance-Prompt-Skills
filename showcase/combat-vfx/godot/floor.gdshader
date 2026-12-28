// UVs are rest positions, so a tile that flies away and returns still matches its neighbours.
shader_type spatial;
#include "energy.gdshaderinc"

void fragment() {
	vec2 q = UV, f = abs(fract(q) - 0.5);
	float gap = 1.0 - smoothstep(0.465, 0.490, max(f.x, f.y));
	float grime = fbm(vec3(q * 0.9, 0.0));
	float val = (0.62 + hash(vec3(floor(q), 2.0)) * 0.30 + grime * 0.42) * (0.32 + gap * 0.68);
	ALBEDO = mix(vec3(0.004, 0.005, 0.012), vec3(0.070, 0.078, 0.128), val * 0.75);
	ROUGHNESS = 0.36 + grime * 0.30;
	SPECULAR = 0.5;
}
