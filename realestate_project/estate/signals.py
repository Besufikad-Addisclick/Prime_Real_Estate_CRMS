from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.contrib.auth.models import Group
from .models import CustomUser, Project


@receiver(post_save, sender=CustomUser)
def assign_default_group(sender, instance, created, **kwargs):
    """
    Assign default group to new users
    """
    if created:
        # Assign to 'User' group by default
        try:
            user_group = Group.objects.get(name='User')
            instance.groups.add(user_group)
        except Group.DoesNotExist:
            # Create default groups if they don't exist
            default_groups = ['Admin', 'Manager', 'Supervisor', 'Sales', 'User']
            for group_name in default_groups:
                Group.objects.get_or_create(name=group_name)

            # Assign to User group
            user_group = Group.objects.get(name='User')
            instance.groups.add(user_group)


@receiver(pre_save, sender=Project)
def generate_project_code(sender, instance, **kwargs):
    """
    Generate project code before saving
    """
    if not instance.code:
        last_project = Project.objects.order_by('-id').first()
        if last_project and last_project.code:
            try:
                last_num = int(last_project.code.split('_')[1])
                instance.code = f"PRO_{str(last_num + 1).zfill(3)}"
            except (IndexError, ValueError):
                instance.code = "PRO_001"
        else:
            instance.code = "PRO_001"