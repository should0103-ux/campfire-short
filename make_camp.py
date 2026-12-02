# ============================================================================
#  "The Campfire That Nobody Lit"  -  built from real CC0 scans + rigged CC0
#  characters, cut into short directed shots like the reference shorts.
#
#  blender -b -P make_camp.py -- <out_dir> <samples> <width> <frames|all|chunk:i/n> [noencode]
# ============================================================================
import bpy, math, os, sys, random, time, json
from mathutils import Vector, Euler, noise

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else "frames"
SMP = int(argv[1]) if len(argv) > 1 else 16
WID = int(argv[2]) if len(argv) > 2 else 540
SPEC = argv[3] if len(argv) > 3 else "all"
NOENC = "noencode" in argv
FPS = int(os.environ.get("FPS", "30"))
BNC = int(os.environ.get("BNC", "3"))
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)
rnd = random.Random(20261202)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
r = sc.render

# ---------------------------------------------------------------- material
def mat(name, col, rough=0.75, metal=0.0, emit=None, estr=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = estr
    if sss:
        try:
            b.inputs["Subsurface Weight"].default_value = sss
        except Exception:
            pass
    return m

SNOW = mat("Snow", (0.62, 0.70, 0.86), rough=0.78, sss=0.15)
SNOWB = mat("SnowBank", (0.55, 0.63, 0.80), rough=0.8, sss=0.12)
FIRE = mat("FireCore", (1.0, 0.55, 0.15), emit=(1.0, 0.42, 0.08), estr=26.0)
EMBER = mat("Ember", (1.0, 0.35, 0.06), emit=(1.0, 0.30, 0.05), estr=40.0)

# ---------------------------------------------------------------- snow ground
bpy.ops.mesh.primitive_grid_add(x_subdivisions=140, y_subdivisions=140, size=260, location=(0, 0, 0))
ground = bpy.context.object
ground.name = "SnowGround"
g = ground.data
for v in g.vertices:
    p = v.co
    d = math.hypot(p.x, p.y)
    h = noise.noise(Vector((p.x * 0.06, p.y * 0.06, 0.0))) * 0.30
    h += noise.noise(Vector((p.x * 0.22, p.y * 0.22, 5.0))) * 0.07
    h += max(0.0, (p.y - 26.0) / 60.0) ** 1.6 * 14.0   # ridge behind the camp
    v.co.z = h
g.materials.append(SNOW)
for p in g.polygons:
    p.use_smooth = True

# ---------------------------------------------------------------- asset import
def imp(name, loc=(0, 0, 0), rotz=0.0, scale=1.0, tilt=0.0):
    path = os.path.join(ASSETS, name + ".glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    for o in roots:
        o.location = loc
        o.rotation_euler = Euler((tilt, 0.0, rotz), "XYZ")
        o.scale = (o.scale[0] * scale, o.scale[1] * scale, o.scale[2] * scale)
    return new

# --- forest: one import, many linked instances (shared mesh data)
def scatter_tree(name, count, rmin, rmax, smin, smax, avoid=7.0):
    base = imp(name, (0, 0, 0))
    meshes = [o for o in base if o.type == "MESH"]
    if not meshes:
        return []
    src = meshes[0]
    for extra in meshes[1:]:
        bpy.data.objects.remove(extra, do_unlink=True)
    out = []
    for i in range(count):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(rmin, rmax)
        x, y = math.sin(a) * d, math.cos(a) * d
        if abs(x) < avoid and -2 < y < 26:
            continue
        o = src.copy()               # shares mesh data -> cheap instances
        o.location = (x, y, -0.1)
        o.rotation_euler = Euler((0, 0, rnd.uniform(0, math.tau)), "XYZ")
        s = rnd.uniform(smin, smax)
        o.scale = (s, s, s * rnd.uniform(0.92, 1.10))
        bpy.context.scene.collection.objects.link(o)
        out.append(o)
    bpy.data.objects.remove(src, do_unlink=True)
    return out

trees = scatter_tree("fir_tree_01", 46, 13, 62, 0.55, 1.25)
trees += scatter_tree("fir_sapling", 22, 8, 40, 0.7, 1.5)
trees += scatter_tree("pine_sapling_medium", 14, 16, 48, 0.6, 1.1)

rocks = []
for i in range(16):
    a = rnd.uniform(0, math.tau); d = rnd.uniform(6, 34)
    nm = rnd.choice(["boulder_01", "rock_07", "rock_moss_set_01"])
    rocks += imp(nm, (math.sin(a) * d, math.cos(a) * d, -0.15),
                 rnd.uniform(0, math.tau), rnd.uniform(0.5, 1.3))
for i in range(34):
    a = rnd.uniform(0, math.tau); d = rnd.uniform(3.5, 26)
    imp("grass_medium_01", (math.sin(a) * d, math.cos(a) * d, -0.05),
        rnd.uniform(0, math.tau), rnd.uniform(0.6, 1.4))
for i in range(6):
    a = rnd.uniform(0, math.tau); d = rnd.uniform(5, 20)
    imp("dead_tree_trunk", (math.sin(a) * d, math.cos(a) * d, -0.1),
        rnd.uniform(0, math.tau), rnd.uniform(0.7, 1.2))

# ---------------------------------------------------------------- the campfire
FIRE_POS = Vector((0.0, 0.0, 0.0))
imp("stone_fire_pit", (0, 0, -0.05), 0.0, 1.05)
flames = []
for i in range(7):
    a = rnd.uniform(0, math.tau); rad = rnd.uniform(0.0, 0.22)
    bpy.ops.mesh.primitive_cone_add(vertices=7, radius1=rnd.uniform(0.10, 0.20), radius2=0.0,
                                    depth=rnd.uniform(0.35, 0.75),
                                    location=(math.sin(a) * rad, math.cos(a) * rad, 0.20))
    f = bpy.context.object
    f.data.materials.append(FIRE if i % 3 else EMBER)
    f.rotation_euler = Euler((rnd.uniform(-0.16, 0.16), rnd.uniform(-0.16, 0.16), 0), "XYZ")
    flames.append((f, f.scale.copy(), rnd.uniform(0, 6.2)))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.34, location=(0, 0, 0.10))
core = bpy.context.object
core.data.materials.append(EMBER)

fire_l = bpy.data.lights.new("FireLight", "POINT")
fire_l.energy = 900.0; fire_l.color = (1.0, 0.52, 0.18); fire_l.shadow_soft_size = 0.45
fire_o = bpy.data.objects.new("FireLightO", fire_l)
sc.collection.objects.link(fire_o); fire_o.location = (0, 0, 0.55)

# logs around the fire
for i in range(5):
    a = i / 5 * math.tau + 0.4
    imp("dead_tree_trunk", (math.sin(a) * 1.15, math.cos(a) * 1.15, 0.0),
        a, 0.42, 1.35)

# ---------------------------------------------------------------- stump the warrior sits on
STUMP = Vector((-1.85, 0.55, 0.0))
imp("tree_stump_01", tuple(STUMP), 0.4, 1.05)

# props in the snow: the sword the story turns on
SWORD = Vector((1.55, -1.35, 0.0))
imp("wooden_handle_saber", tuple(SWORD), math.radians(24), 1.15, tilt=math.radians(74))
imp("wooden_axe", (-1.15, -1.55, 0.0), math.radians(-30), 1.0, tilt=math.radians(78))
imp("wooden_bucket_01", (1.95, 0.85, 0.0), math.radians(15), 1.0)

# ---------------------------------------------------------------- rigged characters
CHARS = ["3hC2i0CTuO", "5EGWBMpuXq", "7pn3R6hPvE", "BTALZymknF", "Btfn3G5Xv4",
         "DojKLcO34E", "I1gTjmuK2m", "JFrLIKqvCH", "Yg2bQZO6Hj", "gKLBoRsyKe", "kZ3DmIoGip"]


def action_fcurves(act):
    """Blender 4.4+ keeps curves in layers/strips/channelbags; older keeps act.fcurves."""
    try:
        if hasattr(act, "fcurves") and len(act.fcurves):
            return list(act.fcurves)
    except Exception:
        pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out

def add_char(idx, loc, rotz, action_kind="Idle", scale=1.0):
    """Import a rigged character and play one of its baked animations."""
    name = CHARS[idx % len(CHARS)]
    before_o = set(bpy.data.objects); before_a = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, name + ".glb"))
    new = [o for o in bpy.data.objects if o not in before_o]
    acts = [a for a in bpy.data.actions if a not in before_a]
    roots = [o for o in new if o.parent is None]
    for o in roots:
        o.location = loc
        o.rotation_euler = Euler((0, 0, rotz), "XYZ")
        o.scale = (o.scale[0] * scale, o.scale[1] * scale, o.scale[2] * scale)
    arms = [o for o in new if o.type == "ARMATURE"]
    if arms and acts:
        arm = arms[0]
        pick = None
        for a in acts:
            if action_kind.lower() in a.name.lower():
                pick = a; break
        pick = pick or acts[0]
        if arm.animation_data is None:
            arm.animation_data_create()
        arm.animation_data.action = pick
        try:
            arm.animation_data.action_slot = arm.animation_data.action_suitable_slots[0]
        except Exception:
            pass
        # The baked clips are only ~1-2s. Left as a plain action they play once
        # and then freeze for the rest of the film. A CYCLES f-curve modifier makes
        # every channel repeat forever, and each character's keys are shifted so
        # the crowd never moves in lockstep.
        try:
            f0, f1 = pick.frame_range
            length = max(1.0, f1 - f0)
            phase = (idx * 3.7) % length
            _fcs = action_fcurves(pick)
            for fc in _fcs:
                if phase:
                    for kp in fc.keyframe_points:
                        kp.co.x -= phase
                        kp.handle_left.x -= phase
                        kp.handle_right.x -= phase
                fc.update()
                if not any(m.type == "CYCLES" for m in fc.modifiers):
                    fc.modifiers.new("CYCLES")
            try:
                arm.animation_data.action_slot = arm.animation_data.action_suitable_slots[0]
            except Exception:
                pass
            print("ANIM %-3d %-26s len %.0f phase %.1f curves %d" % (
                idx, pick.name.split("|")[-1], length, phase, len(_fcs)), flush=True)
        except Exception as e:
            print("ANIM FAIL", idx, e, flush=True)
    return new, acts

