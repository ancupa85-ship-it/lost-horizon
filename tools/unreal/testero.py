"""Los testeros de la nave (el hangar), cerrados siguiendo el arco de la cubierta (06-12-2026).

La base (tools/blender/escena_base.py, hangar()) cierra los hastiales con cajas escalonadas bajo cada tramo del arco:
entre cada caja y la chapa queda un triángulo abierto (hasta 46 cm de alto) y en el primer y el último tramo no hay
caja. De lado se veía una escalera con huecos negros por los que se colaba la luz; lo señaló el revisor de imagen en la
primera vuelta de la revisión visual del Clamor («testero en escalera con huecos negros»).

Aquí, en el editor con el nivel Tarsis abierto, se pone bajo cada tramo una cuña: un cubo del motor girado con el tramo,
con la cara de arriba pegada a la chapa (medio centímetro metida en ella) y el resto dentro del muro, con el material
de la pared de la base (va por coordenadas de mundo: no se nota la junta). Un centímetro más delgada que el muro por
cada cara, para que no pelee con las caras de las cajas.

    py tools/unreal/remoto/ue_run.py - 120 C:/LostHorizon/lh-gasp/tools/unreal/testero.py

Quita las que hubiera (etiqueta «testero_arco»), pone las veinte y guarda el nivel. Después hay que cerrar y abrir el
editor antes de probar o capturar. Va detrás de montar_base.py (que vacía el nivel). El día que la base se regenere
con los hastiales cerrados en origen, esto sobra (y no estorba: queda dentro del muro).
"""
import math
import unreal

TAG = 'testero_arco'
CARPETA = 'Base/Testero'
# la nave, en cm (hangar() de escena_base.py: x0, x1, y0, y1, Hh, g = 40, 58, 63, 73.6, 4.2, 0.3; N_, rise = 10, 1.5)
X0, X1, Y0, Y1, HH, G = 4000.0, 5800.0, 6300.0, 7360.0, 420.0, 30.0
N, RISE = 10, 150.0
GRUESO, ALTO = 28.0, 50.0       # lo que mide a lo ancho del muro, y lo que baja desde la chapa (el hueco mayor: 42 cm)
V = unreal.Vector


def arco(t):
    return HH + RISE * math.sin(math.pi * t)


def todo():
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    todos = eas.get_all_level_actors()
    for a in todos:
        if a.actor_has_tag(TAG):
            eas.destroy_actor(a)
    pared = next((a for a in todos if a.get_actor_label() == 'base_pared'), None)
    mat = None
    if pared:
        c = pared.get_component_by_class(unreal.StaticMeshComponent)
        mat = c.get_material(0) if c else None
    if mat is None:
        unreal.log_warning('[Tarsis] testero: no encuentro el material de base_pared; las cuñas salen con el del cubo')
    cubo = unreal.load_asset('/Engine/BasicShapes/Cube.Cube')
    fondo = Y1 - Y0
    n = 0
    for lado, x in (('O', X0 + G / 2.0), ('E', X1 - G / 2.0)):
        for k in range(N):
            ya, yb = Y0 + fondo * k / N, Y0 + fondo * (k + 1) / N
            za, zb = arco(k / N), arco((k + 1) / N)
            largo = math.hypot(yb - ya, zb - za)
            ang = math.atan2(zb - za, yb - ya)
            # el eje Y del cubo va a lo largo del tramo; su Z es la normal del tramo, hacia arriba
            ey = V(0.0, math.cos(ang), math.sin(ang))
            nz = V(0.0, -math.sin(ang), math.cos(ang))
            centro = V(x, (ya + yb) / 2.0, (za + zb) / 2.0) - nz * (ALTO / 2.0)
            rot = unreal.MathLibrary.make_rot_from_xy(V(1.0, 0.0, 0.0), ey)
            a = eas.spawn_actor_from_object(cubo, centro, rot)
            a.set_actor_label('testero_arco_%s_%d' % (lado, k))
            a.set_folder_path(CARPETA)
            a.tags = [unreal.Name(TAG)]
            a.set_actor_scale3d(V(GRUESO / 100.0, largo / 100.0, ALTO / 100.0))
            c = a.static_mesh_component
            c.set_mobility(unreal.ComponentMobility.STATIC)
            c.set_editor_property('can_ever_affect_navigation', False)
            if mat:
                c.set_material(0, mat)
            n += 1
    unreal.log('[Tarsis] testero: %d cuñas puestas (%s)' % (n, mat.get_name() if mat else 'sin material de la base'))
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    return n


if __name__ == '__main__':
    todo()
