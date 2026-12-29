extends Node3D
## Plays a kit spec the way the Roblox player does, on a neutral stage with two mannequins.
##
##   godot --path preview -- kit=/abs/kits/blaze/kit.json
##   godot --path preview --write-movie /abs/out/f.png --fixed-fps 30 --quit-after 171 -- kit=/abs/kits/blaze/kit.json
##
##   godot --path preview --write-movie /abs/out/f.png --fixed-fps 30 --quit-after 4 -- kit=/abs/kits/blaze/kit.json pick=62,122,134,150
##   ... stage=day view=play   shows the same move in daylight from the camera behind the player
##
## Everything is a pure function of the frame number, so from=N starts anywhere and pick=... writes only those frames.

const LN2 := 0.69314718
const RAMPS := {
	"fire": "2a0703 8f1d06 f0560f ffb545 fff0c9", "ice": "0b1a3a 1f5fa8 5fb9ee b9ebff f4fdff", "crimson": "1c0207 6d0716 d9172f ff8585 fff0ec",
	"lightning": "120a33 4a2bb8 8f78ff cfc4ff fbf9ff", "water": "041c2c 0b5f86 1ea7bf 8fe6e2 f1fffb", "wind": "0c2420 2b7a63 7fcfa6 cdf4d8 fafff6",
	"earth": "1d120a 5c3a1e a8753c e0bb7c fff3d8", "dark": "06030d 23103f 5a2a92 a274d8 eadcff", "holy": "3a2405 a56a10 f2bb3d ffe59a fffbea",
	"arcane": "1b0630 6a1590 cf3fd0 ff9be6 fff1fb", "poison": "0d1a04 33680c 82c91e d2f26b fbffe3", "ink": "020204 0c0c12 1c1c26 50505e c9c9d2",
	"steel": "0a0c14 2a3044 6f7c9c c4cfe4 ffffff", "body": "0a0c18 1b2036 39415f 6d7798 c8d0e8", "body2": "0c0a14 262236 4a4462 827a9c d8d2ea",
}

var kit: Dictionary
var root_dir: String
var clock := 0.0
var picks: PackedStringArray = []
var tick := 0
var rng := RandomNumberGenerator.new()
var layers: Array[Dictionary] = []
var textures := {}
var meshes := {}
var cam: Camera3D
var floor_mat: ShaderMaterial
var post: ShaderMaterial
var actors := {}
var poses: Dictionary
var flips: Dictionary
var lamps: Array[Dictionary] = []
var env: Environment
var moon: DirectionalLight3D
var day := false
var play_view := false


func _ready() -> void:
	var args := {}
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		if kv.size() == 2: args[kv[0]] = kv[1]
	var path: String = args.get("kit", ProjectSettings.globalize_path("res://").path_join("../kits/blaze/kit.json"))
	kit = JSON.parse_string(FileAccess.get_file_as_string(path))
	root_dir = path.get_base_dir().path_join("../..").simplify_path()
	clock = float(args.get("from", "0"))
	get_viewport().scaling_3d_scale = float(args.get("scale", "1"))    # scale=0.5 renders drafts about three times faster
	if args.has("pick"):
		picks = args.pick.split(",")
		clock = float(picks[0])
	day = args.get("stage", "") == "day"
	play_view = args.get("view", "") == "play"
	rng.seed = int(kit.get("seed", 7))
	poses = JSON.parse_string(FileAccess.get_file_as_string("res://poses.json"))
	flips = JSON.parse_string(FileAccess.get_file_as_string(root_dir.path_join("assets/flipbooks/index.json")))
	_load_meshes()
	_stage()
	for name in kit.get("actors", {}): _actor(name, kit.actors[name])
	for l in kit.layers: _add(l)
	_apply(clock)


func _process(_delta: float) -> void:
	if picks.size() > 0:
		_apply(float(picks[mini(tick, picks.size() - 1)]))
		tick += 1
		return
	_apply(clock)
	clock += 1.0 if Engine.get_write_movie_path() != "" else _delta * float(kit.fps)
	if clock >= unwarp(float(kit.length)) + 24.0: clock = 0.0


# ---- helpers

func warp(shown: float) -> float:
	## Kit frame on screen at playback frame `shown`. A stop is [frame, frames held, frames of slow motion, its rate].
	var late := 0.0
	for s in kit.get("stops", []):
		var past: float = shown - s[0] - late
		if past <= 0.0: break
		var slow: float = s[2] if s.size() > 2 else 0.0
		var rate: float = s[3] if s.size() > 3 else 1.0
		if past <= s[1]: return s[0]
		if past <= s[1] + slow: return s[0] + (past - s[1]) * rate
		late += s[1] + slow * (1.0 - rate)
	return shown - late

func unwarp(f: float) -> float:
	## First playback frame that shows kit frame f.
	var late := 0.0
	for s in kit.get("stops", []):
		var past: float = f - s[0]
		if past <= 0.0: break
		var slow: float = s[2] if s.size() > 2 else 0.0
		var rate: float = s[3] if s.size() > 3 else 1.0
		if past < slow * rate: return s[0] + late + s[1] + past / rate
		late += s[1] + slow * (1.0 - rate)
	return f + late

func freeze(shown: float) -> float:
	## 1 at the start of a hit-stop, falling to 0 at its end.
	var late := 0.0
	for s in kit.get("stops", []):
		var past: float = shown - s[0] - late
		if past < 0.0: break
		if past < s[1]: return 1.0 - past / float(s[1])
		var slow: float = s[2] if s.size() > 2 else 0.0
		late += s[1] + slow * (1.0 - (float(s[3]) if s.size() > 3 else 1.0))
	return 0.0

func wave1(t: float, lane: int) -> float:
	## Smooth noise in -1..1. Shake made from white noise buzzes, this one swings.
	var i := floorf(t)
	var u := t - i
	u = u * u * (3.0 - 2.0 * u)
	var a := fposmod(sin((i + lane * 57.0) * 127.1) * 43758.5453, 1.0)
	var b := fposmod(sin((i + 1.0 + lane * 57.0) * 127.1) * 43758.5453, 1.0)
	return lerpf(a, b, u) * 2.0 - 1.0

func seq(points: Variant, x: float) -> float:
	if points is float or points is int: return float(points)
	if x <= points[0][0]: return points[0][1]
	for i in range(1, points.size()):
		if x <= points[i][0]:
			var a: Array = points[i - 1]
			var b: Array = points[i]
			return lerpf(a[1], b[1], (x - a[0]) / maxf(b[0] - a[0], 1e-6))
	return points[-1][1]

