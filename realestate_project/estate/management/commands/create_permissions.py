from django.core.management.base import BaseCommand
from estate.models import Project, SalesLead, CommissionRecord
from estate.permissions import create_custom_permissions
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import transaction

class Command(BaseCommand):
    help = 'Create custom permissions for the estate app'

    def handle(self, *args, **options):
        self.stdout.write('Creating custom permissions...')
        
        try:
            with transaction.atomic():
                # Call the permission creation function
                create_custom_permissions()
                
                # Verify permissions were created
                created_permissions = []
                
                # Check dashboard permissions
                dashboard_perms = [
                    'can_view_project_staff_dashboard',
                    'can_view_sales_dashboard', 
                    'can_view_finance_dashboard',
                    'can_view_main_dashboard'
                ]
                
                for perm_name in dashboard_perms:
                    try:
                        perm = Permission.objects.get(codename=perm_name)
                        created_permissions.append(f"✓ {perm.name}")
                    except Permission.DoesNotExist:
                        created_permissions.append(f"✗ {perm_name} - NOT FOUND")
                
                # Check lead management permissions
                lead_perms = [
                    'can_manage_sales_leads',
                    'can_assign_sales_leads',
                    'can_view_all_leads',
                    'can_convert_lead',
                    'can_export_leads'
                ]
                
                for perm_name in lead_perms:
                    try:
                        perm = Permission.objects.get(codename=perm_name)
                        created_permissions.append(f"✓ {perm.name}")
                    except Permission.DoesNotExist:
                        created_permissions.append(f"✗ {perm_name} - NOT FOUND")
                
                # Display results
                self.stdout.write(self.style.SUCCESS('\nPermission Creation Results:'))
                for perm_status in created_permissions:
                    if perm_status.startswith('✓'):
                        self.stdout.write(self.style.SUCCESS(f'  {perm_status}'))
                    else:
                        self.stdout.write(self.style.ERROR(f'  {perm_status}'))
                
                # Show total count
                total_perms = Permission.objects.filter(content_type__app_label='estate').count()
                self.stdout.write(self.style.SUCCESS(f'\nTotal estate app permissions: {total_perms}'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error creating permissions: {str(e)}'))
            raise
