"""manage.py for the screenshot instance: test data only, Keycloak mocked."""

import os
import sys
from unittest.mock import MagicMock

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
sys.path.insert(0, REPO)
os.chdir(REPO)
os.environ.update(
    DJANGO_SETTINGS_MODULE="tapir.settings",
    DATABASE_CONNECTION="postgresql://tapir:tapir@127.0.0.1:5433/tapir_shots",
    CELERY_BROKER_URL="redis://127.0.0.1:6379/10",
    CELERY_RESULT_BACKEND="redis://127.0.0.1:6379/10",
    SECRET_KEY="screenshots-only",
    DEBUG="False",
    ALLOWED_HOSTS="127.0.0.1,localhost",
    DJANGO_VITE_DEBUG="False",
    EMAIL_ENV="dev",
    SITE_URL="http://127.0.0.1:8100",
)

import django  # noqa: E402

django.setup()

from tapir.accounts.models import TapirUser  # noqa: E402
from tapir.accounts.services.keycloak_user_manager import (  # noqa: E402
    KeycloakUserManager,
)

keycloak_ids = {}
client = MagicMock()
client.get_user_id.side_effect = lambda email: keycloak_ids.get(email)
client.create_user.side_effect = lambda data: keycloak_ids.setdefault(
    data["email"], "kc-" + data["email"]
)
KeycloakUserManager.get_keycloak_client = classmethod(lambda cls, *a, **k: client)
TapirUser.has_perm = lambda self, perm, obj=None: self.is_superuser

from django.core.management import execute_from_command_line  # noqa: E402

execute_from_command_line(["manage.py"] + sys.argv[1:])
