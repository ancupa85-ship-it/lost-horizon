"""Cámara de cine: los defectos suaves de una lente, sumados (tanda de físicas y experiencia visual, 04-12-2026).

Sobre el volumen de posproceso «Exposicion» del nivel (el de toda la base, de montar_base.py). No aclara la noche:

  - Exposición local: solo se sujetan las altas luces (los charcos de luz de las farolas dejan de quemarse); el
    contraste de las sombras se queda en 1, que es no tocarlas. Es lo que recomienda Epic con Lumen (Auto Exposure).
  - Grano por tonos: entero en sombras, algo menos en medios y un tercio en altas luces (antes, igual en todo).
  - Aberración cromática solo en los bordes (Start Offset alto): el centro, donde se lee a los guardias, queda limpio.
    Es la receta de Alien: Isolation y Hellblade II: varios defectos suaves, ninguno fuerte.
  - Viñeta ligera en toda la base (antes solo en el barracón oeste).
  - Destellos de lente con el umbral alto: solo los focos y las bombillas vistas de frente.
  - Halo brumoso alrededor de las luces (Fog Screen Space Scattering, nuevo y experimental en 5.8), si la niebla lo trae.

Uso en el editor (sin PIE):  py tools/unreal/visual_cine.py            (para deshacerlo: builtins._visual_cine_quitar = True)
Deja el resultado en builtins._visual_cine. Guarda el nivel.
"""
import builtins
import unreal

QUITAR = bool(getattr(builtins, '_visual_cine_quitar', False))
R = {'estado': 'haciendo', 'puesto': [], 'no': [], 'niebla': []}
builtins._visual_cine = R

AJUSTES = (
    ('local_exposure_highlight_contrast_scale', 0.78), ('local_exposure_shadow_contrast_scale', 1.0), ('local_exposure_detail_strength', 1.0),
    ('film_grain_intensity', 0.14), ('film_grain_intensity_shadows', 1.0), ('film_grain_intensity_midtones', 0.8), ('film_grain_intensity_highlights', 0.33),
    ('film_grain_texel_size', 1.15),
    ('scene_fringe_intensity', 0.42), ('chromatic_aberration_start_offset', 0.58),
    ('vignette_intensity', 0.4),
    ('lens_flare_intensity', 0.3), ('lens_flare_threshold', 14.0), ('lens_flare_bokeh_size', 2.2),
)
# la niebla: el halo en pantalla. Los nombres se prueban (la función es experimental en 5.8 y puede cambiar)
NIEBLA = (
    (('enable_fog_screen_space_scattering', 'fog_screen_space_scattering', 'b_enable_fog_screen_space_scattering'), True),
    (('scene_color_scattering_amount_scale', 'fog_screen_space_scattering_scene_color_scale'), 0.75),
    (('scene_color_scattering_amount_power',), 1.0),
    (('fog_screen_space_scattering_spread_scale', 'spread_scale'), 1.0),
)


def actores(cls):
    return [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if isinstance(a, cls)]


try:
    pp = next((a for a in actores(unreal.PostProcessVolume) if a.get_actor_label() == 'Exposicion'), None)
    if not pp:
        raise RuntimeError('no encuentro el volumen de posproceso «Exposicion»')
    pp.modify()
    st = pp.get_editor_property('settings')
    for k, val in AJUSTES:
        try:
            if QUITAR and k not in ('film_grain_intensity',):
                st.set_editor_property('override_' + k, False)
            else:
                st.set_editor_property('override_' + k, True)
                st.set_editor_property(k, 0.12 if (QUITAR and k == 'film_grain_intensity') else val)
            R['puesto'].append(k)
        except Exception as ex:
            R['no'].append('%s: %s' % (k, str(ex)[:80]))
    pp.set_editor_property('settings', st)
    # la niebla de la escena
    for f in actores(unreal.ExponentialHeightFog):
        c = f.get_component_by_class(unreal.ExponentialHeightFogComponent)
        R['niebla'].append('propiedades de dispersion en pantalla: %s' % [p for p in dir(c) if 'scatter' in p.lower() and 'volumetric' not in p.lower()][:14])
        c.modify()
        for nombres, val in NIEBLA:
            hecho = False
            for n in nombres:
                try:
                    c.set_editor_property(n, (not QUITAR) if isinstance(val, bool) else val)
                    R['niebla'].append('%s = %s' % (n, (not QUITAR) if isinstance(val, bool) else val))
                    hecho = True
                    break
                except Exception:
                    continue
            if not hecho:
                R['niebla'].append('sin ' + nombres[0])
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
    R['estado'] = 'terminado'
except Exception as ex:
    R['estado'] = 'error: %r' % ex
    raise
