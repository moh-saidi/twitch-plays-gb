"""Load config from .env file or environment variables.

Priority:  .env  →  actual environment variables  →  defaults
"""

import os

ENV_MAP = {
    'TWITCH_USER': 'user',
    'TWITCH_OAUTH': 'pass',
    'TWITCH_CHANNEL': 'channel',
    'COMMAND_INTERVAL': 'interval',
}

DEFAULTS = {
    'user': 'your_channel',
    'pass': 'oauth:replace_me',
    'channel': '#your_channel',
    'interval': 5.0,
}


def load_config():
    cfg = dict(DEFAULTS)

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '=' not in line:
                    continue
                key, val = line.split('=', 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key in ENV_MAP:
                    cfg[ENV_MAP[key]] = val

    for env_key, cfg_key in ENV_MAP.items():
        val = os.environ.get(env_key)
        if val is not None:
            cfg[cfg_key] = val

    if isinstance(cfg['interval'], str):
        cfg['interval'] = float(cfg['interval'])

    return cfg
