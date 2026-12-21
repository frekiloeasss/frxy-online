# coding: utf-8
"""Manual positions for one-player native 5v5 AI battles; no room service."""
import json
import traceback

LANE = 'auto'
ROWS = []
PLAYER = None
PANEL = None
SCENE = None
CONTROLS = []
LABEL = None
STARTED = False
NAMES = [('top', u'上路'), ('mid', u'中路'), ('bottom', u'下路'),
         ('jungle', u'打野'), ('support', u'支援'), ('auto', u'自动')]


def lineup(hero, camp, lane, skill):
    from local_team_lanes import complete_team
    result = complete_team([dict(hero_id=hero, camp=camp, user_id=1,
                                 nickname='', lane=lane)], camp)
    result[0]['player_skill'] = skill
    result += complete_team([], 3-camp)
    for index, entry in enumerate(result, 1):
        entry['id'] = index
    return result


def eligible(avatar):
    import moba
    return bool(avatar and getattr(avatar, 'battle_mode', None) == 123 and moba.combatOffline
                and not getattr(moba, '_local_hero_sync', None))


def prepare(avatar):
    global ROWS
    import moba
    infos = moba.battle_infos['playerinfos']
    if len(infos) != 10 or avatar.id not in infos:
        raise ValueError('Solo 5v5 requires exactly ten player slots')
    ROWS = lineup(avatar.hero_id, avatar.camp, LANE, avatar.player_skill_id)
    other = iter(ROWS[1:])
    for aid in sorted(infos):
        entry = ROWS[0] if aid == avatar.id else next(other)
        infos[aid].update(hero_id=entry['hero_id'], camp=entry['camp'],
                          road=entry['road'], player_skill=entry['player_skill'])
        if aid != avatar.id:
            infos[aid].update(name=entry['nickname'].encode('utf8'), fashion_id=0, dye_id=0)
            av = avatar.all_avatars.get(aid)
            if av:
                av.hero_id = entry['hero_id']
                av.camp = entry['camp']
                av.name = entry['nickname'].encode('utf8')
    print('[SOLO_LANES_PREPARED] hero=%s lane=%s' % (avatar.hero_id, ROWS[0]['lane']))


def draw(root, scene):
    global PANEL, SCENE, CONTROLS, LABEL
    import local_room_ui as w
    from cocosui import cc, ccui
    if SCENE is scene:
        return
    SCENE = scene
    CONTROLS = []
    canvas = ccui.Layout.create()
    size = root.getContentSize()
    canvas.setContentSize(cc.Size(1920,1080))
    canvas.setScaleX(size.width/1920.)
    canvas.setScaleY(size.height/1080.)
    canvas.setLocalZOrder(10010)
    root.addChild(canvas)
    PANEL = canvas
    w.panel(canvas, 500, 742, 1000, 80, (26,40,62))
    LABEL = w.label(canvas, u'选择分路，4 名队友人机补齐剩余位置', 1000, 780, 27)
    def choose(lane):
        global LANE
        LANE = lane
        LABEL.setString(w.text(u'我的分路：'+dict(NAMES)[lane]+u' · 开战时人机补齐剩余位置'))
        for key, node, callback in CONTROLS:
            node.setBackGroundColor(cc.Color3B(*( (38,117,98) if key==lane else (35,99,143))))
    for i,(key,name) in enumerate(NAMES):
        node=w.panel(canvas,500+i*167,840,158,66,(35,99,143))
        w.label(node,name,79,33,28)
        def touch(sender,event,key=key):
            if event==ccui.WIDGET_TOUCHEVENTTYPE_ENDED:choose(key)
        node.addTouchEventListener(touch)
        CONTROLS.append((key,node,touch))
    choose(LANE)


def enable():
    global STARTED
    if STARTED:return
    STARTED=True
    import moba
    import local_battle_lanes as lanes
    previous=lanes.assigned
    def assigned(owner):
        if eligible(moba.avatar) and ROWS:
            return next((r for r in ROWS if r['hero_id']==getattr(owner,'hero_id',None)
                         and r['camp']==getattr(owner,'camp',None)),None)
        return previous(owner)
    lanes.assigned=assigned
    def tick():
        global PLAYER, ROWS, SCENE, PANEL, CONTROLS
        try:
            avatar=moba.avatar
            if avatar and hasattr(type(avatar),'local_battle_start') and not getattr(type(avatar),'_solo_lanes_hooked',False):
                cls=type(avatar)
                original=cls.local_battle_start
                def start(av):
                    global PLAYER, ROWS
                    ROWS=[]
                    if eligible(av):prepare(av)
                    result=original(av)
                    PLAYER=moba.player if ROWS else None
                    return result
                cls.local_battle_start=start
                cls._solo_lanes_hooked=True
            scene=getattr(moba.g_ui_mgr,'cur_ui',None)
            vm=getattr(scene,'viewModel',None)
            if eligible(avatar) and vm and hasattr(vm,'heroMgr'):
                draw(scene.widget,scene)
            elif SCENE is not None:
                SCENE=None; PANEL=None; CONTROLS=[]
            if PLAYER is not None and moba.player is PLAYER and getattr(PLAYER,'space',None):
                records=[]
                for ent in PLAYER.space.entities.values():
                    if not getattr(ent,'IsHero',False):continue
                    entry=assigned(ent)
                    if entry:
                        records.append(dict(hero=ent.hero_id,camp=ent.camp,lane=entry['lane'],
                            expected_road=entry['road'],road=getattr(ent,'road',None),
                            ai_init=bool(getattr(ent,'_local_lane_ai_init',False)),
                            ready=getattr(ent,'ready',None),ai_control=bool(ent.ai_control),
                            human=ent is PLAYER,position=list(ent.position)))
                from local_battle_sync import DOCS
                with open(DOCS+'/local_solo_lanes.json','wb') as stream:
                    stream.write(json.dumps(dict(selected=LANE,rows=records,lineup=ROWS,
                        game_time=PLAYER.space.game_time, max_players=avatar.max_player_num,
                        loading=dict(avatar.loading_progress))).encode('utf8'))
        except Exception:
            print('[SOLO_LANES_ERROR] '+traceback.format_exc())
        moba.callback(.5,tick)
    moba.callback(.5,tick)
