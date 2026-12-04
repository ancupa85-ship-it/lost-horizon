"""La caja grande de cobertura (tanda «Que tus actos cuenten», bloque 4).

Las casillas 'c' del plano llevaban la caja de Blender de tools/blender/modelos.py (caja(): un bloque de 1,8 x 1,8 x 1,3 m
con colores lisos y un travesaño en diagonal cuyo borde se veía dentado). Aquí se cambian por el cajón de embalaje de
tools/blender/caja_grande.py (assets/unreal/caja_grande_a.glb y _b.glb): tabla a tabla, con biseles, listones rectos,
patines y cantoneras, pintado de verde caqui con alguna tabla repuesta sin pintar. Mismo sitio y mismo tamaño, con
colisión de caja: la cobertura, lo que ven los guardias y el mapa de navegación no cambian.

En un principio iba a ser un paquete de Fab («Wooden Boxes»), pero instalarlo pide la ventana de Fab del editor y los
archivos de Fab no pueden ir a git; hecha en Blender queda en el repositorio y se rehace con una orden.

Uso en el editor (nivel Tarsis abierto, sin PIE):  py tools/unreal/cajas.py
  1) importa las dos variantes en /Game/Tarsis/Cajas (Nanite, colisión simple de caja);
  2) crea sus materiales: instancias de MI_madera (la textura de tablas, alineada al mundo) con otro tinte;
  3) quita del nivel los actores caja_NNN de la base (los dos vaciados del barracón oeste, de 2 cm, se quedan);
  4) pone en cada casilla una caja nueva (carpeta «Cajas», Caja_grande_<x>_<y>), girada 90 o 270 grados y a escala
     para que la colisión ocupe la casilla entera (1,80 m): entre dos cajas juntas no pasa ni la vista ni una bala;
  5) guarda, y otra vez cuando acaba el mapa de navegación.
Se puede volver a pasar: quita lo de la carpeta «Cajas» y lo pone de nuevo. Después de un montar_base.py (que devuelve
las cajas de Blender viejas) hay que pasarlo otra vez. Luego, cerrar y reabrir el editor.
"""
import builtins, json, os, time
import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(HERE))
BASE = os.path.join(RAIZ, 'assets', 'unreal', 'base.json')
GLB = [os.path.join(RAIZ, 'assets', 'unreal', 'caja_grande_%s.glb' % v) for v in ('a', 'b')]
DEST = '/Game/Tarsis/Cajas'
MATS = '/Game/Tarsis/Materiales'
CARPETA = 'Cajas'
ANCHO, ALTO = 180.0, 130.0          # lo que ocupa la casilla de cobertura (cm)
# casillas 'c' que caen dentro del barracón oeste: su caja se vació en la tanda U y no se repone
SIN_CAJA = {(3, 12), (4, 12)}
# material del glb -> (instancia, de cuál se copia, tinte: el albedo, lineal). El verde caqui, algo más claro que la
# chapa «oliva» (4 %): de noche una caja al 4 % no se distingue del suelo. La tabla repuesta, madera nueva sin pintar
TINTES = {
    'lh_caja_oliva': ('MI_caja_oliva', 'MI_madera', (0.070, 0.082, 0.044)),
    'lh_caja_oliva2': ('MI_caja_oliva2', 'MI_madera', (0.056, 0.068, 0.040)),
    'lh_caja_madera': ('MI_caja_madera', 'MI_madera', (0.200, 0.140, 0.078)),
    'lh_caja_liston': ('MI_caja_liston', 'MI_madera', (0.046, 0.054, 0.030)),
    'lh_hierro': ('MI_hierro', None, None),
}
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
V, R = unreal.Vector, unreal.Rotator


def log(*a):
    unreal.log('[Tarsis] ' + ' '.join(str(x) for x in a))


def eas():
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def materiales():
    """Las instancias de la caja: copia de MI_madera con otro Tinte (y la textura algo más menuda: tabla de cajón)."""
    out = {}
    for nombre, (mi, de, tinte) in TINTES.items():
        ruta = MATS + '/' + mi
        if de is None:
            out[nombre] = eal.load_asset(ruta)
            continue
        if not eal.does_asset_exist(ruta):
            eal.duplicate_asset(MATS + '/' + de, ruta)
        o = eal.load_asset(ruta)
        o.modify()
        mel.set_material_instance_vector_parameter_value(o, 'Tinte', unreal.LinearColor(tinte[0], tinte[1], tinte[2], 1.0))
        mel.set_material_instance_scalar_parameter_value(o, 'Tamano', 120.0)
        mel.set_material_instance_scalar_parameter_value(o, 'Relieve', 1.4)
        mel.update_material_instance(o)
        eal.save_loaded_asset(o, False)
        out[nombre] = o
    return out