CAST = []
WALKERS = []   # (root_object, start_xy, direction, metres_per_second)

def cast(idx, xy, rotz, clip, walk=None):
    objs, _ = add_char(idx, (xy[0], xy[1], 0.0), rotz, clip)
    roots = [o for o in objs if o.parent is None]
    if walk:
        for r in roots:
            WALKERS.append((r, (r.location.x, r.location.y), walk[0], walk[1]))
    CAST.append(objs)
    return roots

# the warrior sitting at the fire (stump height)
warrior, _ = add_char(0, (STUMP.x, STUMP.y, 0.30), math.radians(95), "Interact")
CAST.append(warrior)

# three heroes walking in toward the fire
cast(1, (-3.9, 6.4), math.radians(186), "Walk", ((0.55, -1.0), 0.30))
cast(2, (3.4, 6.9), math.radians(174), "Walk", ((-0.40, -1.0), 0.26))
cast(3, (-1.9, 8.6), math.radians(180), "Walk", ((0.15, -1.0), 0.22))

# the line already standing at the fire
cast(4, (-2.5, 3.4), math.radians(178), "Interact")
cast(5, (-1.0, 3.9), math.radians(184), "Wave")
cast(6, (0.4, 4.05), math.radians(176), "Interact")
cast(7, (1.9, 3.75), math.radians(182), "Interact")
cast(8, (3.2, 3.2), math.radians(172), "Wave")

