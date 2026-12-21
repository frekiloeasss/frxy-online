"""Explicit network settings shared by account and game services."""
import ipaddress
import json
from pathlib import Path


def load_network():
    path = Path(__file__).with_name('network.json')
    config = json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
    bind = config.get('bind', '127.0.0.1')
    ipaddress.IPv4Address(bind)
    advertised = config.get('advertised_host', '127.0.0.1')
    allowed = set(config.get('allowed_hosts', [])) | {'127.0.0.1', 'localhost', advertised}
    if any(not isinstance(host, str) or not host or any(c in host for c in '/:@') for host in allowed):
        raise ValueError('Network hosts must be plain IPv4 addresses or DNS names')
    return dict(bind=bind, advertised_host=advertised, allowed_hosts=allowed)
