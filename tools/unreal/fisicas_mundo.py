# -*- coding: utf-8 -*-
"""Tanda de fisicas (04-12-2026): prepara el nivel para TarsisMundoFisico.cpp. Se pasa en el editor (sin PIE).

1. Trastos. Marca con la etiqueta «trasto» y pone Movable los objetos pequenos sueltos del atrezo (latas, cacharros,
   cubos, aceiteras, termos, bidones, botas), da a sus mallas una colision simple (un casco convexo) si no la tienen
   (sin ella no se pueden simular) y anade unos cuantos donde de verdad se pasa (el pasillo del barracon, el patio de
   dentro de la brecha). El juego los despierta como cuerpos fisicos que suenan (ver TarsisMundoFisico.cpp).
   No se tocan los dos bidones del generador (son un punto de la mision: la gasolina) ni lo que sirve de asiento o tapa.
2. Lamparas colgantes. Marca con «colgante» y pone Movable las siete luces de techo de los cuartos (interior_0..6) y
   el farol de la obra de la brecha (este, ademas, con «viento» y con sombra): el juego esconde las lamparas fijas que
   trae la base y pone las suyas, que se balancean.
3. Polillas. Marca con «polillas» las farolas y el farol de la obra: el juego pone unas cuantas dando vueltas a cada una.
4. Juncos. Marca con «junco» y pone Movable las matas de juncos de la marisma: el juego las mece y las aparta a tu paso.

Se puede pasar las veces que haga falta (quita lo que anadio la vez anterior). Estado en builtins._fisicas_mundo.
Guarda el nivel y las mallas tocadas. Para deshacerlo: builtins._fisicas_mundo_quitar = True antes de pasarlo.
"""
import builtins
import unreal

E = builtins._fisicas_mundo = {'estado': 'empieza', 'avisos': []}
QUITAR = bool(getattr(builtins, '_fisicas_mundo_quitar', False))

TRASTOS = ['can_rusted', 'russian_food_cans', 'pot_enamel', 'wooden_bucket', 'oil_tin', 'small_oil_can', 'modified_thermos',
           'metal_jerrycan', 'rubber_boots']
# etiquetas que se quedan como estaban (puntos de la mision o cosas que no deben moverse)
FIJOS = ['bidon_gen', 'e2gal_cubo']
COLGANTES = ['interior_0', 'interior_1', 'interior_2', 'interior_3', 'interior_4', 'interior_5', 'interior_6']
# al raso: a estas ademas las mueve el viento. El farol de la obra de la brecha es lo primero que se ve al empezar:
# cuelga del andamio y, como ahora dibuja sombra, la del andamio se mece en el muro
VIENTO = ['Relleno_Farol_obra']
CON_SOMBRA = ['Relleno_Farol_obra']
# los que se anaden: (malla, x, y, giro) -- se apoyan en el suelo que haya debajo
EXTRA = [
    ('can_rusted', 2050.0, 2645.0, 20.0),      # en el pasillo del barracon, pasada la puerta este
    ('pot_enamel_01', 1650.0, 2765.0, 75.0),   # a media nave, junto a una litera
    ('can_rusted', 1180.0, 2638.0, 140.0),     # antes de la puerta de la jefatura
    ('can_rusted', 2450.0, -1740.0, 0.0),      # dentro del muro, pasada la brecha
    ('wooden_bucket_02', 2215.0, -1650.0, 30.0),
    ('russian_food_cans_01', 2620.0, -1560.0, 60.0),
]

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mundo = ues.get_editor_world()


def aviso(s):
    E['avisos'].append(s)
    unreal.log_warning('fisicas_mundo: ' + s)


def con_colision(malla):
    """Que la malla tenga colision simple: sin ella, SetSimulatePhysics no hace nada."""
    n = sms.get_simple_collision_count(malla)
    if n and n > 0:
        return False
    nombre = malla.get_name()
    forma = unreal.ScriptCollisionShapeType.BOX if ('boots' in nombre or 'jerrycan' in nombre) else unreal.ScriptCollisionShapeType.NDOP10_Z
    sms.add_simple_collisions(malla, forma)
    bs = malla.get_editor_property('body_setup')
    if bs and bs.get_editor_property('collision_trace_flag') == unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE:
        bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    unreal.EditorAssetLibrary.save_loaded_asset(malla)
    return True


