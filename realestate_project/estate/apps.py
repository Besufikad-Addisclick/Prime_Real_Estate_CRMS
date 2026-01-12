# estate/apps.py
from django.apps import AppConfig


class EstateConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'estate'

    def ready(self):
        # Import signals
        import estate.signals

        # Import permissions module but don't create permissions here
        # Permissions should be created via migrations or post_migrate signal
        import estate.permissions

        # Instead of creating permissions directly, you should:
        # 1. Create a migration that adds these permissions
        # 2. Or use the post_migrate signal in your permissions.py file