func tint(points: Variant, x: float) -> Color:
	if points == null: return Color.WHITE
	if x <= points[0][0]: return Color(points[0][1]).srgb_to_linear()
	for i in range(1, points.size()):
		if x <= points[i][0]:
			return Color(points[i - 1][1]).srgb_to_linear().lerp(Color(points[i][1]).srgb_to_linear(), (x - points[i - 1][0]) / maxf(points[i][0] - points[i - 1][0], 1e-6))
	return Color(points[-1][1]).srgb_to_linear()

func v3(a: Variant) -> Vector3:
	return Vector3(a[0], a[1], a[2])

func pick(a: Variant) -> float:
	return float(a) if a is float or a is int else rng.randf_range(a[0], a[1])

func ramp_of(el: String) -> PackedVector3Array:
	var out := PackedVector3Array()
	var text: String = kit.get("ramps", {}).get(el, RAMPS.get(el, ""))
	for h in text.replace("#", "").replace(",", " ").split(" ", false):
		var c := Color(h).srgb_to_linear()
		out.append(Vector3(c.r, c.g, c.b))
	return out

func texture(name: String) -> ImageTexture:
	if not textures.has(name):
		var folder := "assets/flipbooks/%s.png" % name.trim_prefix("flip/") if name.begins_with("flip/") else "assets/textures/%s.png" % name
		var im := Image.load_from_file(root_dir.path_join(folder))
		im.generate_mipmaps()
		textures[name] = ImageTexture.create_from_image(im)
	return textures[name]

func material(l: Dictionary, order: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://card.gdshader")
	m.set_shader_parameter("tex", texture(l.tex))
	m.set_shader_parameter("ramp", ramp_of(l.el))
	m.set_shader_parameter("light", float(l.get("light", 0.6)))
	m.set_shader_parameter("glow", float(l.get("glow", 1.0)))
	m.set_shader_parameter("cool", float(l.get("cool", 0.0)))
	m.set_shader_parameter("grid", float(flips[l.tex.trim_prefix("flip/")].grid) if l.tex.begins_with("flip/") else 1.0)
	m.render_priority = clampi(order - 60 + int(l.get("z", 0)) * 8, -128, 127)
	return m

func solid(tex: String, el: String, value := 0.5, edge := false, ambient := 0.55) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://solid.gdshader")
	m.set_shader_parameter("ramp", ramp_of(el))
	m.set_shader_parameter("base", value)
	m.set_shader_parameter("has_edge", edge)
	m.set_shader_parameter("ambient", ambient)
	if tex != "":
		m.set_shader_parameter("tex", texture(tex))
		m.set_shader_parameter("has_tex", true)
	return m


# ---- stage and mannequins

func _load_meshes() -> void:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	doc.append_from_file(root_dir.path_join("assets/meshes/kit_meshes.glb"), st)
	for n in doc.generate_scene(st).get_children():
		meshes[String(n.name)] = {mesh = n.mesh, at = n.position}

func _stage() -> void:
	## A neutral night courtyard. Stone relief and broken pillars show what the light of a move does to a place.
	env = Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := ProceduralSkyMaterial.new()
	sky.sky_top_color = Color(0.030, 0.036, 0.075)
	sky.sky_horizon_color = Color(0.105, 0.150, 0.290)
	sky.ground_horizon_color = Color(0.105, 0.150, 0.290)
	sky.ground_bottom_color = Color(0.02, 0.024, 0.05)
	sky.sky_curve = 0.16
	sky.sun_angle_max = 0.0
	env.sky = Sky.new()
	env.sky.sky_material = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.36, 0.44, 0.78)
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.fog_enabled = true
	env.fog_light_color = Color(0.070, 0.105, 0.215)
	env.fog_density = 0.0085
	env.fog_sky_affect = 0.0
	env.glow_enabled = true
	env.glow_normalized = false
	for i in 7: env.set_glow_level(i, [0.0, 0.5, 0.9, 0.8, 0.5, 0.25, 0.08][i])
	env.glow_intensity = 0.30
	env.glow_strength = 0.95
	env.glow_bloom = 0.0
	env.glow_hdr_threshold = 1.0
	env.glow_hdr_scale = 1.6
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	moon = DirectionalLight3D.new()
	moon.rotation_degrees = Vector3(-34, -142, 0)
	moon.light_color = Color(0.56, 0.68, 1.0)
	moon.shadow_enabled = true
	moon.directional_shadow_max_distance = 70.0
	add_child(moon)
	var fl := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(400, 400)
	fl.mesh = plane
	floor_mat = ShaderMaterial.new()
	floor_mat.shader = load("res://floor.gdshader")
	fl.material_override = floor_mat
	add_child(fl)
	if day:
		sky.sky_top_color = Color(0.20, 0.42, 0.80)
		sky.sky_horizon_color = Color(0.62, 0.76, 0.90)
		sky.ground_horizon_color = sky.sky_horizon_color
		sky.ground_bottom_color = Color(0.35, 0.40, 0.42)
		env.ambient_light_color = Color(0.72, 0.80, 0.95)
		env.fog_light_color = Color(0.50, 0.62, 0.76)
		env.fog_density = 0.003
		moon.light_color = Color(1.0, 0.95, 0.86)
		floor_mat.set_shader_parameter("bright", 3.6)
	_ruins()
	cam = Camera3D.new()
	cam.near = 0.2
	add_child(cam)
	var layer := CanvasLayer.new()
	var rect := ColorRect.new()
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	post = ShaderMaterial.new()
	post.shader = load("res://post.gdshader")
	post.set_shader_parameter("lines", texture("hits/impact_frame"))
	rect.material = post
	layer.add_child(rect)
	add_child(layer)

func _ruins() -> void:
	var r := RandomNumberGenerator.new()
	r.seed = 5
	var stone := StandardMaterial3D.new()
	stone.albedo_color = Color(0.30, 0.32, 0.40)
	stone.roughness = 0.9
	for i in 15:
		var a := TAU * (i + r.randf_range(-0.2, 0.2)) / 15.0
		var at := Vector3(cos(a), 0, sin(a)) * r.randf_range(30.0, 40.0) + Vector3(0, 0, -10)
		if at.x > 14.0: continue        # the camera side stays open
		var h := r.randf_range(4.0, 17.0)
		var y := 0.0
		while y < h:
			var b := BoxMesh.new()
			b.size = Vector3(3.0, 1.9, 3.0) * r.randf_range(0.92, 1.04)
			var o := MeshInstance3D.new()
			o.mesh = b
			o.material_override = stone
			o.position = at + Vector3(r.randf_range(-0.12, 0.12), y + 0.95, r.randf_range(-0.12, 0.12))
			o.rotation.y = r.randf_range(-0.12, 0.12) + a
			add_child(o)
			y += 1.95
		for j in 3:
			var c := MeshInstance3D.new()
			c.mesh = meshes["rock_%d" % r.randi_range(0, 4)].mesh
			c.material_override = stone
			c.position = at + Vector3(r.randf_range(-4, 4), 0.3, r.randf_range(-4, 4))
			c.scale = Vector3.ONE * r.randf_range(1.0, 3.2)
			c.rotation.y = r.randf() * TAU
			add_child(c)

