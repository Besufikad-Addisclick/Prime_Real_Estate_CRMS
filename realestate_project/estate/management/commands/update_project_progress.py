# Create a file: estate/management/commands/update_project_progress.py
from django.core.management.base import BaseCommand
from ...models import Project


class Command(BaseCommand):
    help = 'Recalculate project progress from tasks'

    def handle(self, *args, **options):
        projects = Project.objects.all()

        for project in projects:
            old_progress = project.overall_progress
            new_progress = project.update_progress_from_tasks()

            if old_progress != new_progress:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Updated {project.name}: {old_progress:.1f}% → {new_progress:.1f}%'
                    )
                )

        self.stdout.write(self.style.SUCCESS('All project progress updated successfully!'))