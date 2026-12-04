# -*- coding: utf-8 -*-
"""Tanda visual (04-12-2026): bancos de niebla baja sobre la marisma, por fuera del muro. Se pasa en el editor (sin PIE).

Local Fog Volumes del motor (doc de 5.8: «Local Fog Volumes»): esferas achatadas de niebla que se voxelizan en la niebla
volumetrica, asi que reciben la luz y la sombra de lo que les da: el foco de la torre que barre la marisma los corta, y
de noche sin luz casi no se ven. Solo fuera del muro (dentro de la base estorbarian para leer a los guardias) y bajos
(metro y medio): se ven desde donde se empieza la mision y al salir por el portillo o por el bote.

Se puede pasar las veces que haga falta (quita los de la vez anterior). builtins._visual_niebla_quitar = True los quita
y no pone nada. Estado en builtins._visual_niebla. Guarda el nivel.
"""
import builtins
import unreal

E = builtins._visual_niebla = {'estado': 'empieza', 'avisos': [], 'puestos': []}
QUITAR = bool(getattr(builtins, '_visual_niebla_quitar', False))
# (x, y, radio en m, alto en m, densidad)
BANCOS = getattr(builtins, '_visual_niebla_bancos', None) or [
    (1150.0, -3350.0, 17.0, 1.6, 0.55),    # a la izquierda de donde se empieza
    (3300.0, -3700.0, 21.0, 1.5, 0.5),     # a la derecha
    (2200.0, -5600.0, 26.0, 1.8, 0.6),     # detras: el agua abierta
    (-250.0, -2500.0, 15.0, 1.4, 0.45),    # al pie de la torre NO
    (5200.0, -2900.0, 19.0, 1.5, 0.5),     # hacia la enfermeria, por fuera
    (7600.0, -3200.0, 22.0, 1.6, 0.5),
    (-2600.0, 1500.0, 20.0, 1.5, 0.5),     # marisma del oeste
    (-2700.0, 4800.0, 22.0, 1.6, 0.55),
    (-900.0, 8300.0, 18.0, 1.5, 0.5),      # ante el portillo de la marisma
    (2600.0, 8600.0, 24.0, 1.7, 0.5),
]

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mundo = ues.get_editor_world()


def aviso(s):
    E['avisos'].append(s)
    unreal.log_warning('visual_niebla: ' + s)


for a in eas.get_all_level_actors():
    if a.get_actor_label().startswith('Niebla_banco_'):
        eas.destroy_actor(a)

clase = getattr(unreal, 'LocalFogVolume', None)
if clase is None:
    aviso('este motor no trae LocalFogVolume')
elif not QUITAR:
    for i, (x, y, radio, alto, dens) in enumerate(BANCOS):
        # la esfera de serie mide 5 m de radio; el centro va al ras del suelo: solo cuenta la mitad de arriba
        a = eas.spawn_actor_from_class(clase, unreal.Vector(x, y, 20.0))
        if not a:
            aviso('no se pudo poner el banco %d' % i)
            continue
        a.set_actor_label('Niebla_banco_%d' % i)
        a.set_folder_path('Niebla')
        a.set_actor_scale3d(unreal.Vector(radio / 5.0, radio / 5.0, alto / 5.0))
        c = a.get_component_by_class(unreal.LocalFogVolumeComponent)
        puesto = {}
        for prop, valor in (('radial_fog_extinction', dens * 0.35), ('height_fog_extinction', dens), ('height_fog_falloff', 600.0),
                            ('height_fog_offset', 0.0), ('fog_phase_g', 0.35),
                            ('fog_albedo', unreal.LinearColor(0.62, 0.68, 0.74, 1.0)), ('fog_emissive', unreal.LinearColor(0.0, 0.0, 0.0, 1.0))):
            try:
                c.set_editor_property(prop, valor)
                puesto[prop] = str(valor)[:40]
            except Exception as e:
                aviso('%s: %s' % (prop, str(e)[:90]))
        E['puestos'].append('%s en (%d, %d) r %.0f m' % (a.get_actor_label(), x, y, radio))
    if E['avisos']:
        try:
            c = clase.get_default_object().get_component_by_class(unreal.LocalFogVolumeComponent)
            E['props'] = [p for p in dir(unreal.LocalFogVolumeComponent) if 'fog' in p.lower()][:40]
        except Exception:
            pass

# la niebla volumetrica tiene que estar encendida para que los bancos reciban luz
for a in unreal.GameplayStatics.get_all_actors_of_class(mundo, unreal.ExponentialHeightFog):
    c = a.component
    for prop in ('enable_volumetric_fog', 'volumetric_fog'):
        try:
            E['volumetrica'] = '%s = %s' % (prop, c.get_editor_property(prop))
            break
        except Exception:
            continue

les.save_current_level()
E['estado'] = 'hecho'
unreal.log('visual_niebla: %s' % E)
print('visual_niebla:', E)