func _box(parent: Node3D, pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var b := BoxMesh.new()
	b.size = size
	var o := MeshInstance3D.new()
	o.mesh = b
	o.position = pos
	o.material_override = mat
	parent.add_child(o)
	return o

func _joint(parent: Node3D, pos: Vector3) -> Node3D:
	var j := Node3D.new()
	j.position = pos
	parent.add_child(j)
	return j

func _actor(name: String, spec: Dictionary) -> void:
	var m := solid("", spec.get("skin", "body"), 0.62, false, 0.75)
	var dark := solid("", spec.get("skin", "body"), 0.36, false, 0.75)
	var r := _joint(self, Vector3.ZERO)
	var hip := _joint(r, Vector3(0, 2.75, 0))
	_box(hip, Vector3(0, 0.05, 0), Vector3(1.15, 0.55, 0.72), dark)
	var torso := _joint(hip, Vector3(0, 0.25, 0))
	_box(torso, Vector3(0, 0.42, 0), Vector3(1.10, 0.85, 0.70), m)
	_box(torso, Vector3(0, 1.22, 0), Vector3(1.50, 0.86, 0.80), m)
	var head := _joint(torso, Vector3(0, 1.72, 0))
	_box(head, Vector3(0, 0.46, -0.02), Vector3(0.80, 0.86, 0.82), m)
	var j := {root = r, hip = hip, torso = torso, head = head}
	for s in [["l", -1.0], ["r", 1.0]]:
		var ua := _joint(torso, Vector3(0.95 * s[1], 1.45, 0))
		_box(ua, Vector3(0, -0.48, 0), Vector3(0.44, 1.10, 0.46), m)
		var fa := _joint(ua, Vector3(0, -1.02, 0))
		_box(fa, Vector3(0, -0.46, 0), Vector3(0.38, 1.02, 0.40), dark)
		var th := _joint(hip, Vector3(0.33 * s[1], -0.10, 0))
		_box(th, Vector3(0, -0.62, 0), Vector3(0.54, 1.30, 0.60), m)
		var sh := _joint(th, Vector3(0, -1.28, 0))
		_box(sh, Vector3(0, -0.60, 0), Vector3(0.46, 1.22, 0.50), dark)
		_box(sh, Vector3(0, -1.26, -0.12), Vector3(0.48, 0.22, 0.86), dark)
		j[s[0] + "a"] = ua
		j[s[0] + "f"] = fa
		j[s[0] + "l"] = th
		j[s[0] + "s"] = sh
	if spec.get("sword", false):
		var h := _joint(j.rf, Vector3(0, -1.0, 0))
		var parts := {"katana_blade": solid("", "steel", 0.72, true, 0.95), "katana_guard": solid("", "holy", 0.5), "katana_grip": solid("", "ink", 0.7)}
		for p in parts:
			var o := MeshInstance3D.new()
			o.mesh = meshes[p].mesh
			o.material_override = parts[p]
			o.position = Vector3(0, 0.55, 0)
			h.add_child(o)
		j["sw"] = h
		j["blade"] = h.get_child(0)
		var sheath := MeshInstance3D.new()
		sheath.mesh = meshes["katana_sheath"].mesh
		sheath.material_override = solid("", "ink", 0.9)
		sheath.position = Vector3(-0.62, 0.15, 0.1)
		sheath.rotation_degrees = Vector3(112, 0, 0)
		hip.add_child(sheath)
	actors[name] = {joints = j, spec = spec, mats = [m, dark]}

func _pose_at(spec: Dictionary, f: float) -> Dictionary:
	## Poses hold until the next key, then travel for `take` frames. That pause is what makes the next move read as a snap.
	var keys: Array = spec.poses
	var out := {}
	var cur: Dictionary = poses[keys[0][1]]
	for k in keys:
		if f < k[0]: break
		var target: Dictionary = poses[k[1]]
		var x := clampf((f - k[0] + 1.0) / maxf(k[2], 1.0), 0.0, 1.0)
		var e := 1.0 - pow(1.0 - x, 3.0) if k[2] <= 5.0 else x * x * (3.0 - 2.0 * x)
		var mix := {}
		for part in ["hip", "torso", "head", "la", "lf", "ra", "rf", "ll", "ls", "rl", "rs", "sw"]:
			var a: Array = cur.get(part, [0, 0, 0])
			var b: Array = target.get(part, [0, 0, 0])
			mix[part] = [lerpf(a[0], b[0], e), lerpf(a[1], b[1], e), lerpf(a[2], b[2], e)]
		mix["y"] = lerpf(cur.get("y", 0.0), target.get("y", 0.0), e)
		mix["blade"] = target.get("blade", 1.0) if x > 0.3 else cur.get("blade", 1.0)
		cur = mix
	out = cur
	return out

func _move_actor(a: Dictionary, f: float, jolt := Vector3.ZERO, tone := -1.0) -> void:
	## `jolt` rattles a struck body inside a hit-stop, `tone` turns it into a flat silhouette on an impact frame.
	var p := _pose_at(a.spec, f)
	for part in ["hip", "torso", "head", "la", "lf", "ra", "rf", "ll", "ls", "rl", "rs", "sw"]:
		if a.joints.has(part):
			var r: Array = p.get(part, [0, 0, 0])
			a.joints[part].basis = Basis.from_euler(Vector3(deg_to_rad(r[0]), deg_to_rad(r[1]), deg_to_rad(r[2])))
	a.joints.hip.position.y = 2.75 + p.get("y", 0.0)
	var at := Vector3.ZERO
	var path: Array = a.spec.path
	at = Vector3(seq(path.map(func(k): return [k[0], k[1]]), f), seq(path.map(func(k): return [k[0], k[2]]), f), seq(path.map(func(k): return [k[0], k[3]]), f))
	a.joints.root.position = at + jolt
	a.joints.root.rotation.y = deg_to_rad(seq(a.spec.get("yaw", 0.0), f))
	if a.joints.has("blade"): a.joints.blade.visible = p.get("blade", 1.0) > 0.5
	for j in a.joints.values():
		for c in j.get_children():
			if c is MeshInstance3D:
				c.set_instance_shader_parameter("heat", seq(a.spec.get("heat", 0.0), f))
				c.set_instance_shader_parameter("flat_tone", tone)


# ---- layers

func _add(l: Dictionary) -> void:
	var e := {spec = l, order = layers.size()}
	match l.t:
		"burst", "card": _add_cards(e)
		"beam": _add_beams(e)
		"ribbon": _add_ribbon(e)
		"solid": _add_solid(e)
		"debris": _add_debris(e)
		"light": _add_lamp(e)
		"bolt": _add_bolt(e)
	layers.append(e)

func _waves(l: Dictionary) -> Array:
	return l.waves if l.has("waves") else [[l.f, l.get("n", 1)]]

func _shape(l: Dictionary, i: int, n: int) -> Array:
	## Position offset and outward direction for one particle.
	var s: Array = l.get("shape", ["point"])
	var a := rng.randf() * TAU
	match s[0]:
		"ring":
			a = TAU * (i + rng.randf_range(0.0, 0.9)) / n
			return [Vector3(cos(a) * s[1], rng.randf() * (s[2] if s.size() > 2 else 0.0), sin(a) * s[1]), Vector3(cos(a), 0, sin(a))]
		"disc":
			var r: float = s[1] * sqrt(rng.randf())
			return [Vector3(cos(a) * r, 0, sin(a) * r), Vector3(cos(a), 0, sin(a))]
		"sphere":
			var d := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
			return [d * s[1], d]
		"line":
			var k := clampf((i + 0.5 + rng.randf_range(-0.35, 0.35)) / n, 0.0, 1.0)
			return [v3(s[1]).lerp(v3(s[2]), k), Vector3.UP]
		"box":
			return [Vector3(rng.randf_range(-1, 1) * s[1], rng.randf_range(-1, 1) * s[2], rng.randf_range(-1, 1) * s[3]), Vector3.UP]
	var d := Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized()
	return [Vector3.ZERO, d]

func _cone(axis: Vector3, spread: float) -> Vector3:
	var t := axis.cross(Vector3.RIGHT if absf(axis.x) < 0.9 else Vector3.UP).normalized()
	var b := axis.cross(t)
	var z := cos(deg_to_rad(spread) * sqrt(rng.randf()))
	var a := rng.randf() * TAU
	return (axis * z + (t * cos(a) + b * sin(a)) * sqrt(maxf(0.0, 1.0 - z * z))).normalized()

func _add_cards(e: Dictionary) -> void:
	var l: Dictionary = e.spec
	var list := []
	for w in _waves(l):
		for i in int(w[1]):
			var s := _shape(l, i, int(w[1]))
			var d: Variant = l.get("dir", [0, 1, 0])
			var dir: Vector3
			if d is String: dir = s[1] if d == "out" else -s[1]
			else: dir = v3(d).normalized()
			if l.has("rise"): dir = (dir + Vector3.UP * pick(l.rise)).normalized()
			if float(l.get("spread", 0.0)) > 0.0: dir = _cone(dir, l.spread)
			list.append({f = float(w[0]) + (float(rng.randi_range(0, int(l.loose))) if l.has("loose") else 0.0) + i * float(l.get("march", 0.0)), at = v3(l.get("at", [0, 0, 0])) + s[0], dir = dir, speed = pick(l.get("speed", 0.0)),
				life = pick(l.life), size = pick(l.get("vary", 1.0)), rot = deg_to_rad(pick(l.get("rot", 0.0))), spin = deg_to_rad(pick(l.get("spin", 0.0))), start = rng.randf()})
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = list.size()
	for p in list: p.s = unwarp(p.f)
	var o := MultiMeshInstance3D.new()
	o.multimesh = mm
	o.material_override = material(l, e.order)
	o.custom_aabb = AABB(Vector3(-80, -20, -80), Vector3(160, 80, 160))
	add_child(o)
	e.merge({list = list, mm = mm, node = o})

func _draw_cards(e: Dictionary, f: float, shown: float) -> void:
	## A layer marked `free` keeps flying while a hit-stop holds everything else.
	var l: Dictionary = e.spec
	var free: bool = l.get("free", false)
	var mm: MultiMesh = e.mm
	var face: String = l.get("face", "cam")
	var acc := v3(l.get("acc", [0, 0, 0]))
	var k := maxf(float(l.get("drag", 0.0)) * LN2, 1e-4)
	var any := false
	var cb := cam.global_basis
	for i in e.list.size():
		var p: Dictionary = e.list[i]
		var age: float = shown - p.s if free else f - p.f
		if age < 0.0 or age >= p.life:
			mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO))
			mm.set_instance_color(i, Color(0, 0, 0, 0))
			continue
		any = true
		var t: float = age / float(kit.fps)
		var x: float = age / p.life
		var g := exp(-k * t)
		var pos: Vector3 = p.at + p.dir * p.speed * (1.0 - g) / k + acc * (t / k - (1.0 - g) / (k * k))
		var vel: Vector3 = p.dir * p.speed * g + acc * (1.0 - g) / k
		if l.has("floor"): pos.y = maxf(pos.y, float(l.floor))
		var size: float = seq(l.size, x) * p.size
		var rot: float = p.rot + p.spin * t
		var b: Basis
		match face:
			"vel":
				var up: Vector3 = vel.normalized() if vel.length() > 0.01 else p.dir
				var side := up.cross(cam.global_position - pos).normalized()
				b = Basis(side, up, side.cross(up))
			"up":
				var fwd := cam.global_position - pos
				fwd.y = 0.0
				fwd = fwd.normalized()
				b = Basis(Vector3.UP.cross(fwd), Vector3.UP, fwd)
			"flat":
				var n: Vector3 = p.dir
				var ref := Vector3.FORWARD if absf(n.y) > 0.9 else Vector3.UP
				var right := ref.cross(n).normalized()
				b = Basis(right, n.cross(right), n) * Basis(Vector3.BACK, rot)
			_:
				b = cb * Basis(Vector3.BACK, rot)
		if face == "up" and l.has("foot"): pos.y += size * 0.5
		mm.set_instance_transform(i, Transform3D(b.scaled_local(Vector3(size * (-1.0 if l.get("mirror", false) and i % 2 == 1 else 1.0), size, 1.0)), pos))
		var c := tint(l.get("tint"), x)
		c.a = seq(l.get("fade", [[0, 1], [0.6, 1], [1, 0]]), x)
		mm.set_instance_color(i, c)
		if l.tex.begins_with("flip/"):
			var info: Dictionary = flips[l.tex.trim_prefix("flip/")]
			var at: float = fposmod(p.start * info.frames + age, info.frames) if info.loop else minf(x, 0.9999) * info.frames
			mm.set_instance_custom_data(i, Color(floorf(at), fposmod(at, 1.0) if l.get("blend", info.grid > 4 or p.life > info.frames * 1.3) else 0.0, 0, 0))
	e.node.visible = any

