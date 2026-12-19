"""Called from a host project; create a disposable schema from current models."""
import os
import sys

sys.path.insert(0, os.getcwd())
sys.argv = ["manage.py", "test", "tests", "map_app.integration_media_bridge", "--noinput"]
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["TEST_USE_SQLITE"] = "True"
from django.conf import settings
from django.core.management import execute_from_command_line

db = settings.DATABASES["default"]
if db["ENGINE"] != "django.db.backends.sqlite3":
    raise RuntimeError("Requires isolated SQLite")
db["TEST"] = {"NAME": ":memory:", "MIGRATE": False}
execute_from_command_line(sys.argv)
