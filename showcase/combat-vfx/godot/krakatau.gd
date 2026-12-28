extends Node3D
## Real-time port of the Blender effect "Letusan Krakatau".
## Every value below is the one in blender/fx_effects.py. Frames are 1/30 s, so retiming means moving frame numbers.
## Record: godot --path . --write-movie out.png --fixed-fps 30 --quit-after 92

const FPS := 30.0
const TOTAL := 92
const HIT := 24.0
const SECOND := 34.0
const HEAL := 72.0
const RADIUS := 3.1

@export var loop := true

var clock := 0.0
var rng := RandomNumberGenerator.new()
var parts := {}
var layers: Array[Dictionary] = []
var tiles: Array[Dictionary] = []
var bursts: Array[Dictionary] = []
var sun: OmniLight3D
var cam: Camera3D


func _ready() -> void:
	rng.seed = 23
	var pack: Node = load("res://assets/krakatau.glb").instantiate()
	for n in pack.get_children():
		parts[String(n.name)] = n
	_stage()
	_tiles()
	_energy()
	_particles()
	pack.queue_free()
	_apply(0.0)


func _process(delta: float) -> void:
	# The small offset keeps float drift from landing a hit one frame late.
	_apply(clock * FPS + 0.01)
	clock += delta
	if loop and clock * FPS >= TOTAL + 20:
		clock = 0.0
		for b in bursts:
			b.fired = false


# ---- curves

func seg(f: float, a: float, b: float) -> float:
	return clampf((f - a) / (b - a), 0.0, 1.0)

func out_expo(x: float) -> float:
	return 1.0 if x >= 1.0 else 1.0 - pow(2.0, -9.0 * clampf(x, 0.0, 1.0))

func out_cubic(x: float) -> float:
	return 1.0 - pow(1.0 - clampf(x, 0.0, 1.0), 3.0)

func out_back(x: float, s := 2.2) -> float:
	var y := clampf(x, 0.0, 1.0) - 1.0
	return 1.0 + (s + 1.0) * y * y * y + s * y * y

func keys(f: float, k: Array) -> float:
	if f <= k[0][0]: return k[0][1]
	for i in range(1, k.size()):
		if f <= k[i][0]:
			return lerpf(k[i - 1][1], k[i][1], (f - k[i - 1][0]) / maxf(k[i][0] - k[i - 1][0], 1e-6))
	return k[-1][1]


# ---- setup

func _mat(path: String, params := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://%s.gdshader" % path)
	for k in params: m.set_shader_parameter(k, params[k])
	return m

func _mesh(mesh: Mesh, mat: Material) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	o.material_override = mat
	o.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	o.visible = false
	add_child(o)
	return o

func _stage() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.010, 0.012, 0.030)
	sky.sky_horizon_color = Color(0.085, 0.13, 0.30)
	sky.ground_horizon_color = Color(0.085, 0.13, 0.30)
	sky.ground_bottom_color = Color(0.01, 0.012, 0.03)
	sky.sky_curve = 0.12
	sky.sun_angle_max = 0.0
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.38, 0.62)
	env.ambient_light_energy = 0.20
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.glow_enabled = true
	env.glow_intensity = 0.42
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.15
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.fog_enabled = true
	env.fog_light_color = Color(0.03, 0.05, 0.13)
	env.fog_density = 0.010
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-52, -38, 0)
	key.light_color = Color(0.62, 0.72, 1.0)
	key.light_energy = 0.42
	key.shadow_enabled = true
	add_child(key)
	sun = OmniLight3D.new()
	sun.position = Vector3(0, 1.6, 0.9)
	sun.light_color = Color(1.0, 0.42, 0.10)
	sun.omni_range = 26.0
	sun.omni_attenuation = 1.4
	add_child(sun)
	cam = Camera3D.new()
	cam.fov = 28.4
	add_child(cam)
	var floor_mat := _mat("floor")
	parts["FloorMat"] = floor_mat
	var fl: MeshInstance3D = parts["Floor"].duplicate()
	fl.material_override = floor_mat
	add_child(fl)
	var rock := StandardMaterial3D.new()
	rock.albedo_color = Color(0.19, 0.195, 0.235)
	rock.roughness = 0.8
	parts["RockMat"] = rock
	var bowl: MeshInstance3D = parts["Bowl"].duplicate()
	bowl.material_override = rock
	add_child(bowl)