func _polar(p: Variant, i: int, n: int, jitter: Array) -> Vector3:
	if p is Array: return v3(p)
	var a := deg_to_rad(float(p.get("a", 0.0)) + float(p.get("span", 360.0)) * (i + jitter[0]) / n)
	var r: float = float(p.r) * (1.0 + jitter[1])
	var at := v3(p.get("at", [0, 0, 0]))
	return at + Vector3(cos(a) * r, float(p.get("y", 0.0)) * (1.0 + jitter[2]), sin(a) * r)

func _add_beams(e: Dictionary) -> void:
	var l: Dictionary = e.spec
	var list := []
	var total := 0
	for w in _waves(l): total += int(w[1])
	var i := 0
	var rough: float = l.get("rough", 0.12)
	for w in _waves(l):
		for j in int(w[1]):
			# Golden-angle order spreads every wave around the ring instead of filling it like a clock.
			var slot := fposmod(i * 0.618034, 1.0) * total if l.get("scatter", true) else float(i)
			var js := [rng.randf_range(-0.3, 0.3), rng.randf_range(-rough, rough), rng.randf_range(-rough, rough)]
			list.append({f = float(w[0]), slot = slot, j = js, w = rng.randf_range(0.65, 1.25) if total > 1 else 1.0, u = rng.randf(), life = pick(l.life)})
			i += 1
	var o := MeshInstance3D.new()
	o.mesh = ArrayMesh.new()
	o.material_override = material(l, e.order)
	o.custom_aabb = AABB(Vector3(-80, -20, -80), Vector3(160, 90, 160))
	add_child(o)
	e.merge({list = list, node = o, total = total})

