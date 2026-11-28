"""Escenario realista de la base de Tarsis (misión 1), a escala, construido en Blender a partir del plano del juego
(MAPSRC_BASE en src/10-zones.js: 2 m por casilla). Materiales PBR procedurales, farolas de sodio, focos de torreta,
niebla volumétrica y lluvia. Renderiza con Cycles y guarda el .blend para abrirlo en Blender.
Uso: python3 tools/blender/escena_base.py [salida] ; variables: LH_RES=1920x1080 LH_SAMPLES=96 LH_CAMS=patio,aerea,torreta LH_BLEND=1"""
import bpy, bmesh, os, sys, re, math, random, json
from mathutils import Vector, Matrix

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else os.path.join(R, 'dist', 'escena')
RES = [int(v) for v in os.environ.get('LH_RES', '1280x720').split('x')]
SAMPLES = int(os.environ.get('LH_SAMPLES', '64'))
CAMS = os.environ.get('LH_CAMS', 'patio,aerea,torreta').split(',')
os.makedirs(OUT, exist_ok=True)
random.seed(1983)
GLB = os.environ.get('LH_GLB')   # si se da una ruta, en vez de renderizar se exporta la escena para el visor en tiempo real
LIGHTS = []
EXT = int(os.environ.get('LH_EXT', '0'))   # casillas que se aleja el muro perimetral (exportación a Unreal, tanda 20); con 0 la base queda como siempre
EXT_OUT = {'conserva': []}

src = open(os.path.join(R, 'src', '10-zones.js'), encoding='utf-8').read()
MAP = re.findall(r'"([^"]+)"', re.search(r'const MAPSRC_BASE=\[(.*?)\];', src, re.S).group(1))
if os.environ.get('LH_GLB'):   # en el visor realista el archivo solo se abre desde la jefatura: la puerta blindada pasa del patio al tabique entre las dos salas
    assert MAP[17][11] == 'V' and MAP[17][6] == 'W'; MAP[17] = MAP[17][:6] + 'V' + MAP[17][7:11] + 'W' + MAP[17][12:]
