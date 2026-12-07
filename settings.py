"""App settings, read from environment variables.

Required for the app to show or store anything:
    SUPABASE_URL   e.g. https://your-project-ref.supabase.co
    SUPABASE_KEY   a server-side key (service_role or secret key)

Optional:
    BUCKET_NAME    storage bucket name (default: photos)
    TABLE_NAME     database table name (default: photos)

A local, git-ignored ``config.py`` (see config.example.py) still works for
running on your own machine; environment variables win over it.
"""

import os

try:
    import config as _local_config  # git-ignored, local runs only
except ImportError:
    _local_config = None


def _setting(name: str, default: str = "") -> str:
    value = os.getenv(name) or getattr(_local_config, name, None) or default
    return str(value).strip()


SUPABASE_URL = _setting("SUPABASE_URL").rstrip("/")
SUPABASE_KEY = _setting("SUPABASE_KEY")
BUCKET_NAME = _setting("BUCKET_NAME", "photos")
TABLE_NAME = _setting("TABLE_NAME", "photos")
