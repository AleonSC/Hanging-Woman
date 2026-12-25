"""Previews the assembled game world in Cycles: python Blender/scripts/render.py <shot> <out.png> [scale] [samples]
Light power is converted from Unity intensity, so this is a fair stand-in for the in-game look (minus rain, fog and post)."""
import json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Quaternion

ROOTB = os.path.join(ROOT, 'Blender', 'HangingWoman.blend')
K = 4 * math.pi ** 2                                     # Unity punctual intensity -> Cycles watts
EYE = 1.62


def B(p):
    return Vector((p['x'], p['z'], p['y']))


RIG = json.load(open(os.path.join(ROOT, 'Assets', 'Data', 'woman_rig.json')))
NECK = next(B(b['head']) for b in RIG['bones'] if b['name'] == 'Neck')


def seat_noose(neck, pts):
    """Same rule as LimpWoman.SeatNoose: neck = the neck joint's matrix (unrotated in the bind pose), pts = rope from the simulated knot up."""
    q = neck.to_quaternion()
    seat = neck @ (B(RIG['knot']) - NECK)
    rest = q @ Vector((0, 0, 1))
    pull = ((pts[0] - seat).normalized() + (pts[1] - seat).normalized()).normalized()
    turn = rest.rotation_difference(pull)
    if turn.angle > math.radians(75):
        turn = Quaternion(turn.axis, math.radians(75)); pull = turn @ rest
    shift, along, last, out = seat + pull * ROPE_EXIT - pts[0], 0., pts[0], []
    for p in pts:
        along += (p - last).length; last = p
        out.append(p + shift * max(0., 1 - along / 2.5))
    return Matrix.Translation(seat) @ (turn @ q).to_matrix().to_4x4(), out


