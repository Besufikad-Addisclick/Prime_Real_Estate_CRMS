from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from estate.models import Project, CustomUser


class Command(BaseCommand):
    help = 'Assign project staff dashboard permission to users'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Username to assign permission to'
        )
        parser.add_argument(
            '--all-staff',
            action='store_true',
            help='Assign permission to all non-superuser staff users'
        )

    def handle(self, *args, **options):
        # Get the permission
        project_ct = ContentType.objects.get_for_model(Project)
        permission, created = Permission.objects.get_or_create(
            codename='can_view_project_staff_dashboard',
            name='Can view project staff dashboard',
            content_type=project_ct
        )
        
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created permission: {permission.name}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Permission already exists: {permission.name}'))

        if options['username']:
            # Assign to specific user
            try:
                user = CustomUser.objects.get(username=options['username'])
                user.user_permissions.add(permission)
                self.stdout.write(self.style.SUCCESS(f'Assigned permission to user: {user.username}'))
            except CustomUser.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User {options["username"]} does not exist'))
        
        elif options['all_staff']:
            # Assign to all staff users (non-superuser)
            staff_users = CustomUser.objects.filter(is_staff=True, is_superuser=False)
            count = 0
            for user in staff_users:
                user.user_permissions.add(permission)
                count += 1
            self.stdout.write(self.style.SUCCESS(f'Assigned permission to {count} staff users'))
        
        else:
            self.stdout.write(self.style.WARNING('Please specify either --username or --all-staff'))
