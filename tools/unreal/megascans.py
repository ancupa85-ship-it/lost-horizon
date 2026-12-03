"""Megascans de Fab en Tarsis (tanda «Megascans»). Los archivos NO van a git (licencia estándar de Fab): Fab los deja en
/Game/Fab/Megascans/{Surfaces,Decals,3D}/<Nombre_código> al instalarlos desde el editor (megascans_lista.json dice
cuáles), y tools/unreal/megascans_prep.py prepara la rugosidad y el color medio de las superficies.

Uso en el editor (nivel Tarsis abierto, sin PIE):  py tools/unreal/megascans.py
  1) texturas de Megascans a 2048 como mucho y Nanite en sus mallas;
  2) superficies: las instancias de M_LH de la base (MI_muro, MI_hormigon, MI_suelo, MI_camino, MI_tierra, MI_tejado,
     MI_tierra_huerto) pasan a las texturas de Megascans, con su color medio (Medio) y SIN tocar el Tinte (albedo): la
     noche queda igual de oscura, cambia el dibujo y el relieve;
  3) calcomanías: M_DecalMS (modulada; con Substrate es la única mezcla que oscurece de verdad: BaseColor = el color
     absoluto de la calcomanía, Opacity = su máscara x Fuerza), una instancia por calcomanía y las calcomanías en el nivel;
  4) atrezo: sacos, palés, bidones, escombros en la brecha, barrera en el control, rocas fuera y cajas pequeñas junto a
     las grandes (las cajas de Megascans miden 0,3-0,6 m: no sustituyen a las de 1,8 m que dan cobertura).
Todo lo que pone en el nivel va a la carpeta «Megascans» y se quita al volver a pasarlo. Sitios: sin medir salvo los
que se apoyan en algo de la base (se trazan contra el suelo o la pared).
"""
import json, math, os, random
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
LISTA = {p['id']: p for p in json.load(open(os.path.join(HERE, 'megascans_lista.json'), encoding='utf-8'))['piezas']}
PREP = os.environ.get('LH_MEGASCANS_DIR') or r'C:\LostHorizon\descargas\megascans'
DM = '/Game/Tarsis/Materiales'
FAB = '/Game/Fab/Megascans'
CARPETA = 'Megascans'
TAM = 2048
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
V, R = unreal.Vector, unreal.Rotator

# superficie de Megascans -> instancias de M_LH que la usan, metros que ocupa una repetición (M_LH: Tamano en cm) y
# relieve. El asfalto se queda en 4,5 m y con el relieve a 0,6: a 3 m y relieve 1 el patio salía de grava gruesa y brillante
SUPERFICIES = {
    'hormigon_gastado': (('MI_muro',), 2.5, 1.0),
    'hormigon_curtido': (('MI_hormigon',), 2.5, 1.0),
    'asfalto_viejo': (('MI_suelo',), 4.5, 0.6),
    'grava_barro': (('MI_camino',), 3.0, 0.8),
    'suelo_barro': (('MI_tierra',), 3.0, 0.8),
    'chapa_oxidada': (('MI_tejado',), 2.0, 1.0),
    'tierra_arada': (('MI_tierra_huerto',), 2.0, 0.9),
}


CONTRASTE = {'grava_barro': 0.55, 'suelo_barro': 0.7}


def log(*a):
    unreal.log('[Tarsis] ' + ' '.join(str(x) for x in a))


def eas():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def mundo():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def carpeta_de(pid):
    """La carpeta que Fab creó para esa pieza (Surfaces/Decals/3D/<Título_código>)."""
    t = LISTA[pid]['titulo'].replace(' ', '_').replace('-', '_')
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for sub in ('Surfaces', 'Decals', '3D'):
        for p in reg.get_sub_paths(FAB + '/' + sub, False):
            nombre = str(p).split('/')[-1]
            if nombre.lower().startswith(t.lower() + '_'):
                return str(p)
    return None


def assets(pid, clase):
    c = carpeta_de(pid)
    if not c:
        return []
    out = []
    for a in eal.list_assets(c, recursive=True):
        o = unreal.load_asset(a)
        if isinstance(o, clase):
            out.append(o)
    return out


def textura(pid, sufijo):
    return next((t for t in assets(pid, unreal.Texture2D) if t.get_name().upper().endswith(sufijo.upper())), None)