func _tiles() -> void:
	for key: String in parts.keys():
		if not key.begins_with("Slab_"): continue
		var o: MeshInstance3D = parts[key].duplicate()
		add_child(o)
		o.set_surface_override_material(0, parts["FloorMat"])
		if o.mesh.get_surface_count() > 1: o.set_surface_override_material(1, parts["RockMat"])
		var home := o.position
		var flat := Vector3(home.x, 0, home.z)
		var out := flat.normalized()
		var k := flat.length() / RADIUS
		tiles.append({node = o, home = home, out = out, k = k, inner = k < 0.52, start = HIT + roundf(k * 2.2),
			amount = clampf(1.25 - absf(k - 0.80) * 2.2, 0.0, 1.0) * rng.randf_range(0.65, 1.25), tilt = 0.80 * rng.randf_range(0.7, 1.25),
			velocity = out * rng.randf_range(1.5, 4.5) + Vector3.UP * 6.2 * rng.randf_range(0.8, 1.7),
			spin = Vector3(rng.randf_range(-7, 7), rng.randf_range(-7, 7), rng.randf_range(-7, 7)), heal = HEAL + rng.randi_range(0, 5)})

func _energy() -> void:
	var wall := _mat("wall")
	var tongue := _mat("wall", {is_ring = false, streak = 3.1, scroll = 2.3, height_var = 0.35})
	for w in [[HIT, 24, 2.25, 3.6, 5, 0.30], [HIT, 30, 1.05, 5.2, 6, 0.36], [SECOND, 26, 1.35, 6.4, 5, 0.30], [SECOND, 22, 0.55, 7.4, 4, 0.34]]:
		var o := _mesh(parts["Wall"].mesh, wall)
		o.set_instance_shader_parameter("seed", rng.randf_range(0, 80))
		layers.append({kind = "wall", node = o, start = w[0], life = float(w[1]), radius = w[2], height = w[3], grow = float(w[4]), erode_from = w[5]})
	for t in [[16, HIT + 1, 24, 2.6, 3.0, 0.42], [9, SECOND, 22, 1.5, 4.4, 0.22]]:
		for i in int(t[0]):
			var o := _mesh(parts["Tongue"].mesh, tongue)
			o.set_instance_shader_parameter("seed", rng.randf_range(0, 80))
			layers.append({kind = "tongue", node = o, start = t[1] + rng.randi_range(0, 4), life = t[2] * rng.randf_range(0.75, 1.0), radius = t[3] * rng.randf_range(0.85, 1.12),
				height = t[4] * rng.randf_range(0.6, 1.15), lean = t[5], angle = TAU * (i + rng.randf_range(0.2, 0.8)) / t[0], width = rng.randf_range(0.9, 1.7)})
	layers.append({kind = "ring", node = _mesh(parts["Ring"].mesh, _mat("ring")), start = HIT, life = 13.0})
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	for q in [[HIT, 4.3, 1.8, 0.95, 1.6], [SECOND, 3.2, 1.8, 1.5, 1.4]]:
		var o := _mesh(quad, _mat("flash"))
		o.position = Vector3(0, q[3], q[4])
		o.set_instance_shader_parameter("seed", rng.randf_range(0, 40))
		layers.append({kind = "flash", node = o, start = q[0], life = 3.0, size = q[1], heat = q[2]})
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	var dark := _mesh(ball, _mat("void"))
	dark.position = Vector3(0, 0.8, 0)
	layers.append({kind = "void", node = dark, start = HIT - 4, life = 4.0, size = 4.2})
	var plane := PlaneMesh.new()
	plane.size = Vector2(14, 14)
	# start, end, reach, rise, cool_from, heat, end_heat, height, cells
	for d in [[4, HIT, 2.5, 16, 60, 1.25, 0.35, 0.012, 1.25], [HIT, 80, 3.0, 2, HIT + 16, 2.0, 0.45, -0.32, 0.85], [HIT, 74, 5.2, 5, HIT + 8, 1.7, 0.25, 0.014, 0.62]]:
		var o := _mesh(plane, _mat("crack", {cells = d[8]}))
		o.position.y = d[7]
		layers.append({kind = "crack", node = o, start = float(d[0]), life = float(d[1] - d[0]), reach = d[2], rise = float(d[3]), cool = float(d[4]), heat = d[5], end_heat = d[6]})