func _strip(st: Dictionary, pts: PackedVector3Array, widths: PackedFloat32Array, us: PackedFloat32Array, cols: PackedColorArray, upright: bool) -> void:
	var base: int = st.v.size()
	for i in pts.size():
		var d := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		var turn := d.cross((cam.global_position - pts[i]).normalized())
		# A strip that points at the camera thins out, so a turn reads as a brush lifting instead of a hard fold.
		var side := turn.normalized() * widths[i] * 0.5 * smoothstep(0.0, 0.55, turn.length())
		st.v.append(pts[i] - side)
		st.v.append(pts[i] + side)
		if upright:
			st.uv.append(Vector2(0, 1.0 - us[i]))
			st.uv.append(Vector2(1, 1.0 - us[i]))
		else:
			st.uv.append(Vector2(us[i], 1))
			st.uv.append(Vector2(us[i], 0))
		st.c.append(cols[i])
		st.c.append(cols[i])
		if i > 0:
			var k := base + i * 2
			st.i.append_array(PackedInt32Array([k - 2, k - 1, k, k - 1, k + 1, k]))

func _commit(o: MeshInstance3D, st: Dictionary) -> void:
	var m: ArrayMesh = o.mesh
	m.clear_surfaces()
	o.visible = st.i.size() > 0
	if not o.visible: return
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = st.v
	arr[Mesh.ARRAY_TEX_UV] = st.uv
	arr[Mesh.ARRAY_COLOR] = st.c
	arr[Mesh.ARRAY_INDEX] = st.i
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)

func _new_strip() -> Dictionary:
	return {v = PackedVector3Array(), uv = PackedVector2Array(), c = PackedColorArray(), i = PackedInt32Array()}

func _draw_beams(e: Dictionary, f: float) -> void:
	var l: Dictionary = e.spec
	var st := _new_strip()
	var seg := int(l.get("segments", 20))
	for p in e.list:
		var age: float = f - p.f
		if age < 0.0 or age >= p.life: continue
		var x: float = age / p.life
		var js: Array = p.j
		if l.get("flicker", 0) > 0:
			var r := RandomNumberGenerator.new()
			r.seed = hash([p.slot, int(age / float(l.flicker)), e.order])
			js = [r.randf_range(-0.4, 0.4), r.randf_range(-0.3, 0.3), r.randf_range(-0.05, 0.05)]
		var a := _polar(l.from, 0, 1, js) if l.from is Array else _polar(l.from, 0, e.total, [p.slot + js[0], js[1], js[2]])
		var b := _polar(l.to, 0, 1, js) if l.to is Array else _polar(l.to, 0, e.total, [p.slot + js[0], js[1], js[2]])
		var out := (a - v3(l.get("axis", [0, 0, 0])))
		out.y = 0.0
		out = out.normalized() if out.length() > 0.01 else Vector3.RIGHT
		var c0: Array = l.get("c0", [0, 0])
		var c1: Array = l.get("c1", [0, 0])
		var p1: Vector3 = a + out * c0[0] + Vector3.UP * c0[1] if l.has("c0") else a.lerp(b, 0.33)
		var p2: Vector3 = b + out * c1[0] + Vector3.UP * c1[1] if l.has("c1") else a.lerp(b, 0.67)
		var pull: float = seq(l.get("open", 1.0), x)
		var pts := PackedVector3Array()
		var ws := PackedFloat32Array()
		var us := PackedFloat32Array()
		var cs := PackedColorArray()
		var head := clampf((age + 1.0) / maxf(float(l.get("grow", 1.0)), 1.0), 0.0, 1.0)
		head = 1.0 - pow(1.0 - head, 2.0)
		var tail := clampf((age - (p.life - float(l.get("drain", 0.0)))) / maxf(float(l.get("drain", 1.0)), 1.0), 0.0, 1.0) if l.has("drain") else 0.0
		var col := tint(l.get("tint"), x)
		var alpha: float = seq(l.get("fade", [[0, 1], [0.6, 1], [1, 0]]), x)
		var len := a.distance_to(b)
		for i in seg + 1:
			var t := lerpf(tail, head, float(i) / seg)
			var q := a.bezier_interpolate(p1, p2, b, t)
			if l.has("open"):
				var ax := v3(l.get("axis", [0, 0, 0]))
				q = Vector3(ax.x + (q.x - ax.x) * pull, q.y * pull, ax.z + (q.z - ax.z) * pull)
			pts.append(q)
			var end := smoothstep(0.0, 1.0, minf(float(i), float(seg - i)) / maxf(1.0, seg * 0.30)) if l.get("taper", true) else 1.0
			ws.append(lerpf(l.w[0], l.w[1], t) * p.w * seq(l.get("wide", 1.0), x) * maxf(end, 0.05))
			us.append((t * len / float(l.tile) if l.has("tile") else t) - float(l.get("scroll", 0.0)) * age / float(kit.fps) + (p.u if l.has("tile") else 0.0))
			col.a = alpha
			cs.append(col)
		_strip(st, pts, ws, us, cs, l.get("upright", false))
	_commit(e.node, st)