def malla(pid):
    ms = assets(pid, unreal.StaticMesh)
    return ms[0] if ms else None


# ---------------------------------------------------------------- 1) texturas a 2K y Nanite

def topes():
    n = m = 0
    reg = unreal.AssetRegistryHelpers.get_asset_registry()
    for d in reg.get_assets_by_path(FAB, recursive=True):
        cls = str(d.asset_class_path.asset_name)
        if cls == 'Texture2D':
            t = d.get_asset()
            if t.get_editor_property('max_texture_size') != TAM:
                t.modify(); t.set_editor_property('max_texture_size', TAM); eal.save_loaded_asset(t, False); n += 1
        elif cls == 'StaticMesh':
            s = d.get_asset()
            ns = s.get_editor_property('nanite_settings')
            if not ns.enabled:
                ns.set_editor_property('enabled', True); s.modify(); s.set_editor_property('nanite_settings', ns); eal.save_loaded_asset(s, False); m += 1
    log('megascans: %d texturas a %d, %d mallas con Nanite' % (n, TAM, m))


# ---------------------------------------------------------------- 2) superficies en M_LH

def rugosidad(pid, info):
    """El canal G del ORM (megascans_prep.py) importado junto a sus texturas como T_<código>_2K_R."""
    t = textura(pid, '_2K_R')
    if t:
        return t
    c = carpeta_de(pid)
    tex_dir = next((str(p) for p in unreal.AssetRegistryHelpers.get_asset_registry().get_sub_paths(c, True) if str(p).endswith('/Textures')), c)
    task = unreal.AssetImportTask()
    task.filename = info['rugosidad']
    task.destination_path = tex_dir
    task.automated = True
    task.replace_existing = True
    task.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    t = textura(pid, '_2K_R')
    if t:
        t.modify()
        t.set_editor_property('srgb', False)
        t.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_GRAYSCALE)
        t.set_editor_property('max_texture_size', TAM)
        eal.save_loaded_asset(t, False)
    return t


def superficies():
    medios = json.load(open(os.path.join(PREP, 'medios.json'), encoding='utf-8'))
    hechas = []
    for pid, (mis, metros, relieve) in SUPERFICIES.items():
        info = medios.get(pid)
        col, nor = textura(pid, '_2K_B'), textura(pid, '_2K_N')
        if not info or not col or not nor:
            log('AVISO: megascans: falta la superficie', pid)
            continue
        rug = rugosidad(pid, info)
        for nombre in mis:
            mi = unreal.load_asset(DM + '/' + nombre)
            if not mi:
                log('AVISO: megascans: no existe', nombre)
                continue
            mi.modify()
            mel.set_material_instance_texture_parameter_value(mi, 'Color', col)
            mel.set_material_instance_texture_parameter_value(mi, 'Normal', nor)
            if rug:
                mel.set_material_instance_texture_parameter_value(mi, 'Rugosidad', rug)
            mel.set_material_instance_vector_parameter_value(mi, 'Medio', unreal.LinearColor(*info['medio'], 1.0))
            mel.set_material_instance_scalar_parameter_value(mi, 'Repite', 1.0 / metros)
            mel.set_material_instance_scalar_parameter_value(mi, 'Tamano', metros * 100.0)
            mel.set_material_instance_scalar_parameter_value(mi, 'Relieve', relieve)
            # la grava con barro es oscura (color medio 0,05): dividida por él, el dibujo sale muy picado; se le baja
            if pid in CONTRASTE:
                mel.set_material_instance_scalar_parameter_value(mi, 'Contraste', CONTRASTE[pid])
            eal.save_loaded_asset(mi, False)
            hechas.append(nombre)
    log('megascans: superficies en', hechas)
    return hechas


# ---------------------------------------------------------------- 3) calcomanías

