from django.apps import AppConfig


class SdoConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sdo'

    def ready(self) -> None:
        import sdo.signals