ROWS, COLS, T = len(MAP), len(MAP[0]), 2.0
def cell(x, y): return MAP[y][x] if 0 <= x < COLS and 0 <= y < ROWS else '#'
def wpos(x, y, z=0.0): return Vector((x * T + T / 2, -(y * T + T / 2), z))   # casilla → metros (norte = +Y)
def roomy(x, y): return cell(x, y) in '_zLV'
def building(x, y):
    c = cell(x, y)
    return c == 'W' or roomy(x, y) or (c in 'Dbc' and any(roomy(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) and c != 'c') or (c == 'c' and all(cell(x + a, y + b) in '_zcW' for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))
def rnd(x, y, k=0): return random.Random(x * 7919 + y * 104729 + k * 31).random()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection

# ---------------------------------------------------------------- materiales
def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes.get('Principled BSDF'); return m, nt, b
def N(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        if hasattr(n, k): setattr(n, k, v)
        else: n.inputs[k].default_value = v
    return n
def L(nt, a, b): nt.links.new(a, b)
def noise(nt, vec, scale, detail=6.0, rough=0.55, stretch=None):
    n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough
    if stretch:
        mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; L(nt, vec, mp.inputs['Vector']); vec = mp.outputs['Vector']
    L(nt, vec, n.inputs['Vector']); return n.outputs[0]
def ramp(nt, fac, stops):
    r = N(nt, 'ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(0.5)
    for i, (p, c) in enumerate(stops):
        e[i].position = p; e[i].color = (*c, 1) if len(c) == 3 else (c[0], c[0], c[0], 1)
    L(nt, fac, r.inputs['Fac']); return r.outputs['Color']
def mixc(nt, fac, a, b, blend='MIX'):
    m = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type=blend)
    for sock, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if hasattr(v, 'links'): L(nt, v, sock)
        elif isinstance(v, (int, float)): sock.default_value = v
        else: sock.default_value = (*v, 1)
    return m.outputs[2]
def math_(nt, op, a, b=None):
    m = N(nt, 'ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b)):
        if v is None: continue
        if hasattr(v, 'links'): L(nt, v, m.inputs[i])
        else: m.inputs[i].default_value = v
    return m.outputs[0]
def bump(nt, b, height, strength=0.4, dist=0.02):
    bn = N(nt, 'ShaderNodeBump'); bn.inputs['Strength'].default_value = strength; bn.inputs['Distance'].default_value = dist
    L(nt, height, bn.inputs['Height']); L(nt, bn.outputs['Normal'], b.inputs['Normal'])
def wpos_node(nt): return N(nt, 'ShaderNodeNewGeometry').outputs['Position']

MAT = {}
def m_suelo():
    m, nt, b = new_mat('asfalto_mojado'); p = wpos_node(nt)
    charco = ramp(nt, noise(nt, p, 0.16, 3, 0.5), [(0.47, (0,)), (0.56, (1,))])
    fino = noise(nt, p, 9.0, 8, 0.65); medio = noise(nt, p, 0.7, 4, 0.6)
    br = N(nt, 'ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Brick Width'].default_value = 4; br.inputs['Row Height'].default_value = 4; L(nt, p, br.inputs['Vector']); junta = br.outputs['Fac']
    base = mixc(nt, medio, (0.022, 0.022, 0.024), (0.06, 0.058, 0.054))
    base = mixc(nt, junta, base, (0.008, 0.008, 0.008))
    base = mixc(nt, charco, base, (0.006, 0.007, 0.008))
    L(nt, base, b.inputs['Base Color'])
    seco = math_(nt, 'ADD', math_(nt, 'MULTIPLY', fino, 0.3), 0.3)
    r = N(nt, 'ShaderNodeMix', data_type='FLOAT'); L(nt, charco, r.inputs[0]); L(nt, seco, r.inputs[2]); r.inputs[3].default_value = 0.015
    L(nt, r.outputs[0], b.inputs['Roughness'])
    h = math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', fino, math_(nt, 'SUBTRACT', 1.0, charco)), math_(nt, 'MULTIPLY', junta, 1.5))
    bump(nt, b, h, 0.5, 0.015); return m
def m_hormigon(name='hormigon', tone=(0.16, 0.16, 0.155), wet=0.5):
    m, nt, b = new_mat(name); p = wpos_node(nt)
    var = noise(nt, p, 1.3, 6, 0.6); chorreo = ramp(nt, noise(nt, p, 1.0, 5, 0.6, stretch=(2.2, 2.2, 0.12)), [(0.42, (0,)), (0.72, (1,))])
    sep = N(nt, 'ShaderNodeSeparateXYZ'); L(nt, p, sep.inputs[0])
    tablas = math_(nt, 'LESS_THAN', math_(nt, 'FRACT', math_(nt, 'DIVIDE', sep.outputs['Z'], 1.2)), 0.02)
    zocalo = ramp(nt, sep.outputs['Z'], [(0.0, (1,)), (0.6, (0,))])
    c = mixc(nt, var, tuple(v * 0.75 for v in tone), tuple(v * 1.25 for v in tone))
    c = mixc(nt, math_(nt, 'MULTIPLY', chorreo, 0.75), c, (0.025, 0.024, 0.02))
    c = mixc(nt, math_(nt, 'MULTIPLY', zocalo, 0.6), c, (0.02, 0.022, 0.018))
    L(nt, c, b.inputs['Base Color'])
    L(nt, math_(nt, 'SUBTRACT', 0.8, math_(nt, 'MULTIPLY', chorreo, wet)), b.inputs['Roughness'])
    bump(nt, b, math_(nt, 'SUBTRACT', noise(nt, p, 14, 8, 0.7), math_(nt, 'MULTIPLY', tablas, 2.0)), 0.35, 0.02); return m
def m_simple(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, grime=0.0, bumpk=0.0, scale=8.0):
    m, nt, b = new_mat(name); p = wpos_node(nt)
    if grime:
        g = noise(nt, p, scale * 0.25, 6, 0.65); L(nt, mixc(nt, math_(nt, 'MULTIPLY', g, grime), color, tuple(v * 0.25 for v in color)), b.inputs['Base Color'])
        L(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', g, 0.3), rough - 0.15), b.inputs['Roughness'])
    else:
        b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    if bumpk: bump(nt, b, noise(nt, p, scale, 8, 0.7), bumpk, 0.01)
    return m
def m_madera():
    m, nt, b = new_mat('madera_real'); tc = N(nt, 'ShaderNodeTexCoord').outputs['Object']
    veta = noise(nt, tc, 3.0, 8, 0.6, stretch=(1.0, 14.0, 14.0)); man = noise(nt, tc, 2.0, 4, 0.6)
    c = mixc(nt, veta, (0.09, 0.05, 0.022), (0.24, 0.14, 0.06)); c = mixc(nt, math_(nt, 'MULTIPLY', man, 0.5), c, (0.03, 0.02, 0.012))
    L(nt, c, b.inputs['Base Color']); L(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', veta, 0.3), 0.35), b.inputs['Roughness']); bump(nt, b, veta, 0.5, 0.01); return m

# ---- texturas escaneadas de Poly Haven (assets/texturas, ver tools/blender/texturas.py): proyección en caja, sin UV
TEXDIR = os.path.join(R, 'assets', 'texturas')
def has_tex(i): return os.path.exists(os.path.join(TEXDIR, i + '_diff.jpg')) and not os.environ.get('LH_NOTEX')
def tex(nt, vec, i, kind, size):
    n = N(nt, 'ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(TEXDIR, '%s_%s.jpg' % (i, kind)), check_existing=True)
    if kind != 'diff': n.image.colorspace_settings.name = 'Non-Color'
    n.projection = 'BOX'; n.projection_blend = 0.2
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size,) * 3; L(nt, vec, mp.inputs['Vector']); L(nt, mp.outputs['Vector'], n.inputs['Vector']); return n.outputs['Color']
def m_tex(name, i, size, tint=(1, 1, 1), rough_mul=1.0, obj=False, bumpk=0.6, metal=0.0, stains=0.0, plinth=0.0, puddles=False):
    m, nt, b = new_mat(name); p = N(nt, 'ShaderNodeTexCoord').outputs['Object'] if obj else wpos_node(nt); wp = wpos_node(nt)
    c = mixc(nt, 1.0, tex(nt, p, i, 'diff', size), tint, 'MULTIPLY'); r = math_(nt, 'MULTIPLY', tex(nt, p, i, 'rough', size), rough_mul); h = tex(nt, p, i, 'disp', size)
    if stains:
        ch = ramp(nt, noise(nt, wp, 1.0, 5, 0.6, stretch=(2.2, 2.2, 0.12)), [(0.42, (0,)), (0.72, (1,))])
        c = mixc(nt, math_(nt, 'MULTIPLY', ch, stains), c, (0.02, 0.02, 0.017)); r = math_(nt, 'SUBTRACT', r, math_(nt, 'MULTIPLY', ch, 0.3))
    if plinth:
        sep = N(nt, 'ShaderNodeSeparateXYZ'); L(nt, wp, sep.inputs[0])
        c = mixc(nt, math_(nt, 'MULTIPLY', ramp(nt, sep.outputs['Z'], [(0.0, (1,)), (0.7, (0,))]), plinth), c, (0.015, 0.017, 0.013))
    if puddles:
        ch = ramp(nt, noise(nt, wp, 0.16, 3, 0.5), [(0.46, (0,)), (0.56, (1,))])
        c = mixc(nt, ch, c, (0.005, 0.006, 0.007)); mx = N(nt, 'ShaderNodeMix', data_type='FLOAT'); L(nt, ch, mx.inputs[0]); L(nt, r, mx.inputs[2]); mx.inputs[3].default_value = 0.012; r = mx.outputs[0]
        h = math_(nt, 'MULTIPLY', h, math_(nt, 'SUBTRACT', 1.0, ch))
    L(nt, c, b.inputs['Base Color']); L(nt, r, b.inputs['Roughness']); b.inputs['Metallic'].default_value = metal
    bump(nt, b, h, bumpk, 0.03); return m

def build_materials():
    MAT['suelo'] = m_suelo(); MAT['muro'] = m_hormigon('hormigon_muro'); MAT['pared'] = m_hormigon('enfoscado', (0.34, 0.32, 0.28), 0.35)
    MAT['hormigon'] = MAT['muro']; MAT['madera'] = m_madera(); MAT['veta'] = m_simple('madera_oscura', (0.05, 0.03, 0.015), 0.55, grime=0.5, bumpk=0.4)
    MAT['hierro'] = m_simple('hierro', (0.12, 0.11, 0.1), 0.45, 0.9, grime=0.6, bumpk=0.2)
    MAT['oliva'] = m_simple('pintura_oliva', (0.055, 0.075, 0.035), 0.38, grime=0.55, bumpk=0.1, scale=20)
    MAT['bajos'] = m_simple('chasis', (0.018, 0.022, 0.014), 0.5, 0.3, grime=0.5)
    MAT['metal'] = m_simple('galvanizado', (0.3, 0.32, 0.33), 0.38, 0.9, grime=0.7, bumpk=0.15)
    MAT['oscuro'] = m_simple('acero_negro', (0.02, 0.022, 0.025), 0.42, 0.7, grime=0.4)
    MAT['lona'] = m_simple('lona', (0.1, 0.1, 0.06), 0.75, grime=0.5, bumpk=0.5, scale=40)
    MAT['goma'] = m_simple('goma', (0.012, 0.012, 0.013), 0.7, bumpk=0.4, scale=30)
    MAT['cristal'] = m_simple('cristal', (0.01, 0.015, 0.018), 0.04)
    MAT['piel'] = m_simple('piel', (0.36, 0.22, 0.16), 0.5)
    MAT['pelo'] = m_simple('pelo', (0.02, 0.014, 0.01), 0.55, bumpk=0.6, scale=90)
    MAT['capote'] = m_simple('capote_mojado', (0.016, 0.021, 0.015), 0.22, grime=0.3, bumpk=0.25, scale=14)
    MAT['uniforme'] = m_simple('uniforme', (0.07, 0.085, 0.05), 0.8, grime=0.4, bumpk=0.5, scale=60)
    MAT['traje'] = m_simple('traje_infiltracion', (0.016, 0.02, 0.028), 0.42, bumpk=0.3, scale=70)
    MAT['cuero'] = m_simple('cuero', (0.03, 0.02, 0.012), 0.45, bumpk=0.3, scale=50)
    MAT['faro'] = m_simple('faro_apagado', (0.5, 0.45, 0.35), 0.1, emit=(1, 0.6, 0.3), strength=0.15)
    MAT['piloto'] = m_simple('piloto', (0.3, 0.02, 0.02), 0.2, emit=(1, 0.05, 0.03), strength=0.08)
    MAT['aviso'] = m_simple('aviso', (0.5, 0.36, 0.03), 0.5, grime=0.5)
    MAT['tejado'] = m_simple('tela_asfaltica', (0.03, 0.03, 0.032), 0.45, grime=0.5, bumpk=0.5, scale=3)
    MAT['ventana_on'] = m_simple('ventana_luz', (0.8, 0.6, 0.35), 0.2, emit=(1.0, 0.62, 0.3), strength=9.0)
    MAT['ventana_off'] = m_simple('ventana_oscura', (0.01, 0.014, 0.018), 0.05)
    MAT['bombilla'] = m_simple('sodio', (1, 0.6, 0.2), 0.3, emit=(1.0, 0.5, 0.14), strength=120.0)
    MAT['baliza'] = m_simple('baliza', (1, 0.05, 0.02), 0.3, emit=(1.0, 0.04, 0.02), strength=60.0)
    MAT['foco'] = m_simple('foco', (1, 1, 1), 0.3, emit=(0.8, 0.9, 1.0), strength=400.0)
    MAT['marisma'] = m_simple('marisma', (0.008, 0.012, 0.012), 0.08, bumpk=0.15, scale=0.6)
    MAT['camino'] = m_hormigon('camino', (0.11, 0.11, 0.105), 0.6); MAT['tierra'] = m_simple('tierra', (0.05, 0.043, 0.034), 0.85, grime=0.6, bumpk=0.6, scale=5)
    MAT['alquitran'] = m_simple('alquitran', (0.012, 0.012, 0.013), 0.32, bumpk=0.2, scale=30)   # juntas y grietas selladas del camino (tanda 22)
    # con texturas descargadas, las superficies grandes pasan a material escaneado
    if has_tex('asphalt_02'): MAT['suelo'] = m_tex('asfalto_mojado_tex', 'asphalt_02', 3.0, (0.3, 0.3, 0.32), 0.45, puddles=True, bumpk=0.8)
    if has_tex('concrete_wall_008'): MAT['muro'] = MAT['hormigon'] = m_tex('hormigon_tex', 'concrete_wall_008', 3.2, (0.5, 0.5, 0.5), 0.8, stains=0.8, plinth=0.6)
    if has_tex('painted_plaster_wall'): MAT['pared'] = m_tex('enfoscado_tex', 'painted_plaster_wall', 2.6, (0.62, 0.6, 0.55), 0.9, stains=0.6, plinth=0.7)
    if has_tex('wood_planks_dirt'): MAT['madera'] = m_tex('madera_tex', 'wood_planks_dirt', 1.6, (0.8, 0.7, 0.6), 0.85, obj=True)
    if has_tex('rusty_metal_02'): MAT['hierro'] = m_tex('hierro_tex', 'rusty_metal_02', 1.4, (0.5, 0.5, 0.5), 0.8, metal=0.6)
    if has_tex('green_metal_rust'): MAT['oliva'] = m_tex('pintura_oliva_tex', 'green_metal_rust', 2.2, (0.32, 0.4, 0.2), 0.7, obj=True, bumpk=0.25)
    if has_tex('corrugated_iron_02'): MAT['tejado'] = m_tex('uralita_tex', 'corrugated_iron_02', 2.0, (0.35, 0.35, 0.36), 0.8, metal=0.5)
    MAT['suelo_int'] = m_tex('suelo_interior_tex', 'concrete_floor_worn_001', 2.0, (0.55, 0.55, 0.55), 0.9) if has_tex('concrete_floor_worn_001') else m_simple('suelo_interior', (0.12, 0.12, 0.115), 0.6, grime=0.4)
    MAT['techo_int'] = m_simple('techo_interior', (0.3, 0.29, 0.26), 0.9, grime=0.3)
    if GLB:   # para el visor: materiales lisos con nombre; las texturas y el mojado los pone el visor
        for k in list(MAT):
            m = bpy.data.materials.new('lh_' + k); m.use_nodes = True; MAT[k] = m
    m, nt, b = new_mat('lluvia'); b.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1); b.inputs['Roughness'].default_value = 0.1
    b.inputs['Alpha'].default_value = 0.3; MAT['lluvia'] = m

# ---------------------------------------------------------------- geometría por lotes (una malla por material)
BM = {}
def bm_of(mat):
    if mat not in BM: BM[mat] = bmesh.new()
    return BM[mat]
def box(mat, size, center, rotz=0.0, rot=None):
    bm = bm_of(mat); r = bmesh.ops.create_cube(bm, size=1.0)
    M = Matrix.Translation(center) @ (rot if rot is not None else Matrix.Rotation(rotz, 4, 'Z')) @ Matrix.Diagonal((*size, 1))
    bmesh.ops.transform(bm, matrix=M, verts=r['verts'])
def cyl(mat, radius, depth, center, rot=None, seg=16):
    bm = bm_of(mat); r = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=radius, radius2=radius, depth=depth)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(center) @ (rot if rot is not None else Matrix.Identity(4)), verts=r['verts'])
def box_uv(me):
    """UV por proyección en caja, en metros: el visor repite la textura según su tamaño real."""
    uv = (me.uv_layers[0] if me.uv_layers else me.uv_layers.new(name='UVMap')).data; vs = me.vertices; ls = me.loops
    for poly in me.polygons:
        n = poly.normal; ax = 2 if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y) else (0 if abs(n.x) >= abs(n.y) else 1)
        for li in poly.loop_indices:
            c = vs[ls[li].vertex_index].co; uv[li].uv = (c.x, c.y) if ax == 2 else ((c.y, c.z) if ax == 0 else (c.x, c.z))
def flush(prefix='base'):
    for mat, bm in BM.items():
        me = bpy.data.meshes.new(prefix + '_' + mat); bm.to_mesh(me); bm.free(); me.materials.append(MAT[mat])
        o = bpy.data.objects.new(prefix + '_' + mat, me); col.objects.link(o); box_uv(me)
        if mat not in ('lluvia',) and not GLB:
            md = o.modifiers.new('bisel', 'BEVEL'); md.width = 0.015; md.segments = 2; md.limit_method = 'ANGLE'
    BM.clear()

HW, HB = 4.6, 3.6   # altura del muro perimetral y de los edificios
def bars(p, horiz):
    """Reja del calabozo: barrotes y dos pletinas, con la cerradura a un lado."""
    for k in range(9):
        d = -0.6 + k * 0.15; cyl('hierro', 0.016, 2.2, p + (Vector((d, 0, 1.1)) if horiz else Vector((0, d, 1.1))), seg=8)
    for z in (0.35, 1.9): box('hierro', (1.3, 0.05, 0.05) if horiz else (0.05, 1.3, 0.05), p + Vector((0, 0, z)))
    box('oscuro', (0.16, 0.09, 0.22) if horiz else (0.09, 0.16, 0.22), p + (Vector((0.5, 0, 1.05)) if horiz else Vector((0, 0.5, 1.05))))

# ---------------------------------------------------------------- mobiliario sencillo de cuartel (piezas propias, materiales del lote)
OBST = []   # huellas de los muebles (centro, medias dimensiones, giro): el visor choca con ellas y tools/audit-muebles.py comprueba que no tapan puertas
def obst(name, p, hx, hy, rz=0.0): OBST.append([name, round(p[0], 3), round(p[1], 3), round(hx, 3), round(hy, 3), round(rz, 4)])
def _fb(p, rz):
    R_ = Matrix.Rotation(rz, 4, 'Z')
    return lambda mat, size, off, extra=0.0: box(mat, size, p + R_ @ Vector(off), rotz=rz + extra)
def bunk(p, rz=0.0, top=True):
    """Litera de tubo (1,95 x 0,85): somier, colchoneta, manta doblada y almohada."""
    b = _fb(p, rz); obst('litera', p, 0.98, 0.43, rz)
    for sx in (-0.95, 0.95):
        for sy in (-0.4, 0.4): b('hierro', (0.045, 0.045, 1.75 if top else 0.75), (sx, sy, 0.875 if top else 0.375))
        b('hierro', (0.035, 0.8, 0.035), (sx, 0, 0.7)); b('hierro', (0.035, 0.8, 0.035), (sx, 0, 1.7)) if top else None
    for z in ((0.42, 1.38) if top else (0.42,)):
        b('hierro', (1.9, 0.82, 0.04), (0, 0, z)); b('lona', (1.86, 0.78, 0.11), (0, 0, z + 0.075)); b('uniforme', (0.9, 0.74, 0.05), (0.42, 0, z + 0.155)); b('techo_int', (0.42, 0.56, 0.08), (-0.68, 0, z + 0.17))
def lockers(p, rz=0.0, n=4):
    """Fila de taquillas de chapa contra la pared (0,45 de ancho cada una)."""
    b = _fb(p, rz); obst('taquillas', p, n * 0.23, 0.25, rz)
    for k in range(n):
        x = (k - (n - 1) / 2) * 0.46
        b('oliva', (0.45, 0.48, 1.85), (x, 0, 0.925)); b('bajos', (0.012, 0.01, 1.8), (x + 0.225, -0.243, 0.925)); b('metal', (0.03, 0.02, 0.1), (x + 0.16, -0.25, 1.0))
        for z in (1.6, 1.66, 1.72): b('bajos', (0.26, 0.01, 0.018), (x, -0.243, z))
def table(p, rz=0.0, stools=4):
    b = _fb(p, rz); b('madera', (1.5, 0.8, 0.045), (0, 0, 0.76)); obst('mesa', p, 0.75, 0.9 if stools > 2 else 0.4, rz)
    if stools == 2: obst('taburetes', p + Matrix.Rotation(rz, 4, 'Z') @ Vector((0, -0.72, 0)), 0.6, 0.2, rz)
    for sx in (-0.68, 0.68):
        for sy in (-0.33, 0.33): b('hierro', (0.04, 0.04, 0.74), (sx, sy, 0.37))
    for k in range(stools):
        sx, sy = ((-0.4, -0.72), (0.4, -0.72), (-0.4, 0.72), (0.4, 0.72))[k]; b('madera', (0.34, 0.34, 0.035), (sx, sy, 0.46), 0.3 * k)
        for dx in (-0.13, 0.13):
            for dy in (-0.13, 0.13): b('hierro', (0.025, 0.025, 0.45), (sx + dx, sy + dy, 0.225))
    b('metal', (0.1, 0.1, 0.11), (0.3, 0.1, 0.84)); b('metal', (0.1, 0.1, 0.11), (-0.2, -0.15, 0.84)); b('techo_int', (0.3, 0.21, 0.004), (-0.35, 0.18, 0.786), 0.3)   # jarrillos y un parte
def board(p, rz=0.0, w=1.5):
    """Tablón en la pared (p es el punto de la pared, a la altura de los ojos): plano, partes y cuadrante."""
    b = _fb(p, rz); b('veta', (w, 0.03, 0.95), (0, 0, 0)); b('techo_int', (w * 0.5, 0.008, 0.62), (-w * 0.2, -0.02, 0.05)); b('aviso', (0.24, 0.008, 0.3), (w * 0.28, -0.02, 0.2))
    b('techo_int', (0.22, 0.008, 0.3), (w * 0.3, -0.02, -0.18), 0.0); b('piloto', (0.03, 0.012, 0.03), (-w * 0.3, -0.026, 0.2)); b('piloto', (0.03, 0.012, 0.03), (-w * 0.05, -0.026, -0.1))
def furnish():
    """Barracón, despacho, archivo, cuerpo de guardia y calabozo, con lo que tendría una base de 1983."""
    P_ = lambda x, y, dx=0.0, dy=0.0, z=0.0: wpos(x, y) + Vector((dx, dy, z)); F = lambda i, x, y, dx=0.0, dy=0.0, r=0.0, z=0.0: has_ph(i) and putf(i, P_(x, y, dx, dy, z), r)
    # barracón (comunicaciones al fondo): taquillas en la pared norte, literas al sur, mesa en medio
    lockers(P_(1, 11, 0.0, 0.72), 0, 4); lockers(P_(2, 11, 0.25, 0.72), 0, 4)
    bunk(P_(1.5, 14, -0.9, -0.52)); bunk(P_(2.5, 14, -0.25, -0.52)); bunk(P_(5, 14, 0.3, -0.52))   # dejan libre la puerta del despacho
    table(P_(5, 12, 0.6, 0.3)); board(P_(9, 11, 0.0, 0.97, 1.75)); F('ammo_box', 6, 14, 0.5, -0.6, 0.4); F('old_military_crate', 10, 14, -0.45, -0.1, 0.2)
    # despacho: archivadores, tablón, alfombra bajo la mesa, perchero
    F('drawer_cabinet', 1, 19, -0.55, -0.3, math.pi / 2); F('drawer_cabinet', 1, 18, -0.55, 0.1, math.pi / 2); board(P_(3, 19, 0.0, -0.97, 1.7), math.pi, 1.8)
    box('lona', (2.6, 1.9, 0.012), P_(3, 17, 0, 0.2, 0.034)); cyl('oscuro', 0.02, 1.75, P_(5, 16, 0.6, 0.6, 0.875), seg=8); cyl('oscuro', 0.16, 0.03, P_(5, 16, 0.6, 0.6, 0.015), seg=12)
    box('capote', (0.34, 0.1, 0.8), P_(5, 16, 0.6, 0.52, 1.3)); F('SchoolChair_01', 4, 18, 0.3, -0.2, 2.6)
    # archivo: más estantes y cajas de expedientes por el suelo
    F('worn_metal_rack', 10, 16, 0.35, 0, math.pi / 2); F('old_military_crate', 7, 16, 0.4, -0.15, 0.3); F('wooden_crate_02', 10, 19, 0.2, -0.3, 0.5); F('ammo_box', 8, 19, 0, -0.5, 1.1)
    # cuerpo de guardia: mesa, taquillas, mesa del cabo; al sur, las literas del retén
    table(P_(29, 6, 0.9, -0.6), 0.08); lockers(P_(31, 6, 0.3, 0.72), 0, 4); lockers(P_(33, 6, -0.4, 0.72), 0, 3)
    F('metal_office_desk', 33, 7, -0.1, 1.0, -math.pi / 2); F('SchoolChair_01', 32, 7, 1.0, 1.0, math.pi / 2); board(P_(28, 6, 0.0, 0.97, 1.75), 0, 1.6)
    bunk(P_(27, 9, -0.9, -0.52)); bunk(P_(28, 9, 0.9, -0.52)); F('ammo_box', 26, 7, -0.5, 0.5, 0.2)
    # pasillo y sala del calabozo
    F('worn_metal_rack', 33, 11, 0.45, 0, math.pi / 2); F('old_military_crate', 26, 11, 0.55, -0.1, 0.4); F('wooden_crate_02', 33, 10, 0.3, 0.2, 0.2); table(P_(28, 11, 0.4, 0.2), 0, 2)
    bunk(P_(32, 13, 0.52, -0.9), math.pi / 2, top=False); cyl('metal', 0.14, 0.28, P_(30, 13, -0.6, 0.55, 0.14), seg=12); box('techo_int', (0.5, 0.008, 0.36), P_(30, 14, -0.98, 0.2, 1.5), rotz=math.pi / 2)

def Mp(xm, ym, z=0.0): return Vector((xm, -ym, z))   # metros del plano (x al este, y al sur) → Blender
def ext_borde(x, y, p):
    """Con el muro perimetral alejado (LH_EXT), la casilla de borde queda libre salvo donde un edificio se apoyaba en el muro:
    ahí se levanta la pared trasera del edificio, con la cara de dentro donde estaba (y del mismo hormigón), y se cierra el tejado."""
    if (x in (0, COLS - 1)) and (y in (0, ROWS - 1)): return
    dx, dy = (1 if x == 0 else -1 if x == COLS - 1 else 0), (1 if y == 0 else -1 if y == ROWS - 1 else 0)
    back = lambda xx, yy: roomy(xx + dx, yy + dy) or cell(xx + dx, yy + dy) in 'bB'
    n = cell(x + dx, y + dy); d = Vector((dx, -dy, 0)); S = lambda a, b, h: (a, b, h) if dx else (b, a, h)   # a: grosor hacia dentro; b: largo del muro
    if n == '#':     # tabique interior que llegaba hasta el muro: sigue hasta el muro nuevo (build_exterior)
        box('muro', S(T, T * 0.5, HW), p + Vector((0, 0, HW / 2))); EXT_OUT['conserva'].append([x, y]); return
    if back(x, y):
        box('muro', S(0.2, T, HB), p + d * 0.35 + Vector((0, 0, HB / 2))); box('pared', S(1.25, T, HB), p - d * 0.375 + Vector((0, 0, HB / 2)))
        box('techo_int', S(0.55, T, 0.04), p + d * 0.725 + Vector((0, 0, HB - 0.02))); box('pared', S(1.59, T + 0.14, 0.3), p - d * 0.345 + Vector((0, 0, HB + 0.33)))
    elif n == 'W' and any(back(x + abs(dy) * s, y + abs(dx) * s) for s in (-1, 1)):   # esquina del edificio: bloque entero, para que la fachada trasera quede a paño
        box('pared', (T, T, HB), p + Vector((0, 0, HB / 2))); box('pared', (T + 0.14, T + 0.14, 0.3), p + Vector((0, 0, HB + 0.33)))
    else: return
    box('tejado', (T + 0.02, T + 0.02, 0.22), p + Vector((0, 0, HB + 0.11))); EXT_OUT['conserva'].append([x, y])

def porton(xc, ya, yb):
    """Hoja corredera de un portón, en el plano x = xc y de ya a yb (metros del plano): chapa abajo y barrotes arriba."""
    L_ = yb - ya; ym = (ya + yb) / 2
    for z in (0.16, 1.3, 2.6): box('hierro', (0.08, L_, 0.08), Mp(xc, ym, z))
    for yy in (ya + 0.04, ym, yb - 0.04): box('hierro', (0.08, 0.08, 2.5), Mp(xc, yy, 1.38))
    box('oliva', (0.03, L_ - 0.1, 1.1), Mp(xc, ym, 0.73)); k = ya + 0.2
    while k < yb - 0.12:
        box('oscuro', (0.03, 0.03, 1.3), Mp(xc, k, 1.95)); box('oscuro', (0.02, 0.02, 0.22), Mp(xc, k, 2.72)); k += 0.16
    for yy in (ya + 0.5, yb - 0.5): cyl('oscuro', 0.09, 0.07, Mp(xc, yy, 0.1), rot=Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=10)   # ruedas
def garita(xc, yc, luz, puerta):
    """Garita de 2,4 m con ventana al camino (sur) y al portón; la puerta, del lado de la base (puerta = +1 al este, -1 al oeste)."""
    box('pared', (2.4, 2.4, 2.5), Mp(xc, yc, 1.25)); box('tejado', (3.0, 3.0, 0.12), Mp(xc, yc, 2.56)); box('hormigon', (2.7, 2.7, 0.12), Mp(xc, yc, 0.06))
    v = 'ventana_on' if luz else 'ventana_off'
    box(v, (1.3, 0.05, 0.8), Mp(xc, yc + 1.205, 1.6)); box('oscuro', (1.45, 0.08, 0.07), Mp(xc, yc + 1.21, 2.04)); box('pared', (1.5, 0.16, 0.08), Mp(xc, yc + 1.22, 1.16))
    box(v, (0.05, 1.1, 0.8), Mp(xc - puerta * 1.205, yc, 1.6)); box('oscuro', (0.08, 1.25, 0.07), Mp(xc - puerta * 1.21, yc, 2.04))
    box('hierro', (0.06, 0.85, 2.0), Mp(xc + puerta * 1.2, yc - 0.4, 1.0)); box('oscuro', (0.1, 0.05, 0.2), Mp(xc + puerta * 1.23, yc - 0.08, 1.05))
def baculo(xm, ym, largo, s=1):
    """Báculo con brazo hacia el sur (s = 1) o hacia el norte (s = -1): la luminaria queda sobre el camino."""
    box('hierro', (0.1, 0.1, 4.0), Mp(xm, ym, 2.0)); box('hierro', (0.07, largo + 0.2, 0.07), Mp(xm, ym + s * largo / 2, 3.96)); box('hormigon', (0.4, 0.4, 0.3), Mp(xm, ym, 0.15))
    box('oscuro', (0.3, 0.44, 0.1), Mp(xm, ym + s * largo, 3.88)); box('bombilla', (0.16, 0.26, 0.03), Mp(xm, ym + s * largo, 3.82))
def cinta(mat, pts, anchos, z):
    """Tira plana que sigue una línea quebrada (metros del plano), con un ancho por punto. Mira hacia arriba."""
    bm = bm_of(mat); prev = None
    for i, (px, py) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, len(pts) - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l * anchos[i] / 2, dx / l * anchos[i] / 2
        cur = (bm.verts.new(Mp(px + nx, py + ny, z)), bm.verts.new(Mp(px - nx, py - ny, z)))
        if prev:
            f = bm.faces.new((prev[0], prev[1], cur[1], cur[0])); f.normal_update()
            if f.normal.z < 0: f.normal_flip()
        prev = cur
def lengua(mat, cx, cy, rx, ry, z, rs, n=11, giro=0.0, ylim=None):
    """Mancha plana de contorno irregular (un abanico): grava acumulada contra el bordillo o arrastrada por las ruedas.
    ylim = (mínimo, máximo): el contorno no sale de esa franja (queda recto contra el bordillo)."""
    lim = (lambda v: min(ylim[1], max(ylim[0], v))) if ylim else (lambda v: v)
    bm = bm_of(mat); c = bm.verts.new(Mp(cx, lim(cy), z)); ring = []
    for k in range(n):
        a = 2 * math.pi * k / n; r = rs.uniform(0.6, 1.0); x, y = math.cos(a) * rx * r, math.sin(a) * ry * r
        ring.append(bm.verts.new(Mp(cx + x * math.cos(giro) - y * math.sin(giro), lim(cy + x * math.sin(giro) + y * math.cos(giro)), z)))
    for k in range(n):
        f = bm.faces.new((c, ring[k], ring[(k + 1) % n])); f.normal_update()
        if f.normal.z < 0: f.normal_flip()
def desgaste_camino(X0, X1, ya, yb, CAUSE):
    """Tanda 22: la losa del camino deja de ser una pieza lisa y recién puesta. Juntas de dilatación cada 6 m y la junta
    del centro, grietas selladas con alquitrán, parches de asfalto y grava del anillo que se ha ido saliendo por los bordes.
    Todo queda entre 2 y 5 mm por encima de la losa (z 0,04): no estorba al andar ni a la navegación."""
    rs = random.Random(2222); zt = 0.04; yc = (ya + yb) / 2; an = yb - ya
    xs = []; x = X0 - CAUSE + 3.0
    while x < X1 + CAUSE - 2.0: xs.append(x); x += 6.0
    for x in xs:
        box('alquitran', (0.024 + rs.random() * 0.012, an - 0.04, 0.008), Mp(x + (rs.random() - 0.5) * 0.04, yc, zt))
    for a, b in zip(xs, xs[1:]):       # la junta del centro, losa a losa: alguna falta y ninguna cae exactamente en línea
        if rs.random() < 0.9: box('alquitran', (b - a - 0.03, 0.018 + rs.random() * 0.012, 0.008), Mp((a + b) / 2, yc + (rs.random() - 0.5) * 0.03, zt))
    grietas = []
    for k in range(16):                # grietas selladas: nacen en una junta o en el borde y vagan unos metros
        x = rs.choice(xs) if k % 2 else rs.uniform(X0 - 14, X1 + 14); y = rs.uniform(ya + 0.3, yb - 0.3) if k % 2 else rs.choice((ya + 0.15, yb - 0.15))
        ang = rs.uniform(-0.6, 0.6) + (0 if k % 2 else (math.pi / 2 if y < yc else -math.pi / 2)); n = rs.randint(7, 15); pts = []; anchos = []
        for i in range(n):
            pts.append((x, y)); anchos.append((0.02 + 0.03 * math.sin(math.pi * i / (n - 1))) * rs.uniform(0.7, 1.2))
            ang += rs.uniform(-0.6, 0.6); st = rs.uniform(0.22, 0.5); x += math.cos(ang) * st; y = min(yb - 0.12, max(ya + 0.12, y + math.sin(ang) * st))
        cinta('alquitran', pts, anchos, zt + 0.003); grietas.append([round(pts[0][0], 2), round(pts[0][1], 2), round(pts[-1][0], 2), round(pts[-1][1], 2)])
    parches = [(14.0, 55.5, 2.6, 1.7, 0.04), (47.5, 58.5, 1.8, 1.4, -0.07), (71.0, 56.1, 3.2, 1.5, 0.02), (-9.5, 58.2, 2.0, 1.3, 0.05)]
    for px, py, sx, sy, rz in parches:   # parches de asfalto con el canto sellado
        Rz = -rz; c, s_ = math.cos(Rz), math.sin(Rz)
        box('suelo', (sx, sy, 0.012), Mp(px, py, zt), rotz=Rz)
        for ox, oy, bx, by in ((0, sy / 2, sx + 0.05, 0.05), (0, -sy / 2, sx + 0.05, 0.05), (sx / 2, 0, 0.05, sy + 0.05), (-sx / 2, 0, 0.05, sy + 0.05)):
            box('alquitran', (bx, by, 0.016), Mp(px, py, zt) + Vector((ox * c - oy * s_, ox * s_ + oy * c, 0)), rotz=Rz)
    # grava acumulada contra los bordillos (la misma textura del anillo, proyectada en el mundo)
    for k in range(46):
        lado = ya if k % 2 else yb; x = rs.uniform(X0 + 1.5, X1 - 1.5)
        lengua('tierra', x, lado + rs.uniform(-0.1, 0.1), rs.uniform(0.7, 2.6), rs.uniform(0.2, 0.6), zt + 0.002 + rs.random() * 0.002, rs, giro=rs.uniform(-0.12, 0.12), ylim=(ya + 0.02, yb - 0.02))
    for s, xg in ((1, X0 + 1.6), (-1, X1 - 1.6)):      # y lo que arrastran las ruedas al pasar por los portones
        for k in range(5):
            lengua('tierra', xg + s * rs.uniform(-0.6, 3.5), yc + rs.choice((-0.9, 0.9)) + rs.uniform(-0.35, 0.35), rs.uniform(0.5, 1.4), rs.uniform(0.12, 0.3), zt + 0.003, rs)
    EXT_OUT['desgaste'] = {'juntas': [round(v, 2) for v in xs if X0 < v < X1], 'grietas': grietas, 'parches': [list(q) for q in parches]}

def brecha(x, y):
    """Tanda 40 (Andres, 2026-11-18): un tramo del muro norte roto, con dos muñones, el dintel que aguanta y el canto
    desconchado. Tanda U (Andres, 2026-11-28): se empieza fuera, así que la brecha ya no está cegada: el cascote se ha
    apartado a los lados y queda un paso de 1,15 m de ancho (95 cm entre los desconchones) y 2,2 m libres de alto, de pie
    (la cápsula de pie llega a 1,92-1,96 m).
    Cascotes a los dos lados, fuera del paso, y una laja apoyada."""
    p = wpos(x, y); g = T * 0.45; R = random.Random(4040); DIN = 2.35
    box('muro', (0.45, g, HW), p + Vector((-0.775, 0, HW / 2))); box('muro', (0.4, g, HW), p + Vector((0.8, 0, HW / 2)))
    box('muro', (1.15, g, HW - DIN), p + Vector((0.025, 0, DIN + (HW - DIN) / 2)))
    for dx, w, h in ((-0.3, 0.3, 0.1), (0.2, 0.26, 0.14), (0.45, 0.18, 0.15)):                       # desconchones del dintel (lo más bajo, a 2,2 m)
        box('muro', (w, g * 0.8, h), p + Vector((dx, 0, DIN - h / 2)), rotz=R.uniform(-0.08, 0.08))
    for dx, w, h in ((-0.5, 0.1, 1.3), (0.55, 0.1, 0.9)):                                             # y de los muñones
        box('muro', (w, g * 0.8, h), p + Vector((dx, 0, h / 2)), rotz=R.uniform(-0.08, 0.08))
    for k in range(7):                                                                                # el cascote, apartado a los lados
        w, d, h = R.uniform(0.3, 0.6), R.uniform(0.4, 0.9), R.uniform(0.25, 0.45)
        s = -1 if k % 2 else 1
        box('muro', (w, d, h), p + Vector((s * R.uniform(1.25, 1.6), R.uniform(0.5, 1.6) * (1 if k < 4 else -1), h * 0.4)),
            rot=Matrix.Rotation(R.uniform(-0.5, 0.5), 4, 'Z') @ Matrix.Rotation(R.uniform(-0.25, 0.25), 4, 'X'))
    for k in range(16):                                                                               # desparramado dentro y fuera, fuera del paso
        s = -1 if k % 4 else 1; q = R.uniform(0.6, 2.4)
        w = R.uniform(0.12, 0.42) * (1.2 - q / 4)
        lado = -1 if k % 2 else 1
        box('muro', (w, w * R.uniform(0.6, 1.3), w * R.uniform(0.4, 0.8)), p + Vector((lado * R.uniform(0.75, 1.5), s * q, w * 0.25)), rot=Matrix.Rotation(R.uniform(0, 3.1), 4, 'Z') @ Matrix.Rotation(R.uniform(-0.4, 0.4), 4, 'Y'))
    box('muro', (0.7, 0.12, 0.95), p + Vector((1.45, -0.8, 0.4)), rot=Matrix.Rotation(0.3, 4, 'Z') @ Matrix.Rotation(-0.5, 4, 'X'))   # laja caída contra el muro
    EXT_OUT['brecha'] = {'pos': [round(p.x, 2), round(-p.y, 2)], 'paso': [round(p.x - 0.45, 2), round(p.x + 0.5, 2), round(DIN - 0.15, 2)], 'inicio': [round(p.x, 2), -42.0], 'giro': 90}

def monton(mat, cx, cy, rx, ry, h, rs, n=12):
    """Tanda U: montón de tierra (o de escombro) de contorno irregular: cima, un anillo a media altura y la base."""
    bm = bm_of(mat); top = bm.verts.new(Mp(cx, cy, h)); mid = []; low = []
    for k in range(n):
        a = 2 * math.pi * k / n; r = rs.uniform(0.75, 1.0)
        mid.append(bm.verts.new(Mp(cx + math.cos(a) * rx * r * 0.55, cy + math.sin(a) * ry * r * 0.55, h * rs.uniform(0.65, 0.8))))
        low.append(bm.verts.new(Mp(cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r, -0.06)))
    for k in range(n):
        j = (k + 1) % n
        for vs in ((top, mid[k], mid[j]), (mid[k], low[k], low[j], mid[j])):
            f = bm.faces.new(vs); f.normal_update()
            if f.normal.z < 0: f.normal_flip()

def exterior_norte(bx):
    """Tanda U (Andres, 2026-11-28): se empieza fuera de la base. Delante de la brecha del muro norte, una franja de tierra
    de 52 x 36 m (x -5..47, y -56..-19,5 en metros del plano) sobre la marisma, con montones de la obra (tierra), cascotes del
    muro y dos tubos de hormigón para cubrirse. Los bordes bajan en talud a la marisma; los juncos y los límites invisibles
    los pone relleno.py (exterior_norte). Barato: el material de la tierra del anillo y ninguna textura nueva."""
    x0, x1, y0, y1 = -5.0, 47.0, -56.0, -19.8
    box('tierra', (x1 - x0, y1 - y0, 0.4), Mp((x0 + x1) / 2, (y0 + y1) / 2, -0.2))
    box('tierra', (x1 - x0 + 3.0, 3.2, 0.3), Mp((x0 + x1) / 2, y0 - 1.45, -0.33), rot=Matrix.Rotation(-0.14, 4, 'X'))      # taludes
    box('tierra', (3.2, y1 - y0, 0.3), Mp(x0 - 1.45, (y0 + y1) / 2, -0.33), rot=Matrix.Rotation(-0.14, 4, 'Y'))
    box('tierra', (3.2, y1 - y0, 0.3), Mp(x1 + 1.45, (y0 + y1) / 2, -0.33), rot=Matrix.Rotation(0.14, 4, 'Y'))
    rs = random.Random(1983)
    montones = [(9.0, -36.0, 3.2, 2.2, 1.25), (31.0, -38.0, 3.5, 2.4, 1.3), (14.5, -27.0, 2.6, 1.8, 1.1), (36.0, -27.5, 2.8, 2.0, 1.15),
                (4.0, -46.0, 3.0, 2.4, 1.2), (26.5, -48.5, 3.2, 2.2, 1.25), (42.0, -44.0, 2.6, 2.0, 1.1), (-1.0, -30.0, 2.4, 2.0, 1.05)]
    for cx, cy, rx, ry, h in montones:
        monton('tierra', cx, cy, rx, ry, h, rs)
    for cx, cy in ((17.0, -22.6), (29.5, -23.5), (7.5, -24.5)):                       # escombro del muro, en montoncitos
        monton('muro', cx, cy, 1.3, 0.9, 0.55, rs, 8)
        for k in range(5):
            w = rs.uniform(0.25, 0.5)
            box('muro', (w, w * rs.uniform(0.6, 1.2), w * 0.6), Mp(cx + rs.uniform(-1.2, 1.2), cy + rs.uniform(-0.8, 0.8), 0.15),
                rot=Matrix.Rotation(rs.uniform(0, 3.1), 4, 'Z') @ Matrix.Rotation(rs.uniform(-0.4, 0.4), 4, 'Y'))
    tubos = [(28.0, -33.0, 0.1), (28.4, -34.25, -0.06), (11.0, -41.5, 1.4)]           # tubos de hormigón tumbados (1,1 m)
    for cx, cy, gz in tubos:
        cyl('hormigon', 0.55, 2.0, Mp(cx, cy, 0.55), rot=Matrix.Rotation(-gz, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=14)
    EXT_OUT['exterior'] = {'x0': x0, 'x1': x1, 'y0': y0, 'y1': -19.45, 'brecha_x': round(wpos(bx, 0).x, 2),
                           'montones': [[m[0], m[1], m[4]] for m in montones], 'tubos': [[t[0], t[1]] for t in tubos]}

def hangar():
    """Tanda 40: hangar de suministros en la franja sur, entre el camino y el muro, que era lo más vacío de la base. Nave de
    18 x 10,6 m con cubierta en arco de chapa, portón corredero abierto de 7 m hacia el camino (el camión para delante) y
    una sola bombilla de foco en el centro: las esquinas quedan a oscuras."""
    x0, x1, y0, y1, Hh, g = 40.0, 58.0, 63.0, 73.6, 4.2, 0.3
    W, D, cx, cy, pw, ph = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, 7.0, 3.6
    box('hormigon', (W, D, 0.08), Mp(cx, cy, 0.0)); box('hormigon', (pw + 1.0, y0 - 60.1, 0.06), Mp(cx, (y0 + 60.1) / 2, -0.01))   # solera y rampa al camino
    for xx in (x0 + g / 2, x1 - g / 2): box('pared', (g, D, Hh), Mp(xx, cy, Hh / 2))
    box('pared', (W, g, Hh), Mp(cx, y1 - g / 2, Hh / 2))
    lado = (W - pw) / 2
    for xx in (x0 + lado / 2, x1 - lado / 2): box('pared', (lado, g, Hh), Mp(xx, y0 + g / 2, Hh / 2))
    box('pared', (pw, g, Hh - ph), Mp(cx, y0 + g / 2, ph + (Hh - ph) / 2))
    for xx in (cx - pw / 2 - 0.12, cx + pw / 2 + 0.12): box('hierro', (0.24, g + 0.1, ph + 0.1), Mp(xx, y0 + g / 2, (ph + 0.1) / 2))   # jambas de perfil
    # cubierta: arco rebajado de chapa (N tramos) sobre cerchas, y testeros escalonados que cierran los hastiales
    N_, rise = 10, 1.5
    arco = lambda t: Hh + rise * math.sin(math.pi * t)
    for k in range(N_):
        ta, tb = k / N_, (k + 1) / N_; ya_, yb_, za, zb = y0 + D * ta, y0 + D * tb, arco(ta), arco(tb)
        L_ = math.hypot(yb_ - ya_, zb - za); ang = math.atan2(zb - za, yb_ - ya_)
        box('tejado', (W + 0.7, L_ + 0.05, 0.07), Mp(cx, (ya_ + yb_) / 2, (za + zb) / 2 + 0.03), rot=Matrix.Rotation(-ang, 4, 'X'))
        hm = min(za, zb) - Hh
        if hm > 0.02:
            for xx in (x0 + g / 2, x1 - g / 2): box('pared', (g, yb_ - ya_, hm), Mp(xx, (ya_ + yb_) / 2, Hh + hm / 2))
    for xx in (x0 + 4.5, cx, x1 - 4.5):
        box('hierro', (0.1, D - 0.4, 0.14), Mp(xx, cy, Hh - 0.07))                                   # tirante de la cercha
        for k in range(1, N_):
            t = k / N_; box('hierro', (0.06, 0.06, arco(t) - Hh), Mp(xx, y0 + D * t, (arco(t) + Hh) / 2))
    # portón corredero, abierto: dos hojas de chapa corridas a los lados por fuera, con su guía
    box('hierro', (W - 1.0, 0.08, 0.12), Mp(cx, y0 - 0.1, ph + 0.2))
    for s in (-1, 1):
        xh = cx + s * (pw / 2 + 1.85)
        box('hierro', (3.6, 0.07, ph), Mp(xh, y0 - 0.1, ph / 2 + 0.06))
        for q in (-1.2, 0.0, 1.2): box('oscuro', (0.06, 0.1, ph - 0.1), Mp(xh + q, y0 - 0.12, ph / 2 + 0.06))
    box('aviso', (1.6, 0.03, 0.5), Mp(cx, y0 - 0.03, ph + 0.75))
    box('oscuro', (0.03, 0.03, Hh + rise - 3.9 - 0.1), Mp(cx, cy, (Hh + rise + 3.9) / 2)); box('bombilla', (0.3, 0.3, 0.12), Mp(cx, cy, 3.9))
    EXT_OUT['hangar'] = {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1, 'alto': Hh, 'puerta': [cx, y0, pw, ph], 'luz': [cx, cy, 3.8]}
    # tanda 42: la trampilla. Acero nuevo en una solera vieja, al fondo, entre los bidones y los cajones: tres cerrojos por
    # fuera, bisagras gruesas y una rendija por la que sale un hilo de luz roja. No se abre en esta misión
    tx, ty = 44.8, 69.9
    box('hormigon', (2.5, 2.5, 0.05), Mp(tx, ty, 0.055)); box('oscuro', (2.02, 2.02, 0.02), Mp(tx, ty, 0.078))             # brocal y foso (negro)
    box('baliza', (1.98, 0.035, 0.012), Mp(tx, ty - 0.985, 0.084))                                                        # la rendija encendida, del lado de la puerta
    box('metal', (1.96, 1.9, 0.035), Mp(tx, ty + 0.03, 0.105))                                                            # la hoja
    for q in (-0.62, 0.0, 0.62): box('hierro', (0.05, 1.84, 0.03), Mp(tx + q, ty + 0.03, 0.135))                          # nervios
    for q in (-0.7, 0.7): box('hierro', (0.26, 0.12, 0.07), Mp(tx + q, ty + 0.99, 0.125)); cyl('oscuro', 0.035, 0.3, Mp(tx + q, ty + 1.02, 0.15), rot=Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=10)   # bisagras
    for q in (-0.7, 0.0, 0.7):                                                                                             # cerrojos con candado
        box('hierro', (0.1, 0.34, 0.035), Mp(tx + q, ty - 0.9, 0.14)); box('oscuro', (0.16, 0.08, 0.06), Mp(tx + q, ty - 1.08, 0.115)); box('aviso', (0.07, 0.05, 0.09), Mp(tx + q, ty - 1.13, 0.1))
    box('hierro', (0.36, 0.05, 0.05), Mp(tx, ty - 0.3, 0.15))                                                              # asa
    EXT_OUT['trampilla'] = {'pos': [tx, ty], 'lado': 2.0}

def cocina():
    """Tanda 42 (Andres, 2026-11-18): la cocina de la tropa, pegada al sur del calabozo, donde el patio estaba vacío. Nave baja
    de 9,6 x 5,4 m con puerta al patio (oeste), fogón de hierro con su tubo, mesa de despiece, poyo de acero y despensa. En la
    olla del rincón queda el hueso que le gusta al perro."""
    x0, x1, y0, y1, Hh, g = 58.0, 67.6, 32.0, 37.4, 2.9, 0.25
    W, D, cx, cy, dy, dw, dh = x1 - x0, y1 - y0, (x0 + x1) / 2, (y0 + y1) / 2, 35.4, 1.6, 2.1
    box('suelo_int', (W - 0.1, D - 0.1, 0.06), Mp(cx, cy, 0.03))
    box('pared', (W, 0.14, Hh), Mp(cx, y0 + 0.07, Hh / 2)); box('pared', (W, g, Hh), Mp(cx, y1 - g / 2, Hh / 2)); box('pared', (g, D, Hh), Mp(x1 - g / 2, cy, Hh / 2))
    na, nb = (dy - dw / 2) - y0, y1 - (dy + dw / 2)                                                 # pared oeste: dos paños y el dintel
    box('pared', (g, na, Hh), Mp(x0 + g / 2, y0 + na / 2, Hh / 2)); box('pared', (g, nb, Hh), Mp(x0 + g / 2, y1 - nb / 2, Hh / 2))
    box('pared', (g, dw, Hh - dh), Mp(x0 + g / 2, dy, dh + (Hh - dh) / 2))
    for q in (-1, 1): box('madera', (g + 0.06, 0.08, dh), Mp(x0 + g / 2, dy + q * (dw / 2 - 0.04), dh / 2))   # marco
    box('madera', (g + 0.06, dw, 0.08), Mp(x0 + g / 2, dy, dh - 0.04))
    box('madera', (0.05, dw - 0.2, dh - 0.12), Mp(x0 - 0.04, dy - dw / 2 - (dw - 0.2) / 2 - 0.03, dh / 2))   # hoja abierta del todo, pegada a la pared (a 78 grados estorbaba el paso)
    box('aviso', (0.03, 0.9, 0.3), Mp(x0 - 0.02, dy, dh + 0.38))
    box('techo_int', (W - 0.2, D - 0.2, 0.05), Mp(cx, cy, Hh - 0.025)); box('tejado', (W + 0.5, D + 0.3, 0.1), Mp(cx, cy + 0.1, Hh + 0.05))
    box('ventana_on', (1.3, 0.04, 0.7), Mp(x0 + 2.2, y1 + 0.01, 1.75)); box('ventana_on', (0.04, 0.9, 0.5), Mp(x1 + 0.01, cy, 2.0))   # se ve encendida desde el patio
    # fogón de hierro contra la pared norte, con campana y tubo que sale por la cubierta (se lee «cocina» desde fuera)
    fx = 63.4
    box('oscuro', (2.4, 0.85, 0.82), Mp(fx, y0 + 0.6, 0.41)); box('hierro', (2.5, 0.95, 0.05), Mp(fx, y0 + 0.62, 0.845))
    for q in (-0.75, 0.0, 0.75): cyl('oscuro', 0.2, 0.02, Mp(fx + q, y0 + 0.62, 0.88), seg=14); box('hierro', (0.5, 0.03, 0.34), Mp(fx + q, y0 + 1.04, 0.42))
    box('metal', (2.6, 1.0, 0.5), Mp(fx, y0 + 0.62, 2.05)); cyl('metal', 0.14, Hh + 1.3 - 2.3, Mp(fx, y0 + 0.5, (Hh + 1.3 + 2.3) / 2), seg=12)
    cyl('metal', 0.2, 0.06, Mp(fx, y0 + 0.5, Hh + 1.36), seg=12)
    cyl('hierro', 0.3, 0.42, Mp(fx - 0.75, y0 + 0.62, 1.1), seg=20); cyl('oscuro', 0.2, 0.26, Mp(fx + 0.75, y0 + 0.62, 1.02), seg=14)   # ollas sobre el fuego
    # poyo de acero con pila en la pared este, y barra de ganchos encima
    box('metal', (0.7, 3.4, 0.05), Mp(x1 - g - 0.37, cy + 0.5, 0.88)); box('oscuro', (0.62, 3.3, 0.82), Mp(x1 - g - 0.37, cy + 0.5, 0.42)); box('oscuro', (0.5, 0.7, 0.03), Mp(x1 - g - 0.37, cy + 1.4, 0.9))
    cyl('hierro', 0.015, 3.0, Mp(x1 - g - 0.12, cy + 0.5, 1.95), rot=Matrix.Rotation(math.pi / 2, 4, 'X'), seg=8)
    for k in range(6):
        yy = cy - 0.75 + k * 0.5; box('hierro', (0.012, 0.012, 0.14), Mp(x1 - g - 0.12, yy, 1.88))
        if k % 2 == 0: cyl('oscuro', 0.13, 0.02, Mp(x1 - g - 0.1, yy, 1.66), rot=Matrix.Rotation(math.pi / 2, 4, 'Y'), seg=14); box('oscuro', (0.015, 0.03, 0.24), Mp(x1 - g - 0.1, yy, 1.86))   # sartenes
    # mesa de despiece en el centro
    box('madera', (2.2, 0.95, 0.07), Mp(61.6, cy + 0.2, 0.8))
    for a in (-1, 1):
        for b in (-1, 1): box('madera', (0.09, 0.09, 0.78), Mp(61.6 + a * 0.98, cy + 0.2 + b * 0.38, 0.39))
    box('hierro', (0.34, 0.07, 0.012), Mp(61.2, cy + 0.1, 0.845), rotz=0.5)                                 # cuchilla
    # despensa: estantes de tabla en la pared sur y el rincón de la olla fría (suroeste), con su tajo
    for z in (0.5, 1.05, 1.6): box('madera', (3.6, 0.36, 0.035), Mp(64.6, y1 - g - 0.19, z))
    for xx in (62.8, 64.6, 66.4): box('madera', (0.05, 0.36, 1.65), Mp(xx, y1 - g - 0.19, 0.83))
    ox, oy = x0 + 0.95, y1 - 0.95
    cyl('madera', 0.32, 0.5, Mp(ox + 0.9, oy + 0.1, 0.25), seg=14)                                           # tajo
    cyl('hierro', 0.34, 0.5, Mp(ox, oy, 0.25), seg=24); cyl('hierro', 0.365, 0.035, Mp(ox, oy, 0.5), seg=24); cyl('oscuro', 0.31, 0.02, Mp(ox, oy, 0.51), seg=24)   # la olla grande, en el suelo: hierro negro con su reborde
    for q in (-1, 1): box('hierro', (0.05, 0.16, 0.03), Mp(ox + q * 0.37, oy, 0.4))   # asas
    EXT_OUT['cocina'] = {'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1, 'alto': Hh, 'puerta': [x0, dy, dw, dh], 'luz': [cx - 0.6, cy + 0.3, 2.6], 'olla': [ox, oy], 'fogon': [fx, y0 + 0.6]}

def build_exterior():
    """Tanda 20 (Andres, 2026-11-14): el muro perimetral EXT casillas más afuera por los cuatro lados, un portón de entrada al oeste
    y otro de salida al este, y un camino que cruza la base de uno a otro por la franja sur. Dentro del muro antiguo no se mueve nada."""
    X0, X1, Y0, Y1 = -EXT * T, (COLS + EXT) * T, -EXT * T, (ROWS + EXT) * T
    GR = (ROWS - 1, ROWS, ROWS + 1); ya, yb = GR[0] * T, (GR[-1] + 1) * T; yc = (ya + yb) / 2; CAUSE = 120.0   # filas del portón, ancho del camino y largo del terraplén de fuera
    # suelo del anillo (el asfalto de la base se queda como estaba) y terraplén del camino sobre la marisma
    for sx, sy, cx, cy in ((X1 - X0, -Y0, (X0 + X1) / 2, Y0 / 2), (X1 - X0, Y1 - ROWS * T, (X0 + X1) / 2, (ROWS * T + Y1) / 2), (-X0, ROWS * T, X0 / 2, ROWS * T / 2), (X1 - COLS * T, ROWS * T, (COLS * T + X1) / 2, ROWS * T / 2)):
        box('tierra', (sx, sy, 0.4), Mp(cx, cy, -0.2))
    for s in (-1, 1):
        box('tierra', (CAUSE, 13.0, 0.7), Mp((X0 - CAUSE / 2) if s < 0 else (X1 + CAUSE / 2), yc, -0.37))
        for k in range(int(CAUSE / 6)):      # hitos del terraplén
            for q in (-5.6, 5.6): box('hormigon', (0.22, 0.22, 0.8), Mp((X0 - 3 - k * 6) if s < 0 else (X1 + 3 + k * 6), yc + q, 0.4))
    box('camino', (X1 - X0 + 2 * CAUSE, yb - ya, 0.24), Mp((X0 + X1) / 2, yc, -0.08))
    for q in (ya - 0.1, yb + 0.1): box('hormigon', (X1 - X0 + 2 * CAUSE, 0.24, 0.3), Mp((X0 + X1) / 2, q, -0.08))   # bordillo enrasado
    desgaste_camino(X0, X1, ya, yb, CAUSE)
    # muro nuevo, con sus contrafuertes y la alambrada
    def tramo(x, y, size):
        p = wpos(x, y); box('muro', size, p + Vector((0, 0, HW / 2)))
        if (x + y) % 3 == 0 and y not in (GR[0] - 1, GR[-1] + 1):
            box('muro', (0.6, 0.6, HW + 0.1), p + Vector((0, 0, HW / 2))); box('oscuro', (0.06, 0.06, 1.0), p + Vector((0, 0, HW + 0.5)))
    BX = 10   # tanda 40: columna de la brecha del muro norte (por ahí entra Cuttlas)
    for x in range(-EXT, COLS + EXT):
        for y in (-EXT, ROWS + EXT - 1):
            if x == BX and y == -EXT: brecha(x, y); continue
            tramo(x, y, (T, T * 0.45, HW))
    exterior_norte(BX)   # tanda U: se empieza fuera, delante de la brecha
    hangar(); cocina()
    for y in range(-EXT + 1, ROWS + EXT - 1):
        if y in GR: continue
        for x in (-EXT, COLS + EXT - 1): tramo(x, y, (T * 0.45, T, HW))
    xw, xe, yn, ys = X0 + T / 2, X1 - T / 2, Y0 + T / 2, Y1 - T / 2
    for k in range(3):
        z = HW + 0.35 + k * 0.28
        for yy in (yn, ys): box('oscuro', (X1 - X0 - 2, 0.02, 0.02), Mp((X0 + X1) / 2, yy, z))
        for xx in (xw, xe):
            box('oscuro', (0.02, ya - 0.7 - yn, 0.02), Mp(xx, (yn + ya - 0.7) / 2, z)); box('oscuro', (0.02, ys - yb - 0.7, 0.02), Mp(xx, (yb + 0.7 + ys) / 2, z))
    # el tabique que separa el patio norte de la zona este sigue hasta el muro nuevo
    for x, y in EXT_OUT['conserva']:
        if y == 0 and cell(x, 1) == '#':
            for k in range(1, EXT): box('muro', (T * 0.5, T, HW), wpos(x, -k, HW / 2))
            EXT_OUT.setdefault('tabiques', []).append([x, -EXT + 1, x, -1])
    # portones: pilares, hoja corredera con su carril, garita, báculo y cartel. Entrada (oeste) cerrada; salida (este) con la hoja corrida
    for xx, s in ((xw, 1), (xe, -1)):     # s: hacia dentro de la base
        for yy in (ya - 0.3, yb + 0.3):       # los pilares asoman 5 cm al hueco: el paso libre queda en 5,9 m
            box('muro', (1.1, 0.7, HW + 0.5), Mp(xx, yy, (HW + 0.5) / 2)); box('hormigon', (1.3, 0.9, 0.14), Mp(xx, yy, HW + 0.57)); box('oscuro', (0.06, 0.06, 1.0), Mp(xx, yy, HW + 1.1))
        xi = xx + s * 0.62
        box('hierro', (0.06, (yb - ya) * 2 + 1.6, 0.03), Mp(xi, yb + 0.5, 0.055))                              # carril
        box('hierro', (0.1, 0.1, 2.9), Mp(xi + s * 0.14, yb + 0.5, 1.45)); box('hierro', (0.36, 0.1, 0.08), Mp(xi + s * 0.02, yb + 0.5, 2.86))   # guía
        if s > 0:
            # la hoja de la entrada va en su propia malla (hojaentrada_*): en Unreal se corre hacia el sur para el camión
            guardado = dict(BM); BM.clear(); porton(xi, ya - 0.3, yb + 0.3); flush('hojaentrada'); BM.update(guardado)
        else: porton(xi, yb + 0.2, yb + 0.2 + (yb - ya) + 0.6)
        gx = xx + s * 3.2; garita(gx, ya - 2.4, s < 0, s); mx = gx + s * 1.2; baculo(mx, ya - 0.4, 2.8)
        box('hierro', (0.05, 0.05, 1.5), Mp(mx + s * 1.6, yb + 0.5, 0.75)); box('aviso', (0.03, 0.7, 0.45), Mp(mx + s * 1.6, yb + 0.5, 1.4))
        EXT_OUT['entrada' if s > 0 else 'salida'] = {'pos': [xx, yc], 'ancho': yb - ya, 'garita': [gx, ya - 2.4], 'farol': [mx, ya + 2.4, 3.8], 'baculo': [mx, ya - 0.4], 'hoja': 'cerrada' if s > 0 else 'abierta', 'recorrido': (yb - ya) + 0.4,
                                                         'barrera': {'pos': [xx + s * 5.0, ya], 'giro': 90, 'largo': yb - ya}, 'meta': [xx + s * 0.5, yc]}
    # portillo de la marisma: puerta de chapa en el muro sur, lejos de los portones (la partida acaba al usarlo: no se abre de verdad)
    px = 3.1; yi = ys - T * 0.225
    for q, k in ((yi - 0.04, -1), (ys + T * 0.225 + 0.04, 1)):
        box('hierro', (1.0, 0.1, 2.1), Mp(px, q, 1.05)); box('oscuro', (1.24, 0.14, 0.12), Mp(px, q, 2.16)); box('oscuro', (0.05, 0.05, 0.2), Mp(px + 0.38, q + k * 0.06, 1.05))
        for a in (-0.56, 0.56): box('oscuro', (0.12, 0.14, 2.1), Mp(px + a, q, 1.05))
    box('aviso', (0.3, 0.03, 0.2), Mp(px, yi - 0.1, 1.65))
    # tanda 21: aplique sobre el portillo (antes era una mancha negra en el muro) y farolas a lo largo del camino, del lado
    # del anillo y con el brazo hacia el norte. Van separadas: entre charco y charco de luz queda sombra para cruzar
    box('oscuro', (0.24, 0.1, 0.14), Mp(px, yi - 0.09, 2.5)); box('bombilla', (0.14, 0.06, 0.08), Mp(px, yi - 0.16, 2.47))
    EXT_OUT['portillo_luz'] = [px, round(yi - 0.3, 2), 2.4]
    fx0, fx1 = EXT_OUT['entrada']['farol'][0], EXT_OUT['salida']['farol'][0]; NF = 3; EXT_OUT['farolas'] = []
    for k in range(1, NF + 1):
        fx = round(fx0 + (fx1 - fx0) * k / (NF + 1), 1); baculo(fx, yb + 0.5, 2.8, -1); EXT_OUT['farolas'].append([fx, round(yb + 0.5 - 2.8, 2), 3.8])
    for k in ('entrada', 'salida'): EXT_OUT[k] = json.loads(json.dumps(EXT_OUT[k]), parse_float=lambda v: round(float(v), 3))
    EXT_OUT.update({'casillas': EXT, 'x0': X0, 'x1': X1, 'y0': Y0, 'y1': Y1, 'camino': {'y': yc, 'ancho': yb - ya, 'x0': X0 - CAUSE, 'x1': X1 + CAUSE, 'alto': 0.04},
                    'portillo': [px, round(yi - 0.65, 2)], 'filas_porton': list(GR)})

def build_world():
    # suelo de la base y marisma alrededor
    box('suelo', (COLS * T, ROWS * T, 0.4), (COLS * T / 2, -ROWS * T / 2, -0.2))
    box('marisma', (900, 900, 0.2), (COLS * T / 2, -ROWS * T / 2, -0.45))
    for y in range(ROWS):
        for x in range(COLS):
            c = cell(x, y); p = wpos(x, y)
            if c == '#' and EXT and (x in (0, COLS - 1) or y in (0, ROWS - 1)): ext_borde(x, y, p)
            elif c == '#':
                box('muro', (T, T * 0.45, HW) if (y in (0, ROWS - 1)) else (T * 0.45, T, HW) if x in (0, COLS - 1) else (T * 0.5, T, HW), p + Vector((0, 0, HW / 2)))
                if (x + y) % 3 == 0 and (x in (0, COLS - 1) or y in (0, ROWS - 1)):   # contrafuerte y poste de alambrada
                    box('muro', (0.6, 0.6, HW + 0.1), p + Vector((0, 0, HW / 2)))
                    box('oscuro', (0.06, 0.06, 1.0), p + Vector((0, 0, HW + 0.5)))
            elif c == 'W':
                box('pared', (T, T, HB), p + Vector((0, 0, HB / 2)))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):      # ventanas hacia el patio
                    n = cell(x + dx, y + dy)
                    if n in '.slP' and rnd(x, y, dx * 3 + dy) < 0.42:
                        on = rnd(x, y, 9 + dx + dy * 2) < 0.55; q = p + Vector((dx * (T / 2 + 0.005), -dy * (T / 2 + 0.005), 2.05))
                        s = (0.05, 1.15, 0.85) if dx else (1.15, 0.05, 0.85)
                        box('ventana_on' if on else 'ventana_off', s, q)
                        fr = (0.09, 1.3, 0.07) if dx else (1.3, 0.09, 0.07)
                        box('oscuro', fr, q + Vector((0, 0, 0.46))); box('pared', (0.16, 1.4, 0.08) if dx else (1.4, 0.16, 0.08), q + Vector((0, 0, -0.47)))
                        for k in (-0.38, -0.19, 0, 0.19, 0.38):           # reja
                            box('oscuro', (0.03, 0.03, 0.9), q + (Vector((dx * 0.05, k, 0)) if dx else Vector((k, -dy * 0.05, 0))))
            elif c in 'DLVbB':
                horiz = cell(x - 1, y) in 'W#' and cell(x + 1, y) in 'W#'     # el muro corre en X: la puerta mira a ±Y
                top = HB if building(x, y) or c != 'D' or True else HW
                mat = 'pared'
                if horiz:
                    box(mat, (T, 0.5, top - 2.2), p + Vector((0, 0, 2.2 + (top - 2.2) / 2)))
                    for s in (-1, 1): box(mat, (0.35, 0.5, 2.2), p + Vector((s * 0.825, 0, 1.1)))
                    if c == 'b': GLB or bars(p, True)   # en el visor la reja es una pieza aparte, para poder abrirla
                    elif c == 'D': box('hierro', (0.07, 1.3, 2.2), p + Vector((-0.62, 0.72, 1.1)), rotz=-0.12); box('oscuro', (0.12, 0.05, 0.2), p + Vector((-0.55, 1.2, 1.05)))   # hoja abierta
                    elif not (GLB and c in 'LV'): box('hierro', (1.3, 0.07, 2.2), p + Vector((0, 0, 1.1))); box('oscuro', (0.05, 0.12, 0.2), p + Vector((0.45, 0, 1.05)))   # en el visor esas dos hojas son piezas aparte, para poder abrirlas
                else:
                    box(mat, (0.5, T, top - 2.2), p + Vector((0, 0, 2.2 + (top - 2.2) / 2)))
                    for s in (-1, 1): box(mat, (0.5, 0.35, 2.2), p + Vector((0, s * 0.825, 1.1)))
                    if c == 'b': GLB or bars(p, False)
                    elif c == 'D': box('hierro', (1.3, 0.07, 2.2), p + Vector((0.72, 0.62, 1.1)), rotz=-0.12); box('oscuro', (0.05, 0.12, 0.2), p + Vector((1.2, 0.55, 1.05)))
                    elif not (GLB and c in 'LV'): box('hierro', (0.07, 1.3, 2.2), p + Vector((0, 0, 1.1))); box('oscuro', (0.12, 0.05, 0.2), p + Vector((0, 0.45, 1.05)))
            if building(x, y) or c in 'LVbB' or (c == 'D' and (roomy(x - 1, y) or roomy(x + 1, y) or roomy(x, y - 1) or roomy(x, y + 1))):
                box('tejado', (T + 0.02, T + 0.02, 0.22), p + Vector((0, 0, HB + 0.11)))
                if c != 'W': box('suelo_int', (T, T, 0.03), p + Vector((0, 0, 0.012))); box('techo_int', (T, T, 0.04), p + Vector((0, 0, HB - 0.02)))
                if c == 'W': box('pared', (T + 0.14, T + 0.14, 0.3), p + Vector((0, 0, HB + 0.33)))   # peto
                elif rnd(x, y, 5) < 0.06: box('metal', (1.1, 0.8, 0.7), p + Vector((0, 0, HB + 0.57)), rotz=rnd(x, y, 6))
                elif rnd(x, y, 7) < 0.04: cyl('metal', 0.18, 1.1, p + Vector((0, 0, HB + 0.75)))
    # alambrada sobre el muro: tres hilos por lado
    Wm, Hm = COLS * T, ROWS * T
    if EXT: build_exterior()
    for k in range(0 if EXT else 3):
        z = HW + 0.35 + k * 0.28
        for yy in (-1.0, -(Hm - 1.0)): box('oscuro', (Wm - 2, 0.02, 0.02), (Wm / 2, yy, z))
        for xx in (1.0, Wm - 1.0): box('oscuro', (0.02, Hm - 2, 0.02), (xx, -Hm / 2, z))
    # mástil de antena sobre comunicaciones, con baliza roja
    a = wpos(9, 11, HB + 0.2)
    for sx in (-1, 1):
        for sy in (-1, 1): box('metal', (0.06, 0.06, 14), a + Vector((sx * 0.3, sy * 0.3, 7)))
    for i in range(14):
        z = 0.5 + i; s = 1 if i % 2 else -1
        for sy in (-1, 1): box('metal', (0.72, 0.03, 0.03), a + Vector((0, sy * 0.3, z)), rot=Matrix.Rotation(s * sy * 0.95, 4, 'Y'))
        for sx in (-1, 1): box('metal', (0.03, 0.72, 0.03), a + Vector((sx * 0.3, 0, z)), rot=Matrix.Rotation(s * sx * 0.95, 4, 'X'))
    cyl('baliza', 0.12, 0.25, a + Vector((0, 0, 14.2)), seg=10)
    for k in range(3): box('oscuro', (1.6, 0.04, 0.04), a + Vector((0, 0, 10 + k * 1.2)), rotz=k * 1.0)
    flush()

CAM_XY = [(3.0, -11.4), (18.4, -18.0), (40.2, -13.4), (49.4, -26.0)]   # posiciones de las cámaras a pie de suelo
def rain(n=34000):
    # cada gota es una raya: dos planos cruzados muy finos, inclinados por el viento
    V, F = [], []
    for i in range(n):
        x = random.uniform(-4, COLS * T + 4); y = -random.uniform(-4, ROWS * T + 4); z = random.uniform(0.2, 12); l = random.uniform(0.3, 0.75); w = 0.0013
        if any((x - cx) ** 2 + (y - cy) ** 2 < 20 for cx, cy in CAM_XY): continue
        for ax, ay in ((w, 0), (0, w)):
            k = len(V); V += [(x - ax, y - ay, z), (x + ax, y + ay, z), (x + ax + l * 0.07, y + ay, z + l), (x - ax + l * 0.07, y - ay, z + l)]; F.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('lluvia'); me.from_pydata(V, [], F); me.materials.append(MAT['lluvia'])
    o = bpy.data.objects.new('lluvia', me); col.objects.link(o); o.visible_shadow = False

# ---------------------------------------------------------------- modelos del juego (assets/models/*.glb) con materiales reales
PROTO = {}
def proto(name):
    if name in PROTO: return PROTO[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(R, 'assets', 'models', name + '.glb'))
    o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH'][0]
    for x in [x for x in bpy.data.objects if x not in before and x is not o]: bpy.data.objects.remove(x)
    o.parent = None; o.rotation_mode = 'XYZ'
    for i, s in enumerate(o.material_slots):
        base = s.material.name.split('.')[0]
        s.material = MAT.get(base, MAT['metal'])
    box_uv(o.data)
    if not GLB: md = o.modifiers.new('bisel', 'BEVEL'); md.width = 0.012; md.segments = 2; md.limit_method = 'ANGLE'
    for c in list(o.users_collection): c.objects.unlink(o)
    PROTO[name] = o; return o
def place(name, pos, rotz=0.0, scale=1.0):
    o = proto(name).copy(); col.objects.link(o); o.location = pos; o.rotation_euler = (0, 0, rotz); o.scale = (scale,) * 3; return o

def lamp(kind, name, pos, color, power, **kw):
    d = bpy.data.lights.new(name, kind); d.color = color; d.energy = power
    for k, v in kw.items(): setattr(d, k, v)
    o = bpy.data.objects.new(name, d); col.objects.link(o); o.location = pos; LIGHTS.append(o); return o
def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- piezas redondeadas (sombreado suave) para vehículos
SM = {}
def _append(mat, bm):
    me = bpy.data.meshes.new('tmp'); bm.to_mesh(me); bm.free()
    if mat not in SM: SM[mat] = bmesh.new()
    SM[mat].from_mesh(me); bpy.data.meshes.remove(me)
def rbox(mat, size, center, r=0.04, seg=3, rot=None, M0=None):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if r > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(r, min(size) * 0.45), segments=seg, affect='EDGES', profile=0.5)
    M = Matrix.Translation(center) @ (rot if rot is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=(M0 @ M) if M0 is not None else M, verts=bm.verts); _append(mat, bm)
def rcyl(mat, radius, depth, center, axis='Z', r=0.03, seg=28, M0=None, bseg=3):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=radius, radius2=radius, depth=depth)
    if r > 0:
        rim = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and abs(abs(e.verts[0].co.z) - depth / 2) < 1e-6]
        bmesh.ops.bevel(bm, geom=rim, offset=min(r, depth * 0.45, radius * 0.45), segments=bseg, affect='EDGES', profile=0.5)
    rot = {'Z': Matrix.Identity(4), 'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
    M = Matrix.Translation(center) @ rot
    bmesh.ops.transform(bm, matrix=(M0 @ M) if M0 is not None else M, verts=bm.verts); _append(mat, bm)
def flush_smooth(prefix):
    for mat, bm in SM.items():
        me = bpy.data.meshes.new(prefix + '_' + mat); bm.to_mesh(me); bm.free(); me.materials.append(MAT[mat])
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38)); box_uv(me)
        o = bpy.data.objects.new(prefix + '_' + mat, me); col.objects.link(o)
    SM.clear()