func _add_bolt(e: Dictionary) -> void:
	## Lightning. One channel is drawn once and lit again by every stroke. Only the leader and the first stroke branch.
	var l: Dictionary = e.spec
	var a := v3(l.from)
	var b := v3(l.to)
	var main := _jag(a, b, float(l.get("rough", 0.16)), 4)
	var twigs := []
	for i in int(l.get("branches", 4)):
		var k := rng.randi_range(2, main.size() - 4)
		var d: Vector3 = (b - a).normalized()
		var side := d.cross(Vector3(rng.randfn(), rng.randfn(), rng.randfn())).normalized()
		var reach := a.distance_to(b) * rng.randf_range(0.14, 0.34)
		twigs.append({at = float(k) / (main.size() - 1), pts = _jag(main[k], main[k] + (d * 0.75 + side).normalized() * reach, 0.24, 3)})
	var o := MeshInstance3D.new()
	o.mesh = ArrayMesh.new()
	o.material_override = material(l, e.order)
	o.custom_aabb = AABB(Vector3(-80, -20, -80), Vector3(160, 120, 160))
	add_child(o)
	e.merge({main = main, twigs = twigs, node = o})

func _jag(a: Vector3, b: Vector3, rough: float, levels: int) -> PackedVector3Array:
	var p := PackedVector3Array([a, b])
	for _k in levels:
		var q := PackedVector3Array([p[0]])
		for i in range(1, p.size()):
			var d := p[i] - p[i - 1]
			var side := d.cross(Vector3(rng.randfn(), rng.randfn(), rng.randfn())).normalized()
			q.append((p[i] + p[i - 1]) * 0.5 + side * d.length() * rough * rng.randf_range(-1.0, 1.0))
			q.append(p[i])
		p = q
	return p

func bolt_light(l: Dictionary, f: float) -> Array:
	## [strength, twigs shown, length shown from the top]. The leader creeps, a stroke is there at once and flickers out.
	var lead: float = l.get("leader", 0)
	if f < l.f - lead: return [0.0, 0.0, 0.0]
	if f < l.f: return [0.16, 0.7, clampf((f - l.f + lead + 1.0) / lead, 0.0, 1.0)]
	var best := 0.0
	var first := false
	for s in l.get("strikes", [[0, 1.0], [4, 0.6], [8, 0.35]]):
		var age: float = f - l.f - s[0]
		if age >= 0.0 and age < 10.0:
			var v: float = s[1] * [1.0, 0.72, 0.30, 0.14, 0.09, 0.06, 0.045, 0.03, 0.02, 0.01][int(age)]
			if v > best:
				best = v
				first = s[0] == 0
	return [best, best if first else 0.0, 1.0]

func _draw_bolt(e: Dictionary, f: float) -> void:
	var l: Dictionary = e.spec
	var st := _new_strip()
	var lit := bolt_light(l, f)
	if lit[0] > 0.012:
		var hue := Color(l.get("hue", "8f78ff")).srgb_to_linear()
		var w: float = l.get("w", 1.0)
		_bolt_line(st, e.main, lit[2], w * 3.4, hue, 0.55 * lit[0])
		_bolt_line(st, e.main, lit[2], w * (0.35 + 0.65 * lit[0]), Color.WHITE, minf(1.0, lit[0] * 1.6))
		if lit[1] > 0.05:
			for t in e.twigs:
				if t.at <= lit[2]: _bolt_line(st, t.pts, 1.0, w * 0.42 * (0.4 + 0.6 * lit[0]), Color.WHITE.lerp(hue, 0.35), minf(1.0, lit[1] * 1.3), true)
	_commit(e.node, st)

func _bolt_line(st: Dictionary, pts: PackedVector3Array, reach: float, w: float, col: Color, alpha: float, thin := false) -> void:
	var n := maxi(2, int(ceilf(pts.size() * reach)))
	var ws := PackedFloat32Array()
	var us := PackedFloat32Array()
	var cs := PackedColorArray()
	col.a = alpha
	for i in n:
		var k := float(i) / (pts.size() - 1)
		ws.append(w * (1.0 - 0.8 * k if thin else 1.0))
		us.append(0.06 + 0.88 * fposmod(k * 2.0, 1.0) if not thin else 0.1 + 0.8 * k)
		cs.append(col)
	_strip(st, pts.slice(0, n), ws, us, cs, false)

func _add_ribbon(e: Dictionary) -> void:
	var o := MeshInstance3D.new()
	o.mesh = ArrayMesh.new()
	o.material_override = material(e.spec, e.order)
	o.custom_aabb = AABB(Vector3(-80, -20, -80), Vector3(160, 90, 160))
	add_child(o)
	e.node = o

func path_point(l: Dictionary, s: int, f: float) -> Vector3:
	var path: Array = l.path
	var a := deg_to_rad(seq(path.map(func(k): return [k[0], k[1]]), f) + float(l.get("phase", [0])[s % l.get("phase", [0]).size()]))
	var r := seq(path.map(func(k): return [k[0], k[2]]), f)
	var y := seq(path.map(func(k): return [k[0], k[3]]), f)
	var tilt := deg_to_rad(float(l.get("tilt", [0])[s % l.get("tilt", [0]).size()]))
	var q := Vector3(cos(a) * r, sin(a) * r * sin(tilt), sin(a) * r * cos(tilt))
	return v3(l.get("at", [0, 0, 0])) + q + Vector3.UP * (y + float(l.get("lift", [0])[s % l.get("lift", [0]).size()]))

func _draw_ribbon(e: Dictionary, f: float) -> void:
	var l: Dictionary = e.spec
	var st := _new_strip()
	for s in int(l.get("n", 1)):
		var late: float = l.get("late", [0])[s % l.get("late", [0]).size()]
		var f0: float = l.f[0] + late
		var f1: float = l.f[1]
		var now := minf(f, f1)
		var start := maxf(f0, f - float(l.len))
		if f < f0 or start >= now: continue
		var n := clampi(int((now - start) * 4.0), 3, 90)
		var pts := PackedVector3Array()
		var ws := PackedFloat32Array()
		var us := PackedFloat32Array()
		var cs := PackedColorArray()
		var dist := 0.0
		for i in n + 1:
			var g := lerpf(start, now, float(i) / n)
			var q := path_point(l, s, g)
			if i > 0: dist += q.distance_to(pts[-1])
			pts.append(q)
			var x: float = clampf((f - g) / float(l.len), 0.0, 1.0)
			var tip := smoothstep(0.0, 1.0, minf(1.0, minf(float(n - i) / (n * 0.14), float(i) / (n * 0.45))))
			ws.append(float(l.w) * seq(l.get("width", [[0, 1], [1, 0]]), x) * maxf(0.04, tip))
			us.append(-dist / float(l.get("tile", 8.0)))
			var c := tint(l.get("tint"), x)
			c.a = seq(l.get("fade", [[0, 1], [0.7, 1], [1, 0]]), x)
			cs.append(c)
		_strip(st, pts, ws, us, cs, false)
	_commit(e.node, st)

