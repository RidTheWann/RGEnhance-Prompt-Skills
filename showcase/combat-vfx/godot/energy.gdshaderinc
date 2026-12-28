// Shared by every energy layer: value noise plus the dark -> deep -> hue -> tint -> core ramp.
float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise(vec3 p) {
	vec3 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
			mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float fbm(vec3 p) {
	return (vnoise(p) + 0.6 * vnoise(p * 2.03 + 7.1) + 0.36 * vnoise(p * 4.1 + 3.7)) / 1.96;
}

vec3 heat_color(float heat) {
	float k = clamp(heat * 0.5, 0.0, 1.0);
	vec3 c = mix(vec3(0.010, 0.002, 0.001), vec3(0.22, 0.010, 0.001), smoothstep(0.0, 0.24, k));
	c = mix(c, vec3(0.95, 0.13, 0.006), smoothstep(0.24, 0.50, k));
	c = mix(c, vec3(1.0, 0.55, 0.06), smoothstep(0.50, 0.76, k));
	c = mix(c, vec3(1.0, 0.96, 0.80), smoothstep(0.76, 0.97, k));
	return c * (0.85 + 6.0 * pow(k, 4.0));
}
