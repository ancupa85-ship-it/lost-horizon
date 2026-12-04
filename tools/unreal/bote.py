# -*- coding: utf-8 -*-
"""El bote en el que Cuttlas llega a Tarsis (04-12-2026). Se pasa en el editor (nivel Tarsis abierto, sin PIE).

El final «EL MAR por el bote» y el aviso «VOLVER AL BOTE» hablaban de un bote que no existia: el sitio era el punto
donde se empieza la noche y nada mas. Aqui se importa el de tools/blender/bote.py (assets/unreal/bote.glb) y se deja
varado a dos pasos de donde empiezas, a tu derecha, algo escorado, con tres matas de juncos alrededor («el bote sigue
entre los juncos»). El punto de salida del juego (BoatLoc, el PlayerStart) no cambia: el bote queda dentro de su radio.

  1) importa la malla en /Game/Tarsis/Bote (Nanite, colision simple de caja);
  2) crea sus materiales: copias de MI_madera con otro tinte (casco pintado y madera vista), MI_hierro y MI_cordel;
  3) quita lo que pusiera la vez anterior y coloca el bote (Relleno_Bote, etiqueta «bote») y las matas;
  4) guarda el nivel.
Despues hay que pasar tools/unreal/fisicas_mundo.py (marca las matas nuevas con «junco») y cerrar y reabrir el editor.
Estado en builtins._bote.
"""
import builtins, os
import unreal

E = builtins._bote = {'estado': 'empieza', 'avisos': []}
HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(HERE))
GLB = os.path.join(RAIZ, 'assets', 'unreal', 'bote.glb')
DEST = '/Game/Tarsis/Bote'
MATS = '/Game/Tarsis/Materiales'
# material del glb -> (instancia, de cual se copia, tinte lineal)
TINTES = {
    'lh_bote_casco': ('MI_bote_casco', 'MI_madera', (0.030, 0.045, 0.050)),
    'lh_bote_madera': ('MI_bote_madera', 'MI_madera', (0.190, 0.135, 0.075)),
    'lh_hierro': ('MI_hierro', None, None),
    'lh_cabo': ('MI_cordel', None, None),
}
# Donde queda: el centro del bote, a 1,9 m de donde empiezas (2100, -4200), a tu derecha y algo por delante. Miras
# al norte, al muro: la proa asoma por la derecha de la pantalla nada mas empezar, y casi todo su contorno cae
# dentro del radio del aviso «VOLVER AL BOTE» (3 m desde el PlayerStart). El costado mas cercano queda a 1,2 m.
BOTE = (1930.0, -4110.0)
GIRO = (7.0, -2.0, 80.0)        # escora, cabeceo y rumbo (la proa, tierra adentro)
# matas de juncos a su alrededor: (dx, dy, giro), por la banda de fuera y por la popa, sin tapar el paso hacia el muro
MATAS = [(-190.0, -60.0, 40.0), (-150.0, 150.0, 200.0), (45.0, -290.0, 110.0)]

eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
mundo = ues.get_editor_world()
V, R = unreal.Vector, unreal.Rotator


def aviso(s):
    E['avisos'].append(s)
    unreal.log_warning('bote: ' + s)


def materiales():
    out = {}
    for nombre, (mi, de, tinte) in TINTES.items():
        ruta = MATS + '/' + mi
        if de is not None:
            if not eal.does_asset_exist(ruta):
                eal.duplicate_asset(MATS + '/' + de, ruta)
            o = eal.load_asset(ruta)
            o.modify()
            mel.set_material_instance_vector_parameter_value(o, 'Tinte', unreal.LinearColor(tinte[0], tinte[1], tinte[2], 1.0))
            mel.set_material_instance_scalar_parameter_value(o, 'Tamano', 110.0)
            mel.set_material_instance_scalar_parameter_value(o, 'Relieve', 1.3)
            mel.update_material_instance(o)
            eal.save_loaded_asset(o, False)
            out[nombre] = o
        else:
            out[nombre] = eal.load_asset(ruta)
            if not out[nombre]:
                aviso('falta el material %s' % ruta)
    return out


