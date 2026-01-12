# estate/management/commands/test_payment_trigger.py
from django.core.management.base import BaseCommand
from ...models import ProjectTask, PaymentTriggerTask, ProjectUnit
from datetime import date


class Command(BaseCommand):
    help = 'Test payment trigger creation'

    def handle(self, *args, **options):
        # Get a task and trigger it
        task = ProjectTask.objects.get(pk=16)  # Your task ID

        # Manually mark advance as paid for testing
        unit = ProjectUnit.objects.get(pk=7)
        unit.advance_paid = True
        unit.advance_payment_date = date(2024, 1, 1)
        unit.save()

        self.stdout.write(f"Testing payment trigger for task: {task.name}")
        self.stdout.write(f"Unit {unit.unit_number}: advance_paid={unit.advance_paid}")

        # Get all triggers for the project
        triggers = PaymentTriggerTask.objects.filter(project=task.project, is_active=True)

        for trigger in triggers:
            self.stdout.write(f"\nChecking trigger: {trigger.name}")
            self.stdout.write(f"  Associated task name: '{trigger.associated_task_name}'")
            self.stdout.write(f"  Task name: '{task.name}'")

            # Test the matching
            if trigger.associated_task_name and trigger.associated_task_name.lower() in task.name.lower():
                self.stdout.write(f"  ✓ MATCH FOUND: '{trigger.associated_task_name}' in '{task.name}'")
                result = trigger.check_and_trigger_payments(task)
                self.stdout.write(f"  Trigger result: {result}")
            else:
                self.stdout.write(f"  ✗ No match")

        # Check if any payment requests were created
        payment_requests = unit.payment_requests.all()
        self.stdout.write(f"\nPayment requests for unit {unit.unit_number}: {payment_requests.count()}")
        for pr in payment_requests:
            self.stdout.write(f"  - {pr.reference_number}: ${pr.amount} for {pr.payment_trigger.name}")