def rprofile(mat, pts, width, center=(0, 0, 0), r=0.03, seg=2, M0=None, along='X'):
    """Extruye un perfil 2D. along='X': puntos (y, z) extruidos a lo ancho; along='Y': puntos (x, z) extruidos a lo largo."""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((-width / 2, a, b)) for a, b in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(width, 0, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
    if r > 0: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=r, segments=seg, affect='EDGES', profile=0.5, clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    M = Matrix.Translation(center) @ (Matrix(((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))) if along == 'Y' else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=(M0 @ M) if M0 is not None else M, verts=bm.verts); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); _append(mat, bm)

def truck(pos, rotz):
    """Camión ligero 4x4 de cabina corta y ruedas grandes (del estilo de los Unimog de la época), con caja de lona.
    Frente hacia -Y; mide 4 x 2,1 m y cabe en el bloque de 4 x 4 m del plano."""
    M0 = Matrix.Translation(pos) @ Matrix.Rotation(rotz, 4, 'Z'); V = Vector; rad = math.radians
    B = lambda mat, size, c, r=0.02, rot=None: rbox(mat, size, V(c), r, 2, rot, M0)
    C = lambda mat, ra, dep, c, axis='Z', r=0.02, seg=24: rcyl(mat, ra, dep, V(c), axis, r, seg, M0)
    Pr = lambda mat, pts, w, c=(0, 0, 0), r=0.03, along='X': rprofile(mat, pts, w, V(c), r, 2, M0, along)
    arc = lambda y0, z0, R, th, a0=18, a1=162, n=10: [(y0 + R * math.cos(rad(a0 + (a1 - a0) * k / n)), z0 + R * math.sin(rad(a0 + (a1 - a0) * k / n))) for k in range(n + 1)] + [(y0 + (R - th) * math.cos(rad(a1 - (a1 - a0) * k / n)), z0 + (R - th) * math.sin(rad(a1 - (a1 - a0) * k / n))) for k in range(n + 1)]
    RW, ZW = 0.5, 0.5; AX = (-1.12, 1.18)
    # ruedas con taco, llanta de disco y tuercas
    for s in (-1, 1):
        for y in AX:
            x = s * 0.86
            C('goma', RW - 0.025, 0.3, (x, y, ZW), 'X', 0.07, 40)
            for k in range(26):
                a = k * 2 * math.pi / 26; side = 1 if k % 2 else -1
                rbox('goma', (0.15, 0.085, 0.05), V((x + side * 0.07, y + math.cos(a) * (RW - 0.012), ZW + math.sin(a) * (RW - 0.012))), 0.008, 1, Matrix.Rotation(a - math.pi / 2, 4, 'X') @ Matrix.Rotation(side * 0.35, 4, 'Z'), M0)
            C('goma', 0.41, 0.33, (x, y, ZW), 'X', 0.05, 40)                                   # flanco
            C('oliva', 0.31, 0.2, (x + s * 0.075, y, ZW), 'X', 0.03, 32); C('bajos', 0.25, 0.2, (x + s * 0.079, y, ZW), 'X', 0.04, 28); C('oliva', 0.2, 0.2, (x + s * 0.086, y, ZW), 'X', 0.03, 24)
            C('oliva', 0.09, 0.14, (x + s * 0.15, y, ZW), 'X', 0.03, 16)
            for k in range(6):
                a = k * math.pi / 3; C('metal', 0.02, 0.03, (x + s * 0.186, y + math.cos(a) * 0.15, ZW + math.sin(a) * 0.15), 'X', 0.004, 6)
            # ballestas y guardabarros
            for k in range(4): B('bajos', (0.07, 1.0 - k * 0.16, 0.022), (s * 0.5, y, ZW + 0.2 + k * 0.024), 0.004)
        Pr('oliva', arc(AX[0], ZW, 0.66, 0.035), 0.44, (s * 0.86, 0, 0), 0.01)
        Pr('bajos', arc(AX[1], ZW, 0.64, 0.03, 30, 150), 0.4, (s * 0.86, 0, 0), 0.008)
        B('goma', (0.4, 0.02, 0.36), (s * 0.86, AX[1] + 0.6, 0.52), 0.004)
        B('bajos', (0.12, 3.75, 0.2), (s * 0.4, 0.02, 0.86), 0.02)                               # largueros
        B('bajos', (0.3, 0.6, 0.05), (s * 1.0, -0.62, 0.72), 0.012); B('bajos', (0.04, 0.04, 0.3), (s * 0.95, -0.4, 0.86), 0.008); B('bajos', (0.04, 0.04, 0.3), (s * 0.95, -0.84, 0.86), 0.008)   # estribo
        # faros con aro, intermitentes, retrovisores, puertas
        C('oscuro', 0.125, 0.07, (s * 0.72, -1.93, 1.22), 'Y', 0.015, 24); C('faro', 0.1, 0.06, (s * 0.72, -1.955, 1.22), 'Y', 0.02, 24); C('metal', 0.112, 0.02, (s * 0.72, -1.962, 1.22), 'Y', 0.006, 24)
        B('piloto', (0.09, 0.035, 0.06), (s * 0.72, -1.95, 1.4), 0.01)
        B('oscuro', (0.025, 0.025, 0.42), (s * 1.06, -1.2, 1.95), 0.006, Matrix.Rotation(s * -0.25, 4, 'Y')); B('oscuro', (0.035, 0.15, 0.24), (s * 1.12, -1.22, 2.12), 0.015)
        B('cristal', (0.02, 0.62, 0.4), (s * 1.004, -0.64, 1.98), 0.006)
        for yy in (-1.02, -0.22): B('bajos', (0.012, 0.014, 0.72), (s * 1.006, yy, 1.36), 0)   # juntas de la puerta
        B('bajos', (0.012, 0.8, 0.014), (s * 1.006, -0.62, 1.0), 0); B('metal', (0.025, 0.11, 0.025), (s * 1.02, -0.32, 1.62), 0.008)
        # adrales de chapa con nervios, pilotos traseros
        B('oliva', (0.035, 1.98, 0.42), (s * 1.03, 1.0, 1.31), 0.008); B('oliva', (0.05, 1.98, 0.04), (s * 1.035, 1.0, 1.52), 0.01)
        for yy in (0.1, 0.55, 1.0, 1.45, 1.9): B('oliva', (0.05, 0.06, 0.4), (s * 1.045, yy, 1.3), 0.01)
        for yy in (0.4, 1.0, 1.6): B('metal', (0.03, 0.05, 0.03), (s * 1.07, yy, 1.42), 0.006); B('oscuro', (0.012, 0.03, 0.34), (s * 1.075, yy, 1.6), 0.003)   # ganchos y correas de la lona
        B('piloto', (0.12, 0.03, 0.08), (s * 0.88, 2.0, 1.0), 0.01); B('faro', (0.06, 0.03, 0.06), (s * 0.72, 2.0, 1.0), 0.008)
        B('bajos', (0.05, 0.16, 0.08), (s * 0.5, -1.99, 0.84), 0.015)                           # ganchos de remolque
    for y in AX:
        C('bajos', 0.065, 1.6, (0, y, ZW), 'X', 0, 12); B('bajos', (0.34, 0.36, 0.34), (0.12, y, ZW), 0.13)
    C('bajos', 0.045, 2.2, (0.12, 0.03, 0.6), 'Y', 0, 8)
    B('bajos', (2.0, 0.1, 0.2), (0, -1.93, 0.82), 0.03); B('bajos', (1.9, 0.08, 0.14), (0, 1.97, 0.84), 0.02); B('metal', (0.4, 0.015, 0.11), (0.0, -1.985, 0.82), 0.003)
    # cabina: perfil con morro corto inclinado y parabrisas tendido
    Pr('oliva', [(-1.9, 0.95), (-1.9, 1.5), (-1.82, 1.6), (-1.38, 1.72), (-1.12, 2.3), (-0.2, 2.3), (-0.12, 2.22), (-0.12, 0.95)], 2.0, r=0.045)
    Pr('lona', [(-1.1, 2.3), (-1.06, 2.36), (-0.24, 2.36), (-0.2, 2.3)], 1.9, r=0.012)
    ws = Matrix.Rotation(math.atan2(0.58, 0.26), 4, 'X')
    for s in (-1, 1): B('cristal', (0.82, 0.5, 0.02), (s * 0.44, -1.262, 2.005), 0.004, ws)
    B('oliva', (0.05, 0.56, 0.03), (0, -1.265, 2.006), 0.006, ws); B('bajos', (1.84, 0.025, 0.03), (0, -1.395, 1.735), 0.006)
    for s in (-1, 1): B('oscuro', (0.4, 0.014, 0.014), (s * 0.4, -1.375, 1.82), 0.003, Matrix.Rotation(s * 0.5, 4, 'Y') @ ws)
    B('oscuro', (1.24, 0.03, 0.42), (0, -1.905, 1.22), 0.01)
    for k in range(5): B('oliva', (1.2, 0.03, 0.035), (0, -1.925, 1.06 + k * 0.08), 0.008)
    B('oliva', (0.05, 0.05, 0.06), (0, -1.8, 1.64), 0.012)
    C('oscuro', 0.006, 1.7, (-0.9, -0.2, 3.1), 'Z', 0, 5); C('oscuro', 0.03, 0.12, (-0.9, -0.2, 2.3), 'Z', 0.008, 8)    # antena
    C('oscuro', 0.045, 1.5, (0.94, -0.06, 1.75), 'Z', 0.01, 12); C('metal', 0.07, 0.42, (0.94, -0.06, 1.35), 'Z', 0.02, 12)   # escape
    C('oliva', 0.21, 0.6, (-0.82, 0.3, 0.8), 'Y', 0.05, 20); C('metal', 0.04, 0.04, (-0.82, 0.3, 1.02), 'Z', 0.008, 10)        # depósito
    B('bajos', (0.36, 0.56, 0.34), (0.84, 0.3, 0.8), 0.025)
    # caja y lona con arcos. Desde la tanda 22 la caja es hueca (se viaja dentro): la lona es una cáscara con su cara de
    # dentro, los arcos de tubo se ven por el interior, la trasera va abierta y la carga se apila contra el frontal
    B('bajos', (2.06, 1.98, 0.1), (0, 1.0, 1.06), 0.015); B('madera', (1.96, 1.9, 0.025), (0, 1.0, 1.12), 0.004)
    B('oliva', (2.06, 0.035, 0.42), (0, 1.975, 1.31), 0.008); B('oliva', (2.06, 0.035, 0.42), (0, 0.025, 1.31), 0.008)
    lona = [(-1.05, 1.5), (-1.05, 2.12), (-0.96, 2.32), (-0.72, 2.45), (-0.3, 2.5), (0.3, 2.5), (0.72, 2.45), (0.96, 2.32), (1.05, 2.12), (1.05, 1.5)]
    esc = lambda k: [(x * k, 1.5 + (z - 1.5) * k) for x, z in lona]
    cascara = lambda k0, k1: esc(k0) + esc(k1)[::-1]            # perfil en arco, de k0 (fuera) a k1 (dentro)
    Pr('lona', cascara(1.0, 0.976), 1.94, (0, 1.0, 0), 0.006, 'Y')
    Pr('lona', esc(0.99), 0.04, (0, 0.05, 0), 0.008, 'Y')                                   # frontal cerrado, tras la cabina
    for yy in (0.68, 1.32, 1.94): Pr('lona', cascara(1.014, 0.99), 0.05, (0, yy, 0), 0.008, 'Y')    # costuras por fuera
    for yy in (0.36, 1.0, 1.64, 1.93): Pr('oliva', cascara(0.972, 0.948), 0.035, (0, yy, 0), 0.006, 'Y')   # arcos por dentro
    for s in (-1, 1): Pr('lona', [(-0.12, 1.5), (-0.12, 2.3), (0.12, 2.42), (0.12, 1.5)], 0.03, (s * 0.92, 1.985, 0), 0.008, 'Y')
    C('lona', 0.07, 1.8, (0, 1.99, 2.42), 'X', 0.02, 12)                                    # lona trasera enrollada
    zc = 1.133                                                                              # tablas del suelo de la caja
    for cx_, cy_, dz, sx_, sy_, sz_, rz_ in ((-0.52, 0.42, 0.0, 0.82, 0.6, 0.5, 0.03), (0.45, 0.36, 0.0, 0.7, 0.5, 0.44, -0.05), (-0.5, 0.4, 0.5, 0.66, 0.5, 0.38, -0.09)):
        Rz = Matrix.Rotation(rz_, 4, 'Z'); c0 = V((cx_, cy_, zc + dz + sz_ / 2))
        B('madera', (sx_, sy_, sz_), c0, 0.012, Rz)                                         # cajas de madera con flejes
        for q in (-0.3, 0.3): B('oscuro', (0.03, sy_ + 0.012, sz_ + 0.012), c0 + Rz @ V((q * sx_, 0, 0)), 0.003, Rz)
    C('oliva', 0.2, 0.62, (0.66, 0.78, zc + 0.31), 'Z', 0.03, 18); C('oscuro', 0.03, 0.02, (0.72, 0.74, zc + 0.625), 'Z', 0.004, 8)   # bidón
    for sx_, sy_, sz_, rz_, k in ((-0.05, 0.86, 0.1, 0.25, 1.0), (0.12, 0.9, 0.27, -0.2, 0.92), (-0.62, 0.9, 0.1, 1.4, 0.9)):               # sacos
        ell('lona', V((sx_, sy_, zc + sz_)), (0.33 * k, 0.21 * k, 0.11), M0, Matrix.Rotation(rz_, 4, 'Z'))
    # tanda 23: la caja por dentro, para quien viaja en ella (los ojos quedan en x 0, y 1,25, z 1,95, mirando a la trasera).
    # Bancos de listones a los lados, con su respaldo en los arcos; correas que cuelgan del último arco y se recortan contra
    # el camino; un farol apagado en el arco central; un rollo de cuerda y un cajón con una lona doblada junto al portalón
    for s in (-1, 1):
        for k in range(3): B('madera', (0.085, 0.78, 0.022), (s * (0.93 - k * 0.1), 1.5, zc + 0.4), 0.004)
        for yy in (1.16, 1.84):
            B('bajos', (0.3, 0.03, 0.03), (s * 0.83, yy, zc + 0.375), 0.004); B('bajos', (0.03, 0.03, 0.38), (s * 0.7, yy, zc + 0.19), 0.004)
        B('madera', (0.02, 0.78, 0.1), (s * 0.985, 1.5, 1.68), 0.004)
        B('oscuro', (0.03, 0.008, 0.36), (s * 0.5, 1.9, 2.24), 0.002, Matrix.Rotation(s * 0.07, 4, 'Y'))
        B('metal', (0.034, 0.012, 0.03), (s * 0.512, 1.9, 2.07), 0.003)                                         # hebilla
        C('oscuro', 0.007, 0.5, (s * 0.97, 1.955, 1.86), 'Z', 0, 6)                                              # cabo de atar la lona
    C('oscuro', 0.005, 0.1, (0, 1.0, 2.39), 'Z', 0, 6); C('oscuro', 0.05, 0.03, (0, 1.0, 2.335), 'Z', 0.008, 12)  # farol de petróleo
    C('cristal', 0.038, 0.1, (0, 1.0, 2.27), 'Z', 0.004, 12); C('oscuro', 0.052, 0.035, (0, 1.0, 2.205), 'Z', 0.008, 12)
    for k, rr in enumerate((0.17, 0.162, 0.148)): C('lona', rr, 0.034, (-0.42, 1.62, zc + 0.018 + k * 0.032), 'Z', 0.014, 18)   # cuerda
    Rz = Matrix.Rotation(0.12, 4, 'Z'); c0 = V((0.4, 1.66, zc + 0.15))
    B('madera', (0.5, 0.38, 0.3), c0, 0.012, Rz); B('lona', (0.46, 0.34, 0.07), c0 + V((0, 0, 0.185)), 0.03, Rz)
    for q in (-0.3, 0.3): B('oscuro', (0.03, 0.392, 0.312), c0 + Rz @ V((q * 0.5, 0, 0)), 0.003, Rz)
    if has_ph('metal_jerrycan_green'):
        for k in (0, 1): put('metal_jerrycan_green', M0 @ V((1.0 if not k else -1.0, -0.62 + 0.0, 0.745)), rotz + math.pi / 2)

