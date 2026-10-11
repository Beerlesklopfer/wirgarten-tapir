from django.apps import AppConfig


class FarmingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tapir.farming"

    def ready(self):
        from tapir.core.app_switcher import register_app
        from tapir.farming.app_entry import FARMING_APP

        register_app(FARMING_APP)
