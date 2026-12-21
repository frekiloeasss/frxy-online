# -*- coding: utf-8 -*-
"""Keep native hero details usable when local favorability data is incomplete."""

def progress(value, threshold, level):
    if level >= 5:
        return 100.0
    if threshold <= 0:
        return 0.0
    return max(0.0, min(100.0, value * 100.0 / threshold))


def update_hero_fetter_data(self):
    from ui.ViewModelImpl.hero import MenuHeroFetterViewModelImpl as module
    moba = module.moba
    config = module.Config_HeroStateInfo
    if not self.hero_id:
        return
    level, value, threshold = -1, 0, 1
    if moba.avatar and self.hero_id in moba.avatar.herolist:
        value = moba.avatar.get_hero_favorability(self.hero_id)
        level = moba.avatar.get_hero_favorability_level(self.hero_id)
        next_level = min(level + 1, 5)
        threshold = module.hero_favorability_level_data.data.get(next_level, {}).get('favorability', 0)
    info = self.fetter_info
    info.show_empty = level < 0
    info.show_favorability = not info.show_empty
    if info.show_favorability:
        # Level zero is returned for some locally unlocked, untouched heroes.
        info.favorability_icon_path = config.hero_restrain_icon_fmt % max(1, min(level, 5))
        info.favorability_percent = progress(value, threshold, level)
        if level >= 5:
            info.favorability_text = module.Tr('羁绊值[已达最大值]')
        elif threshold > 0:
            info.favorability_text = '%d/%d' % (value, threshold)
        else:
            info.favorability_text = module.Tr('羁绊数据暂不可用')
        info.show_gift_new_btn = level < 5 and threshold > 0
    for gift_model in self.gift_models:
        self._update_hero_gift_model(level, gift_model)
    self.reward_models = []
    for idx, reward in enumerate(config.reward_config):
        if idx == 2:
            emotion = module.hero_emotion_data.data.get(self.hero_id, {})
            item_id = emotion.get('emotion_id', 0)
            if module.const.get_item_type(item_id) != module.const.ITEM_TYPE.ITEM_EMOTION:
                continue
        hero_idx = module.hero_archives_data.data['hero_id_dict'].get(self.hero_id)
        external = module.hero_archives_data.data.get(hero_idx, {}).get('is_external_hero', False)
        if external and idx == 6:
            continue
        model = module.MenuHeroFetterReward(idx)
        self._update_hero_reward_model(level, model)
        self.reward_models.append(model)
    self.UPDATE_FETTER_REWARD_LIST.trigger()


def enable():
    import moba
    if not getattr(moba, 'avatar', None):
        moba.callback(1, enable)
        return
    from ui.ViewModelImpl.hero.MenuHeroFetterViewModelImpl import MenuHeroFetterViewModelImpl
    MenuHeroFetterViewModelImpl.update_hero_fetter_data = update_hero_fetter_data