func _curve(points: Array) -> CurveTexture:
	var c := Curve.new()
	c.max_value = 2.0
	for p in points: c.add_point(Vector2(p[0], p[1]))
	var t := CurveTexture.new()
	t.curve = c
	return t

func _alpha_ramp(points: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array(points.map(func(p): return p[0]))
	g.colors = PackedColorArray(points.map(func(p): return Color(1, 1, 1, p[1])))
	var t := GradientTexture1D.new()
	t.gradient = g
	return t

func _burst(at: float, amount: int, life: float, pm: ParticleProcessMaterial, mesh: Mesh, pos: Vector3, explosive := 1.0) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = amount
	p.lifetime = life
	p.one_shot = true
	p.emitting = false
	p.explosiveness = explosive
	p.randomness = 0.4
	p.use_fixed_seed = true
	p.seed = 100 + bursts.size()
	p.process_material = pm
	p.draw_pass_1 = mesh
	p.position = pos
	p.visibility_aabb = AABB(Vector3(-14, -2, -14), Vector3(28, 20, 28))
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p)
	bursts.append({node = p, at = at, fired = false})
	return p

func _comets(at: float, amount: int, life: float, speed: Vector2, spread: float, gravity: float, damp: float, size: Vector2, pos: Vector3, box: float, explosive := 1.0, heat := 1.0) -> void:
	var comet: Mesh = parts["Comet"].mesh.duplicate()
	comet.surface_set_material(0, _mat("comet"))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = Vector3(box, 0.2, box)
	pm.direction = Vector3.UP
	pm.spread = spread
	pm.initial_velocity_min = speed.x
	pm.initial_velocity_max = speed.y
	pm.gravity = Vector3(0, gravity, 0)
	pm.damping_min = damp * 0.8
	pm.damping_max = damp * 1.2
	pm.scale_min = size.x
	pm.scale_max = size.y
	pm.scale_curve = _curve([[0, 1.0], [0.6, 0.8], [1, 0.0]])
	pm.particle_flag_align_y = true
	pm.lifetime_randomness = 0.5
	pm.color_ramp = _alpha_ramp([[0.0, heat], [0.35, heat * 0.72], [1.0, 0.10]])
	_burst(at, amount, life, pm, comet, pos, explosive)

## Anticipation: born on a wide ring, pulled to the centre, brighter as they close in.
func _inflow() -> void:
	var comet: Mesh = parts["Comet"].mesh.duplicate()
	comet.surface_set_material(0, _mat("comet"))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	pm.emission_ring_axis = Vector3.UP
	pm.emission_ring_radius = 5.6
	pm.emission_ring_inner_radius = 3.4
	pm.emission_ring_height = 2.6
	pm.initial_velocity_min = 0.0
	pm.initial_velocity_max = 0.2
	pm.gravity = Vector3(0, -2.4, 0)
	pm.radial_accel_min = -26.0
	pm.radial_accel_max = -20.0
	pm.tangential_accel_min = 5.0
	pm.tangential_accel_max = 8.0
	pm.scale_min = 0.55
	pm.scale_max = 1.1
	pm.scale_curve = _curve([[0, 0.0], [0.25, 1.0], [0.9, 0.8], [1, 0.0]])
	pm.particle_flag_align_y = true
	pm.color_ramp = _alpha_ramp([[0.0, 0.12], [0.6, 0.45], [1.0, 1.0]])
	_burst(2, 60, 0.58, pm, comet, Vector3(0, 0.9, 0), 0.6)


