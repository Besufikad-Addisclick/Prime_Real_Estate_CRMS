# project_staff_dashboard.py - Project Staff Dashboard View
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView
from django.utils import timezone
from django.db.models import Count, Sum, Q
from django.db.models import Decimal
from datetime import timedelta
from .models import Project, ProjectTask, ProjectUnit, ManualPaymentRequest, PaymentSchedule


class ProjectStaffDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Dashboard for project staff - focused on projects, tasks, and units"""
    template_name = 'estate/project_staff/dashboard.html'
    permission_required = 'estate.can_view_project_staff_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        # 1. PROJECT STATISTICS
        context['total_projects'] = Project.objects.filter(is_active=True).count()
        context['active_projects'] = Project.objects.filter(status='active', is_active=True).count()
        context['completed_projects'] = Project.objects.filter(status='completed', is_active=True).count()

        # 2. UNIT STATISTICS
        context['total_units'] = ProjectUnit.objects.count()
        context['sold_units'] = ProjectUnit.objects.filter(status='sold').count()
        context['available_units'] = ProjectUnit.objects.filter(status='available').count()
        context['reserved_units'] = ProjectUnit.objects.filter(status='reserved').count()
        context['under_construction_units'] = ProjectUnit.objects.filter(status='under_construction').count()

        # Unit status for chart
        unit_status_distribution = ProjectUnit.objects.values('status').annotate(
            count=Count('id')
        ).order_by('-count')

        # Prepare unit status data for chart
        unit_status_labels = []
        unit_status_data = []

        for status in unit_status_distribution:
            unit_status_labels.append(status['status'].title())
            unit_status_data.append(status['count'])

        context['unit_status_labels'] = unit_status_labels
        context['unit_status_data'] = unit_status_data

        # 3. TASK STATISTICS
        context['active_tasks'] = ProjectTask.objects.filter(status='in_progress').count()
        context['completed_tasks'] = ProjectTask.objects.filter(status='completed').count()
        context['in_progress_tasks'] = ProjectTask.objects.filter(status='in_progress').count()
        context['overdue_tasks'] = ProjectTask.objects.filter(
            expected_completion_date__lt=today,
            status__in=['not_started', 'in_progress']
        ).count()

        # Task status distribution for chart
        task_status_distribution = ProjectTask.objects.values('status').annotate(
            count=Count('id')
        ).order_by('-count')

        task_status_labels = []
        task_status_data = []

        status_display = {
            'not_started': 'Not Started',
            'in_progress': 'In Progress',
            'completed': 'Completed',
            'on_hold': 'On Hold',
            'cancelled': 'Cancelled'
        }

        for status in task_status_distribution:
            if status['status'] in status_display:
                task_status_labels.append(status_display[status['status']])
                task_status_data.append(status['count'])

        context['task_status_labels'] = task_status_labels
        context['task_status_data'] = task_status_data

        # 4. RECENT PROJECTS
        context['recent_projects'] = Project.objects.filter(is_active=True).select_related(
            'country', 'city'
        ).annotate(
            units_sold_count=Count('units', filter=Q(units__status='sold')),
            total_units_count=Count('units')
        ).order_by('-created_at')[:5]

        # 5. MY ASSIGNED TASKS (for logged-in staff)
        user_tasks = ProjectTask.objects.filter(
            assigned_to=self.request.user
        ).select_related('project').order_by('-created_at')[:10]
        
        context['my_tasks'] = user_tasks
        context['my_tasks_count'] = user_tasks.count()
        context['my_completed_tasks'] = user_tasks.filter(status='completed').count()
        context['my_pending_tasks'] = user_tasks.filter(status__in=['not_started', 'in_progress']).count()

        # 6. UNITS RECENTLY UPDATED
        context['recent_units'] = ProjectUnit.objects.select_related(
            'project', 'client'
        ).order_by('-updated_at')[:10]

        # 7. PROJECT PROGRESS SUMMARY
        projects_with_progress = []
        for project in context['recent_projects']:
            total_units = project.units.count()
            sold_units = project.units.filter(status='sold').count()
            completed_tasks = project.tasks.filter(status='completed').count()
            total_tasks = project.tasks.count()
            
            progress_percentage = 0
            if total_units > 0:
                progress_percentage = (sold_units / total_units) * 100
            
            projects_with_progress.append({
                'project': project,
                'units_progress': progress_percentage,
                'task_progress': (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0,
                'sold_units': sold_units,
                'total_units': total_units,
                'completed_tasks': completed_tasks,
                'total_tasks': total_tasks
            })
        
        context['projects_with_progress'] = projects_with_progress

        # 8. UPCOMING DEADLINES
        upcoming_deadlines = ProjectTask.objects.filter(
            expected_completion_date__range=[today, today + timedelta(days=7)],
            status__in=['not_started', 'in_progress']
        ).select_related('project', 'assigned_to').order_by('expected_completion_date')[:10]
        
        for task in upcoming_deadlines:
            task.days_remaining = (task.expected_completion_date - today).days
            if task.days_remaining == 0:
                task.urgency = 'due_today'
            elif task.days_remaining <= 2:
                task.urgency = 'urgent'
            elif task.days_remaining <= 5:
                task.urgency = 'soon'
            else:
                task.urgency = 'normal'
        
        context['upcoming_deadlines'] = upcoming_deadlines
        context['upcoming_deadlines_count'] = upcoming_deadlines.count()

        return context
