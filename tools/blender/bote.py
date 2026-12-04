"""El bote en el que Cuttlas llega a Tarsis (04-12-2026), hecho con Blender.

El final «EL MAR por el bote» y el aviso «VOLVER AL BOTE» hablaban de un bote que no existia en el nivel: el sitio era
el punto donde se empieza y nada mas. Este es un bote de remos de marisma de 3,4 m, varado en el fango:
  - casco de tablas con pantoque marcado, proa afilada que levanta y espejo de popa, con su grueso (2,2 cm);
  - regala por fuera de la borda, cinco cuadernas, dos bancadas y el asiento de popa;
  - dos remos dentro, apoyados en las bancadas, dos chumaceras de hierro y un cabo adujado a proa.
Materiales por nombre (los pone tools/unreal/bote.py): lh_bote_casco (tabla pintada), lh_bote_madera (madera vista),
lh_hierro y lh_cabo.

Uso (sin abrir Blender):
    "C:\\Program Files (x86)\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python tools/blender/bote.py
Deja assets/unreal/bote.glb, con el origen en el centro y la quilla en z = 0, la proa hacia +X.
"""
import bpy, os, math
from mathutils import Vector

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(R, 'assets', 'unreal')

L, B = 3.4, 1.26           # eslora y manga (m)
N = 16                     # secciones del casco
GRUESO = 0.022


def mat(nombre, rgb, rug=0.8):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rug
    return m


# ---- la forma del casco: u = 0 en la popa, 1 en la proa
def x_de(u):
    return -L / 2 + u * L

def wt(u):      # media manga en la borda
    return max(0.012, (B / 2) * (1 - u ** 2.4) ** 0.55 * (0.86 + 0.14 * min(1.0, u / 0.25)))

def wb(u):      # media manga en el pantoque (el fondo es mas estrecho: los costados abren)
    return max(0.008, wt(u) * 0.70)

def h(u):       # altura de la borda: la proa levanta
    return 0.40 + 0.13 * u ** 2.2

def zk(u):      # la quilla: algo de arrufo a proa
    return 0.0 + 0.10 * u ** 3

def seccion(u):
    x = x_de(u)
    a, b_, k, c, s = wt(u), wb(u), zk(u), zk(u) + 0.035, h(u)
    medio = [(0.0, k), (0.5 * b_, k + 0.008), (b_, c), ((b_ + a) / 2 + 0.012, (c + s) / 2), (a, s)]
    izq = [(-y, z) for y, z in reversed(medio[1:])]
    return [Vector((x, y, z)) for y, z in izq + medio]


def caja(nombre, tam, pos, m, rot=(0, 0, 0), bisel=0.003):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos, rotation=rot)
    o = bpy.context.object; o.name = nombre; o.scale = tam; o.data.materials.append(m)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bisel > 0:
        bv = o.modifiers.new('bisel', 'BEVEL'); bv.width = bisel; bv.segments = 1; bv.limit_method = 'ANGLE'
        bpy.ops.object.modifier_apply(modifier='bisel')
    return o


def liston(nombre, p, q, ancho, alto, m):
    """Un liston de p a q (un tramo de regala, una cuaderna): caja orientada a lo largo del tramo."""
    d = q - p
    largo = d.length
    if largo < 1e-4:
        return None
    guinada = math.atan2(d.y, d.x)
    cabeceo = -math.atan2(d.z, math.hypot(d.x, d.y))
    return caja(nombre, (largo + 0.004, ancho, alto), (p + q) / 2, m, rot=(0, cabeceo, guinada), bisel=0.002)


