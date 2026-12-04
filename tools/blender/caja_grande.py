"""La caja militar grande de cobertura (tanda «Que tus actos cuenten», bloque 4), hecha con Blender.

Sustituye a la caja de tools/blender/modelos.py -> caja() en las casillas 'c' del plano: aquella era un bloque liso con un
marco y un travesaño en diagonal cuyo borde se veía dentado. Esta es un cajón de embalaje de 1983 tabla a tabla:
  - tres patines y un suelo de tablas, para que no apoye plana en el suelo (se ve la rendija de sombra debajo);
  - paredes de tablas verticales de 14,5 cm, cada una con su bisel, un pelo más metida o más salida que la de al lado;
  - listones por fuera (dos en horizontal y tres en vertical por cara): ninguno en diagonal;
  - tapa de tablas con tres travesaños, y cantoneras de chapa en las ocho esquinas.
Ocupa 1,75 x 1,75 x 1,30 m con la tapa: en la casilla de 1,80 quedan 2,5 cm por lado, y dos cajas juntas se ven como dos.
Materiales por nombre (los pone tools/unreal/cajas.py): lh_caja_oliva (tabla pintada), lh_caja_oliva2 (otra mano de
pintura), lh_caja_madera (tabla repuesta, sin pintar), lh_caja_liston (listones y patines) y lh_hierro (cantoneras).

Uso (sin abrir Blender):
    "C:\\Program Files (x86)\\Steam\\steamapps\\common\\Blender\\blender.exe" --background --python tools/blender/caja_grande.py
Deja assets/unreal/caja_grande_a.glb y caja_grande_b.glb (dos variantes: distinta semilla y distintas tablas repuestas).
"""
import bpy, os, random, math
from mathutils import Vector

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(R, 'assets', 'unreal')

W, H = 1.68, 1.30            # lado del cuerpo de tablas (con listones y tapa, 1,75) y alto total
TABLA, GRUESO = 0.145, 0.022  # ancho y grueso de tabla
LISTON, LG = 0.095, 0.026     # ancho y grueso de listón
PATIN = 0.09                  # alto del patín
SUELO = 0.025
TAPA_T = 0.020                # travesaño de la tapa
Z0 = PATIN + SUELO            # donde arrancan las paredes
Z1 = H - TAPA_T - GRUESO      # donde acaban (debajo de la tapa)
BISEL = 0.0035


def mat(nombre, rgb):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.8
    return m


def caja(nombre, tam, pos, m, rot=(0, 0, 0), bisel=BISEL):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos, rotation=rot)
    o = bpy.context.object; o.name = nombre; o.scale = tam; o.data.materials.append(m)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bisel > 0:
        b = o.modifiers.new('bisel', 'BEVEL'); b.width = bisel; b.segments = 1; b.limit_method = 'ANGLE'
        bpy.ops.object.modifier_apply(modifier='bisel')
    return o


