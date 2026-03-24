# estate/management/commands/recalculate_project_budgets.py
from django.core.management.base import BaseCommand
from estate.models import Project

class Command(BaseCommand):
    help = 'Recalculate all project budget metrics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--project-id',
            type=int,
            help='Recalculate only a specific project by ID',
        )
        parser.add_argument(
            '--project-code',
            type=str,
            help='Recalculate only a specific project by code',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )

    def handle(self, *args, **options):
        project_id = options.get('project_id')
        project_code = options.get('project_code')
        verbose = options.get('verbose')
        
        # Build queryset based on filters
        if project_id:
            projects = Project.objects.filter(id=project_id)
            if not projects.exists():
                self.stdout.write(
                    self.style.ERROR(f'Project with ID {project_id} not found')
                )
                return
        elif project_code:
            projects = Project.objects.filter(code=project_code)
            if not projects.exists():
                self.stdout.write(
                    self.style.ERROR(f'Project with code {project_code} not found')
                )
                return
        else:
            projects = Project.objects.all()
        
        total_projects = projects.count()
        self.stdout.write(f'Found {total_projects} projects to recalculate...')
        
        updated_count = 0
        error_count = 0
        
        for project in projects:
            try:
                # Store old values for comparison
                old_spent = project.spent_budget
                old_allocated = project.allocated_budget
                
                # This will trigger the financial summary recalculation
                financial = project.get_financial_summary()
                
                # Save the project (this will update spent_budget if changed)
                project.save()
                
                # Check if values changed
                if old_spent != project.spent_budget or old_allocated != project.allocated_budget:
                    updated_count += 1
                    
                    if verbose:
                        self.stdout.write(
                            f'\nProject: {project.code} - {project.name}'
                        )
                        self.stdout.write(
                            f'  Allocated: {old_allocated:,.2f} → {project.allocated_budget:,.2f} ETB'
                        )
                        self.stdout.write(
                            f'  Spent: {old_spent:,.2f} → {project.spent_budget:,.2f} ETB'
                        )
                        self.stdout.write(
                            f'  Utilization: {financial["budget_utilization"]:.1f}%'
                        )
                        self.stdout.write(
                            f'  Profit Margin: {financial["profit_margin"]:.1f}%'
                        )
                        self.stdout.write(
                            f'  Status: {project.get_budget_status()["status"]}'
                        )
                else:
                    if verbose:
                        self.stdout.write(
                            self.style.WARNING(
                                f'\n{project.code}: No changes (spent: {project.spent_budget:,.2f} ETB)'
                            )
                        )
                
            except Exception as e:
                error_count += 1
                self.stdout.write(
                    self.style.ERROR(
                        f'\nError processing {project.code}: {str(e)}'
                    )
                )
        
        # Summary
        self.stdout.write('\n' + '=' * 50)
        self.stdout.write(self.style.SUCCESS('RECALCULATION COMPLETE'))
        self.stdout.write(f'Total projects processed: {total_projects}')
        self.stdout.write(f'Projects updated: {updated_count}')
        if error_count > 0:
            self.stdout.write(self.style.ERROR(f'Errors encountered: {error_count}'))
        self.stdout.write('=' * 50)