# ---------------------------------------------------------------- personas (formas orgánicas hechas de cápsulas, elipsoides y un capote de lluvia)
def ell(mat, c, rad, M0, rot=None, cut=None, seg=14):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1.0)
    if cut is not None:
        g = bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, 0, cut), plane_no=(0, 0, -1), clear_outer=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.scale(bm, vec=rad, verts=bm.verts)
    M = Matrix.Translation(c) @ (rot if rot is not None else Matrix.Identity(4))
    bmesh.ops.transform(bm, matrix=M0 @ M, verts=bm.verts); _append(mat, bm)
def cap(mat, a, b, r0, r1, M0, sx=1.0, sy=1.0, seg=12):
    a = Vector(a); b = Vector(b); d = b - a; L = max(d.length, 1e-4)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=seg, radius1=r0, radius2=r1, depth=L)
    bmesh.ops.translate(bm, vec=(0, 0, L / 2), verts=bm.verts)
    for z, r in ((0, r0), (L, r1)):
        t = bmesh.new(); bmesh.ops.create_uvsphere(t, u_segments=seg, v_segments=6, radius=r); bmesh.ops.translate(t, vec=(0, 0, z), verts=t.verts)
        me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
    M = Matrix.Translation(a) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=M0 @ M, verts=bm.verts); _append(mat, bm)
