# coding: utf-8
"""Position controls attached to the native hero selection scene."""
import local_room_ui as ui

LANES = [('top', u'上路'), ('mid', u'中路'), ('bottom', u'下路'),
         ('jungle', u'打野'), ('support', u'支援'), ('auto', u'自动补位')]
NAMES = dict(LANES)


def clear(active):
    canvas = getattr(active, 'lane_canvas', None)
    if canvas is not None:
        canvas.removeFromParent()
    active.lane_canvas = None
    active.lane_root = None
    active.lane_scene = None
    active.lane_fingerprint = None
    active.lane_controls = []


def flush(active):
    """Consume input after network results, before the next automatic poll."""
    request = getattr(active, 'lane_pending', None)
    if not request or active.busy:
        return
    active.lane_pending = None
    room = active.room
    if not room or room.get('phase') != 'selecting':
        return
    me = next(p for p in room['players'].values() if p['user_id'] == active.auth['user_id'])
    if request[0] == 'choose':
        lane = request[1]
        occupant = next((p for p in room['players'].values() if p['camp'] == me['camp'] and
                         p['user_id'] != me['user_id'] and p.get('lane') == lane and lane != 'auto'), None)
        if occupant:
            active.action('lane_swap', dict(operation='request', target=occupant['user_id'], revision=room['revision']))
        else:
            active.action('lane', dict(lane=lane, revision=room['revision']))
    elif room.get('lane_swap', {}).get('id') == request[2]:
        active.action('lane_swap', dict(operation=request[1], swap_id=request[2], revision=room['revision']))


def draw(active, root):
    from cocosui import cc, ccui
    import moba
    room = active.room
    if not room or room.get('phase') != 'selecting':
        clear(active)
        return
    players = list(room['players'].values())
    me = next(p for p in players if p['user_id'] == active.auth['user_id'])
    others = [p for p in players if p['camp'] == me['camp'] and p['user_id'] != me['user_id']]
    fingerprint = repr(([(p['user_id'], p.get('lane'), p['hero_id']) for p in players], room.get('lane_swap')))
    scene = moba.g_ui_mgr.cur_ui
    if getattr(active, 'lane_scene', None) is scene and getattr(active, 'lane_fingerprint', None) == fingerprint:
        return
    clear(active)
    active.lane_root = root
    active.lane_scene = scene
    canvas = ccui.Layout.create()
    canvas.setContentSize(cc.Size(1920, 1080))
    size = root.getContentSize()
    canvas.setScaleX(size.width / 1920.)
    canvas.setScaleY(size.height / 1080.)
    canvas.setLocalZOrder(10010)
    root.addChild(canvas)
    active.lane_canvas = canvas
    ui.panel(canvas, 500, 732, 1000, 98, (26, 40, 62))
    status = u'我的分路：' + NAMES.get(me.get('lane'), u'自动补位')
    for p in others:
        status += u'   队友：%s · %s' % (p['nickname'], NAMES.get(p.get('lane'), u'自动补位'))
    # Keep the native hero name and category at the top unobscured.
    ui.label(canvas, status, 1050, 790, 26)
    ui.label(canvas, u'点击队友位置申请交换；剩余位置由人机补齐。', 1050, 747, 23)

    def choose(lane):
        print('[LOCAL_LANE_CLICK] ' + lane)
        active.lane_pending = ('choose', lane)

    def button(value, x, y, width, callback):
        node = ui.panel(canvas, x, y, width, 66, (35, 99, 143))
        ui.label(node, value, width / 2, 33, 28)
        def touched(sender, event):
            if event == ccui.WIDGET_TOUCHEVENTTYPE_ENDED:
                callback()
        node.addTouchEventListener(touched)
        # Keep Python listener wrappers alive independently of C++ child ownership.
        active.lane_controls.append((node, touched, callback))
        return node

    for i, (lane, name) in enumerate(LANES):
        occupant = next((p for p in others if p.get('lane') == lane and lane != 'auto'), None)
        value = (u'✓ ' if me.get('lane', 'auto') == lane else u'') + name
        if occupant:
            value += u' ↔'
        node = button(value, 500 + i * 167, 840, 158, lambda lane=lane: choose(lane))
        if me.get('lane', 'auto') == lane:
            node.setBackGroundColor(cc.Color3B(38, 117, 98))
        if occupant:
            try:
                icon = ccui.ImageView.create()
                icon.loadTexture('ui/v1/icons/minimap/80/%05d.png' % occupant['hero_id'], 0)
                icon.setScale(.45)
                icon.setPosition(cc.Vec2(20, 33))
                node.addChild(icon)
            except RuntimeError:
                # A missing cosmetic thumbnail must never hide position controls.
                print('[LOCAL_LANE_ICON_UNAVAILABLE] ' + str(occupant['hero_id']))
    pending = room.get('lane_swap')
    if pending:
        if pending['target'] == me['user_id']:
            ui.label(canvas, u'队友申请：你的%s ↔ 对方%s' % (NAMES[pending['target_lane']], NAMES[pending['sender_lane']]), 970, 695, 25)
            def respond(operation):
                active.lane_pending = ('respond', operation, pending['id'])
            button(u'同意换位', 790, 610, 200, lambda: respond('accept'))
            button(u'拒绝', 1010, 610, 160, lambda: respond('decline'))
        else:
            ui.label(canvas, u'已申请换位，等待队友确认', 1000, 695, 25)
    active.lane_fingerprint = fingerprint
