"""Install shared hero/NPC presentation after the frozen native login hook."""


def enable():
    import moba
    import local_teammate_motion as motion
    import local_movement_visual as hero_visual
    import local_npc_movement_visual as npc_visual
    import local_presentation as presentation
    import local_npc_completion as completion

    def update(sync, entity, moving, yaw):
        visual = npc_visual if type(entity).__name__ == 'Monster' else hero_visual
        return visual.update(sync, entity, moving, yaw)

    def clear(sync, entity=None):
        if entity is not None:
            visual = npc_visual if type(entity).__name__ == 'Monster' else hero_visual
            return visual.clear(sync, entity)
        try:
            hero_visual.clear(sync)
        finally:
            npc_visual.clear(sync)

    motion.set_visual(update, clear)
    motion.enable()
    presentation.enable()
    completion.enable()
    moba._r29_motion_patch = dict(enabled=True, shared_frame_callback=True,
        hero_and_combat_npc=True, reliable_spawn_lifecycle=True,
        native_npc_clip_verified=True, native_attack_completion=True)


def attach():
    import local_native_rooms as native
    import local_room_ui as ui
    if getattr(native, '_r29_motion_install_attached', False):
        return
    original = native.install

    def install(auth):
        result = original(auth)
        try:
            enable()
        except Exception:
            import traceback
            import moba
            message = traceback.format_exc()
            moba._r29_motion_patch = dict(enabled=False, error=message)
            print('[R29_MOTION_INSTALL_ERROR] ' + message)
        return result

    native.install = install
    if ui.install is original:
        ui.install = install
    native._r29_motion_install_attached = True