def material_calcomania():
    ruta = DM + '/M_DecalMS'
    if eal.does_asset_exist(ruta):
        return unreal.load_asset(ruta)
    m = unreal.AssetToolsHelpers.get_asset_tools().create_asset('M_DecalMS', DM, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MODULATE)
    m.set_editor_property('material_domain', unreal.MaterialDomain.MD_DEFERRED_DECAL)
    t = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -600, 0)
    t.set_editor_property('parameter_name', 'Color')
    f = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, 300)
    f.set_editor_property('parameter_name', 'Fuerza'); f.set_editor_property('default_value', 0.9)
    mu = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 200)
    mel.connect_material_expressions(t, 'A', mu, 'A')
    mel.connect_material_expressions(f, '', mu, 'B')
    mel.connect_material_property(t, 'RGB', unreal.MaterialProperty.MP_BASE_COLOR)
    mel.connect_material_property(mu, '', unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_loaded_asset(m, False)
    return m


def instancia_calcomania(pid, fuerza):
    tex = next((t for t in assets(pid, unreal.Texture2D) if '_B' in t.get_name().upper() and ('O' in t.get_name().upper().split('_B')[-1])), None)
    if not tex:
        log('AVISO: megascans: calcomanía sin color+máscara', pid)
        return None
    nom = 'MI_Decal_' + pid
    ruta = DM + '/' + nom
    mi = unreal.load_asset(ruta) if eal.does_asset_exist(ruta) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        nom, DM, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, material_calcomania())
    mel.set_material_instance_texture_parameter_value(mi, 'Color', tex)
    mel.set_material_instance_scalar_parameter_value(mi, 'Fuerza', fuerza)
    eal.save_loaded_asset(mi, False)
    return mi, tex.blueprint_get_size_x() / max(1, tex.blueprint_get_size_y())


def suelo(x, y, desde=500.0):
    h = unreal.SystemLibrary.line_trace_single(mundo(), V(x, y, desde), V(x, y, -300), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               True, [], unreal.DrawDebugTrace.NONE, True)
    return h.to_tuple()[4].z if h else 0.0