# the hooded watcher at the treeline
cast(10, (-7.4, 12.5), math.radians(200), "Interact")

# ---------------------------------------------------------------- lighting
world = bpy.data.worlds.new("Night"); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.035, 0.055, 0.10, 1); bg.inputs[1].default_value = 1.0

moon_d = bpy.data.lights.new("Moon", "SUN")
moon_d.energy = 3.2; moon_d.color = (0.62, 0.76, 1.0); moon_d.angle = math.radians(0.8)
moon = bpy.data.objects.new("MoonO", moon_d)
sc.collection.objects.link(moon)
moon.rotation_euler = Euler((math.radians(62), 0, math.radians(-38)), "XYZ")

rim_d = bpy.data.lights.new("Rim", "AREA")
rim_d.energy = 900.0; rim_d.color = (0.55, 0.70, 1.0); rim_d.size = 12.0
rim = bpy.data.objects.new("RimO", rim_d)
sc.collection.objects.link(rim); rim.location = (2, 26, 9)
rim.rotation_euler = Euler((math.radians(58), 0, math.radians(6)), "XYZ")

# ---------------------------------------------------------------- camera + shots
cd = bpy.data.cameras.new("Cam"); cd.sensor_width = 36.0
cd.clip_start = 0.05; cd.clip_end = 4000.0
cam = bpy.data.objects.new("CamO", cd)
sc.collection.objects.link(cam); sc.camera = cam
cam.rotation_mode = "QUATERNION"