def hacer():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    casco_m = mat('lh_bote_casco', (0.07, 0.10, 0.11))
    madera = mat('lh_bote_madera', (0.36, 0.26, 0.15))
    hierro = mat('lh_hierro', (0.25, 0.25, 0.26), 0.5)
    cabo = mat('lh_cabo', (0.45, 0.38, 0.24), 0.95)

    # el casco: una lamina de secciones, cerrada por el espejo de popa, y luego con grueso
    us = [i / N for i in range(N + 1)]
    secs = [seccion(u) for u in us]
    M = len(secs[0])
    verts = [v for s in secs for v in s]
    caras = []
    for i in range(N):
        for j in range(M - 1):
            a, b_ = i * M + j, i * M + j + 1
            c, d = (i + 1) * M + j + 1, (i + 1) * M + j
            caras.append((a, d, c, b_))
    caras.append(tuple(range(M)))                      # el espejo
    me = bpy.data.meshes.new('casco'); me.from_pydata(verts, [], caras); me.update()
    casco = bpy.data.objects.new('casco', me); bpy.context.collection.objects.link(casco)
    casco.data.materials.append(casco_m)
    bpy.context.view_layer.objects.active = casco; casco.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    so = casco.modifiers.new('grueso', 'SOLIDIFY'); so.thickness = GRUESO; so.offset = -1.0; so.use_even_offset = True
    bpy.ops.object.modifier_apply(modifier='grueso')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    casco.select_set(False)

    # la regala: un liston por fuera de la borda, tramo a tramo, a cada banda
    for banda in (-1, 1):
        for i in range(N):
            p = Vector((x_de(us[i]), banda * (wt(us[i]) + 0.012), h(us[i]) - 0.012))
            q = Vector((x_de(us[i + 1]), banda * (wt(us[i + 1]) + 0.012), h(us[i + 1]) - 0.012))
            liston('regala', p, q, 0.034, 0.05, madera)
    # la roda: el canto de proa
    liston('roda', Vector((x_de(1.0) + 0.006, 0, zk(1.0) + 0.0)), Vector((x_de(1.0) + 0.012, 0, h(1.0) + 0.02)), 0.036, 0.04, madera)

    # cuadernas: una varenga en el fondo y un genol a cada costado
    for u in (0.14, 0.30, 0.46, 0.62, 0.78):
        x = x_de(u)
        caja('varenga', (0.035, 2 * wb(u) * 0.8, 0.04), (x, 0, zk(u) + 0.066), madera)     # por dentro del forro, sin asomar
        for banda in (-1, 1):
            p = Vector((x, banda * (wb(u) - 0.02), zk(u) + 0.05))
            q = Vector((x, banda * (wt(u) - 0.03), h(u) - 0.03))
            d = q - p
            # el genol sigue el costado: caja larga en Z girada sobre X lo que abre el costado
            bpy.ops.mesh.primitive_cube_add(size=1, location=(p + q) / 2, rotation=(math.atan2(-d.y, d.z), 0, 0))
            o = bpy.context.object; o.name = 'genol'; o.scale = (0.035, 0.03, d.length); o.data.materials.append(madera)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # bancadas y asiento de popa
    # (a la altura de la bancada el costado aun no ha abierto del todo: 0,885 de la media manga de la borda)
    for u, fondo in ((0.30, 0.25), (0.60, 0.23)):
        caja('bancada', (fondo, 2 * (0.885 * wt(u) - 0.03), 0.03), (x_de(u), 0, 0.275), madera)
    caja('asiento_popa', (0.34, 2 * (0.885 * wt(0.05) - 0.03), 0.03), (x_de(0.0) + 0.19, 0, 0.275), madera)

    # chumaceras
    for banda in (-1, 1):
        u = 0.44
        caja('chumacera', (0.06, 0.03, 0.07), (x_de(u), banda * (wt(u) + 0.012), h(u) + 0.03), hierro, bisel=0.004)

    # los remos, dentro, apoyados en las bancadas: cada uno a un lado, algo cruzados
    for banda, desvio in ((-1, 0.05), (1, -0.07)):
        y = banda * 0.17
        giro = desvio
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.019, depth=2.25, location=(x_de(0.42), y, 0.315), rotation=(0, math.pi / 2, giro))
        o = bpy.context.object; o.name = 'remo'; o.data.materials.append(madera)
        ex = x_de(0.42) + math.cos(giro) * 1.30
        ey = y + math.sin(giro) * 1.30
        caja('pala', (0.50, 0.13, 0.016), (ex, ey, 0.317), madera, rot=(0.25 * banda, 0, giro), bisel=0.004)

    # un cabo adujado a proa
    for k in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.15 - 0.012 * k, minor_radius=0.017, major_segments=20, minor_segments=6,
                                         location=(x_de(0.80), 0.02 * (k - 1), zk(0.80) + 0.075 + 0.028 * k), rotation=(0.05 * k, 0.04, 0.5 * k))
        o = bpy.context.object; o.name = 'cabo'; o.data.materials.append(cabo)

    # una sola malla, origen en el centro y la quilla en el suelo
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = casco
    bpy.ops.object.join()
    o = bpy.context.object; o.name = 'bote'; o.data.name = 'bote'
    bpy.ops.object.shade_smooth()
    try:
        wn = o.modifiers.new('normales', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 100
        bpy.ops.object.modifier_apply(modifier='normales')
    except Exception as ex:
        print('normales con peso no aplicadas:', ex)
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    o.data.calc_loop_triangles()
    bb = [o.matrix_world @ Vector(cn) for cn in o.bound_box]
    size = [max(q[i] for q in bb) - min(q[i] for q in bb) for i in range(3)]
    os.makedirs(OUT, exist_ok=True)
    ruta = os.path.join(OUT, 'bote.glb')
    bpy.ops.export_scene.gltf(filepath=ruta, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_animations=False, export_cameras=False, export_lights=False)
    print('bote: %d triangulos, %.3f x %.3f x %.3f m, quilla en %.3f -> %s' % (
        len(o.data.loop_triangles), size[0], size[1], size[2], min(q[2] for q in bb), ruta))


if __name__ == '__main__':
    hacer()