func _add_solid(e: Dictionary) -> void:
	var l: Dictionary = e.spec
	var mat := solid(l.tex, l.el, 0.5, true, float(l.get("ambient", 0.6)))
	mat.set_shader_parameter("line_value", float(l.get("line", 0.94)))
	mat.set_shader_parameter("depth", float(l.get("depth", 1.0)))
	mat.set_shader_parameter("lit", float(l.get("lit", 1.0)))
	mat.set_shader_parameter("crack", float(l.get("crack", 0.0)))
	var items := []
	for it in l.items:
		var name: String = l.mesh[int(it.get("m", items.size())) % l.mesh.size()]
		var lean := deg_to_rad(float(it.get("lean", 0.0)))
		var az := deg_to_rad(float(it.get("a", 0.0)))
		var axis := Vector3(sin(az), 0, -cos(az))
		var b := Basis(axis, -lean) * Basis(Vector3.UP, float(it.get("turn", items.size() * 1.7)))
		var size := Vector3(it.get("w", it.h), it.h, it.get("w", it.h))
		var o := _solid_node(meshes[name].mesh, mat)
		var pieces := []
		if l.has("shatter"):
			var k := 0
			while meshes.has("%s_p%d" % [name, k]) and k < int(l.get("pieces", 99)):
				var m: Dictionary = meshes["%s_p%d" % [name, k]]
				var home: Vector3 = b * (m.at * size)
				var dir := (Vector3(home.x, 0, home.z) * 0.9 + axis.cross(Vector3.UP) * 0.0 + Vector3(rng.randfn(), rng.randfn() * 0.7 + 0.7, rng.randfn())).normalized()
				pieces.append({node = _solid_node(m.mesh, mat), home = home, dir = dir, speed = pick(l.get("burst", [14, 34])), axis = Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized(),
					spin = rng.randf_range(-9, 9), life = rng.randf_range(16, 34)})
				k += 1
		items.append({f = float(it.f), at = v3(it.at), basis = b, size = size, node = o, pieces = pieces})
	e.items = items

func _solid_node(mesh: Mesh, mat: Material) -> MeshInstance3D:
	var o := MeshInstance3D.new()
	o.mesh = mesh
	o.material_override = mat
	o.visible = false
	add_child(o)
	return o

func _draw_solid(e: Dictionary, f: float) -> void:
	var l: Dictionary = e.spec
	var cut: float = l.get("shatter", 1e9)
	for it in e.items:
		var age: float = f - it.f
		var rise: float = l.get("rise", 4.0)
		var fall: Array = l.get("drop", [0, 0])      # [height, frames]: comes down fast and lands on its frame
		it.node.visible = age >= -fall[1] and f < cut and f < float(l.get("end", 1e9))
		if it.node.visible:
			var x := clampf((age + 1.0) / rise, 0.0, 1.0) - 1.0 if fall[1] == 0 else 0.0
			var high: float = fall[0] * (1.0 - pow(clampf(1.0 + age / maxf(fall[1], 1.0), 0.0, 1.0), 2.2))
			var g := 1.0 + 2.6 * x * x * x + 1.6 * x * x
			var sink := smoothstep(0.0, 1.0, (f - float(l.get("sink", 1e9))) / 14.0)
			var s: Vector3 = it.size * Vector3(minf(1.0, 0.55 + 0.45 * g), maxf(g, 0.02), minf(1.0, 0.55 + 0.45 * g))
			it.node.transform = Transform3D(it.basis * Basis.from_scale(s), it.at + Vector3.UP * (high - sink * it.size.y * 1.1))
			it.node.set_instance_shader_parameter("heat", maxf(float(l.get("flash", 0.9)) * exp(-absf(age) / 3.0), seq(l.get("heat", 0.0), f)))
		for p in it.pieces:
			var t: float = (f - cut) / float(kit.fps)
			var life: float = p.life / float(kit.fps)
			p.node.visible = t >= 0.0 and t < life
			if p.node.visible:
				var k := 2.4 * LN2
				var g := exp(-k * t)
				var off: Vector3 = p.dir * p.speed * (1.0 - g) / k + Vector3(0, -46, 0) * (t / k - (1.0 - g) / (k * k))
				var pos: Vector3 = it.at + p.home + off
				pos.y = maxf(pos.y, 0.1)
				var shrink := 1.0 - smoothstep(0.55, 1.0, t / life)
				p.node.transform = Transform3D(Basis(p.axis, p.spin * t) * it.basis * Basis.from_scale(it.size * shrink), pos)
				p.node.set_instance_shader_parameter("heat", exp(-t * 14.0) * minf(1.0, float(l.get("flash", 0.9)) * 2.0))


func _add_lamp(e: Dictionary) -> void:
	var l: Dictionary = e.spec
	var o := OmniLight3D.new()
	o.position = v3(l.at)
	o.light_color = Color(l.color)
	o.omni_range = float(l.get("range", 44.0))
	o.omni_attenuation = 1.15
	o.light_specular = 1.0
	o.shadow_enabled = lamps.size() < 2
	add_child(o)
	e.node = o
	lamps.append(e)

func _add_debris(e: Dictionary) -> void:
	## Rocks with real flight: closed-form ballistics, one bounce, then they lie still, cool and shrink away.
	var l: Dictionary = e.spec
	var mat := solid(l.tex, l.el, 0.5, true, float(l.get("ambient", 0.5)))
	mat.set_shader_parameter("line_value", float(l.get("line", 0.34)))
	mat.set_shader_parameter("crack", float(l.get("crack", 0.0)))
	var list := []
	for w in _waves(l):
		for i in int(w[1]):
			var s := _shape(l, i, int(w[1]))
			var dir: Vector3 = (s[1] + Vector3.UP * pick(l.get("rise", 1.0))).normalized()
			list.append({f = float(w[0]) + rng.randf_range(0.0, float(l.get("loose", 0))), at = v3(l.at) + s[0], v = dir * pick(l.speed), size = pick(l.size), life = pick(l.life), axis = Vector3(rng.randfn(), rng.randfn(), rng.randfn()).normalized(),
				spin = rng.randf_range(-12, 12), node = _solid_node(meshes[l.mesh[rng.randi() % l.mesh.size()]].mesh, mat), squash = Vector3(1, rng.randf_range(0.6, 1.0), rng.randf_range(0.7, 1.2))})
	e.list = list