def importar():
    """Importa las dos variantes (cada una en su carpeta) y devuelve sus mallas ya preparadas."""
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    mis = materiales()
    mallas = []
    for glb in GLB:
        nombre = os.path.splitext(os.path.basename(glb))[0]
        carpeta = DEST + '/' + nombre
        if eal.does_directory_exist(carpeta):
            eal.delete_directory(carpeta)
        t = unreal.AssetImportTask()
        t.filename = glb
        t.destination_path = carpeta
        t.automated = True
        t.replace_existing = True
        t.save = True
        tools.import_asset_tasks([t])
        m = None
        for a in eal.list_assets(carpeta, recursive=True):
            o = unreal.load_asset(a)
            if isinstance(o, unreal.StaticMesh):
                m = o
        if not m:
            log('AVISO: no se ha importado', glb)
            continue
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
        mallas.append(m)
        bb = m.get_bounding_box()
        log('caja importada:', nombre, '%.1f x %.1f x %.1f cm' % (bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z),
            [x.get_editor_property('material_interface').get_name() for x in m.get_editor_property('static_materials')])
    return mallas


def casillas():
    mp = json.load(open(BASE, encoding='utf-8'))['map']
    return [(x, y) for y, fila in enumerate(mp) for x, ch in enumerate(fila) if ch == 'c' and (x, y) not in SIN_CAJA]


def quitar_viejas():
    """Fuera las cajas de Blender (caja_NNN, carpeta Base) y lo que hubiera en la carpeta «Cajas»."""
    n = 0
    for a in eas().get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        carpeta, etiqueta = str(a.get_folder_path()), str(a.get_actor_label())
        if carpeta == CARPETA:
            eas().destroy_actor(a); n += 1
        elif carpeta == 'Base' and etiqueta.startswith('caja_'):
            _, e = a.get_actor_bounds(False)
            if e.z > 20.0:      # las vaciadas (2 cm) se quedan
                eas().destroy_actor(a); n += 1
    return n


def colocar(mallas):
    if not mallas:
        log('AVISO: no hay mallas de caja - no se toca nada')
        return 0
    quitadas = quitar_viejas()
    n = 0
    for x, y in casillas():
        k = (x * 7 + y * 13) % 97
        m = mallas[k % len(mallas)]
        bb = m.get_bounding_box()
        dx, dy, dz = bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z
        # la malla tiene el origen en el centro de su huella y en el suelo. Solo a 90 o 270 grados: la textura de tablas
        # va alineada al mundo y sus juntas corren a lo largo de Y; así las tablas de la tapa (a lo largo de X en la malla)
        # quedan siempre a favor de la veta. A 0 o 180 la tapa parecía un enlosado
        act = eas().spawn_actor_from_object(m, V(x * 200.0 + 100.0, y * 200.0 + 100.0, 0.0), R(0.0, 0.0, 90.0 + 180.0 * ((k // 2) % 2)))
        act.set_actor_scale3d(V(ANCHO / dx, ANCHO / dy, ALTO / dz))
        act.set_actor_label('Caja_grande_%d_%d' % (x, y))
        act.set_folder_path(CARPETA)
        comp = act.static_mesh_component
        comp.set_mobility(unreal.ComponentMobility.STATIC)
        comp.set_collision_profile_name('BlockAll')
        n += 1
    log('cajas: %d viejas fuera, %d nuevas puestas (%d variantes)' % (quitadas, n, len(mallas)))
    return n


def guardar_tras_navegacion(estado):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.save_current_level()
    mundo = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    st = {'t': 0.0, 'h': None, 't0': time.time()}

    def tick(dt):
        # en tiempo de reloj: con el editor en segundo plano Slate va a unos 3 fotogramas por segundo y su dt se queda
        # corto (el 04-12-2026, 180 s «de Slate» fueron ocho minutos). Con las cajas en el mismo sitio y del mismo
        # tamaño el mapa no cambia; si a los 45 s el motor sigue diciendo que construye, se guarda igual (al reabrir
        # el editor ya no hay nada pendiente)
        st['t'] = time.time() - st['t0']
        try:
            ocupado = unreal.NavigationSystemV1.is_navigation_being_built(mundo)
        except Exception:
            ocupado = st['t'] < 20.0
        if (st['t'] > 2.0 and not ocupado) or st['t'] > 45.0:
            unreal.unregister_slate_post_tick_callback(st['h'])
            les.save_current_level()
            estado['estado'] = 'terminado'
            log('cajas: navegación construida y nivel guardado de nuevo (%.0f s)' % st['t'])
    st['h'] = unreal.register_slate_post_tick_callback(tick)


if __name__ == '__main__':
    E = {'estado': 'colocando', 'n': 0}
    builtins._tarsis_cajas = E
    try:
        E['n'] = colocar(importar())
        if E['n']:
            guardar_tras_navegacion(E)
        else:
            E['estado'] = 'error: no se han importado las cajas'
    except Exception as ex:
        E['estado'] = 'error: %r' % ex
        raise