func _particles() -> void:
	# The comet mesh points along +Y after the glTF axis change, so ALIGN_Y puts its head into the velocity.
	_inflow()
	_comets(HIT, 88, 1.0, Vector2(9, 21), 68, -13, 12, Vector2(0.9, 1.7), Vector3(0, 0.5, 0), 0.8)
	_comets(SECOND, 52, 1.05, Vector2(10, 20), 48, -12, 10, Vector2(0.8, 1.5), Vector3(0, 1.4, 0), 0.5)
	_comets(HIT + 20, 46, 1.4, Vector2(1.0, 3.6), 57, 1.4, 0.8, Vector2(0.22, 0.42), Vector3(0, 0.6, 0), 1.6, 0.35, 0.75)
	# Smoke uses the flipbook baked in Blender. Frame follows age, so shape, colour and dissolve are already in the texture.
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	sm.albedo_texture = load("res://assets/puff_8x8.png")
	sm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	sm.billboard_keep_scale = true
	sm.particles_anim_h_frames = 8
	sm.particles_anim_v_frames = 8
	sm.particles_anim_loop = false
	sm.vertex_color_use_as_albedo = true
	sm.proximity_fade_enabled = true
	sm.proximity_fade_distance = 0.5
	for s in [[HIT + 5, 11, 1.25, 1.9, 2.7, 2.3, 0.5, 78.0], [SECOND + 6, 6, 1.15, 1.7, 2.4, 0.8, 2.4, 35.0]]:
		var q := QuadMesh.new()
		q.size = Vector2(1, 1)
		q.material = sm
		var pm := ParticleProcessMaterial.new()
		pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
		pm.emission_ring_axis = Vector3.UP
		pm.emission_ring_radius = s[5]
		pm.emission_ring_inner_radius = s[5] * 0.4
		pm.emission_ring_height = 0.3
		pm.direction = Vector3.UP
		pm.spread = s[7]
		pm.initial_velocity_min = 1.6
		pm.initial_velocity_max = 3.6
		pm.damping_min = 2.6
		pm.damping_max = 3.4
		pm.gravity = Vector3(0, 0.7, 0)
		pm.angle_min = -30
		pm.angle_max = 30
		pm.angular_velocity_min = -14
		pm.angular_velocity_max = 14
		pm.scale_min = s[3]
		pm.scale_max = s[4]
		pm.anim_speed_min = 1.0
		pm.anim_speed_max = 1.0
		pm.color = Color(0.80, 0.74, 0.76)
		_burst(s[0], s[1], s[2], pm, q, Vector3(0, s[6], 0), 0.85)
	for i in 3:
		var pm := ParticleProcessMaterial.new()
		pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		pm.emission_sphere_radius = 0.8
		pm.direction = Vector3.UP
		pm.spread = 54
		pm.initial_velocity_min = 6
		pm.initial_velocity_max = 13
		pm.gravity = Vector3(0, -15, 0)
		pm.angular_velocity_min = -500
		pm.angular_velocity_max = 500
		pm.scale_min = 0.12
		pm.scale_max = 0.38
		pm.scale_curve = _curve([[0, 1], [0.75, 1], [1, 0]])
		var rock: Mesh = parts["Rock_%d" % i].mesh.duplicate()
		rock.surface_set_material(0, parts["RockMat"])
		_burst(HIT, 11, 1.25, pm, rock, Vector3(0, 0.2, 0)).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON


# ---- timeline: a pure function of the frame, so it can be scrubbed, paused or replayed

func _apply(f: float) -> void:
	for b in bursts:
		if not b.fired and f >= b.at:
			b.fired = true
			b.node.restart()
	for t in tiles: _tile(t, f)
	for l in layers:
		var o: MeshInstance3D = l.node
		var x: float = f - l.start
		o.visible = x >= 0.0 and x < l.life
		if o.visible: _layer(l, o, x, x / l.life, f)
	sun.light_energy = keys(f, [[3, 0.0], [HIT - 5, 1.0], [HIT - 4, 0.0], [HIT - 0.02, 0.0], [HIT, 34.0], [HIT + 2, 24.0], [HIT + 8, 11.0],
		[SECOND, 28.0], [SECOND + 3, 18.0], [SECOND + 14, 7.0], [SECOND + 30, 1.0], [88, 0.0]])
	var shake := Vector3.ZERO
	for h in [[HIT, 0.24], [SECOND, 0.15]]:
		if f >= h[0]:
			var a: float = h[1] * exp(-(f - h[0]) / 3.2)
			shake += Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * a
	var drift := smoothstep(0.0, 1.0, f / TOTAL)
	cam.position = Vector3(0.6 + 1.3 * drift, 4.0 + 0.15 * drift, 14.2 - 0.6 * drift) + shake * 0.35
	cam.look_at(Vector3(0, 2.15, 0) + shake * 1.2)