def pared(x, y, z, dx, dy, alcance=400.0):
    """Primer muro desde (x, y, z) en la dirección (dx, dy): punto y normal."""
    h = unreal.SystemLibrary.line_trace_single(mundo(), V(x, y, z), V(x + dx * alcance, y + dy * alcance, z), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               True, [], unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return t[4], t[6]


def calcomania(mi_y_aspecto, nombre, pos, normal, tam, giro=0.0):
    mi, aspecto = mi_y_aspecto
    rot = unreal.MathLibrary.make_rot_from_x(V(-normal.x, -normal.y, -normal.z))
    rot = R(rot.roll + giro, rot.pitch, rot.yaw)
    a = eas().spawn_actor_from_class(unreal.DecalActor, pos, rot)
    a.set_actor_label('Megascans_' + nombre)
    a.set_folder_path(CARPETA)
    d = a.get_component_by_class(unreal.DecalComponent)
    d.set_decal_material(mi)
    d.set_editor_property('decal_size', V(12.0, tam * aspecto / 2.0, tam / 2.0))
    return a


def calcomanias():
    mis = {pid: instancia_calcomania(pid, f) for pid, f in (('grieta_1', 0.85), ('grieta_2', 0.8), ('oxido', 0.8), ('goteo', 0.75),
                                                              ('mancha_barro', 0.8), ('salpicon_barro', 0.75), ('aceite', 0.7))}
    rs = random.Random(1983)
    n = 0
    abajo = V(0, 0, 1)
    # grietas en el patio central y en el asfalto de la entrada (en el suelo)
    for i, (x, y) in enumerate(((4500, 3600), (5200, 3800), (6000, 4000), (3200, 2600), (1200, 4300))):
        pid = 'grieta_1' if i % 2 == 0 else 'grieta_2'
        if mis.get(pid):
            calcomania(mis[pid], 'grieta_%d' % i, V(x, y, suelo(x, y) + 2), abajo, rs.uniform(140, 220), rs.uniform(0, 360)); n += 1
    # barro en el camino y junto a las garitas
    for i, (x, y) in enumerate(((-600, 5700), (1500, 5750), (4000, 5650), (7600, 5700), (-1100, 5250))):
        pid = 'mancha_barro' if i % 2 == 0 else 'salpicon_barro'
        if mis.get(pid):
            calcomania(mis[pid], 'barro_%d' % i, V(x, y, suelo(x, y) + 2), abajo, rs.uniform(160, 260), rs.uniform(0, 360)); n += 1
    # aceite en el hangar y en el desguace
    for i, (x, y) in enumerate(((4600, 6600), (4950, 6750), (8600, 1900))):
        if mis.get('aceite'):
            calcomania(mis['aceite'], 'aceite_%d' % i, V(x, y, suelo(x, y) + 2), abajo, rs.uniform(120, 200), rs.uniform(0, 360)); n += 1
    # goteos y óxido en paredes: se busca el muro desde dentro del patio, a 1,6 m de alto
    for i, (x, y, dx, dy, pid) in enumerate(((4300, 3000, 0, -1, 'goteo'), (6600, 3500, 1, 0, 'goteo'), (2000, 2300, 0, 1, 'goteo'),
                                             (4400, 6200, 0, 1, 'oxido'), (5200, 6300, 0, 1, 'oxido'))):
        if not mis.get(pid):
            continue
        z = suelo(x, y) + 160
        p = pared(x, y, z, dx, dy)
        if p:
            calcomania(mis[pid], '%s_%d' % (pid, i), p[0], p[1], 220 if pid == 'goteo' else 180); n += 1
    log('megascans: %d calcomanías' % n)
    return n


# ---------------------------------------------------------------- 4) atrezo

def poner(pid, nombre, x, y, giro=0.0, escala=1.0, colision=True, hundido=0.0):
    m = malla(pid)
    if not m:
        log('AVISO: megascans: falta la malla', pid)
        return None
    a = eas().spawn_actor_from_object(m, V(x, y, suelo(x, y) - hundido), R(0, 0, giro))
    a.set_actor_scale3d(V(escala, escala, escala))
    a.set_actor_label('Megascans_' + nombre)
    a.set_folder_path(CARPETA)
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    c.set_mobility(unreal.ComponentMobility.STATIC)
    if not colision:
        c.set_collision_profile_name('NoCollision')
    return a


def atrezo():
    n = 0
    sitios = [
        # sacos terreros junto a las garitas (portón de entrada y control de salida) y en el hangar (sitios sin medir)
        ('sacos_barrera', 'sacos_garita_entrada', -1250, 5050, 0), ('sacos_barrera', 'sacos_control', 8050, 5050, 0),
        ('sacos_monton', 'sacos_hangar', 4150, 6350, 20), ('sacos_monton', 'sacos_torre_ne', 8450, -1300, 0),
        # palés en el hangar, uno sobre otro
        ('pale', 'pale_hangar_0', 4650, 6550, 5), ('pale', 'pale_hangar_1', 4800, 6560, -8),
        # bidones: desguace, hangar y plaza de armas
        ('bidon', 'bidon_desguace_0', 8350, 2050, 0), ('bidon', 'bidon_desguace_1', 8420, 2120, 40), ('bidon', 'bidon_hangar', 4950, 6820, 15),
        ('bidon', 'bidon_plaza', 8150, 4550, 70),
        # escombros en la obra de la brecha (fuera del muro norte)
        ('escombro_1', 'escombro_brecha', 2650, -2450, 30), ('escombro_2', 'escombro_brecha_2', 2250, -2150, -20),
        # barrera de hormigón en el control de salida, a un lado del camino (no lo corta)
        ('barrera', 'barrera_control', 7900, 5250, 0),
        # rocas fuera del muro (marisma oeste y norte)
        ('roca', 'roca_oeste_0', -2600, 3000, 10), ('roca', 'roca_oeste_1', -2450, 1300, 75), ('roca', 'roca_norte', 3600, -2700, 140),
        # cajas pequeñas (munición) junto a las grandes del patio y en el hangar
        ('caja_militar', 'caja_patio_0', 1420, 420, 15), ('caja_militar_2', 'caja_patio_1', 2210, 440, -10), ('caja_militar', 'caja_hangar', 4500, 6720, 30),
    ]
    pequenos = {'caja_militar', 'caja_militar_2', 'bidon', 'pale'}
    for pid, nombre, x, y, giro in sitios:
        if poner(pid, nombre, x, y, giro, colision=pid not in pequenos, hundido=4.0 if pid.startswith(('roca', 'escombro')) else 0.0):
            n += 1
    log('megascans: %d piezas de atrezo' % n)
    return n


def limpiar():
    for a in eas().get_all_level_actors():
        if str(a.get_folder_path()) == CARPETA:
            eas().destroy_actor(a)


if __name__ == '__main__':
    limpiar()
    topes()
    superficies()
    calcomanias()
    atrezo()
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    log('megascans: montado')
