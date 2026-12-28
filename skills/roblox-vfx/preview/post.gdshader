// Impact frames. The picture drops to a few flat values, drawn lines take over, and most of the screen stays dark.
shader_type canvas_item;
uniform sampler2D screen : hint_screen_texture, filter_linear;
uniform sampler2D lines : filter_linear_mipmap;
uniform sampler2D mask : filter_linear;
uniform int style = 0;
uniform vec3 pale;
uniform vec3 hue;
uniform vec3 deep;
uniform vec2 centre = vec2(0.5);
uniform float flip = 0.0;

void fragment() {
	vec3 c = texture(screen, SCREEN_UV).rgb;
	if (style > 0) {
		float l = max(c.r, max(c.g, c.b));
		vec2 u = (SCREEN_UV - centre) * 0.56 + 0.5;
		u.x = mix(u.x, 1.0 - u.x, flip);
		vec4 t = texture(lines, clamp(u, 0.001, 0.999));
		float ink = smoothstep(0.35, 0.55, t.a);
		if (style == 1) {
			c = mix(vec3(0.004, 0.003, 0.008), pale, smoothstep(0.50, 0.62, l));
			c = mix(c, pale * 0.92, ink * (1.0 - smoothstep(0.50, 0.62, l)));
		} else if (style == 2) {
			c = mix(deep * 0.35, hue, smoothstep(0.30, 0.42, l));
			c = mix(c, pale, smoothstep(0.72, 0.84, l));
			c = mix(c, vec3(0.004, 0.003, 0.008), ink);
		} else {
			c = mix(vec3(0.004, 0.003, 0.008), hue, smoothstep(0.42, 0.52, l));
			c = mix(c, pale, smoothstep(0.80, 0.90, l));
		}
	}
	COLOR = vec4(c, 1.0);
}
