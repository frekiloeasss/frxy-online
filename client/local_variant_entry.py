# coding: utf-8
"""Only authenticated server login is enabled; legacy variant code is archived."""
MODE = 'public'
PANEL = None
CONTROLS = []

def enable(env, standalone):
    import moba
    import local_player_profile as profile
    profile.enable()
    public_login = env['_open_local_login']
    def servers(manager):
        manager.pulling_server_list = False
        moba.callback(.1, public_login)
    env['ServerManager'].pull_server_list = servers