func _tile(t: Dictionary, f: float) -> void:
	var pos: Vector3 = t.home
	var rot := Basis.IDENTITY
	if f >= t.start:
		if t.inner:
			var s: float = (f - t.start) / FPS
			var d := 0.7
			var e := exp(-d * s)
			pos += t.velocity * (1.0 - e) / d + Vector3(0, -13.0, 0) * (s / d - (1.0 - e) / (d * d))
			pos.y = maxf(pos.y, 0.06)
			var spin: Vector3 = t.spin * pow(minf(s, 0.95), 0.9)
			rot = Basis.from_euler(spin)
		else:
			var g := out_back((f - t.start) / 6.0)
			pos += (t.out * 0.42 + Vector3.UP * 0.72) * t.amount * g
			# Lift the inner edge: rotate around the tangent so the tile leans away from the blast.
			rot = Basis(Vector3.UP.cross(t.out).normalized(), t.tilt * t.amount * g)
	var q := smoothstep(0.0, 1.0, (f - t.heal) / 11.0)
	t.node.transform = Transform3D(Basis(rot.get_rotation_quaternion().slerp(Quaternion.IDENTITY, q)), pos.lerp(t.home, q))

func _layer(l: Dictionary, o: MeshInstance3D, x: float, k: float, f: float) -> void:
	match l.kind:
		"wall":
			var g := out_expo((x + 0.7) / l.grow)
			var r: float = l.radius * (0.72 + 0.28 * g) * (1.0 + 0.10 * k)
			o.scale = Vector3(r, l.height * (0.35 + 0.65 * g) * (1.0 + 0.12 * k), r)
			o.rotation.y = 0.5 * k
			_energy_params(o, 2.0 * (1.0 - 0.6 * smoothstep(0.0, 1.0, (k - 0.10) / 0.75)), keys(k, [[0, 0.0], [l.erode_from, 0.10], [1.0, 1.02]]), x / FPS)
		"tongue":
			var g := out_expo((x + 0.8) / 4.0)
			var r: float = l.radius * (0.75 + 0.25 * g)
			o.position = Vector3(cos(l.angle) * r, -0.05, -sin(l.angle) * r)
			o.basis = Basis(Vector3.UP, l.angle - PI / 2) * Basis(Vector3.RIGHT, -l.lean * (0.4 + 0.6 * k)) \
				* Basis.from_scale(Vector3(l.width * (0.55 + 0.45 * g), l.height * (0.25 + 0.75 * g) * (1.0 + 0.2 * k), l.width))
			_energy_params(o, 1.9 * (1.0 - 0.62 * smoothstep(0.0, 1.0, k / 0.85)), keys(k, [[0, 0.0], [0.3, 0.10], [1, 1.05]]), x / FPS)
		"ring":
			var r := 1.5 + 4.5 * out_expo((x + 0.6) / (l.life * 0.75))
			o.position.y = 0.05
			o.scale = Vector3(r, 1, r)
			_energy_params(o, 1.9 * (1.0 - 0.65 * k), pow(k, 1.3), k)
		"flash":
			o.scale = Vector3.ONE * l.size * (1.0 + 0.35 * out_cubic(k))
			_energy_params(o, l.heat * (1.0 - 0.35 * k), maxf(0.0, k * 1.05 - 0.05), k)
		"void":
			o.scale = Vector3.ONE * l.size * (0.7 + 0.3 * out_cubic(k * 2.0))
			o.set_instance_shader_parameter("amount", keys(k, [[0, 0.55], [0.4, 1.0], [1, 1.0]]))
		"crack":
			var c := smoothstep(0.0, 1.0, (f - l.cool) / maxf(1.0, l.start + l.life - l.cool))
			o.set_instance_shader_parameter("reach", l.reach * out_cubic((x + 1.0) / l.rise))
			o.set_instance_shader_parameter("heat", lerpf(l.heat, l.end_heat, pow(c, 0.7)))
			o.set_instance_shader_parameter("erode", keys(c, [[0, 0.0], [0.6, 0.35], [1, 1.0]]))

func _energy_params(o: MeshInstance3D, heat: float, erode: float, age: float) -> void:
	o.set_instance_shader_parameter("heat", heat)
	o.set_instance_shader_parameter("erode", erode)
	o.set_instance_shader_parameter("age", age)
