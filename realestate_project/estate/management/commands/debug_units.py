# estate/management/commands/debug_units.py
from django.core.management.base import BaseCommand
from ...models import ProjectUnit


class Command(BaseCommand):
    help = 'Debug unit price calculations'

    def handle(self, *args, **options):
        units = ProjectUnit.objects.all()

        self.stdout.write(f"Found {units.count()} units")

        for unit in units:
            self.stdout.write(f"\nUnit: {unit.unit_number} (ID: {unit.id})")
            self.stdout.write(f"  Project: {unit.project.name}")
            self.stdout.write(f"  Area: {unit.unit_area_sqft} sqft")
            self.stdout.write(f"  Price per sqft: ${unit.price_per_spft}")
            self.stdout.write(f"  Base price: ${unit.base_price}")
            self.stdout.write(f"  Payment plan: {unit.payment_plan}")
            self.stdout.write(f"  Advance payment: ${unit.advance_payment}")
            self.stdout.write(f"  Remaining payment: ${unit.remaining_payment}")
            self.stdout.write(f"  Advance paid: {unit.advance_paid}")
            self.stdout.write(f"  Status: {unit.status}")

            # Check if base price should be recalculated
            if unit.unit_area_sqft and unit.price_per_spft:
                calculated = unit.unit_area_sqft * unit.price_per_spft
                if calculated != unit.base_price:
                    self.stdout.write(
                        f"  WARNING: Base price mismatch! Calculated: ${calculated}, Stored: ${unit.base_price}")