def loft(mat, rings, M0, seg=32, folds=7, amp=0.07, phase=0.0):
    """rings: (z, rx, ry, cy). Los pliegues crecen hacia el bajo."""
    bm = bmesh.new(); rows = []; n = len(rings)
    for i, (z, rx, ry, cy) in enumerate(rings):
        k = (i / (n - 1)) ** 1.6 * amp; row = []
        for j in range(seg):
            t = 2 * math.pi * j / seg; f = 1 + k * math.sin(folds * t + phase) + k * 0.5 * math.sin((folds * 2 + 1) * t + phase * 2)
            row.append(bm.verts.new((rx * f * math.cos(t), cy + ry * f * math.sin(t), z + k * 0.25 * math.sin(3 * t + phase))))
        rows.append(row)
    for i in range(n - 1):
        for j in range(seg): bm.faces.new((rows[i][j], rows[i][(j + 1) % seg], rows[i + 1][(j + 1) % seg], rows[i + 1][j]))
    bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.transform(bm, matrix=M0, verts=bm.verts); _append(mat, bm)
def rifle(M):
    """Fusil de asalto de la época; boca hacia +Z local, cargador hacia -Y."""
    B = lambda mat, size, c, r=0.006, rot=None: rbox(mat, size, Vector(c), r, 1, rot, M)
    B('oscuro', (0.045, 0.07, 0.36), (0, 0, 0)); B('veta', (0.04, 0.085, 0.3), (0, 0.012, -0.32), 0.012, Matrix.Rotation(0.07, 4, 'X'))
    B('veta', (0.05, 0.05, 0.26), (0, 0.005, 0.3), 0.014); rcyl('oscuro', 0.011, 0.34, Vector((0, 0.012, 0.58)), 'Z', 0, 8, M); rcyl('oscuro', 0.016, 0.07, Vector((0, 0.012, 0.74)), 'Z', 0.004, 8, M)
    B('oscuro', (0.03, 0.06, 0.2), (0, -0.1, 0.06), 0.008, Matrix.Rotation(-0.25, 4, 'X')); B('oscuro', (0.032, 0.04, 0.1), (0, -0.07, -0.12), 0.008, Matrix.Rotation(0.3, 4, 'X'))
    B('oscuro', (0.012, 0.03, 0.03), (0, 0.05, 0.4), 0.002)

