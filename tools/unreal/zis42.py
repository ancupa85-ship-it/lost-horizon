"""Camión ZIS-42 del desguace (Fab, EVOLVE Studio, gratis; licencia estándar de Fab, Personal: uso comercial sí,
redistribuir los archivos sueltos no). Por eso el modelo y sus texturas NO van a git: se leen de ZIS42_DIR (fuera del
repositorio; por defecto C:/LostHorizon/descargas/zis42, el glTF que se baja de la ficha de Fab).

Uso en el editor (nivel Tarsis abierto):  py tools/unreal/zis42.py
  1) importa scene.gltf a /Game/Tarsis/Atrezo/ZIS42 (si no está ya; LH_ZIS42_FORZAR=1 lo rehace),
  2) junta sus piezas en SM_ZIS42 (en el origen), con Nanite, y texturas a 2048 como mucho (las del paquete vienen a 4K),
  3) lo deja abandonado: más oscuro, oxidado y polvoriento (tinte y rugosidad en sus instancias de material),
  4) relleno.cambiar_camion(): lo pone en el desguace del anillo este, hundido de un lado (rueda pinchada).
"""
import os, sys
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FUENTE = os.environ.get('LH_ZIS42_DIR') or r'C:\LostHorizon\descargas\zis42'
DESTINO = '/Game/Tarsis/Atrezo/ZIS42'
MALLA = DESTINO + '/SM_ZIS42'
TAM = 2048
# abandonado: el color de fábrica, apagado y hacia el óxido; mate y polvoriento
TINTE = unreal.LinearColor(0.62, 0.50, 0.40, 1.0)
RUGOSIDAD = 0.92


def log(*a):
    unreal.log('[Tarsis] ' + ' '.join(str(x) for x in a))


def importar(forzar=False):
    eal = unreal.EditorAssetLibrary
    if eal.does_asset_exist(MALLA) and not forzar:
        return unreal.load_asset(MALLA)
    if eal.does_directory_exist(DESTINO):
        eal.delete_directory(DESTINO)
    t = unreal.AssetImportTask()
    t.filename = os.path.join(FUENTE, 'scene.gltf')
    t.destination_path = DESTINO
    t.automated = True
    t.replace_existing = True
    t.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    partes = [unreal.load_asset(a) for a in eal.list_assets(DESTINO, recursive=True)]
    partes = [p for p in partes if isinstance(p, unreal.StaticMesh)]
    if not partes:
        log('AVISO: ZIS-42: no se ha importado ninguna malla de', t.filename)
        return None
    # todas las piezas (cabina, caja, ruedas) en una malla, en el origen
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actores = [eas.spawn_actor_from_object(p, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0)) for p in partes]
    o = unreal.MergeStaticMeshActorsOptions()
    o.set_editor_property('base_package_name', DESTINO + '/ZIS42')
    o.set_editor_property('destroy_source_actors', True)
    o.set_editor_property('spawn_merged_actor', False)
    ms = o.get_editor_property('mesh_merging_settings')
    ms.set_editor_property('pivot_type', unreal.MeshMergePivotType.WORLD_ORIGIN)
    ms.set_editor_property('merge_materials', False)
    o.set_editor_property('mesh_merging_settings', ms)
    unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).merge_static_mesh_actors(actores, o)
    for a in actores:
        if a and unreal.SystemLibrary.is_valid(a):
            eas.destroy_actor(a)
    return unreal.load_asset(MALLA)


def ajustar(m):
    eal = unreal.EditorAssetLibrary
    mel = unreal.MaterialEditingLibrary
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    # Nanite (malla de muchos triángulos) y colisión de caja
    ns = m.get_editor_property('nanite_settings')
    ns.set_editor_property('enabled', True)
    m.set_editor_property('nanite_settings', ns)
    sms.remove_collisions(m)
    sms.add_simple_collisions(m, unreal.ScriptCollisionShapeType.BOX)
    eal.save_loaded_asset(m, False)
    tex = mis = 0
    for a in eal.list_assets(DESTINO, recursive=True):
        o = unreal.load_asset(a)
        if isinstance(o, unreal.Texture2D) and o.get_editor_property('max_texture_size') != TAM:
            o.modify()
            o.set_editor_property('max_texture_size', TAM)
            eal.save_loaded_asset(o, False)
            tex += 1
        elif isinstance(o, unreal.MaterialInstanceConstant):
            o.modify()
            padre = o.get_editor_property('parent')
            nombres = [str(n) for n in mel.get_vector_parameter_names(padre)] if padre else []
            for n in ('BaseColorFactor', 'Base Color Factor', 'base_color_factor'):
                if n in nombres:
                    mel.set_material_instance_vector_parameter_value(o, n, TINTE)
            snombres = [str(n) for n in mel.get_scalar_parameter_names(padre)] if padre else []
            for n in ('RoughnessFactor', 'Roughness Factor', 'roughness_factor'):
                if n in snombres:
                    mel.set_material_instance_scalar_parameter_value(o, n, RUGOSIDAD)
            for n in ('MetallicFactor', 'Metallic Factor', 'metallic_factor'):
                if n in snombres:
                    mel.set_material_instance_scalar_parameter_value(o, n, 0.35)   # la pintura comida deja menos metal limpio
            eal.save_loaded_asset(o, False)
            mis += 1
    log('ZIS-42: Nanite, %d texturas a %d, %d materiales envejecidos' % (tex, TAM, mis))


if __name__ == '__main__':
    m = importar(os.environ.get('LH_ZIS42_FORZAR') == '1')
    if m:
        ajustar(m)
        import importlib, relleno
        importlib.reload(relleno)
        relleno.cambiar_camion()
