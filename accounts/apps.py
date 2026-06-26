from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    verbose_name = '   مدیریت کاربران '

    def ready(self) -> None:
        import accounts.signals
        import accounts.mh_vehicle_admin  # noqa: F401