func _draw_debris(e: Dictionary, f: float) -> void:
	var g: float = e.spec.get("gravity", 62.0)
	for p in e.list:
		var age: float = f - p.f
		p.node.visible = age >= 0.0 and age < p.life
		if not p.node.visible: continue
		var t: float = age / float(kit.fps)
		var y0: float = p.at.y
		var land: float = 1e9 if g <= 0.0 else (p.v.y + sqrt(maxf(p.v.y * p.v.y + 2.0 * g * maxf(y0 - 0.1, 0.0), 0.0))) / g
		var pos: Vector3
		var turn: float
		if t < land:
			pos = p.at + p.v * t - Vector3.UP * 0.5 * g * t * t
			turn = p.spin * t
		else:
			var u := t - land
			var hop: float = (g * land - p.v.y) * 0.32
			var air := 2.0 * hop / g
			var slide: Vector3 = Vector3(p.v.x, 0, p.v.z) * (minf(u, air) * 0.55 + 0.10 * (1.0 - exp(-maxf(u - air, 0.0) * 9.0)))
			pos = p.at + Vector3(p.v.x, 0, p.v.z) * land + slide
			pos.y = 0.1 + maxf(0.0, hop * u - 0.5 * g * u * u) if u < air else 0.1
			turn = p.spin * land + p.spin * 0.4 * minf(u, air)
		pos.y = maxf(pos.y, 0.1)
		var k: float = age / p.life
		p.node.transform = Transform3D(Basis(p.axis, turn) * Basis.from_scale(p.squash * p.size * (1.0 - smoothstep(0.78, 1.0, k))), pos + Vector3.UP * p.size * 0.12)
		p.node.set_instance_shader_parameter("heat", float(e.spec.get("flash", 0.0)) * exp(-age / 4.0))


# ---- frame

func _apply(shown: float) -> void:
	var f := warp(shown)
	var c: Array = kit.camera.keys
	var get_key := func(i: int) -> float:
		var k: Array = []
		for q in c: k.append([q[0], q[i]])
		for j in range(1, k.size()):
			if f <= k[j][0]:
				var x: float = clampf((f - k[j - 1][0]) / maxf(k[j][0] - k[j - 1][0], 1e-6), 0.0, 1.0)
				return lerpf(k[j - 1][1], k[j][1], x * x * (3.0 - 2.0 * x))
		return k[-1][1]
	var shake := Vector3.ZERO
	var r := RandomNumberGenerator.new()
	r.seed = int(shown) * 7919 + 13
	# Every hit adds trauma that drains at a steady rate. Shaking by its square keeps small hits quiet and lets the last one win.
	var trauma := 0.0
	for s in kit.camera.get("shake", []):
		var age := shown - unwarp(s[0])
		if age >= 0.0: trauma += maxf(0.0, s[1] * 0.8 - age / 26.0)
	trauma = minf(trauma, 1.0)
	shake = Vector3(wave1(shown * 0.42, 1), wave1(shown * 0.47, 2), wave1(shown * 0.40, 3)) * trauma * trauma * 2.2
	cam.position = Vector3(get_key.call(1), get_key.call(2), get_key.call(3)) + shake * 0.5
	cam.look_at(Vector3(get_key.call(4), get_key.call(5), get_key.call(6)) + shake)
	cam.fov = get_key.call(7)
	if play_view:
		cam.position = Vector3(2.5, 6.8, 12.5) + shake * 0.5
		cam.look_at(Vector3(0, 3.6, -14) + shake)
		cam.fov = 70.0
	cam.force_update_transform()
	var dim := 0.0
	var style := 0
	var impact: Dictionary = {}
	for e in layers:
		if e.spec.t == "impact" and int(f) in e.spec.f.map(func(q): return int(q)):
			impact = e.spec
			style = int(impact.style[impact.f.map(func(q): return int(q)).find(int(f))])
			# Hit-stop and slow motion must not stretch a flash: three frames on screen, then the picture comes back.
			var run := int(f)
			while (run - 1) in impact.f.map(func(q): return int(q)): run -= 1
			if shown - unwarp(run) >= 3.0: style = 0
	var ice := freeze(shown)
	for name in actors:
		var hurt: bool = name != "caster"
		var jolt := cam.global_basis.x * (0.42 if int(shown) % 2 == 0 else -0.42) * ice if hurt else Vector3.ZERO
		_move_actor(actors[name], f, jolt, (0.0 if hurt else 1.0) if style > 0 else -1.0)
	for e in layers:
		var l: Dictionary = e.spec
		match l.t:
			"burst", "card": _draw_cards(e, f, shown)
			"bolt": _draw_bolt(e, f)
			"beam": _draw_beams(e, f)
			"ribbon": _draw_ribbon(e, f)
			"solid": _draw_solid(e, f)
			"debris": _draw_debris(e, f)
			"light": e.node.light_energy = seq(l.keys, f) * 4.0 * (r.randf_range(0.88, 1.0) if l.get("flicker", true) else 1.0)
			"dim": dim = maxf(dim, seq(l.keys, f))
	env.ambient_light_energy = lerpf(0.8 if day else 0.55, 0.10, dim)
	env.background_energy_multiplier = lerpf(1.0, 0.32, dim)
	env.fog_light_energy = lerpf(1.0, 0.30, dim)
	moon.light_energy = lerpf(1.5 if day else 0.55, 0.10, dim)
	if day and style > 0:
		# The Roblox player puts black sheets behind the effect in daylight, or the whole screen would turn white.
		env.ambient_light_energy = 0.05
		env.background_energy_multiplier = 0.01
		env.fog_light_energy = 0.01
		moon.light_energy = 0.0
	post.set_shader_parameter("style", style)
	if style > 0:
		var q := ramp_of(impact.el)
		var g := func(v: Vector3) -> Vector3:
			var s := Color(v.x, v.y, v.z).linear_to_srgb()
			return Vector3(s.r, s.g, s.b)
		post.set_shader_parameter("pale", g.call(q[4]))
		post.set_shader_parameter("hue", g.call(q[2]))
		post.set_shader_parameter("deep", g.call(q[1]))
		post.set_shader_parameter("flip", float(int(f) % 2))
		var s := cam.unproject_position(v3(impact.at)) / get_viewport().get_visible_rect().size
		post.set_shader_parameter("centre", s)
