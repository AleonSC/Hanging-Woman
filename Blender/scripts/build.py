"""Builds every model: python Blender/scripts/build.py [props|woman|city|materials]
Writes FBX files to Assets/Art/Models, data to Assets/Data and HangingWoman.blend next to the scripts."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import props, woman, city


def write_materials():
    out = []
    for n, d in MATS.items():
        e = d.get('emis', (0, 0, 0, 0))
        c = d.get('color', (1, 1, 1))
        t = d.get('tex', '')
        out.append(dict(name=n, tex=t, normalTex=t + '_N' if t and os.path.exists(os.path.join(TEX, t + '_N.png')) else '', normal=d.get('normal', 1.),
                        color=dict(r=c[0], g=c[1], b=c[2], a=d.get('alpha', 1.)), metallic=d.get('metal', 0.), smoothness=d.get('smooth', 1.), smoothFromAlbedo='smooth' not in d and bool(t),
                        emission=dict(r=e[0], g=e[1], b=e[2], a=1.), emissionStrength=e[3], emissionTex=d.get('emis_tex', ''), mode=d.get('mode', 'opaque'), cutoff=d.get('cutoff', .5),
                        twoSided=d.get('two_sided', False), wet=d.get('wet', 0.), unlit=d.get('unlit', False), bright=d.get('bright', 1.)))
    with open(os.path.join(ROOT, 'Assets', 'Data', 'materials.json'), 'w') as f:
        json.dump(dict(materials=out), f, indent=1)


if __name__ == '__main__':
    t = time.time()
    reset()
    write_materials()
    groups = props.build()
    groups['HangingWoman'] = woman.build()
    groups.update(city.build())
    for k, obs in groups.items():
        export(obs, k)
        move_to(obs, collection(k))
    print('exported in', round(time.time() - t, 1), 's')
    if '--no-blend' not in sys.argv:
        for im in bpy.data.images:
            if im.filepath:
                im.filepath = '//../Assets/Art/Textures/' + os.path.basename(im.filepath)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'Blender', 'HangingWoman.blend'), compress=True, relative_remap=False)