POSES = {
    'pie': dict(pel=(0, 0, 0.95), che=(0, -0.01, 1.3), nk=(0, -0.01, 1.5), hd=(0, -0.025, 1.655),
                sh=(0.22, 0, 1.45), el=((0.25, 0.03, 1.17), (-0.25, 0.03, 1.17)), ha=((0.235, -0.07, 0.92), (-0.235, -0.07, 0.92)),
                hip=0.095, kn=((0.11, -0.03, 0.5), (-0.11, -0.02, 0.5)), an=((0.125, 0.03, 0.1), (-0.125, 0.02, 0.1)), toe=((0.15, -0.2, 0.05), (-0.15, -0.2, 0.05))),
    'firme': dict(pel=(0.02, 0, 0.95), che=(0.01, 0.0, 1.3), nk=(0, 0, 1.5), hd=(0, -0.02, 1.655),
                sh=(0.22, 0, 1.45), el=((0.27, 0.1, 1.2), (-0.26, -0.1, 1.2)), ha=((0.12, 0.2, 1.02), (-0.08, -0.25, 1.12)),
                hip=0.095, kn=((0.14, -0.02, 0.5), (-0.12, -0.04, 0.5)), an=((0.17, 0.04, 0.1), (-0.14, 0.0, 0.1)), toe=((0.22, -0.18, 0.05), (-0.17, -0.22, 0.05))),
    'agachado': dict(pel=(0, 0.14, 0.5), che=(0, -0.1, 0.82), nk=(0, -0.2, 0.98), hd=(0, -0.27, 1.11),
                sh=(0.22, -0.16, 0.95), el=((0.27, -0.1, 0.68), (-0.27, -0.26, 0.72)), ha=((0.2, -0.38, 0.6), (-0.15, -0.4, 0.57)),
                hip=0.1, kn=((0.13, -0.1, 0.075), (-0.14, -0.3, 0.52)), an=((0.13, 0.4, 0.1), (-0.14, -0.3, 0.1)), toe=((0.13, 0.5, 0.045), (-0.15, -0.53, 0.05))),
}
def person(pos, rotz, pose='pie', poncho=False, head='', hair=True, gun='', suit='uniforme', gloves=False, seed=0.0):
    M0 = Matrix.Translation(pos) @ Matrix.Rotation(rotz, 4, 'Z'); V = Vector; P = POSES[pose]
    pel, che, nk, hd = V(P['pel']), V(P['che']), V(P['nk']), V(P['hd']); up = (nk - che).normalized()
    lean = V((0, 0, 1)).rotation_difference((che - pel).normalized()).to_matrix().to_4x4()
    # tronco
    cap(suit, pel, pel.lerp(che, 0.55), 0.16, 0.155, M0, 1.15, 0.8); cap(suit, pel.lerp(che, 0.5), che + up * 0.07, 0.16, 0.175, M0, 1.28, 0.74)
    cap(suit, che + up * 0.1, nk, 0.1, 0.06, M0, 1.5, 0.8); cap('piel', nk - up * 0.03, hd - up * 0.04, 0.052, 0.05, M0)
    ell(suit, pel - V((0, 0, 0.03)), (0.175, 0.125, 0.12), M0, lean)
    rbox('cuero', (0.34, 0.24, 0.05), pel.lerp(che, 0.22), 0.02, 2, lean, M0); rbox('metal', (0.045, 0.02, 0.04), pel.lerp(che, 0.22) + lean @ V((0, -0.125, 0)), 0.005, 1, lean, M0)
    for k, s in enumerate((1, -1)):
        hipp = pel + V((s * P['hip'], 0, -0.04)); kn, an, toe = V(P['kn'][k]), V(P['an'][k]), V(P['toe'][k])
        cap(suit, hipp, kn, 0.102, 0.07, M0); cap(suit, kn, an.lerp(kn, 0.35), 0.068, 0.062, M0)
        cap('goma', an.lerp(kn, 0.42), an, 0.06, 0.052, M0); cap('goma', an + V((0, 0, -0.03)), toe, 0.052, 0.045, M0, 1.0, 1.0)
        ell('goma', (an + toe) / 2 + V((0, 0, -0.035)), (0.055, 0.15, 0.03), M0, V((0, 1, 0)).rotation_difference((toe - an).normalized()).to_matrix().to_4x4())
        sh = che + lean @ V((s * P['sh'][0], 0, 0.15)); el, ha = V(P['el'][k]), V(P['ha'][k])
        ell(suit, sh, (0.08, 0.078, 0.072), M0)
        if not poncho or pose == 'firme':
            cap(suit, sh, el, 0.066, 0.052, M0); cap(suit, el, ha.lerp(el, 0.12), 0.05, 0.04, M0)
            ell('goma' if gloves else 'piel', ha, (0.04, 0.05, 0.055), M0, V((0, 0, 1)).rotation_difference((ha - el).normalized()).to_matrix().to_4x4())
        if suit == 'traje':   # rodilleras, coderas y correaje
            ell('goma', kn + V((0, -0.035, 0.0)), (0.062, 0.05, 0.075), M0); ell('goma', el, (0.052, 0.052, 0.06), M0)
            cap('cuero', che + lean @ V((s * 0.13, -0.115, 0.17)), pel.lerp(che, 0.25) + lean @ V((s * 0.1, -0.12, 0)), 0.018, 0.018, M0, 1.0, 0.4)
            cap('cuero', che + lean @ V((s * 0.13, 0.115, 0.17)), pel.lerp(che, 0.25) + lean @ V((s * 0.1, 0.12, 0)), 0.018, 0.018, M0, 1.0, 0.4)
    if suit == 'traje':
        hipp = pel + V((P['hip'], 0, -0.04)); th = hipp.lerp(V(P['kn'][0]), 0.4)
        rbox('cuero', (0.05, 0.11, 0.17), th + V((0.085, 0, 0)), 0.012, 2, V((0, 0, 1)).rotation_difference((hipp - V(P['kn'][0])).normalized()).to_matrix().to_4x4(), M0)
        rbox('goma', (0.2, 0.09, 0.14), pel.lerp(che, 0.3) + lean @ V((0, 0.14, 0)), 0.03, 2, lean, M0)   # riñonera
    else:
        for s in (1, -1): rbox('cuero', (0.09, 0.05, 0.11), pel.lerp(che, 0.2) + lean @ V((s * 0.12, -0.13, -0.02)), 0.015, 2, lean, M0)   # cartucheras
    # cabeza
    H = V((0, 0, 1)).rotation_difference(V((0, -0.12, 1)).normalized() if pose != 'agachado' else V((0, 0.1, 1)).normalized()).to_matrix().to_4x4()
    ell('piel', hd, (0.082, 0.1, 0.112), M0, H); ell('piel', hd + H @ V((0, -0.03, -0.055)), (0.068, 0.075, 0.07), M0, H)
    rbox('piel', (0.026, 0.035, 0.05), hd + H @ V((0, -0.1, -0.012)), 0.01, 2, H @ Matrix.Rotation(-0.25, 4, 'X'), M0)
    ell('piel', hd + H @ V((0, -0.082, 0.028)), (0.066, 0.03, 0.016), M0, H)                       # cejas
    for s in (1, -1): ell('piel', hd + H @ V((s * 0.082, 0.005, -0.01)), (0.012, 0.022, 0.032), M0, H)
    if hair: ell('pelo', hd + H @ V((0, 0.014, 0.022)), (0.088, 0.105, 0.105), M0, H @ Matrix.Rotation(-0.3, 4, 'X')); ell('pelo', hd + H @ V((0, 0.03, -0.03)), (0.084, 0.085, 0.08), M0, H)
    if head == 'casco':
        ell('oliva', hd + H @ V((0, 0.005, 0.03)), (0.118, 0.14, 0.105), M0, H, cut=-0.12); ell('oliva', hd + H @ V((0, 0.0, 0.02)), (0.132, 0.158, 0.02), M0, H)
        cap('cuero', hd + H @ V((0.09, -0.02, 0.0)), hd + H @ V((0.03, -0.07, -0.115)), 0.007, 0.007, M0); cap('cuero', hd + H @ V((-0.09, -0.02, 0.0)), hd + H @ V((-0.03, -0.07, -0.115)), 0.007, 0.007, M0)
    elif head == 'gorra':
        ell('uniforme', hd + H @ V((0, 0.005, 0.07)), (0.095, 0.11, 0.07), M0, H, cut=-0.5); rbox('uniforme', (0.15, 0.09, 0.012), hd + H @ V((0, -0.13, 0.05)), 0.005, 2, H @ Matrix.Rotation(0.2, 4, 'X'), M0)
    if poncho:
        z0 = nk.z
        loft('capote', [(z0 + 0.03, 0.075, 0.08, 0.0), (z0 - 0.02, 0.15, 0.115, 0.0), (z0 - 0.07, 0.25, 0.15, 0.0), (z0 - 0.2, 0.3, 0.19, 0.0), (z0 - 0.45, 0.33, 0.23, 0.01),
                        (z0 - 0.7, 0.36, 0.27, 0.01), (z0 - 0.92, 0.39, 0.3, 0.02), (z0 - 1.02, 0.4, 0.31, 0.02)], M0, phase=seed)
        ell('capote', nk + V((0, 0.07, 0.0)), (0.12, 0.1, 0.06), M0, Matrix.Rotation(0.5, 4, 'X'))   # capucha caída
    if gun == 'espalda': rifle(M0 @ Matrix.Translation((0.06, 0.2 if not poncho else 0.25, 1.22)) @ Matrix.Rotation(0.5, 4, 'Y'))
    elif gun == 'hombro': rifle(M0 @ Matrix.Translation((0.3 if not poncho else 0.34, 0.08, 1.2)) @ Matrix.Rotation(0.06, 4, 'X'))
    elif gun == 'terciado':
        a, b = V(P['ha'][0]), V(P['ha'][1]); d = (b - a).normalized()
        rifle(M0 @ Matrix.Translation(a.lerp(b, 0.42) + V((0, -0.05, 0.0))) @ V((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
    elif gun == 'pistola':
        ha = V(P['ha'][0]); rbox('oscuro', (0.028, 0.19, 0.036), ha + V((0, -0.1, 0.035)), 0.006, 1, None, M0); rbox('oscuro', (0.03, 0.04, 0.1), ha + V((0, -0.02, -0.01)), 0.008, 1, None, M0)
        rcyl('oscuro', 0.017, 0.14, ha + V((0, -0.26, 0.04)), 'Y', 0.004, 10, M0)   # silenciador

def gear(M0, meta, head='', poncho=False, gun='', seed=0.0, part=None, belt=False):
    """Equipo sobre una persona de MakeHuman (casco o gorra, capote, arma), colocado con las medidas de su esqueleto."""
    V = Vector; hb, ht, nk = V(meta['head']), V(meta['head_tip']), V(meta['neck_01']); up = (ht - hb).normalized()
    H = V((0, 0, 1)).rotation_difference(up).to_matrix().to_4x4(); hd = hb + up * 0.105 + V((0, -0.012, 0))
    if part in (None, 'pelvis') and belt:   # correaje: cinturón de lona, cartucheras y cantimplora
        pv = V(meta['pelvis']); z = pv.z + 0.11; cy = pv.y + 0.01
        loft('cuero', [(z - 0.03, 0.172, 0.128, cy), (z + 0.03, 0.172, 0.128, cy)], M0, seg=24, amp=0.0)
        for sx in (-0.11, 0.11): rbox('cuero', (0.085, 0.045, 0.11), V((sx, cy - 0.135, z - 0.01)), 0.012, 2, None, M0)
        rbox('metal', (0.045, 0.02, 0.04), V((0, cy - 0.13, z)), 0.005, 1, None, M0); rcyl('oliva', 0.055, 0.15, V((-0.15, cy + 0.1, z - 0.07)), 'Z', 0.03, 12, M0)
    if part == 'pelvis': return
    if part not in (None, 'head'): head = ''
    if part not in (None, 'spine_03'): poncho = False; gun = '' if gun == 'hombro' else gun
    if part not in (None, 'hand_r'): gun = gun if gun == 'hombro' else ''
    if head == 'casco':
        ell('oliva', hd + H @ V((0, 0.012, 0.035)), (0.112, 0.135, 0.1), M0, H, cut=-0.12); ell('oliva', hd + H @ V((0, 0.008, 0.024)), (0.126, 0.152, 0.02), M0, H)
        for s in (1, -1): cap('cuero', hd + H @ V((s * 0.088, -0.02, 0.0)), hd + H @ V((s * 0.035, -0.075, -0.125)), 0.007, 0.007, M0)
    elif head == 'gorra':
        ell('uniforme', hd + H @ V((0, 0.012, 0.062)), (0.097, 0.115, 0.07), M0, H, cut=-0.5); rbox('uniforme', (0.15, 0.09, 0.012), hd + H @ V((0, -0.135, 0.045)), 0.005, 2, H @ Matrix.Rotation(0.2, 4, 'X'), M0)
    if poncho:
        z0 = nk.z + 0.05; cy = nk.y
        loft('capote', [(z0 + 0.03, 0.07, 0.075, cy), (z0 - 0.02, 0.15, 0.12, cy), (z0 - 0.07, 0.27, 0.17, cy), (z0 - 0.2, 0.32, 0.21, cy), (z0 - 0.45, 0.35, 0.25, cy),
                        (z0 - 0.7, 0.38, 0.28, cy), (z0 - 0.92, 0.4, 0.3, cy), (z0 - 1.02, 0.41, 0.31, cy)], M0, phase=seed)
        ell('capote', nk + V((0, 0.085, 0.03)), (0.12, 0.1, 0.06), M0, Matrix.Rotation(0.5, 4, 'X'))   # capucha caída
    if gun == 'hombro': rifle(M0 @ Matrix.Translation((-0.36 if poncho else -0.25, nk.y + 0.06, 1.2)) @ Matrix.Rotation(0.06, 4, 'X'))
    elif gun == 'terciado':
        a, b = V(meta['hand_r_tip']), V(meta['hand_l_tip']); d = (b - a).normalized()
        rifle(M0 @ Matrix.Translation(a + d * 0.1 + V((0, -0.035, 0.0))) @ V((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
    elif gun == 'pistola':
        ha = V(meta['hand_r_tip']) + V((0, -0.03, 0.0))
        rbox('oscuro', (0.028, 0.19, 0.036), ha + V((0, -0.08, 0.04)), 0.006, 1, None, M0); rbox('oscuro', (0.03, 0.04, 0.1), ha + V((0, 0.0, -0.005)), 0.008, 1, None, M0)
        rcyl('oscuro', 0.017, 0.14, ha + V((0, -0.24, 0.045)), 'Y', 0.004, 10, M0)   # silenciador

PEOPLE_OUT = []
def people():
    """Los personajes del nivel en su sitio: Cuttlas agazapado tras las cajas de la entrada y los tres guardias del patio sur.
    Si están las personas de MakeHuman (tools/blender/personas.py) se usan esas; si no, los maniquíes."""
    cast = [('cuttlas', wpos(4.9, 2.6), math.pi / 2 + 0.25, dict(gun='pistola'), dict(pose='agachado', gun='pistola', suit='traje', gloves=True)),
            ('ibarra', wpos(12.6, 4.2), 0.6, dict(poncho=True, head='gorra', gun='hombro', seed=1.3, belt=True), dict(pose='pie', poncho=True, head='gorra', gun='hombro', seed=1.3)),
            ('moya', wpos(20.4, 15.6), -1.9, dict(head='casco', gun='terciado', belt=True), dict(pose='firme', head='casco', gun='terciado')),
            ('peris', wpos(26.4, 6.6), 2.4, dict(belt=True), dict(pose='pie')),
            ('roig', wpos(3.6, 1.0), -2.3, dict(), dict(pose='pie'))]
    walk = {'ibarra': [[13, 4], [13, 9], [9, 9], [9, 4]], 'moya': [[20, 19], [33, 19], [33, 20], [20, 20]]}   # rondas del visor, por casillas libres
    for name, pos, rz, g, old in cast:
        i = 'persona_' + name; M0 = Matrix.Translation(pos) @ Matrix.Rotation(rz, 4, 'Z')
        if has_ph(i):
            meta = json.load(open(os.path.join(PHDIR, i, 'meta.json')))
            if GLB and os.path.exists(os.path.join(PHDIR, i, i + '_anim.glb')):   # el visor la carga animada; aquí solo va su equipo, una pieza por hueso
                for a, b in zip(walk.get(name, []), walk.get(name, [])[1:] + walk.get(name, [])[:1]):
                    for k in range(21):
                        cx, cy = round(a[0] + (b[0] - a[0]) * k / 20), round(a[1] + (b[1] - a[1]) * k / 20)
                        if cell(cx, cy) not in '.PGg': print('AVISO ronda de', name, 'pisa', cx, cy, cell(cx, cy), flush=True)
                PEOPLE_OUT.append({'name': name, 'pos': [round(v, 3) for v in pos], 'rz': rz, 'wps': walk.get(name, [])})
                for part in ('head', 'spine_03', 'hand_r', 'pelvis'):
                    gear(M0, meta, part=part, **g); flush_smooth('gear_%s_%s' % (name, part))
            else: put(i, pos, rz); gear(M0, meta, **g)
        else: person(pos, rz, **old)
    flush_smooth('gente')

# ---------------------------------------------------------------- modelos escaneados de Poly Haven (assets/modelos-ph)
PHDIR = os.path.join(R, 'assets', 'modelos-ph'); PH = {}
def has_ph(i): return os.path.exists(os.path.join(PHDIR, i, i + '.gltf')) and not os.environ.get('LH_NOPH')
def ph(i, only=None):
    key = (i, only)
    if key in PH: return PH[key]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(PHDIR, i, i + '.gltf'))
    new = [o for o in bpy.data.objects if o not in before]; bpy.context.view_layer.update()
    keep = [o for o in new if o.type == 'MESH' and (only is None or o.name.split('.')[0] in only or (callable(only) and only(o.name)))]
    mats = [(o, o.matrix_world.copy()) for o in keep]
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o, mw in mats:
        for c in o.bound_box:
            w = mw @ Vector(c)
            for k in range(3): mn[k] = min(mn[k], w[k]); mx[k] = max(mx[k], w[k])
        for s in o.material_slots:                  # mojado por la lluvia: menos rugosidad
            b = s.material.node_tree.nodes.get('Principled BSDF') if s.material and s.material.node_tree else None
            if b and not GLB and not s.material.get('lh_wet'):
                s.material['lh_wet'] = 1; inp = b.inputs['Roughness']
                if inp.is_linked:
                    src_ = inp.links[0].from_socket; nt = s.material.node_tree; mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.6
                    nt.links.new(src_, mm.inputs[0]); nt.links.new(mm.outputs[0], inp)
    if GLB:   # para tiempo real: se reduce la malla escaneada
        if i.startswith('persona_'):   # personas: sin mapas de relieve, y transparencia solo en pelo, cejas y pestañas (texturas pequeñas)
            for o, _ in mats:
                for s in o.material_slots:
                    nt = s.material.node_tree; bs = nt.nodes.get('Principled BSDF'); fine = any(k in s.material.name for k in ('short', 'eyebrow', 'eyelash'))
                    for inp in ('Normal', 'Alpha') if not fine else ('Normal',):
                        for l in list(bs.inputs[inp].links): nt.links.remove(l)
                    if not fine: s.material.blend_method = 'OPAQUE'
                    for n in list(nt.nodes):
                        if n.type == 'TEX_IMAGE' and not n.outputs[0].links and not n.outputs[1].links: nt.nodes.remove(n)
                        elif n.type == 'TEX_IMAGE' and n.image and fine and n.image.size[0] > 256: n.image.scale(256, 256)
        total = sum(len(o.data.polygons) for o, _ in mats); budget = 5500 if i.startswith('persona_') else {'covered_car': 7000, 'street_lamp_01': 2600, 'wooden_military_crate': 1300, 'wooden_crate_02': 900}.get(i, 1600)
        if total > budget:
            for o, _ in mats:
                md = o.modifiers.new('dec', 'DECIMATE'); md.ratio = budget / total
                me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me2
    off = Matrix.Translation((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z))
    for o in new:
        o.parent = None
        for c in list(o.users_collection): c.objects.unlink(o)
    PH[key] = ([(o, off @ mw) for o, mw in mats], mx - mn); return PH[key]
def put(i, pos, rotz=0.0, scale=1.0, only=None, rot=None):
    parts, dim = ph(i, only); M = Matrix.Translation(pos) @ (rot if rot is not None else Matrix.Rotation(rotz, 4, 'Z')) @ Matrix.Scale(scale, 4)
    for o, mw in parts:
        c = o.copy(); col.objects.link(c); c.matrix_world = M @ mw
    return dim

def putf(i, pos, rotz=0.0):
    """Mueble de interior: lo coloca y apunta su huella (lo que va subido a una mesa no cuenta)."""
    dim = put(i, pos, rotz)
    if pos[2] < 0.3 and dim: obst(i, pos, dim[0] / 2, dim[1] / 2, rotz)
    return dim

def crate_stack(p, x, y):
    """Pila de cajas militares que ocupa la casilla (1,8 x 1,8 m) y tapa la vista (1,4 m)."""
    turn = int(rnd(x, y, 1) * 2) * math.pi / 2; kind = rnd(x, y, 8)
    if kind < 0.7 and has_ph('wooden_military_crate'):
        for layer in range(3):
            a = turn + (math.pi / 2 if layer % 2 else 0)
            for k in (-1, 0, 1):
                if layer == 2 and rnd(x, y, 20 + k) < 0.22: continue
                d = Vector((math.cos(a + math.pi / 2), math.sin(a + math.pi / 2), 0)) * (k * 0.55)
                dim = put('wooden_military_crate', p + d + Vector(((rnd(x, y, 30 + k + layer * 3) - 0.5) * 0.06, (rnd(x, y, 40 + k + layer * 3) - 0.5) * 0.06, layer * 0.462)), a + (rnd(x, y, 50 + k + layer * 3) - 0.5) * 0.07)
        if dim: m = max(dim[0] / 2, 0.55 + dim[1] / 2) + 0.03; obst('pila', p, m, m, turn)
    elif has_ph('wooden_crate_02'):
        for layer in range(3):
            a = turn + (math.pi / 2 if layer % 2 else 0)
            for k in (-1, 0, 1):
                d = Vector((math.cos(a), math.sin(a), 0)) * (k * 0.56)
                dim = put('wooden_crate_02', p + d + Vector((0, 0, layer * 0.455)), a + (rnd(x, y, 50 + k + layer * 3) - 0.5) * 0.06, 1.0)
        if dim: m = max(0.56 + dim[0] / 2, dim[1] / 2) + 0.03; obst('pila', p, m, m, turn)
    else:
        place('caja', p, turn); obst('pila', p, 0.9, 0.9, turn)

def pick_lamps(min_d=17.0):
    """De las farolas del plano se queda con las que distan al menos min_d metros entre sí, empezando por las más céntricas."""
    cells = [(x, y) for y in range(ROWS) for x in range(COLS) if cell(x, y) == 'l' and not building(x, y)]
    cells.sort(key=lambda c: abs(c[0] - COLS / 2) + abs(c[1] - ROWS / 2)); keep = []
    for c in cells:
        if all(math.hypot((c[0] - k[0]) * T, (c[1] - k[1]) * T) >= min_d for k in keep): keep.append(c)
    print('FAROLAS', len(keep), 'de', len(cells), keep, flush=True); return set(keep)
def build_props():
    seen = set(); ntruck = 0; LAMPS = pick_lamps()
    for y in range(ROWS):
        for x in range(COLS):
            c = cell(x, y); p = wpos(x, y)
            if c == 'c': crate_stack(p, x, y)
            elif c == 'T' and (x, y) not in seen:
                seen.update({(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)}); ntruck += 1; q = p + Vector((T / 2, -T / 2, 0))
                if ntruck == 3 and has_ph('covered_car'): putf('covered_car', q + Vector((-0.6, 0, 0)), 0.08); putf('concrete_road_barrier', q + Vector((1.2, 0.3, 0)), math.pi / 2 + 0.05)
                else: ta = (math.pi if rnd(x, y, 1) < 0.5 else 0) + (rnd(x, y, 2) - 0.5) * 0.1; truck(q, ta); obst('camion', q, 1.08, 2.02, ta)
            elif c == 'g':
                g_ = place('generador', p, 0); bb = [Vector(c_) for c_ in g_.bound_box]; obst('generador', p + Vector(((max(b.x for b in bb) + min(b.x for b in bb)) / 2, (max(b.y for b in bb) + min(b.y for b in bb)) / 2, 0)), (max(b.x for b in bb) - min(b.x for b in bb)) / 2, (max(b.y for b in bb) - min(b.y for b in bb)) / 2, 0)
                if has_ph('metal_jerrycan_green'): put('metal_jerrycan_green', p + Vector((1.3, -0.5, 0)), 0.4); put('metal_jerrycan_green', p + Vector((1.35, -0.1, 0)), 1.9)
            elif c == 'l' and (x, y) in LAMPS:
                if has_ph('street_lamp_01'):
                    a = (x * 3 + y) % 4 * math.pi / 2; put('street_lamp_01', p, a)
                    h = Matrix.Rotation(a, 4, 'Z') @ LAMP_HEAD; cyl('bombilla', 0.05, 0.04, p + h + Vector((0, 0, -0.03)), seg=10)
                    lamp('POINT', 'farola', p + h + Vector((0, 0, -0.16)), (1.0, 0.55, 0.2), 2200, shadow_soft_size=0.07)
                else:
                    place('farola', p); cyl('bombilla', 0.07, 0.12, p + Vector((0, 0, 3.17)), seg=10); lamp('POINT', 'farola', p + Vector((0, 0, 3.05)), (1.0, 0.55, 0.2), 1500, shadow_soft_size=0.08)
            elif c == 's' and rnd(x, y, 11) < 0.4 and has_ph('Barrel_01'):
                n = 2 + int(rnd(x, y, 12) * 3)
                for i in range(n):
                    putf(('Barrel_01', 'Barrel_02', 'barrel_03')[int(rnd(x, y, 60 + i) * 3)], p + Vector((-0.6 + (i % 3) * 0.6, 0.55 - (i // 3) * 0.6 - 0.1 * (i % 2), 0)), rnd(x, y, 70 + i) * 6)
                if rnd(x, y, 13) < 0.5 and has_ph('old_tyre'): put('old_tyre', p + Vector((0.5, -0.6, 0.08)), rnd(x, y, 14) * 3, rot=Matrix.Rotation(math.pi / 2, 4, 'X'))
            # trastos pequeños junto a las cajas: no ocupan casilla
            if c == 'c' and cell(x + 1, y) == '.' and rnd(x, y, 15) < 0.45:
                q = p + Vector((1.25, (rnd(x, y, 16) - 0.5) * 1.0, 0)); k = rnd(x, y, 17)
                if k < 0.35 and has_ph('ammo_box'): put('ammo_box', q, k * 9); put('ammo_box', q + Vector((0.05, 0.3, 0)), k * 5)
                elif k < 0.6 and has_ph('metal_jerrycan_green'): put('metal_jerrycan_green', q, k * 9)
                elif k < 0.8 and has_ph('trashbag'): put('trashbag', q, k * 9)
                elif has_ph('wooden_crate_01'): putf('wooden_crate_01', q, k * 9)
            # paredes: luminaria sobre las puertas, cajas eléctricas, aire acondicionado y bajantes
            if c in 'DLV':
                horiz = cell(x - 1, y) in 'W#' and cell(x + 1, y) in 'W#'
                for sgn in (-1, 1):
                    nx, ny = (x, y + sgn) if horiz else (x + sgn, y)
                    if cell(nx, ny) in '.sl' and has_ph('industrial_wall_lamp') and rnd(x, y, 90 + sgn) < 0.5:
                        n = Vector((0, -sgn, 0)) if horiz else Vector((sgn, 0, 0)); q = p + n * 0.33 + Vector((0, 0, 2.55))
                        put('industrial_wall_lamp', q, math.atan2(n.y, n.x) + math.pi / 2)
                        lamp('POINT', 'aplique', q + n * 0.12 + Vector((0, 0, -0.12)), (1.0, 0.72, 0.42), 55, shadow_soft_size=0.05)
            if c == 'W':
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if cell(x + dx, y + dy) not in '.sl': continue
                    n = Vector((dx, -dy, 0)); ang = math.atan2(n.y, n.x) + math.pi / 2; k = rnd(x, y, 80 + dx * 2 + dy)
                    side = Vector((-n.y, n.x, 0))
                    if k < 0.1 and has_ph('exterior_aircon_unit'): put('exterior_aircon_unit', p + n * 1.2 + Vector((0, 0, 2.6)), ang, only=('exterior_aircon_unit',))
                    elif k < 0.18 and has_ph('utility_box_01'): put('utility_box_01', p + n * 1.22 + side * 0.5, ang)
                    elif k < 0.3:                                                             # bajante con abrazaderas
                        q = p + n * 1.07 + side * 0.8; cyl('metal', 0.05, HB + 0.1, q + Vector((0, 0, HB / 2)), seg=10)
                        for z in (0.5, 1.8, 3.1): box('oscuro', (0.14, 0.14, 0.03), q + Vector((0, 0, z)))
                    box('metal', (T if dy else 0.12, 0.12 if dy else T, 0.1), p + n * 1.07 + Vector((0, 0, HB + 0.02)))   # canalón
    # mobiliario de los interiores, en las casillas donde el juego tiene sus muebles
    F = lambda i, x, y, dx=0.0, dy=0.0, r=0.0, z=0.0: has_ph(i) and putf(i, wpos(x, y) + Vector((dx, dy, z)), r)
    F('drawer_cabinet', 1, 12, -0.55, 0, math.pi / 2)
    F('metal_office_desk', 3, 17); F('SchoolChair_01', 3, 17, 0, 0.85, math.pi); F('metal_tool_chest', 3, 17, 1.5, -0.3, 0.3)
    for x, y in ((8, 17), (9, 18), (7, 18)): F('worn_metal_rack', x, y, 0, -0.5)
    F('metal_office_desk', 9, 11, 0, 0.4); F('vintage_radio_transceiver', 9, 11, -0.3, 0.45, 0.2, 0.79); F('SchoolChair_01', 9, 11, 0.2, -0.45, 0.2)
    F('painted_wooden_bench', 30, 14, 0, 0.6); F('metal_tool_chest', 7, 8, 0, 0, 0.5); F('ammo_box', 29, 21, 0, 0, 0.8)
    furnish()
    flush('luces'); flush_smooth('camiones')
    if EXT:   # tanda 21: el camión que cruza la base por el camino. En el origen y con el frente hacia +X: en Unreal se mueve el actor
        truck(Vector((0, 0, 0)), math.pi / 2); flush_smooth('camionmovil')
        EXT_OUT['camion'] = {'largo': 4.0, 'ancho': 2.1, 'alto': 2.5, 'faros': [[1.96, 0.72, 1.22], [1.96, -0.72, 1.22]]}
    people()
    # luces interiores del plano (despacho, archivo, calabozo...): se ven por las puertas y calientan las ventanas
    for m in re.finditer(r'\[([\d.]+),([\d.]+),0x([0-9a-f]{6}),([\d.]+)\]', re.search(r"ZONES\.base=.*?lights:\[(.*?)\]\],", src, re.S).group(1) + ']'):
        x, y, hx, k = float(m.group(1)), float(m.group(2)), m.group(3), float(m.group(4))
        q = Vector((x * T, -y * T, 0)); cyl('oscuro', 0.012, HB - 2.78, q + Vector((0, 0, (HB + 2.78) / 2)), seg=6); cyl('bombilla', 0.045, 0.1, q + Vector((0, 0, 2.73)), seg=10)
        lamp('POINT', 'interior', Vector((x * T, -y * T, 2.55)), tuple(int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)), 120 * k, shadow_soft_size=0.15)
    # torretas con foco: [x, y, hacia x, hacia y, ...]
    for sx, sy, tx, ty in ((18, 0, 7, 25), (35, 27, 13, 7)):   # apuntan lejos, casi horizontales, cruzando el patio
        p = wpos(sx, sy)
        if GLB: lamp('SPOT', 'foco_torreta', p + Vector((0, 0, 6.3)), (0.8, 0.9, 1.0), 90000, spot_size=math.radians(13)); continue   # en el visor el foco cuelga de la torre de madera y lo mueve su centinela
        place('torreta', p)
        head = p + Vector((0, 0, 7.25)); t = wpos(tx, ty, 1.2)
        s = lamp('SPOT', 'foco_torreta', head, (0.8, 0.9, 1.0), 90000, spot_size=math.radians(13), spot_blend=0.25, shadow_soft_size=0.12); aim(s, t)
        d = (t - head).normalized()
        cyl('oscuro', 0.26, 0.5, head - d * 0.15, rot=d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), seg=16)
        cyl('foco', 0.22, 0.02, head + d * 0.11, rot=d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), seg=16)
    flush('focos')
    for o in bpy.data.objects:
        if o.name.startswith('focos_foco'): o.visible_shadow = False
    s = lamp('SUN', 'luna', (0, 0, 30), (0.55, 0.7, 1.0), 0.035, angle=math.radians(2)); s.rotation_euler = (math.radians(52), 0, math.radians(140))

# posición de la cabeza de la farola escaneada respecto a su base
LAMP_HEAD = Vector((0, 0, 3.6))
if has_ph('street_lamp_01'):
    parts, dim = ph('street_lamp_01'); o, mw = parts[0]
    top = [mw @ v.co for v in o.data.vertices]; zmax = max(v.z for v in top); hi = [v for v in top if v.z > zmax - 0.45]
    far = max(hi, key=lambda v: v.x * v.x + v.y * v.y); zs = [v.z for v in hi if (v - far).length < 0.3]
    LAMP_HEAD = Vector((far.x * 0.8, far.y * 0.8, min(zs))); print('FAROLA', tuple(round(v, 2) for v in LAMP_HEAD), tuple(round(v, 2) for v in dim), flush=True)

def atmosphere():
    w = bpy.data.worlds.new('noche'); w.use_nodes = True; scene.world = w
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.006, 0.012, 0.03, 1); bg.inputs['Strength'].default_value = 0.35
    # niebla: un volumen que cubre la base
    bpy.ops.mesh.primitive_cube_add(size=1, location=(COLS * T / 2, -ROWS * T / 2, 11)); f = bpy.context.object; f.name = 'niebla'; f.scale = (COLS * T + 60, ROWS * T + 60, 24)
    m = bpy.data.materials.new('niebla'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); v = nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = float(os.environ.get('LH_FOG', '0.011')); v.inputs['Anisotropy'].default_value = 0.55
    nt.links.new(v.outputs[0], out.inputs['Volume']); f.data.materials.append(m)

def camera(name, pos, target, lens):
    d = bpy.data.cameras.new(name); d.lens = lens; d.clip_end = 600; o = bpy.data.objects.new('cam_' + name, d); col.objects.link(o); o.location = pos; aim(o, target); return o

import time; T0 = time.time()
build_materials(); build_world(); build_props()
if GLB:
    import json
    for img in bpy.data.images:
        lim = 256 if any(k in img.name for k in ('_arm_', '_nor_', 'lamp', 'opacity')) else 512   # los mapas de brillo y relieve de los modelos, y lo que lleva transparencia (PNG), más pequeños
        if img.size[0] > lim: img.scale(lim, lim)
    L_ = []
    for o in LIGHTS:
        d = o.rotation_euler.to_quaternion() @ Vector((0, 0, -1)); L_.append({'kind': o.data.type, 'name': o.name.split('.')[0], 'pos': [round(v, 3) for v in o.location], 'color': [round(v, 3) for v in o.data.color], 'power': o.data.energy, 'dir': [round(v, 3) for v in d]})
    json.dump({'map': MAP, 'T': T, 'HB': HB, 'HW': HW, 'lights': L_, 'lampHead': list(LAMP_HEAD), 'people': PEOPLE_OUT, 'obst': OBST, **({'ext': EXT_OUT} if EXT else {})}, open(os.path.splitext(GLB)[0] + '.json', 'w'))
    for o in bpy.data.objects: o.select_set(o.type == 'MESH' and o.name in col.objects)
    kw = dict(filepath=GLB, export_format='GLB', use_selection=True, export_yup=True, export_cameras=False, export_lights=False, export_animations=False, export_image_format='JPEG')
    try: bpy.ops.export_scene.gltf(**kw, export_image_quality=72)
    except TypeError: bpy.ops.export_scene.gltf(**kw, export_jpeg_quality=72)
    tr = sum(len(o.data.polygons) for o in col.objects if o.type == 'MESH'); print('GLB', os.path.getsize(GLB) // 1024, 'KB', len([o for o in col.objects if o.type == 'MESH']), 'objetos', tr, 'caras', flush=True); sys.exit(0)
if not os.environ.get('LH_NORAIN'): rain()
atmosphere()
if os.environ.get('LH_NOFOG'): bpy.data.objects.remove(bpy.data.objects['niebla'])
if os.environ.get('LH_NOBEVEL'):
    for o in bpy.data.objects:
        for md in list(o.modifiers): o.modifiers.remove(md)
print('ESCENA', round(time.time() - T0, 1), 's', flush=True)
CAMERAS = {
    'gente': camera('gente', wpos(10.2, 6.4, 1.5), wpos(12.6, 4.2, 1.25), 35),
    'cuttlas': camera('cuttlas', wpos(3.4, 5.0, 1.0), wpos(4.9, 2.6, 0.75), 35),
    'moya': camera('moya', wpos(18.9, 18.2, 1.5), wpos(20.4, 15.6, 1.25), 35),
    'patio': camera('patio', wpos(1.0, 5.2, 1.6), wpos(9.5, 6.0, 1.9), 22),
    'aerea': camera('aerea', Vector((-16, -ROWS * T - 14, 24)), wpos(17, 13, 0), 26),
    'torreta': camera('torreta', wpos(24.2, 12.5, 1.4), wpos(19.3, 2.0, 4.4), 20),
    'camion': camera('camion', wpos(8.7, 8.5, 1.25), wpos(5.6, 7.4, 1.45), 26),
    'oficinas': camera('oficinas', wpos(19.6, 6.2, 1.5), wpos(26.5, 7.6, 1.9), 24),
}

scene.render.engine = 'CYCLES'; cy = scene.cycles; cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = True; cy.max_bounces = 5; cy.volume_bounces = 0; cy.volume_step_rate = 4; cy.sample_clamp_indirect = 6; cy.caustics_reflective = False; cy.caustics_refractive = False
scene.render.resolution_x, scene.render.resolution_y = RES; scene.render.threads_mode = 'AUTO'
try: scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('vista:', e)
scene.view_settings.exposure = float(os.environ.get('LH_EXPOSURE', '1.6'))
scene.render.image_settings.file_format = 'PNG'
if os.environ.get('LH_BLEND'):
    scene.camera = CAMERAS['patio']; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'base-tarsis.blend'), compress=True)
for name in CAMS:
    if name not in CAMERAS: continue
    scene.camera = CAMERAS[name]; scene.render.filepath = os.path.join(OUT, name + '.png'); t1 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', name, round(time.time() - t1, 1), 's', flush=True)
