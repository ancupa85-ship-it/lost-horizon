"""Lista los actores del nivel (editor) dentro de una caja en planta: builtins._zona = (x0, y0, x1, y1). Escribe en builtins._zona_out."""
import builtins, unreal
x0, y0, x1, y1 = getattr(builtins, '_zona', (200, 3200, 2200, 4000))
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
out = []
for a in eas.get_all_level_actors():
    try:
        o, e = a.get_actor_bounds(False)
    except Exception:
        continue
    l = a.get_actor_location()
    cx, cy = (o.x, o.y) if (e.x + e.y) > 0 else (l.x, l.y)
    if not (x0 <= cx <= x1 and y0 <= cy <= y1):
        continue
    if e.x > 1500 or e.y > 1500:
        continue
    malla = ''
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c and c.static_mesh:
        malla = c.static_mesh.get_name()
    out.append('%-34s %-22s %-30s c(%5d,%5d,%4d) e(%4d,%4d,%4d) yaw %4d' % (a.get_actor_label()[:34], a.get_class().get_name()[:22], malla[:30], o.x, o.y, o.z, e.x, e.y, e.z, a.get_actor_rotation().yaw))
builtins._zona_out = sorted(out)