def poner_tag(a, tag, poner=True):
    tags = [str(t) for t in a.tags]
    if poner and tag not in tags:
        tags.append(tag)
    if not poner and tag in tags:
        tags.remove(tag)
    a.set_editor_property('tags', [unreal.Name(t) for t in tags])


def suelo(x, y, z0=260.0):
    h = unreal.SystemLibrary.line_trace_single(mundo, unreal.Vector(x, y, z0), unreal.Vector(x, y, -200.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                               False, [], unreal.DrawDebugTrace.NONE, True)
    if not h:
        return None
    t = h.to_tuple()
    return t[4].z, (t[9].get_actor_label() if t[9] else '')


actores = eas.get_all_level_actors()
# lo que se anadio la vez anterior
viejos = [a for a in actores if a.get_actor_label().startswith('Trasto_extra_')]
for a in viejos:
    eas.destroy_actor(a)
actores = [a for a in actores if a not in viejos]

mallas_por_nombre = {}
tocadas, marcados, saltados = [], [], []
for a in actores:
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    c = a.static_mesh_component
    m = c.static_mesh
    if not m:
        continue
    n = m.get_name()
    if not any(k in n for k in TRASTOS):
        continue
    mallas_por_nombre.setdefault(n, m)
    lab = a.get_actor_label()
    if QUITAR or any(f in lab for f in FIJOS):
        if 'trasto' in [str(t) for t in a.tags]:
            poner_tag(a, 'trasto', False)
            c.set_mobility(unreal.ComponentMobility.STATIC)
        saltados.append(lab)
        continue
    if con_colision(m):
        tocadas.append(n)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    poner_tag(a, 'trasto')
    marcados.append(lab)

# 4) juncos: las matas de la marisma, movibles y con la etiqueta «junco» (el juego las mece y las aparta a tu paso)
juncos = 0
for a in actores:
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    m = a.static_mesh_component.static_mesh
    if not m or 'Juncos' not in m.get_name():
        continue
    poner_tag(a, 'junco', not QUITAR)
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC if QUITAR else unreal.ComponentMobility.MOVABLE)
    juncos += 0 if QUITAR else 1

extras = []
if not QUITAR:
    for i, (clave, x, y, giro) in enumerate(EXTRA):
        m = next((v for k, v in mallas_por_nombre.items() if clave in k), None)
        if m is None:
            aviso('no hay malla para %s' % clave)
            continue
        s = suelo(x, y)
        if s is None:
            aviso('sin suelo en (%d, %d)' % (x, y))
            continue
        a = eas.spawn_actor_from_object(m, unreal.Vector(x, y, s[0] + 0.5), unreal.Rotator(0.0, 0.0, giro))
        a.set_actor_label('Trasto_extra_%d' % i)
        a.set_folder_path('Trastos')
        a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        poner_tag(a, 'trasto')
        extras.append('%s en (%d, %d, %.0f) sobre %s' % (clave, x, y, s[0], s[1]))

luces = []
polillas = []
for a in actores:
    if not isinstance(a, unreal.Light):
        continue
    lab = a.get_actor_label()
    # 3) polillas: las farolas y el farol de la obra
    if lab.startswith('farola_') or lab == 'Relleno_Farol_obra':
        poner_tag(a, 'polillas', not QUITAR)
        if not QUITAR:
            polillas.append(lab)
    if lab not in COLGANTES and lab not in VIENTO:
        continue
    r = a.root_component
    if QUITAR:
        poner_tag(a, 'colgante', False)
        poner_tag(a, 'viento', False)
        r.set_mobility(unreal.ComponentMobility.STATIONARY)
        continue
    r.set_mobility(unreal.ComponentMobility.MOVABLE)
    poner_tag(a, 'colgante')
    if lab in VIENTO:
        poner_tag(a, 'viento')
    if lab in CON_SOMBRA:
        a.light_component.set_editor_property('cast_shadows', True)
    luces.append(lab)

les.save_current_level()
E.update({'estado': 'hecho', 'trastos': len(marcados), 'extras': extras, 'mallas_con_colision_nueva': sorted(set(tocadas)),
          'fijos': saltados, 'colgantes': luces, 'polillas': polillas, 'juncos': juncos})
unreal.log('fisicas_mundo: %s' % E)
print('fisicas_mundo:', E)