S = []
def shot(secs, p0, p1, t0, t1, lens, fstop=2.8, dof=None, name=""):
    S.append(dict(secs=secs, p0=Vector(p0), p1=Vector(p1), t0=Vector(t0), t1=Vector(t1),
                  lens=lens, fstop=fstop, dof=dof, name=name))

# opening on the warrior at the fire, then the gathering, the sword, the watcher
shot(3.2, (2.15, -4.2, 1.35), (1.55, -3.1, 1.30), (0.15, 0.35, 1.05), (0.05, 0.25, 1.15), 50, 1.6, 3.4, "fire_warrior")
shot(1.6, (0.55, -2.3, 0.55), (0.35, -1.9, 0.60), (0.0, 0.0, 0.35), (0.0, 0.0, 0.30), 70, 1.4, 1.6, "fire_close")
shot(2.2, (0.2, -7.5, 1.25), (0.1, -5.6, 1.35), (0.0, 4.2, 1.55), (0.0, 4.0, 1.60), 34, 3.2, 9.0, "line_wide")
shot(1.8, (1.05, 1.2, 1.62), (0.85, 1.9, 1.60), (-0.6, 4.0, 1.55), (-0.5, 4.1, 1.55), 85, 1.5, 2.4, "hero_close")
shot(2.0, (1.55, -3.0, 0.42), (1.15, -2.2, 0.48), (1.55, -1.35, 0.12), (1.50, -1.30, 0.10), 60, 1.2, 1.1, "sword_close")
shot(2.4, (-2.0, -6.0, 0.35), (-1.6, -4.4, 0.40), (0.0, 3.5, 1.7), (0.0, 3.5, 1.9), 26, 4.0, 12.0, "low_heroes")
shot(2.2, (3.4, 9.5, 2.0), (2.6, 7.0, 1.85), (-6.5, 12.0, 1.5), (-6.8, 12.2, 1.5), 55, 2.2, 6.0, "watcher")
shot(2.6, (0.0, -14.0, 12.5), (0.0, -8.0, 8.0), (0.0, 4.0, 1.2), (0.0, 4.0, 1.0), 30, 5.0, 16.0, "aerial_camp")
shot(2.0, (1.1, -2.6, 1.55), (0.9, -2.0, 1.5), (0.0, 3.8, 1.5), (0.0, 3.9, 1.5), 40, 2.0, 4.0, "fire_to_line")
shot(2.4, (-0.4, 7.2, 1.62), (-0.2, 6.4, 1.58), (0.2, -0.2, 0.9), (0.2, -0.2, 0.85), 65, 1.8, 3.0, "heroes_back")
shot(2.0, (2.3, 2.6, 1.30), (2.0, 1.9, 1.35), (0.4, -0.4, 0.55), (0.35, -0.35, 0.5), 50, 1.6, 2.6, "fire_side")
shot(2.8, (0.0, -11.0, 5.6), (0.0, -7.5, 4.2), (0.0, 3.2, 1.4), (0.0, 3.4, 1.3), 32, 3.6, 11.0, "push_in")
shot(2.2, (-6.0, 9.0, 1.5), (-4.6, 8.2, 1.45), (-7.4, 12.5, 1.45), (-7.4, 12.5, 1.45), 70, 1.8, 5.0, "watcher_close")
shot(3.0, (0.0, -22.0, 16.0), (0.0, -13.0, 10.0), (0.0, 4.0, 0.8), (0.0, 4.0, 0.6), 28, 5.6, 20.0, "aerial_out")

