import builtins, unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
pal = getattr(builtins, '_busca', ['jerrycan', 'bidon', 'barrel', 'PlayerStart', 'Salida', 'bote', 'boat', 'barca'])
out = []
for a in eas.get_all_level_actors():
    lab = a.get_actor_label()
    malla = ''
    c = a.get_component_by_class(unreal.StaticMeshComponent)
    if c and c.static_mesh:
        malla = c.static_mesh.get_name()
    if any(p.lower() in (lab + ' ' + malla + ' ' + a.get_class().get_name()).lower() for p in pal):
        l = a.get_actor_location()
        out.append('%-34s %-22s %-30s (%6d,%6d,%4d)' % (lab[:34], a.get_class().get_name()[:22], malla[:30], l.x, l.y, l.z))
builtins._busca_out = sorted(out)