def hacer(variante, semilla):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rnd = random.Random(semilla)
    oliva, oliva2 = mat('lh_caja_oliva', (0.16, 0.19, 0.10)), mat('lh_caja_oliva2', (0.13, 0.16, 0.09))
    madera, liston, hierro = mat('lh_caja_madera', (0.42, 0.30, 0.17)), mat('lh_caja_liston', (0.11, 0.13, 0.07)), mat('lh_hierro', (0.25, 0.25, 0.26))
    nucleo = mat('lh_caja_liston', (0.11, 0.13, 0.07))

    def tabla_mat():
        r = rnd.random()
        return madera if r < 0.07 else (oliva2 if r < 0.30 else oliva)

    # patines (a lo largo de Y) y suelo
    for x in (-(W / 2 - 0.09), 0.0, W / 2 - 0.09):
        caja('patin', (0.10, W - 0.04, PATIN), (x, 0, PATIN / 2), liston, bisel=0.006)
    caja('suelo', (W - 0.01, W - 0.01, SUELO), (0, 0, PATIN + SUELO / 2), liston, bisel=0.002)
    # lo de dentro, oscuro, para que por las rendijas no se vea el otro lado
    caja('nucleo', (W - 2 * GRUESO - 0.006, W - 2 * GRUESO - 0.006, Z1 - Z0 - 0.01), (0, 0, (Z0 + Z1) / 2), nucleo, bisel=0)

    # paredes: tablas verticales. Las de las caras ±Y cubren el canto de las de ±X
    n = round(W / TABLA)
    hueco = 0.003
    alto = Z1 - Z0
    for cara in range(4):
        largo = W if cara < 2 else W - 2 * GRUESO
        k = n if cara < 2 else n - 1
        ancho = largo / k
        for i in range(k):
            u = -largo / 2 + ancho * (i + 0.5)
            sale = rnd.uniform(-0.0018, 0.0018)        # unas un pelo más metidas que otras
            corta = rnd.choice((0.0, 0.0, 0.0, 0.004, 0.007))   # y alguna no llega del todo abajo
            g = W / 2 - GRUESO / 2 + sale
            tam = (ancho - hueco, GRUESO, alto - corta)
            z = Z0 + corta + (alto - corta) / 2
            if cara == 0:
                caja('tabla', tam, (u, -g, z), tabla_mat())
            elif cara == 1:
                caja('tabla', tam, (u, g, z), tabla_mat())
            elif cara == 2:
                caja('tabla', (GRUESO, ancho - hueco, alto - corta), (-g, u, z), tabla_mat())
            else:
                caja('tabla', (GRUESO, ancho - hueco, alto - corta), (g, u, z), tabla_mat())

    # listones por fuera: dos horizontales (abajo y arriba) y tres verticales (los cantos y el centro) por cara
    e = W / 2 + LG / 2                      # centro del listón, pegado por fuera a las tablas
    zb, zt = Z0 + LISTON / 2 + 0.004, Z1 - LISTON / 2 - 0.004
    for s in (-1, 1):
        # caras ±Y (los verticales de los cantos llegan hasta el borde, tapando el canto de los de ±X)
        for z in (zb, zt):
            caja('liston_h', (W + 2 * LG, LG, LISTON), (0, s * e, z), liston)
            caja('liston_h', (LG, W, LISTON), (s * e, 0, z), liston)
        for u in (-(W / 2 + LG - LISTON / 2), 0.0, W / 2 + LG - LISTON / 2):
            caja('liston_v', (LISTON, LG, zt - zb - LISTON - 0.002), (u, s * e, (zb + zt) / 2), liston)
        for u in (-(W / 2 - LISTON / 2), 0.0, W / 2 - LISTON / 2):
            caja('liston_v', (LG, LISTON, zt - zb - LISTON - 0.002), (s * e, u, (zb + zt) / 2), liston)

    # tapa: tablas a lo largo de X, con un vuelo de un centímetro, y tres travesaños encima (a lo largo de Y)
    vuelo = LG + 0.010
    lado = W + 2 * vuelo
    k = round(lado / TABLA)
    ancho = lado / k
    for i in range(k):
        v = -lado / 2 + ancho * (i + 0.5)
        caja('tapa', (lado + rnd.uniform(-0.006, 0.0), ancho - hueco, GRUESO), (0, v, Z1 + GRUESO / 2 + rnd.uniform(0.0, 0.0012)), tabla_mat())
    for x in (-(W / 2 - 0.16), 0.0, W / 2 - 0.16):
        caja('travesano', (LISTON, lado - 0.02, TAPA_T), (x, 0, Z1 + GRUESO + TAPA_T / 2), liston)

    # cantoneras de chapa: en las ocho esquinas, tres placas por esquina (dos caras y la tapa o el canto de abajo)
    c, t = 0.11, 0.0022
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (W / 2 + LG + t / 2), sy * (W / 2 + LG + t / 2)
            for z in (zb, zt):
                caja('cantonera', (t, c, LISTON + 0.012), (x, sy * (W / 2 + LG - c / 2), z), hierro, bisel=0)
                caja('cantonera', (c, t, LISTON + 0.012), (sx * (W / 2 + LG - c / 2), y, z), hierro, bisel=0)
            caja('cantonera', (c, c, t), (sx * (lado / 2 - c / 2), sy * (lado / 2 - c / 2), Z1 + GRUESO + t / 2 + 0.0015), hierro, bisel=0)

    # una sola malla, origen en el suelo y en el centro, normales con peso para que el bisel recoja la luz
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    o = bpy.context.object; o.name = 'caja_grande_' + variante; o.data.name = o.name
    bpy.ops.object.shade_smooth()
    wn = o.modifiers.new('normales', 'WEIGHTED_NORMAL'); wn.keep_sharp = True; wn.weight = 100
    try:
        bpy.ops.object.modifier_apply(modifier='normales')
    except Exception as ex:
        print('normales con peso no aplicadas:', ex)
    bpy.context.scene.cursor.location = (0, 0, 0); bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    o.data.calc_loop_triangles()
    bb = [o.matrix_world @ Vector(cn) for cn in o.bound_box]
    size = [max(q[i] for q in bb) - min(q[i] for q in bb) for i in range(3)]
    os.makedirs(OUT, exist_ok=True)
    ruta = os.path.join(OUT, 'caja_grande_%s.glb' % variante)
    bpy.ops.export_scene.gltf(filepath=ruta, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_animations=False, export_cameras=False, export_lights=False)
    print('caja_grande_%s: %d triangulos, %.3f x %.3f x %.3f m, suelo en %.3f -> %s' % (
        variante, len(o.data.loop_triangles), size[0], size[1], size[2], min(q[2] for q in bb), ruta))


if __name__ == '__main__':
    hacer('a', 1983)
    hacer('b', 1129)