class World:
    def __init__(self, off=(), gates=False):
        bpy.ops.wm.open_mainfile(filepath=ROOTB)
        self.sc = bpy.context.scene
        self.L = json.load(open(os.path.join(ROOT, 'Assets', 'Data', 'layout.json')))
        self.off = set(off)
        self.names = {c.name: [o for o in c.objects] for c in bpy.data.collections}
        for k, obs in self.names.items():
            if k not in ('Street', 'Alley', 'Blood'):
                for o in obs:
                    o.hide_render = True
        self.dark = {}
        for s in self.L['shops']:
            shut = s['name'] in self.off or s['closed']
            for o in self.names['Street']:
                if o.name.startswith(s['name'] + '_'):
                    if 'Shutter' in o.name:
                        o.hide_render = not (shut and s['shutter'])
                    elif shut:
                        self.darken(o)
        for o in self.names['Alley']:
            if 'Mart_Shutter' in o.name:
                o.hide_render = True
        for p in self.L['props']:
            loc = B(p['pos'])
            if p['group'] == 'StreetGate' and not gates:
                loc.y -= 3.5                             # open: slid into the wall
            if p['group'] == 'SideGate' and gates:
                loc.x -= 3.2
            self.place(p['model'], loc, -p['yaw'], p['group'] in self.off)
        for l in self.L['lights']:
            if l['group'] in self.off or l['intensity'] <= 0:
                continue
            d = bpy.data.lights.new(l['name'], 'SPOT' if l['kind'] == 'spot' else 'POINT')
            d.energy = l['intensity'] * K; d.color = (l['color']['r'], l['color']['g'], l['color']['b']); d.shadow_soft_size = .06
            if l['kind'] == 'spot':
                d.spot_size = math.radians(l['angle']); d.spot_blend = .6
            o = bpy.data.objects.new(l['name'], d); o.location = B(l['pos']); self.sc.collection.objects.link(o)
        w = bpy.data.worlds.new('W'); self.sc.world = w; w.use_nodes = True
        bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.055, .075, .115, 1); bg.inputs[1].default_value = .30

    def darken(self, o):
        for s in o.material_slots:
            m = s.material
            if m and MATS.get(m.name, {}).get('emis'):
                if m.name not in self.dark:
                    c = m.copy(); c.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
                    if m.name.startswith('Interior'):
                        c.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .1
                    self.dark[m.name] = c
                s.link = 'OBJECT'; s.material = self.dark[m.name]

    def place(self, model, loc, deg=0, dark=False, mtx=None):
        out = []
        for o in self.names[model]:
            if o.type != 'MESH':
                continue
            c = o.copy(); c.hide_render = False
            c.parent = None; c.modifiers.clear() if model == 'HangingWoman' else None
            z = Vector((0, 0, .73)) if o.name == 'TrashCanLid' else Vector()
            c.matrix_world = mtx @ Matrix.Translation(z) if mtx else Matrix.Translation(Vector(loc) + z) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
            self.sc.collection.objects.link(c); out.append(c)
            if dark:
                self.darken(c)
        return out

    def camera(self, pos, yaw, pitch, fov=62, rig=('FP_Phone', 'FP_Umbrella'), phone=(-.075, .33, -.115), torch=False):
        """yaw 0 looks along +Y (up the street), positive turns right; pitch positive looks up."""
        cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); self.sc.collection.objects.link(cam); self.sc.camera = cam
        cd.sensor_fit = 'VERTICAL'; cd.angle = math.radians(fov); cd.clip_start = .02; cd.clip_end = 900
        head = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(-yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X')
        cam.matrix_world = head @ Matrix.Rotation(math.pi / 2, 4, 'X')
        if 'FP_Phone' in rig:
            m = head @ Matrix.Translation(phone) @ Matrix.Rotation(math.radians(-16), 4, 'X') @ Matrix.Rotation(math.radians(9), 4, 'Z')
            for o in self.place('FP_Phone', None, mtx=m):
                if o.name.startswith('PhoneOverlay'):
                    o.hide_render = not torch
            d = bpy.data.lights.new('screen', 'POINT'); d.energy = .035 * K; d.color = (.55, .7, 1); d.shadow_soft_size = .0005
            o = bpy.data.objects.new('screen', d); o.matrix_world = m @ Matrix.Translation((0, -.07, .02)); self.sc.collection.objects.link(o); o.visible_camera = False
        if 'FP_Umbrella' in rig:
            yawonly = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(-yaw), 4, 'Z')
            self.place('FP_Umbrella', None, mtx=yawonly @ Matrix.Translation((.27, .40, -.43)) @ Matrix.Rotation(math.radians(-5), 4, 'Y') @ Matrix.Rotation(math.radians(4), 4, 'X'))
        if 'FP_Reach' in rig:
            self.place('FP_Reach', None, mtx=head @ Matrix.Translation((.13, .42, -.16)) @ Matrix.Rotation(math.radians(8), 4, 'X') @ Matrix.Rotation(math.radians(12), 4, 'Z'))
        if torch:
            d = bpy.data.lights.new('torch', 'SPOT'); d.energy = 9 * K; d.color = (.93, .97, 1.); d.spot_size = math.radians(62); d.spot_blend = .75; d.shadow_soft_size = .01
            o = bpy.data.objects.new('torch', d); o.matrix_world = head @ Matrix.Translation((-.12, .30, -.02)) @ Matrix.Rotation(math.pi / 2, 4, 'X'); self.sc.collection.objects.link(o)
        self.head = head
        return cam

    def rope(self, pts, r=.0145):
        b = MB('RopeLine'); b.tube(pts, r, 'Rope', 9, uvscale=2 * math.pi * r); b.build()

    def woman(self, pos, deg):
        self.place('HangingWoman', pos, deg)
        m = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
        k = m @ Vector((0, .104, 1.765))
        knot, pts = seat_noose(m @ Matrix.Translation(NECK), [k + Vector((0, 0, .2 * i)) for i in range(15)] + [k + Vector((0, 0, 3 * i)) for i in range(1, 120)])
        self.place('Noose', None, mtx=knot)
        self.rope(pts)

    def woman_pose(self, frame):
        """Pose the rig from one frame of Tests/LimpBodySim (Unity axes)."""
        names = [b['name'] for b in RIG['bones']]
        rig = bpy.data.objects['Woman']
        for n, (x, y, z, qx, qy, qz, qw) in zip(names, frame['bones']):
            pb = rig.pose.bones[n]
            rest = pb.bone.matrix_local.to_3x3().to_4x4()
            pb.matrix = Matrix.Translation((x, z, y)) @ Quaternion((qw, -qx, -qz, -qy)).to_matrix().to_4x4() @ rest
            bpy.context.view_layer.update()
            if n == 'Neck':
                neck = Matrix.Translation((x, z, y)) @ Quaternion((qw, -qx, -qz, -qy)).to_matrix().to_4x4()
        for o in self.names['HangingWoman']:
            if o.type == 'MESH':
                o.hide_render = False
        knot, pts = seat_noose(neck, [Vector((x, z, y)) for x, y, z in frame['rope']])
        self.place('Noose', None, mtx=knot)
        self.rope(pts)

    def render(self, out, scale=.5, samples=32, exposure=0.):
        s = self.sc
        s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
        s.cycles.max_bounces = 4; s.cycles.transparent_max_bounces = 24; s.cycles.sample_clamp_indirect = 4
        s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.exposure = exposure
        s.render.resolution_x, s.render.resolution_y = int(1920 * scale), int(1080 * scale)
        s.render.filepath = os.path.abspath(out); s.render.image_settings.file_format = 'PNG'
        bpy.ops.render.render(write_still=True)