def importar():
    mis = materiales()
    if eal.does_directory_exist(DEST):
        eal.delete_directory(DEST)
    t = unreal.AssetImportTask()
    t.filename = GLB
    t.destination_path = DEST
    t.automated = True
    t.replace_existing = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    m = None
    for a in eal.list_assets(DEST, recursive=True):
        o = unreal.load_asset(a)
        if isinstance(o, unreal.StaticMesh):
            m = o
    if not m:
        aviso('no se ha importado ' + GLB)
        return None
    m.modify()
    mats = m.get_editor_property('static_materials')
    for i in range(len(mats)):
        sm = mats[i]
        mi = sm.get_editor_property('material_interface')
        clave = (mi.get_name() if mi else '') or str(sm.get_editor_property('material_slot_name'))
        for k in sorted(mis, key=len, reverse=True):
            if k in clave and mis[k]:
                sm.set_editor_property('material_interface', mis[k]); mats[i] = sm
                break
    m.set_editor_property('static_materials', mats)
    sms.remove_collisions(m)
    sms.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
    ns = m.get_editor_property('nanite_settings')
    ns.set_editor_property('enabled', True)
    m.set_editor_property('nanite_settings', ns)
    eal.save_loaded_asset(m, False)
    bb = m.get_bounding_box()
    E['malla'] = '%s: %.0f x %.0f x %.0f cm, %s' % (m.get_path_name(), bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z,
                                                    [x.get_editor_property('material_interface').get_name() for x in m.get_editor_property('static_materials')])
    return m


def suelo(x, y, ignora=()):
    h = unreal.SystemLibrary.line_trace_single(mundo, V(x, y, 400.0), V(x, y, -300.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               False, list(ignora), unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None, ''
    t = h.to_tuple()
    return t[4].z, (t[9].get_actor_label() if t[9] else '')


# fuera lo de la vez anterior
juncos = {}
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    if lab == 'Relleno_Bote' or lab.startswith('Relleno_Juncos_bote_'):
        eas.destroy_actor(a)
    elif isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and 'Juncos' in a.static_mesh_component.static_mesh.get_name():
        juncos.setdefault(a.static_mesh_component.static_mesh.get_name(), a.static_mesh_component.static_mesh)

malla = importar()
if malla:
    z, sobre = suelo(BOTE[0], BOTE[1])
    if z is None:
        aviso('sin suelo donde va el bote')
        z = 0.0
    a = eas.spawn_actor_from_object(malla, V(BOTE[0], BOTE[1], z - 2.0), R(GIRO[0], GIRO[1], GIRO[2]))
    a.set_actor_label('Relleno_Bote')
    a.set_folder_path('Relleno')
    a.set_editor_property('tags', [unreal.Name('bote')])
    E['bote'] = 'en (%d, %d, %.0f) sobre %s' % (BOTE[0], BOTE[1], z, sobre)
    nombres = sorted(juncos)
    E['matas'] = []
    for i, (dx, dy, giro) in enumerate(MATAS):
        if not nombres:
            break
        m = juncos[nombres[i % len(nombres)]]
        x, y = BOTE[0] + dx, BOTE[1] + dy
        zj, _ = suelo(x, y, [a])
        j = eas.spawn_actor_from_object(m, V(x, y, (zj if zj is not None else z) - 6.0), R(0.0, 0.0, giro))
        j.set_actor_label('Relleno_Juncos_bote_%d' % i)
        j.set_folder_path('Relleno')
        j.static_mesh_component.set_collision_profile_name('NoCollision')
        E['matas'].append('%s en (%d, %d)' % (nombres[i % len(nombres)], x, y))

les.save_current_level()
E['estado'] = 'hecho'
unreal.log('bote: %s' % E)
print('bote:', E)
