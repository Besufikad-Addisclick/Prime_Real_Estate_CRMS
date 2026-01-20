# Create estate/management/commands/check_kpi_compliance.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from estate.models import SalesKPI, QuarterlySalesAgreement
from datetime import timedelta


class Command(BaseCommand):
    help = 'Check KPI compliance and send warnings for quarterly requirements'

    def handle(self, *args, **options):
        today = timezone.now().date()
        self.stdout.write(f"Checking KPI compliance for {today}")

        # Get active quarterly KPIs
        active_kpis = SalesKPI.objects.filter(
            period='quarterly',
            is_active=True,
            end_date__gte=today
        ).select_related('employee')

        warnings_sent = 0
        violations_found = 0

        for kpi in active_kpis:
            # Calculate days remaining
            days_remaining = kpi.days_remaining

            # Check if warning needs to be updated
            old_warning_level = kpi.warning_level
            kpi.save()  # This will update warning level

            if kpi.warning_level != old_warning_level and kpi.warning_level != 'none':
                # Send notification
                kpi.send_warning_notification()
                warnings_sent += 1

                self.stdout.write(
                    f"Warning sent to {kpi.employee.get_full_name()}: "
                    f"{kpi.warning_level} - {kpi.warning_reason}"
                )

            # Check for completed KPIs that failed
            if today > kpi.end_date and not kpi.is_mandatory_met:
                violations_found += 1

                # Update agreement
                agreement = QuarterlySalesAgreement.objects.filter(
                    employee=kpi.employee,
                    start_date__lte=kpi.start_date,
                    end_date__gte=kpi.end_date
                ).first()

                if agreement:
                    agreement.units_sold = kpi.actual_units_sold
                    agreement.actual_sales_value = kpi.actual_sales_value
                    agreement.save()

                    self.stdout.write(
                        self.style.ERROR(
                            f"VIOLATION: {kpi.employee.get_full_name()} failed to meet "
                            f"quarterly requirement. Sold: {kpi.actual_units_sold}/2 units"
                        )
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Compliance check completed. "
                f"Warnings sent: {warnings_sent}, "
                f"Violations found: {violations_found}"
            )
        )