_sp = os.path.join(HERE, "shotplan.json")
if os.path.exists(_sp):
    _d = {n: sec for n, _, sec in json.load(open(_sp))["plan"]}
    for _s in S:
        if _s["name"] in _d:
            _s["secs"] = _d[_s["name"]]
DUR = sum(s["secs"] for s in S)

# per-frame plan: hold, then a quick eased move (reference cameras are still most of the time)
PLAN = []
for si, s in enumerate(S):
    n = max(2, int(round(s["secs"] * FPS)))
    for k in range(n):
        u = k / max(1, n - 1)
        HOLD = 0.55
        v = 0.0 if u < HOLD else (u - HOLD) / (1 - HOLD)
        e = v * v * (3 - 2 * v)
        p = s["p0"].lerp(s["p1"], e)
        t = s["t0"].lerp(s["t1"], e)
        j = 0.004 * math.sin(k * 1.7 + si)
        PLAN.append((p + Vector((j, j * 0.6, j * 0.4)), t, s["lens"], s["fstop"], s["dof"]))
NF = len(PLAN)
sc.frame_start = 1; sc.frame_end = NF
print("SHOTS %d shots %.1fs %d frames at %dfps %dpx %dspp" % (len(S), DUR, NF, FPS, WID, SMP), flush=True)

# ---------------------------------------------------------------- render setup
r.resolution_x = WID; r.resolution_y = int(WID * 16 / 9) // 2 * 2
r.resolution_percentage = 100
r.use_motion_blur = True; r.motion_blur_shutter = 0.42
r.engine = "CYCLES"
cy = sc.cycles
cy.device = "CPU"
cy.samples = SMP
cy.adaptive_threshold = 0.03
cy.max_bounces = BNC; cy.diffuse_bounces = min(2, BNC); cy.glossy_bounces = min(2, BNC)
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.view_settings.view_transform = "AgX"
try:
    sc.view_settings.look = "AgX - Punchy"
except Exception:
    pass
sc.view_settings.exposure = -0.35

def aim(p, t, lens, fstop, dof):
    cam.location = p
    d = (t - p)
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
    cd.lens = lens
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_distance = max(0.4, d.length)
        cd.dof.aperture_fstop = fstop
    else:
        cd.dof.use_dof = False

# ---------------------------------------------------------------- frames
if SPEC == "all":
    frames = list(range(1, NF + 1))
elif SPEC.startswith("chunk:"):
    i, n = SPEC.split(":")[1].split("/")
    frames = list(range(1, NF + 1))[int(i)::int(n)]
elif SPEC in ("none", ""):
    frames = []
else:
    frames = []
    for part in SPEC.split(","):
        if "-" in part:
            a, b = part.split("-"); frames += list(range(int(a), int(b) + 1))
        else:
            frames.append(int(part))

for f in frames:
    path = os.path.join(OUT, "k_%04d.png" % f)
    if os.path.exists(path):
        continue
    p, t, lens, fstop, dof = PLAN[f - 1]
    aim(p, t, lens, fstop, dof)
    sc.frame_set(f)
    # walkers advance toward the fire so the crowd visibly moves
    for root, base, direction, speed in WALKERS:
        d = Vector((direction[0], direction[1], 0.0)).normalized()
        step = d * (speed * (f - 1) / FPS)
        root.location.x = base[0] + step.x
        root.location.y = base[1] + step.y
    # fire flicker, driven by frame number so strided chunks agree
    fl = 0.82 + 0.18 * math.sin(f * 1.9) + 0.10 * math.sin(f * 4.7 + 1.3)
    fire_l.energy = 760.0 * fl
    core.scale = (1.0, 1.0, 0.9 + 0.25 * fl)
    for i, (fo, s0, ph) in enumerate(flames):
        w = 0.75 + 0.35 * math.sin(f * 2.3 + ph) + 0.18 * math.sin(f * 5.1 + ph * 2)
        fo.scale = (s0.x * (0.9 + 0.2 * w), s0.y * (0.9 + 0.2 * w), s0.z * (0.8 + 0.5 * w))
    t0 = time.time()
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    print("FRAME %d/%d %.1fs" % (f, NF, time.time() - t0), flush=True)

print("DONE", flush=True)
