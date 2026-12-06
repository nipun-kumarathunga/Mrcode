"""Local development settings for Mr.CODE Portal."""

from .base import *  # noqa: F401, F403

DEBUG = get_env_bool("DJANGO_DEBUG", default=True)  # noqa: F405

CORS_ALLOWED_ORIGINS = get_env_list(  # noqa: F405
    "CORS_ALLOWED_ORIGINS",
    ["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173"],
)
CORS_ALLOW_CREDENTIALS = True
