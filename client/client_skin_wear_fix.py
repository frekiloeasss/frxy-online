# -*- coding: utf-8 -*-
"""Local-login compatibility for the native hero fashion wear button."""
def enable():
    import moba
    if not getattr(moba, 'avatar', None):
        moba.callback(1, enable)
        return
    from ui.ViewModelImpl.hero.MenuHeroFashionViewModelImpl import MenuHeroFashionViewModelImpl
    from common_script.consts import const_hero_dress
    if getattr(MenuHeroFashionViewModelImpl, '_local_wear_fixed', False):
        enable_selection_wear()
        return
    def on_touch_wear(self, model):
        # The official login initializes this flag; local login may omit it.
        # Preserve an explicit false value and server-side ownership validation.
        if not getattr(moba, 'show_btn_wear', True) or not getattr(moba, 'avatar', None):
            return
        moba.avatar.request_put_on_dress(model.hero_id, model.fashion_id,
            const_hero_dress.HERO_DRESS_TYPE_FASHION, model.fashion_id, '')
    MenuHeroFashionViewModelImpl.on_touch_wear = on_touch_wear
    MenuHeroFashionViewModelImpl._local_wear_fixed = True
    enable_selection_wear()


def enable_selection_wear():
    """Commit the native picker wear button through the supported save RPC."""
    import moba
    from ui.ViewModelImpl.hero_select_ui.HeroFashionSelectViewModelImpl import HeroFashionSelectViewModelImpl
    from common_script.consts import const_hero_dress
    if getattr(HeroFashionSelectViewModelImpl, '_local_selection_wear_fixed', False):
        return
    original_wear = HeroFashionSelectViewModelImpl.on_touch_wear
    def on_touch_wear(vm, model):
        import local_native_rooms
        active = local_native_rooms.ACTIVE
        if (not getattr(vm, 'in_select', False) or active is None
                or not getattr(active, 'picking', False)):
            return original_wear(vm, model)
        avatar = getattr(moba, 'avatar', None)
        parent = getattr(getattr(moba.g_ui_mgr, 'cur_ui', None), 'viewModel', None)
        auth = getattr(moba, '_local_room_auth', None) or {}
        room = getattr(active, 'room', None) or {}
        uid = (getattr(active, 'auth', None) or {}).get('user_id')
        if (not getattr(moba, 'show_btn_wear', True) or not avatar
                or not getattr(active, 'alive', False) or room.get('phase') != 'selecting'
                or uid is None or auth.get('user_id') != uid
                or not any(p.get('user_id') == uid for p in room.get('players', {}).values())
                or parent is not getattr(active, 'selection_vm', None)
                or parent is None or getattr(parent, 'hero_id', None) != model.hero_id
                or getattr(vm, 'hero_id', None) != model.hero_id
                or getattr(vm, 'cur_fashion', None) != model):
            return
        if model.hero_id not in avatar.herolist:
            return
        if model.fashion_id and model.fashion_id not in avatar.fashions.get(model.hero_id, {}):
            return
        # The existing validated reply updates hero_dress_map before the native
        # MSG_PLAYER_PUT_ON_DRESS refresh. Never fabricate an equipped label.
        avatar.request_put_on_dress(model.hero_id, model.fashion_id,
            const_hero_dress.HERO_DRESS_TYPE_FASHION, model.fashion_id, '')
    HeroFashionSelectViewModelImpl.on_touch_wear = on_touch_wear
    HeroFashionSelectViewModelImpl._local_selection_wear_fixed = True
