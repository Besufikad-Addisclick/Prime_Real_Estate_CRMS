# estate/management/commands/link_triggers_to_tasks.py
from django.core.management.base import BaseCommand
from estate.models import PaymentTriggerTask, ProjectTask


class Command(BaseCommand):
    help = 'Link existing payment triggers to tasks'

    def handle(self, *args, **options):
        triggers = PaymentTriggerTask.objects.all()

        self.stdout.write(f"Processing {triggers.count()} payment triggers")

        for trigger in triggers:
            self.stdout.write(f"\nProcessing trigger: {trigger.name}")

            # Try to find matching task by name
            if trigger.associated_task_name:
                matching_tasks = ProjectTask.objects.filter(
                    project=trigger.project,
                    name__icontains=trigger.associated_task_name
                )

                if matching_tasks.exists():
                    task = matching_tasks.first()
                    trigger.linked_task = task
                    trigger.save()
                    self.stdout.write(f"  ✓ Linked to task: {task.name} (ID: {task.id})")
                else:
                    self.stdout.write(f"  ✗ No matching task found for '{trigger.associated_task_name}'")
            else:
                self.stdout.write(f"  ℹ No associated_task_name set")

        self.stdout.write("\nDone!")