SHOPS_R = ['ShopLaundry', 'ShopNoodle', 'ShopRepair', 'ShopCafe', 'ShopPharmacy']
SHOPS_L = ['ShopVideo', 'ShopPawn', 'ShopFlorist']


def shot(name):
    if name == 'street':
        W = World(off=['ShopLaundry']); W.camera((2.0, 7.5, EYE), -7, -9)
    elif name == 'street2':
        W = World(off=['ShopLaundry', 'ShopVideo', 'ShopNoodle', 'Lamp0', 'LampF0']); W.camera((2.1, 19, EYE), -14, -4)
    elif name == 'blood':
        W = World(off=SHOPS_R + ['ShopVideo', 'ShopPawn'] + ['Lamp0', 'Lamp1', 'LampF0', 'LampF1', 'Lamp2']); W.camera((2.1, 45.6, EYE), 3, -27, phone=(-.17, .36, -.19))
    elif name == 'mouth':
        W = World(off=SHOPS_R + SHOPS_L + ['Lamp0', 'Lamp1', 'LampF0', 'LampF1', 'Lamp2', 'LampF2']); W.woman((21., 59.7, 0), 90); W.camera((3.4, 58.9, EYE), 86, -5, phone=(-.17, .36, -.20))
    elif name == 'alley':
        W = World(off=SHOPS_R + SHOPS_L); W.woman((21., 59.7, 0), 90); W.camera((13.5, 59.7, EYE), 90, -2, phone=(-.17, .36, -.20))
    elif name == 'torch':
        W = World(off=SHOPS_R + SHOPS_L); W.woman((21., 59.7, 0), 90); W.camera((18.4, 59.6, EYE), 88, -4, rig=('FP_Phone', 'FP_Reach'), phone=(-.17, .34, -.17), torch=True)
    elif name == 'rope':
        W = World(off=SHOPS_R + SHOPS_L); W.woman((21., 59.7, 0), 90); W.camera((19.6, 59.6, EYE), 88, 62, rig=(), torch=True)
    elif name == 'turned':
        W = World(off=SHOPS_R + SHOPS_L); W.woman((21., 59.7, 0), -90); W.camera((19.5, 59.6, EYE), 88, 0, rig=(), torch=True)
    elif name == 'chase':
        W = World(off=SHOPS_R + SHOPS_L, gates=True); W.camera((11.5, 67., EYE), 0, -3, rig=('FP_Phone',), phone=(-.17, .34, -.17), torch=True)
    elif name == 'court':
        W = World(off=SHOPS_R + SHOPS_L); W.camera((60.5, 92., EYE), 0, 0, rig=('FP_Phone',), phone=(-.17, .34, -.17), torch=True)
    elif name.startswith('sim'):                         # simNNN: frame NNN of the recorded encounter
        fr = json.load(open(os.environ['SIM_FRAMES']))[int(name[3:])]
        W = World(off=SHOPS_R + SHOPS_L, gates=True); W.woman_pose(fr)
        p = fr['player']; n = fr['bones'][3]
        d = Vector((n[0] - p[0], n[2] - p[2]))
        W.camera((p[0], p[2], EYE), math.degrees(math.atan2(d.x, d.y)), -4, rig=('FP_Phone',), phone=(-.17, .34, -.17), torch=True)
        print(fr['phase'], fr['t'], 'gap', round(d.length, 2))
    elif name == 'top':
        W = World(); c = W.camera((20, 60, 95), 0, -90, fov=70, rig=())
    return W


if __name__ == '__main__':
    t = time.time()
    n, out = sys.argv[1:3]
    shot(n).render(out, float(sys.argv[3]) if len(sys.argv) > 3 else .5, int(sys.argv[4]) if len(sys.argv) > 4 else 32)
    print(n, round(time.time() - t, 1), 's')
