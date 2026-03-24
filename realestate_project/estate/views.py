# estate/views.py - Simplified version without API
import csv
import io
import re
from decimal import Decimal, InvalidOperation
from multiprocessing.sharedctypes import Value

from django.conf import settings
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.core.files.uploadedfile import UploadedFile
from django.forms import DecimalField
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth import get_user_model
from django.db import models
from django.db.models import Sum, Case, When, Value, IntegerField
from django.shortcuts import render, redirect, get_object_or_404
from django.http import Http404
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View, FormView, TemplateView
from django.http import JsonResponse
from django.db.models import Q, Count, Sum, F, Avg
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_http_methods, require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
import json
import csv
from io import StringIO
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.db import transaction
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.conf import settings
from django.db.models.functions import TruncMonth, TruncWeek, Concat
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from datetime import datetime, timedelta, date
import csv
import xlwt
import json
from decimal import Decimal

from io import BytesIO
from decimal import Decimal
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from .models import (
    CustomUser, Project, ProjectTask, TaskList, TaskTemplate,
    ProjectDocument, ProjectPhoto, Country, City, Area, ProjectUnit, UnitStatusUpdate, UnitMedia, UnitAmenity, Position,
    PaymentPlan, UnitType, UnitImportTemplate, PaymentTriggerTask, PaymentRequest, UnitPayment, ManualPaymentRequest,
    PaymentScheduleGenerator, PaymentPlan2, PaymentSchedule, ClientInterestRequest, SubContractorPayment,
    TeamProjectAssignment, SalesTeam, TeamPerformanceLog, SalesLead, LeadDocument, LeadActivityLog, LeadFollowUp,
    TaskExpense, Notification, CommissionType, CommissionRecord
)
from .forms import (
    CustomUserCreationForm, CustomUserChangeForm, ProjectDocumentForm, ProjectFilterForm, ProjectPhotoForm, ProjectForm,
    UnitMediaForm, UnitPaymentForm, UnitImportForm, ProjectUnitForm, PaymentTriggerTaskForm, ProjectTaskForm,
    UnitTypeForm, PaymentPlanForm, TaskTemplateForm, TaskListForm, TaskListFilterForm, ManualPaymentFilterForm,
    ManualPaymentRequestForm, ManualPaymentCollectionForm, ClientFilterForm, BulkPaymentScheduleForm,
    PaymentScheduleForm, ClientRegistrationForm, ClientUpdateForm, GeneratePaymentScheduleForm, PaymentScheduleEditForm,
    InterestActionForm, UnitMediaSimpleForm, SubContractorPaymentFilterForm, SubContractorPaymentForm, SalesTeamForm,
    SalesTeamFilterForm, TeamProjectAssignmentForm, TeamAssignmentFilterForm, LeadDocumentForm, SalesLeadFilterForm,
    SalesLeadForm, LeadConvertForm, LeadFollowUpForm, LeadBulkAssignForm, TaskExpenseForm, UserProfileUpdateForm,
    AddNewClientForm, UpdateClientForm, UnitAmenityForm, SalesAgentRegistrationForm
)

from django.contrib.auth.views import LoginView as BaseLoginView
from django.contrib import messages


class CustomLoginView(BaseLoginView):
    template_name = 'estate/auth/login.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Welcome back, {self.request.user.first_name}!')
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'Invalid login credentials. Please try again.')
        return super().form_invalid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['next'] = self.request.GET.get('next', '')
        return context

    def get_success_url(self):
        """
        Override to redirect based on user group and role
        """
        # First check if there's a 'next' parameter in the URL
        next_url = self.request.POST.get('next') or self.request.GET.get('next')
        if next_url:
            return next_url

        user = self.request.user
        
        # Debug: Print user info
        # print(f"User: {user.username}")
        # print(f"User groups: {[group.name for group in user.groups.all()]}")
        
        # Check if user is a client first
        if hasattr(user, 'is_client') and user.is_client:
            # Redirect clients to client dashboard
            return reverse('client_dashboard')

        # Check user groups and redirect to appropriate dashboard
        # Based on your side nav, these are the main dashboard types
        if user.groups.filter(name='Admin').exists():
            return reverse('dashboard')  # Main dashboard
        elif user.groups.filter(name='Manager').exists():
            return reverse('dashboard')  # Sales dashboard for managers
        elif user.groups.filter(name='Supervisor').exists():
            return reverse('dashboard')  # Sales dashboard for supervisors
        elif user.groups.filter(name='Projects').exists():
            return reverse('project_staff_dashboard')
        elif user.groups.filter(name='Finance').exists():
            return reverse('finance_dashboard')
        elif user.groups.filter(name='Sales').exists():
            return reverse('sales_dashboard')  # Fixed: was 'FinanceDashboardView'
        elif user.is_superuser:
            return reverse('dashboard')
        else:
            # Regular users - check if they have any dashboard permissions
            if user.has_perm('estate.can_view_main_dashboard'):
                return reverse('dashboard')
            elif user.has_perm('estate.can_view_sales_dashboard'):
                return reverse('sales_dashboard')
            elif user.has_perm('estate.can_view_finance_dashboard'):
                return reverse('finance_dashboard')
            elif user.has_perm('estate.can_view_project_staff_dashboard'):
                return reverse('project_staff_dashboard')
            else:
                return reverse('dashboard')


@login_required
@permission_required('estate.can_view_main_dashboard')
def dashboard(request):
    """Main dashboard with permission-based access control"""
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)

    # 1. PROJECT STATISTICS
    total_projects = Project.objects.filter(is_active=True).count()
    active_projects = Project.objects.filter(status='active', is_active=True).count()
    completed_projects = Project.objects.filter(status='completed', is_active=True).count()

    # 2. UNIT STATISTICS
    total_units = ProjectUnit.objects.count()
    sold_units = ProjectUnit.objects.filter(status='sold').count()
    available_units = ProjectUnit.objects.filter(status='available').count()
    reserved_units = ProjectUnit.objects.filter(status='reserved').count()
    under_construction_units = ProjectUnit.objects.filter(status='under_construction').count()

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

    # 3. PAYMENT STATISTICS - Based on ManualPaymentRequest
    total_collected = ManualPaymentRequest.objects.filter(
        status='paid'
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')

    collected_today = ManualPaymentRequest.objects.filter(
        collected_date=today,
        status='paid'
    ).aggregate(
        total=Sum('collected_amount')
    )['total'] or Decimal('0')

    total_outstanding = ManualPaymentRequest.objects.filter(
        status__in=['pending', 'sent', 'partially_paid']
    ).aggregate(
        total=Sum('outstanding_amount')
    )['total'] or Decimal('0')

    overdue_payments_count = ManualPaymentRequest.objects.filter(
        status__in=['pending', 'sent', 'partially_paid'],
        original_due_date__lt=today
    ).count()

    overdue_payments_list = ManualPaymentRequest.objects.filter(
        status__in=['pending', 'sent', 'partially_paid'],
        original_due_date__lt=today
    ).select_related('client', 'unit', 'project').order_by('original_due_date')[:5]

    for payment in overdue_payments_list:
        payment.days_overdue = (today - payment.original_due_date).days

    # Payment status counts for chart
    payment_status_data = []
    payment_status_labels = []

    status_counts = ManualPaymentRequest.objects.values('status').annotate(
        count=Count('id'),
        amount=Sum('amount')
    ).order_by('status')

    status_display = {
        'draft': 'Draft',
        'pending': 'Pending',
        'sent': 'Sent',
        'partially_paid': 'Partial',
        'paid': 'Paid',
        'overdue': 'Overdue',
        'cancelled': 'Cancelled'
    }

    for status in status_counts:
        if status['status'] in status_display:
            payment_status_labels.append(status_display[status['status']])
            payment_status_data.append(status['count'])

    paid_payments_count = ManualPaymentRequest.objects.filter(status='paid').count()
    pending_payments_count = ManualPaymentRequest.objects.filter(status='pending').count()
    sent_payments_count = ManualPaymentRequest.objects.filter(status='sent').count()

    # 4. SCHEDULE PAYMENTS
    total_schedule_amount = PaymentSchedule.objects.filter(
        status__in=['pending', 'upcoming', 'due']
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0')

    upcoming_date = today + timedelta(days=30)
    upcoming_schedules = PaymentSchedule.objects.filter(
        due_date__range=[today, upcoming_date],
        status__in=['pending', 'upcoming']
    ).select_related('client', 'unit').order_by('due_date')[:5]

    upcoming_schedules_count = PaymentSchedule.objects.filter(
        due_date__range=[today, upcoming_date],
        status__in=['pending', 'upcoming']
    ).count()

    total_schedule_count = PaymentSchedule.objects.count()

    for schedule in upcoming_schedules:
        # Calculate days_remaining without assigning it to the object
        days_remaining_calc = (schedule.due_date - today).days

        if schedule.status == 'paid':
            schedule.status_class = 'paid'
        elif schedule.status == 'overdue':
            schedule.status_class = 'overdue'
        elif schedule.due_date <= today:
            schedule.status_class = 'due'
        elif days_remaining_calc <= 7:  # Use the calculated value
            schedule.status_class = 'due'
        else:
            schedule.status_class = 'upcoming'

        schedule._days_remaining = days_remaining_calc

    # 5. TASK STATISTICS - Added for Task Completion Chart
    active_tasks = ProjectTask.objects.filter(status='in_progress').count()
    completed_tasks = ProjectTask.objects.filter(status='completed').count()
    in_progress_tasks = ProjectTask.objects.filter(status='in_progress').count()
    overdue_tasks = ProjectTask.objects.filter(
        expected_completion_date__lt=today,
        status__in=['not_started', 'in_progress']
    ).count()

    # 6. LEAD STATISTICS
    total_leads = SalesLead.objects.count()
    new_leads_today = SalesLead.objects.filter(
        created_date__date=today
    ).count()

    converted_leads = SalesLead.objects.filter(status='won').count()
    lead_conversion_rate = round((converted_leads / total_leads * 100) if total_leads > 0 else 0, 1)

    # 7. SALES VALUE and Sales Performance Chart Data (using m² calculations)
    total_sales_value = ProjectUnit.objects.filter(status='sold').aggregate(
        total=Sum(F('unit_area_sqft') * F('price_per_spft'))
    )['total'] or Decimal('0')

    monthly_sales = ProjectUnit.objects.filter(
        status='sold',
        sale_date__gte=month_ago
    ).aggregate(
        total=Sum(F('unit_area_sqft') * F('price_per_spft'))
    )['total'] or Decimal('0')

    # Sales Performance Chart Data - RESTORED
    sales_data = []
    sales_periods = []

    # Get sales for last 7 days for line chart
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        sales_periods.append(date.strftime('%a'))

        daily_sales = ProjectUnit.objects.filter(
            status='sold',
            sale_date=date
        ).aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or Decimal('0')
        sales_data.append(float(daily_sales))

    # Units sold statistics for chart sub-labels
    units_sold_today = ProjectUnit.objects.filter(
        status='sold',
        sale_date=today
    ).count()

    units_sold_week = ProjectUnit.objects.filter(
        status='sold',
        sale_date__gte=week_ago
    ).count()

    units_sold_month = ProjectUnit.objects.filter(
        status='sold',
        sale_date__gte=month_ago
    ).count()

    # 8. RECENT PROJECTS - Fixed with annotations
    recent_projects = Project.objects.filter(is_active=True).select_related(
        'country', 'city'
    ).annotate(
        units_sold_count=Count('units', filter=Q(units__status='sold')),
        total_units_count=Count('units')
    ).order_by('-created_at')[:5]

    # 9. ALERTS SYSTEM
    alerts = []
    total_alerts = 0

    if overdue_payments_count > 0:
        alerts.append({
            'title': f'{overdue_payments_count} Overdue Payment(s)',
            'message': 'Immediate attention required for collection',
            'icon': 'exclamation-triangle',
            'color': 'danger',
            'time': 'Today'
        })
        total_alerts += 1

    upcoming_alert_count = PaymentSchedule.objects.filter(
        due_date__range=[today, today + timedelta(days=7)],
        status__in=['pending', 'upcoming']
    ).count()

    if upcoming_alert_count > 0:
        alerts.append({
            'title': f'{upcoming_alert_count} Upcoming Payment(s)',
            'message': 'Payment schedules due within 7 days',
            'icon': 'calendar-day',
            'color': 'warning',
            'time': 'This Week'
        })
        total_alerts += 1

    if overdue_tasks > 0:
        alerts.append({
            'title': f'{overdue_tasks} Overdue Task(s)',
            'message': 'Tasks require immediate completion',
            'icon': 'tasks',
            'color': 'danger',
            'time': 'Today'
        })
        total_alerts += 1

    if new_leads_today > 0:
        alerts.append({
            'title': f'{new_leads_today} New Lead(s) Today',
            'message': 'Follow up for conversion',
            'icon': 'user-plus',
            'color': 'info',
            'time': 'Today'
        })
        total_alerts += 1

    if units_sold_today > 0:
        alerts.append({
            'title': f'{units_sold_today} Unit(s) Sold Today',
            'message': 'Great sales performance!',
            'icon': 'check-circle',
            'color': 'success',
            'time': 'Today'
        })
        total_alerts += 1

    if collected_today > 0:
        alerts.append({
            'title': f'ETB {collected_today:,.2f} Collected Today',
            'message': 'Payment collections received',
            'icon': 'money-bill-wave',
            'color': 'success',
            'time': 'Today'
        })
        total_alerts += 1

    context = {
        # Project stats
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,

        # Unit stats
        'total_units': total_units,
        'sold_units': sold_units,
        'available_units': available_units,
        'reserved_units': reserved_units,
        'under_construction_units': under_construction_units,
        'unit_status_labels': json.dumps(unit_status_labels),
        'unit_status_data': json.dumps(unit_status_data),

        # Payment stats
        'total_collected': total_collected,
        'collected_today': collected_today,
        'total_outstanding': total_outstanding,
        'overdue_payments_count': overdue_payments_count,
        'overdue_payments_list': overdue_payments_list,
        'payment_status_labels': json.dumps(payment_status_labels),
        'payment_status_data': json.dumps(payment_status_data),
        'paid_payments_count': paid_payments_count,
        'pending_payments_count': pending_payments_count,
        'sent_payments_count': sent_payments_count,

        # Schedule stats
        'total_schedule_amount': total_schedule_amount,
        'upcoming_schedules': upcoming_schedules,
        'upcoming_schedules_count': upcoming_schedules_count,
        'total_schedule_count': total_schedule_count,

        # Task stats - For Task Completion Chart
        'active_tasks': active_tasks,
        'completed_tasks': completed_tasks,
        'in_progress_tasks': in_progress_tasks,
        'overdue_tasks': overdue_tasks,

        # Lead stats
        'total_leads': total_leads,
        'new_leads_today': new_leads_today,
        'lead_conversion_rate': lead_conversion_rate,

        # Sales stats
        'total_sales_value': total_sales_value,
        'monthly_sales': monthly_sales,

        # Sales Performance Chart Data - RESTORED
        'sales_periods': json.dumps(sales_periods),
        'sales_data': json.dumps(sales_data),
        'units_sold_today': units_sold_today,
        'units_sold_week': units_sold_week,
        'units_sold_month': units_sold_month,

        # Recent data
        'recent_projects': recent_projects,

        # Alerts
        'alerts': alerts,
        'total_alerts': total_alerts,
    }

    return render(request, 'estate/dashboard.html', context)


# estate/views.py - Update UserListView.get_queryset() method

class UserListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = CustomUser
    template_name = 'estate/users/user_list.html'
    context_object_name = 'users'
    permission_required = 'auth.view_user'
    paginate_by = 20

    def get_queryset(self):
        queryset = CustomUser.objects.filter(is_active=True).select_related('position')
        search = self.request.GET.get('search')
        position_name = self.request.GET.get('position')
        department = self.request.GET.get('department')
        is_active_employee = self.request.GET.get('is_active_employee')

        # New date filters
        start_date_from = self.request.GET.get('start_date_from')
        start_date_to = self.request.GET.get('start_date_to')

        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(contact__icontains=search) |
                Q(username__icontains=search)
            )

        if position_name:
            queryset = queryset.filter(position__name__icontains=position_name)

        if department and department != 'all':
            queryset = queryset.filter(position__department__icontains=department)

        if is_active_employee:
            if is_active_employee == 'active':
                queryset = queryset.filter(is_active_employee=True)
            elif is_active_employee == 'inactive':
                queryset = queryset.filter(is_active_employee=False)

        # Apply date filters
        if start_date_from:
            queryset = queryset.filter(start_date__gte=start_date_from)
        if start_date_to:
            queryset = queryset.filter(start_date__lte=start_date_to)

        return queryset.order_by('-id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get statistics
        from django.contrib.auth.models import Group

        queryset = self.get_queryset()
        total_users = queryset.count()
        active_employees = queryset.filter(is_active_employee=True).count()
        sales_staff = queryset.filter(is_sales=True).count()

        # Count managers - FIXED: Use customuser_set instead of user_set
        try:
            manager_group = Group.objects.get(name='Manager')
            # Use customuser_set as defined in your CustomUser model
            manager_count = manager_group.customuser_set.filter(is_active=True).count()
        except Group.DoesNotExist:
            manager_count = 0

        # Get distinct departments
        departments = Position.objects.filter(
            is_active=True,
            department__isnull=False
        ).values_list('department', flat=True).distinct()

        # Get search parameters
        search = self.request.GET.get('search', '')
        position = self.request.GET.get('position', '')
        department = self.request.GET.get('department', 'all')
        is_active_employee = self.request.GET.get('is_active_employee', '')

        # Get date filter values
        start_date_from = self.request.GET.get('start_date_from', '')
        start_date_to = self.request.GET.get('start_date_to', '')

        context.update({
            'total_users': total_users,
            'active_employees': active_employees,
            'sales_staff': sales_staff,
            'manager_count': manager_count,
            'departments': departments,
            'search_value': search,
            'position_value': position,
            'department_value': department,
            'is_active_employee_value': is_active_employee,
            'start_date_from_value': start_date_from,
            'start_date_to_value': start_date_to,
        })
        return context

class UserCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = CustomUser
    form_class = CustomUserCreationForm
    template_name = 'estate/users/user_form.html'
    success_url = reverse_lazy('user_list')
    permission_required = 'auth.add_user'

    def form_valid(self, form):
        messages.success(self.request, 'User created successfully!')
        return super().form_valid(form)


class UserUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = CustomUser
    form_class = CustomUserChangeForm
    template_name = 'estate/users/user_form.html'
    success_url = reverse_lazy('user_list')
    permission_required = 'auth.change_user'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # For editing, we don't need to set password as required
        kwargs['initial'] = {
            'username': self.object.username,
            'email': self.object.email,
            'first_name': self.object.first_name,
            'last_name': self.object.last_name,
            'gender': getattr(self.object, 'gender', ''),
            'contact': getattr(self.object, 'contact', ''),
            'company_name': getattr(self.object, 'company_name', ''),
            'company_website': getattr(self.object, 'company_website', ''),
            'city': getattr(self.object, 'city', ''),
            'state': getattr(self.object, 'state', ''),
            'country': getattr(self.object, 'country', ''),
            'position': self.object.position,
            'salary': self.object.salary,
            'working_hours_per_day': self.object.working_hours_per_day,
            'working_days_per_week': self.object.working_days_per_week,
            'start_date': self.object.start_date,
            'contract_type': getattr(self.object, 'contract_type', ''),
            'contract_notes': getattr(self.object, 'contract_notes', ''),
            'is_sales': getattr(self.object, 'is_sales', False),
            'location': getattr(self.object, 'location', ''),
            'emergency_contact': getattr(self.object, 'emergency_contact', ''),
            'emergency_details': getattr(self.object, 'emergency_details', ''),
            'is_active_employee': getattr(self.object, 'is_active_employee', True),
            'is_active': getattr(self.object, 'is_active', True),
            'is_staff': getattr(self.object, 'is_staff', False),
            'is_superuser': getattr(self.object, 'is_superuser', False),
        }
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'User {form.instance.get_full_name() or form.instance.username} has been updated successfully!')
        return response


class UserDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = CustomUser
    template_name = 'estate/users/user_confirm_delete.html'
    success_url = reverse_lazy('user_list')
    permission_required = 'auth.delete_user'

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'User deleted successfully!')
        return super().delete(request, *args, **kwargs)


class UserDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = CustomUser
    template_name = 'estate/users/user_detail.html'
    permission_required = 'auth.view_user'
    context_object_name = 'user'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()
        context['assigned_tasks'] = ProjectTask.objects.filter(assigned_to=user)
        context['created_tasks'] = ProjectTask.objects.filter(created_by=user)
        context['created_projects'] = Project.objects.filter(created_by=user)
        return context


class ProjectListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = Project
    template_name = 'estate/projects/project_list.html'
    context_object_name = 'projects'
    permission_required = 'estate.view_project'

    def get_queryset(self):
        queryset = Project.objects.filter(is_active=True).select_related('city', 'country')

        # Apply filters
        form = ProjectFilterForm(self.request.GET)
        if form.is_valid():
            status = form.cleaned_data.get('status')
            project_type = form.cleaned_data.get('project_type')
            search = form.cleaned_data.get('search')
            start_date_from = form.cleaned_data.get('start_date_from')
            start_date_to = form.cleaned_data.get('start_date_to')

            if status:
                queryset = queryset.filter(status=status)
            if project_type:
                queryset = queryset.filter(project_type=project_type)
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(code__icontains=search) |
                    Q(developer_name__icontains=search)
                )
            if start_date_from:
                queryset = queryset.filter(start_date__gte=start_date_from)
            if start_date_to:
                queryset = queryset.filter(start_date__lte=start_date_to)

        return queryset

    # In your ProjectListView

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = ProjectFilterForm(self.request.GET)

        # Check if user has financial permissions (supervisor or manager)
        user = self.request.user
        can_view_financial_data = (
            user.is_superuser or 
            user.groups.filter(name__in=['Supervisor', 'Manager']).exists()
        )
        context['can_view_financial_data'] = can_view_financial_data

        # Summary statistics
        queryset = self.get_queryset()
        context['total_projects'] = queryset.count()
        context['total_value'] = Project.get_total_value_for_queryset(queryset)
        context['active_projects'] = queryset.filter(status='active').count()
        context['avg_progress'] = queryset.aggregate(Avg('overall_progress'))['overall_progress__avg'] or 0

        # Add financial data to each project
        projects_data = []
        for project in context['projects']:
            financial_summary = project.get_financial_summary()
            calculated_total_value = financial_summary['total_value']
            calculated_sales_value = financial_summary['total_sales']
            
            # Calculate sales progress percentage
            if calculated_total_value > 0:
                sales_progress = (calculated_sales_value / calculated_total_value) * 100
            else:
                sales_progress = 0
            
            # Store data in a dictionary to avoid model attribute issues
            project_data = {
                'project': project,
                'calculated_total_value': calculated_total_value,
                'calculated_sales_value': calculated_sales_value,
                'sales_progress': sales_progress
            }
            projects_data.append(project_data)
        
        # Replace context['projects'] with our enhanced data
        context['projects'] = projects_data

        # Get all project IDs in the queryset
        project_ids = queryset.values_list('id', flat=True)

        # Calculate total units by COUNTING ACTUAL ProjectUnit instances
        total_units = ProjectUnit.objects.filter(project_id__in=project_ids).count()
        context['total_units'] = total_units

        # Calculate units sold
        sold_units = ProjectUnit.objects.filter(
            project_id__in=project_ids,
            status='sold'
        ).count()
        context['units_sold'] = sold_units

        # Calculate available units
        available_units = ProjectUnit.objects.filter(
            project_id__in=project_ids,
            status='available'
        ).count()
        context['units_available'] = available_units

        return context


class ProjectCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = 'estate/projects/project_form.html'
    success_url = reverse_lazy('project_list')
    permission_required = 'estate.add_project'

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Project created successfully!')
        return super().form_valid(form)


class ProjectUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = 'estate/projects/project_form.html'
    success_url = reverse_lazy('project_list')
    permission_required = 'estate.change_project'

    def form_valid(self, form):
        messages.success(self.request, 'Project updated successfully!')
        return super().form_valid(form)


class ProjectDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Project
    template_name = 'estate/projects/project_confirm_delete.html'
    success_url = reverse_lazy('project_list')
    permission_required = 'estate.delete_project'

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Project deleted successfully!')
        return super().delete(request, *args, **kwargs)


# Update ProjectDetailView to include enhanced information
class ProjectDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = Project
    template_name = 'estate/projects/project_detail.html'
    permission_required = 'estate.view_project'

    def post(self, request, *args, **kwargs):
        project = self.get_object()
        action = request.POST.get('action')

        if action == 'add_photo':
            image = request.FILES.get('photo_image')
            if image:
                title = request.POST.get('photo_title', '').strip()
                description = request.POST.get('photo_description', '').strip()
                taken_at = request.POST.get('photo_taken_at') or None

                ProjectPhoto.objects.create(
                    project=project,
                    title=title or f'{project.name} Photo',
                    description=description,
                    image=image,
                    taken_at=taken_at,
                    uploaded_by=request.user,
                )
                messages.success(request, 'Photo uploaded successfully!')
            else:
                messages.error(request, 'Please select an image to upload.')

        elif action == 'add_document':
            doc_file = request.FILES.get('doc_file')
            if doc_file:
                title = request.POST.get('doc_title', '').strip()
                doc_type = request.POST.get('doc_type', 'other')
                description = request.POST.get('doc_description', '').strip()

                ProjectDocument.objects.create(
                    project=project,
                    title=title or f'{project.name} Document',
                    document_type=doc_type,
                    description=description,
                    file=doc_file,
                    uploaded_by=request.user,
                )
                messages.success(request, 'Document uploaded successfully!')
            else:
                messages.error(request, 'Please select a file to upload.')

        return redirect('project_detail', pk=project.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project = self.get_object()

        # Get project tasks with progress
        tasks = project.tasks.all().select_related('assigned_to')
        context['tasks'] = tasks
        context['completed_tasks'] = tasks.filter(is_completed=True).count()
        context['total_tasks'] = tasks.count()
        context['unit_types'] = project.get_unit_type_distribution()

        # Get project documents and photos
        context['documents'] = project.documents.all()
        context['photos'] = project.photos.all()

        # Get units with related data
        units = project.units.all().select_related('sales_agent')
        context['total_units'] = units.count()
        context['available_units'] = units.filter(status='available').count()
        context['sold_units'] = units.filter(status='sold').count()
        context['reserved_units'] = units.filter(status='reserved').count()

        # Unit statistics and distributions
        context['unit_types'] = project.get_unit_type_distribution()
        context['unit_statuses'] = project.get_unit_status_distribution()
        context['price_range'] = project.get_price_range()
        context['floor_distribution'] = project.get_unit_floor_distribution()

        # Recent and featured units
        context['recent_units'] = units.order_by('-created_at')[:5]
        context['featured_units'] = project.featured_units[:3]
        context['recent_sales'] = project.recent_sales[:5]

        # Unit media
        context['unit_media'] = UnitMedia.objects.filter(
            unit__project=project
        ).select_related('unit')[:6]

        # Unit amenities
        context['unit_amenities'] = project.unit_amenities_list[:10]

        # Budget information
        financial_summary = project.get_financial_summary()
        context.update(financial_summary)

        # Budget Utilization Calculation: (Actual expense / total budget) * 100
        # where Actual expense = project.spent_budget (total task expenses + subcontractor payments)
        # and total budget = project.total_budget
        if project.total_budget > 0:
            context['budget_utilization'] = (project.spent_budget / project.total_budget * 100)
        else:
            context['budget_utilization'] = 0
        context['budget_status'] = project.get_budget_status()

        # Sales timeline for chart
        sales_timeline = project.get_sales_timeline()
        context['sales_months'] = [item['month'].strftime('%b %Y') for item in sales_timeline]
        context['sales_counts'] = [item['count'] for item in sales_timeline]

        # Timeline information
        today = timezone.now().date()
        if project.expected_completion_date:
            days_remaining = (project.expected_completion_date - today).days
            context['days_remaining'] = max(0, days_remaining)

            # Calculate project completion percentage based on timeline
            if project.start_date and project.expected_completion_date:
                total_days = (project.expected_completion_date - project.start_date).days
                if total_days > 0:
                    days_passed = (today - project.start_date).days
                    context['timeline_progress'] = min(100, max(0, (days_passed / total_days) * 100))
                else:
                    context['timeline_progress'] = 0
            else:
                context['timeline_progress'] = 0

        # Calculate sales conversion rate
        if context['total_units'] > 0:
            context['sales_conversion_rate'] = (context['sold_units'] / context['total_units']) * 100
        else:
            context['sales_conversion_rate'] = 0

        # Unit status percentages for chart
        if context['total_units'] > 0:
            context['available_percentage'] = (context['available_units'] / context['total_units']) * 100
            context['sold_percentage'] = (context['sold_units'] / context['total_units']) * 100
            context['reserved_percentage'] = (context['reserved_units'] / context['total_units']) * 100
        else:
            context['available_percentage'] = 0
            context['sold_percentage'] = 0
            context['reserved_percentage'] = 0

        return context


# Unit Type Views
class UnitTypeListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = UnitType
    template_name = 'estate/units/unittype_list.html'
    permission_required = 'estate.can_view_unit_types'
    context_object_name = 'unit_types'

    def get_queryset(self):
        return UnitType.objects.filter(is_active=True)


class UnitTypeCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = UnitType
    form_class = UnitTypeForm
    template_name = 'estate/units/unittype_form.html'
    permission_required = 'estate.can_manage_unit_types'
    success_url = reverse_lazy('unittype_list')

    def form_valid(self, form):
        messages.success(self.request, 'Unit type created successfully!')
        return super().form_valid(form)


class UnitListByTypeView(ListView):
    model = ProjectUnit
    template_name = 'estate/units/unit_list.html'  # Reuse your existing unit list template
    context_object_name = 'units'
    paginate_by = 20
    
    def get_queryset(self):
        return ProjectUnit.objects.filter(unit_type_ref_id=self.kwargs['pk'])
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['unit_type'] = UnitType.objects.get(pk=self.kwargs['pk'])
        context['page_title'] = f"Units - {context['unit_type'].name}"
        return context
    
class UnitTypeUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = UnitType
    form_class = UnitTypeForm
    template_name = 'estate/units/unittype_form.html'
    permission_required = 'estate.can_manage_unit_types'
    success_url = reverse_lazy('unittype_list')

    def form_valid(self, form):
        messages.success(self.request, 'Unit type updated successfully!')
        return super().form_valid(form)


class UnitTypeDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = UnitType
    template_name = 'estate/units/unittype_confirm_delete.html'
    permission_required = 'estate.can_manage_unit_types'
    success_url = reverse_lazy('unittype_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Unit type deleted successfully!')
        return super().delete(request, *args, **kwargs)


# Unit Views
class UnitListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = ProjectUnit
    template_name = 'estate/units/unit_list.html'
    permission_required = 'estate.can_view_unit_financials'
    context_object_name = 'units'
    paginate_by = 20

    def get_queryset(self):
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            project = get_object_or_404(Project, pk=project_pk)
            queryset = project.units.all().select_related(
                'unit_type_ref', 'sales_agent', 'payment_plan'
            )
        else:
            queryset = ProjectUnit.objects.all().select_related(
                'project', 'unit_type_ref', 'sales_agent', 'payment_plan'
            )

        # Apply filters
        status = self.request.GET.get('status')
        unit_type = self.request.GET.get('unit_type')
        floor = self.request.GET.get('floor')
        search = self.request.GET.get('search')

        if status:
            queryset = queryset.filter(status=status)
        if unit_type:
            queryset = queryset.filter(unit_type_ref_id=unit_type)
        if floor:
            queryset = queryset.filter(floor_number=floor)
        if search:
            queryset = queryset.filter(
                Q(unit_number__icontains=search) |
                Q(client_name__icontains=search) |
                Q(client_contact__icontains=search)
            )

        return queryset.order_by('project', 'floor_number', 'unit_number')

    def get_context_data(self, **kwargs):
        from django.db.models import Sum, F
        context = super().get_context_data(**kwargs)
        project_pk = self.kwargs.get('project_pk')

        if project_pk:
            context['project'] = get_object_or_404(Project, pk=project_pk)

        # Add statistics
        queryset = self.get_queryset()
        context['total_units'] = queryset.count()
        context['available_units'] = queryset.filter(status='available').count()
        
        # Calculate total value using unit_area_sqft * price_per_spft (m² values)
        context['total_value'] = queryset.aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft'))
        )['total'] or 0
        
        # Calculate sold value based on actual collected payments ONLY
        sold_units = queryset.filter(status='sold')
        
        # Get total collected from ManualPaymentRequest for sold units ONLY
        collected_amount = ManualPaymentRequest.objects.filter(
            unit__in=sold_units,
            status__in=['paid', 'partially_paid']
        ).aggregate(
            total=Sum('collected_amount')
        )['total'] or Decimal('0.00')
        
        # ALWAYS use collected amount for sold units (no fallback to full unit value)
        # This ensures sold value represents actual cash received, not potential value
        context['sold_value'] = collected_amount
        
        # Debug info (remove in production)
        # print(f"DEBUG: Sold units count: {sold_units.count()}")
        # print(f"DEBUG: Collected amount: {collected_amount}")
        # print(f"DEBUG: Sold value context: {context['sold_value']}")

        # Add filter options
        context['unit_types'] = UnitType.objects.filter(is_active=True)
        context['status_choices'] = ProjectUnit.UNIT_STATUS_CHOICES

        return context


# In views.py - Update UnitCreateView form_valid method:
class UnitCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = ProjectUnit
    form_class = ProjectUnitForm
    template_name = 'estate/units/unit_form.html'
    permission_required = 'estate.can_manage_units'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            kwargs['project'] = get_object_or_404(Project, pk=project_pk)
        return kwargs

    def form_valid(self, form):
        project_pk = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_pk)
        form.instance.project = project
        form.instance.created_by = self.request.user

        # Calculate base price if not set
        if form.instance.unit_area_sqft and form.instance.price_per_spft:
            form.instance.base_price = form.instance.unit_area_sqft * form.instance.price_per_spft

        try:
            # Save the form first
            response = super().form_valid(form)
        except IntegrityError as e:
            # Check if it's a duplicate unit number error
            if 'projectunit_project_id_unit_number' in str(e):
                form.add_error('unit_number', f'Unit number "{form.cleaned_data.get("unit_number", "")}" already exists for this project. Please choose a different unit number.')
                return self.form_invalid(form)
            else:
                # For other integrity errors, re-raise
                raise

        # Commission records are now created in the form's save() method
        # This ensures all fields are properly saved and withholding tax is calculated

        messages.success(self.request, 'Unit created successfully!')

        # If client is selected and unit is sold/reserved, suggest creating payment schedule
        if form.instance.client and form.instance.status in ['sold', 'reserved']:
            messages.info(
                self.request,
                f'Client {form.instance.client.get_full_name()} assigned. '
                f'You can now generate a payment schedule for this unit.'
            )

        return response

    def get_success_url(self):
        return reverse('unit_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project_pk = self.kwargs.get('project_pk')
        context['project'] = get_object_or_404(Project, pk=project_pk)
        return context



class UnitDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = ProjectUnit
    template_name = 'estate/units/unit_detail.html'
    permission_required = 'estate.can_view_unit_financials'
    context_object_name = 'unit'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit = self.get_object()

        # Add all media grouped by type
        context['all_media'] = unit.media.all().order_by('sequence', '-uploaded_at')
        context['photos'] = unit.media.filter(media_type='photo').order_by('sequence', '-uploaded_at')
        context['featured_photos'] = unit.media.filter(media_type='photo', is_featured=True).order_by('sequence')
        context['floor_plans'] = unit.media.filter(is_floor_plan=True).order_by('sequence')
        context['videos'] = unit.media.filter(media_type='video').order_by('sequence')
        context['documents'] = unit.media.filter(media_type='document').order_by('sequence')
        context['other_media'] = unit.media.filter(media_type='other').order_by('sequence')

        # Add amenities - use 'unit_amenities' as the context variable name
        context['unit_amenities'] = unit.amenities.filter(is_available=True)

        # Calculate area conversions
        context['unit_area_sqm'] = unit.unit_area_sqm
        context['price_per_sqm'] = unit.price_per_sqm
        context['price_per_sqft'] = unit.price_per_sqft

        # Get project features
        if unit.project.amenities:
            context['project_amenities'] = [a.strip() for a in unit.project.amenities.split(',') if a.strip()]
        else:
            context['project_amenities'] = []

        # Get featured media count
        context['featured_media_count'] = unit.media.filter(is_featured=True).count()
        context['total_media_count'] = unit.media.count()

        return context


class UnitAmenityCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """View for adding amenities to units via AJAX"""
    model = UnitAmenity
    form_class = UnitAmenityForm
    permission_required = 'estate.can_manage_unit_amenities'
    
    def form_valid(self, form):
        # Set the unit from the URL parameter
        unit_id = self.kwargs.get('unit_pk')
        unit = get_object_or_404(ProjectUnit, pk=unit_id)
        form.instance.unit = unit
        form.instance.is_available = True
        
        # Save the amenity
        self.object = form.save()
        
        # Return JSON response for AJAX
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'id': self.object.pk,
                'name': self.object.name,
                'description': self.object.description,
                'icon': self.object.icon,
                'is_available': self.object.is_available
            })
        
        # If not AJAX, redirect as usual
        return redirect('unit_detail', pk=unit_id)
    
    def form_invalid(self, form):
        # Return JSON response for AJAX with errors
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'errors': form.errors
            }, status=400)
        
        # If not AJAX, render form with errors
        return self.render_to_response(self.get_context_data(form=form))
    
    def get_success_url(self):
        """Return URL for redirect when not AJAX"""
        return reverse('unit_detail', kwargs={'pk': self.kwargs.get('unit_pk')})


class UnitAmenityUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """View for updating unit amenities via AJAX"""
    model = UnitAmenity
    form_class = UnitAmenityForm
    permission_required = 'estate.can_manage_unit_amenities'
    
    def form_valid(self, form):
        response = super().form_valid(form)
        
        # Return JSON response for AJAX
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'id': self.object.pk,
                'name': self.object.name,
                'description': self.object.description,
                'icon': self.object.icon,
                'is_available': self.object.is_available
            })
        
        return response
    
    def form_invalid(self, form):
        # Return JSON response for AJAX with errors
        if self.request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'errors': form.errors
            }, status=400)
        
        return super().form_invalid(form)


class UnitAmenityDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """View for deleting unit amenities via AJAX"""
    model = UnitAmenity
    permission_required = 'estate.can_manage_unit_amenities'
    
    def delete(self, request, *args, **kwargs):
        self.object = self.get_object()
        amenity_id = self.object.pk
        
        # Delete the amenity
        self.object.delete()
        
        # Return JSON response for AJAX
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'id': amenity_id,
                'message': 'Amenity deleted successfully'
            })
        
        # For non-AJAX requests, redirect back to unit detail
        return redirect('unit_detail', pk=self.object.unit.pk)


class UnitUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ProjectUnit
    form_class = ProjectUnitForm
    template_name = 'estate/units/unit_form.html'
    permission_required = 'estate.can_manage_units'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['project'] = self.object.project
        return kwargs

    def form_valid(self, form):
        # Calculate base price if not set
        if form.instance.unit_area_sqft and form.instance.price_per_spft:
            form.instance.base_price = form.instance.unit_area_sqft * form.instance.price_per_spft

        messages.success(self.request, 'Unit updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('unit_detail', kwargs={'pk': self.object.pk})


class UnitDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = ProjectUnit
    template_name = 'estate/units/unit_confirm_delete.html'
    permission_required = 'estate.can_manage_units'

    def get_success_url(self):
        return reverse('unit_list', kwargs={'project_pk': self.object.project.pk})

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Unit deleted successfully!')
        return super().delete(request, *args, **kwargs)



@require_GET
@login_required
def get_commission_agents(request, commission_type_id):
    """Get agents based on commission type"""
    try:
        commission_type = CommissionType.objects.get(id=commission_type_id)

        if commission_type.commission_type == 'internal_sales':
            agents = CustomUser.objects.filter(
                is_sales=True,
                is_active=True,
                is_active_employee=True
            ).order_by('first_name', 'last_name')
        else:  # sales_agent
            agents = CustomUser.objects.filter(
                is_salesagent=True,
                is_active=True
            ).order_by('first_name', 'last_name')

        agents_data = [
            {
                'id': agent.id,
                'name': f"{agent.first_name} {agent.last_name} ({agent.email})"
            }
            for agent in agents
        ]

        return JsonResponse({
            'success': True,
            'agents': agents_data,
            'commission_type': commission_type.commission_type
        })

    except CommissionType.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Commission type not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def get_all_sales_agents(request):
    """Get all sales agents (both internal and external)"""
    try:
        # Get all users who are either internal sales or external sales agents
        agents = CustomUser.objects.filter(
            Q(is_sales=True) | Q(is_salesagent=True),
            is_active=True
        ).order_by('first_name', 'last_name')
        
        agents_data = []
        for agent in agents:
            agent_data = {
                'id': agent.id,
                'name': agent.get_full_name() or agent.username,
                'email': agent.email,
                'agent_type': 'internal' if agent.is_sales else 'external',
                'type_display': 'Internal Sales' if agent.is_sales else 'External Sales Agent'
            }
            agents_data.append(agent_data)
        
        return JsonResponse({
            'success': True,
            'agents': agents_data,
            'count': len(agents_data)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)

def get_commission_type(request, type_id):
    """AJAX view to get commission type details"""
    try:
        commission_type = CommissionType.objects.get(id=type_id, is_active=True)
        return JsonResponse({
            'success': True,
            'id': commission_type.id,
            'name': commission_type.name,
            'percentage': float(commission_type.percentage),
            'commission_type': commission_type.commission_type
        })
    except CommissionType.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'error': 'Commission type not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def get_commission_agents(request, type_id):
    """AJAX view to get agents based on commission type"""
    try:
        commission_type = CommissionType.objects.get(id=type_id, is_active=True)
        
        if commission_type.commission_type == 'internal_sales':
            agents = CustomUser.objects.filter(
                is_sales=True,
                is_active=True,
                is_active_employee=True
            ).values('id', 'first_name', 'last_name', 'email')
        else:  # sales_agent
            agents = CustomUser.objects.filter(
                is_salesagent=True,
                is_active=True
            ).values('id', 'first_name', 'last_name', 'email')
        
        agent_list = []
        for agent in agents:
            agent_list.append({
                'id': agent['id'],
                'name': f"{agent['first_name']} {agent['last_name']} ({agent['email']})"
            })
        
        return JsonResponse({
            'success': True,
            'agents': agent_list,
            'commission_type': commission_type.commission_type,
            'count': len(agent_list)
        })
    except CommissionType.DoesNotExist:
        return JsonResponse({
            'success': False, 
            'error': 'Commission type not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_GET
@login_required
def get_commission_type_details(request, commission_type_id):
    """Get commission type details including default percentage"""
    try:
        commission_type = CommissionType.objects.get(id=commission_type_id)

        return JsonResponse({
            'success': True,
            'percentage': float(commission_type.percentage),
            'name': commission_type.name,
            'type': commission_type.get_commission_type_display()
        })

    except CommissionType.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Commission type not found'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


class CommissionRecordListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = CommissionRecord
    template_name = 'estate/commissions/commission_list.html'
    permission_required = 'estate.can_view_commissions'
    context_object_name = 'commissions'
    paginate_by = 20

    def get_queryset(self):
        queryset = CommissionRecord.objects.select_related(
            'unit', 'unit__project', 'agent', 'commission_type'
        ).order_by('-sale_date', '-created_at')

        # Filter by status if provided
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        # Filter by agent if provided
        agent_id = self.request.GET.get('agent')
        if agent_id:
            queryset = queryset.filter(agent_id=agent_id)

        # Filter by sales type if provided
        sales_type = self.request.GET.get('sales_type')
        if sales_type:
            if sales_type == 'internal':
                queryset = queryset.filter(agent__is_sales=True)
            elif sales_type == 'external':
                queryset = queryset.filter(agent__is_salesagent=True)

        # Filter by date range if provided
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        if start_date and end_date:
            queryset = queryset.filter(sale_date__range=[start_date, end_date])

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Summary statistics
        total_commission = self.get_queryset().aggregate(
            total=Sum('calculated_commission'),
            collected=Sum('collected_amount'),
            outstanding=Sum('outstanding_amount')
        )

        context['total_commission'] = total_commission['total'] or Decimal('0')
        context['total_collected'] = total_commission['collected'] or Decimal('0')
        context['total_outstanding'] = total_commission['outstanding'] or Decimal('0')

        # Count by status
        status_counts = self.get_queryset().values('status').annotate(
            count=Count('id'),
            total_amount=Sum('calculated_commission')
        )
        context['status_counts'] = status_counts

        context['agents'] = CustomUser.objects.filter(
            commissions__isnull=False
        ).distinct().order_by('first_name', 'last_name')

        # Pass filter values back to template
        context['current_status'] = self.request.GET.get('status', '')
        context['current_agent'] = self.request.GET.get('agent', '')
        context['current_sales_type'] = self.request.GET.get('sales_type', '')
        context['start_date'] = self.request.GET.get('start_date', '')
        context['end_date'] = self.request.GET.get('end_date', '')

        return context


class CommissionRecordDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = CommissionRecord
    template_name = 'estate/commissions/commission_detail.html'
    permission_required = 'estate.can_view_commissions'
    context_object_name = 'commission'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['collection_logs'] = self.object.collection_logs.all().order_by('-collection_date')
        return context


# In views.py - Update CollectCommissionView:

class CollectCommissionView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = 'estate.can_collect_commissions'
    
    def post(self, request, pk):
        try:
            # Get the commission record
            commission = get_object_or_404(CommissionRecord, pk=pk)
            
            # Get the amount from POST data
            amount = request.POST.get('collected_amount')
            notes = request.POST.get('notes', '')
            
            if not amount:
                return JsonResponse({
                    'success': False,
                    'error': 'Amount is required'
                }, status=400)
            
            try:
                amount = Decimal(amount)
            except:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid amount format'
                }, status=400)
            
            # Validate amount
            if amount <= 0:
                return JsonResponse({
                    'success': False,
                    'error': 'Amount must be greater than 0'
                }, status=400)
            
            if amount > commission.outstanding_amount:
                return JsonResponse({
                    'success': False,
                    'error': f'Amount exceeds outstanding balance. Maximum allowed: ETB {commission.outstanding_amount:,.2f}'
                }, status=400)
            
            # Process the collection
            success = commission.collect_payment(
                amount=amount,
                collection_date=None,  # Will use today's date
                notes=notes,
                collected_by=request.user
            )
            
            if success:
                return JsonResponse({
                    'success': True,
                    'message': f'Payment of ETB {amount:,.2f} collected successfully!',
                    'data': {
                        'collected_amount': float(commission.collected_amount),
                        'outstanding_amount': float(commission.outstanding_amount),
                        'status': commission.status
                    }
                })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Failed to process payment'
                }, status=400)
                
        except CommissionRecord.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Commission record not found'
            }, status=404)
        except Exception as e:
            # Log the error for debugging
            # print(f"Error in CollectCommissionView: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return JsonResponse({
                'success': False,
                'error': 'An error occurred while processing your request'
            }, status=500)

class UnitMediaCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Simple view for uploading media one by one"""
    model = UnitMedia
    form_class = UnitMediaSimpleForm
    template_name = 'estate/units/unitmedia_form.html'
    permission_required = 'estate.can_upload_unit_media'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit_pk = self.kwargs.get('unit_pk')
        unit = get_object_or_404(ProjectUnit, pk=unit_pk)
        context['unit'] = unit
        return context

    def form_valid(self, form):
        unit_pk = self.kwargs.get('unit_pk')
        unit = get_object_or_404(ProjectUnit, pk=unit_pk)

        # Set the unit and uploaded_by
        form.instance.unit = unit
        form.instance.uploaded_by = self.request.user

        # Set media type for floor plans
        if form.cleaned_data.get('is_floor_plan'):
            form.instance.media_type = 'photo'

        messages.success(self.request, 'Media uploaded successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        unit_pk = self.kwargs.get('unit_pk')
        return reverse('unit_detail', kwargs={'pk': unit_pk})


class UnitMediaBulkUploadView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Quick bulk upload for images"""
    permission_required = 'estate.can_upload_unit_media'
    template_name = 'estate/units/unitmedia_bulk_upload.html'

    def get(self, request, unit_pk):
        unit = get_object_or_404(ProjectUnit, pk=unit_pk)
        return render(request, self.template_name, {'unit': unit})

    def post(self, request, unit_pk):
        unit = get_object_or_404(ProjectUnit, pk=unit_pk)
        files = request.FILES.getlist('images')
        title = request.POST.get('title', f'Unit {unit.unit_number} Photos')
        sequence = int(request.POST.get('sequence', 0))

        uploaded_count = 0

        for i, file in enumerate(files):
            if file:
                # Create unique title for each file
                file_title = f"{title} - {i + 1}"

                UnitMedia.objects.create(
                    unit=unit,
                    media_type='photo',
                    title=file_title,
                    image=file,
                    sequence=sequence + i,
                    uploaded_by=request.user
                )
                uploaded_count += 1

        if uploaded_count > 0:
            messages.success(request, f'Successfully uploaded {uploaded_count} images!')
        else:
            messages.warning(request, 'No images were uploaded.')

        return redirect('unit_detail', pk=unit.pk)


# In views.py - Update UnitPaymentCreateView
class UnitPaymentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for Unit Payments"""
    model = UnitPayment
    form_class = UnitPaymentForm
    template_name = 'estate/units/unitpayment_form.html'
    permission_required = 'estate.can_record_payments'

    def get_form_kwargs(self):
        """Pass unit and payment request to form"""
        kwargs = super().get_form_kwargs()
        kwargs['unit'] = self.get_unit()
        kwargs['payment_request'] = self.get_payment_request()
        return kwargs

    def get_unit(self):
        """Get the unit from URL parameter"""
        unit_pk = self.kwargs.get('unit_pk')
        return get_object_or_404(ProjectUnit, pk=unit_pk)

    def get_payment_request(self):
        """Get payment request from query parameter if provided"""
        payment_request_id = self.request.GET.get('payment_request')
        if payment_request_id:
            try:
                return PaymentRequest.objects.get(
                    id=payment_request_id,
                    unit=self.get_unit()  # Ensure it belongs to this unit
                )
            except PaymentRequest.DoesNotExist:
                messages.warning(self.request, 'Payment request not found or does not belong to this unit')
                return None
        return None

    def get_initial(self):
        """Set initial form values based on payment request"""
        initial = super().get_initial()
        payment_request = self.get_payment_request()

        if payment_request:
            initial.update({
                'amount': payment_request.amount,
                'payment_type': payment_request.get_payment_type(),
                'payment_date': timezone.now().date(),
                'reference_number': f"RECEIPT-{payment_request.reference_number}",
                'notes': f"Payment for {payment_request.payment_trigger.name} - {payment_request.reference_number}"
            })

        return initial

    def form_valid(self, form):
        """Set unit, payment request, and received_by user"""
        unit = self.get_unit()
        payment_request = self.get_payment_request()

        form.instance.unit = unit
        form.instance.received_by = self.request.user

        # Link to payment request if provided
        if payment_request:
            form.instance.payment_request = payment_request

            # Verify the payment amount matches or exceeds the request
            if form.instance.amount < payment_request.amount:
                messages.warning(
                    self.request,
                    f'Payment amount (${form.instance.amount}) is less than '
                    f'requested amount (${payment_request.amount})'
                )

        response = super().form_valid(form)

        # Mark payment request as completed
        if payment_request and payment_request.status != 'completed':
            payment_request.mark_as_paid(form.instance.payment_date)
            messages.success(
                self.request,
                f'Payment recorded and payment request {payment_request.reference_number} marked as completed!'
            )
        else:
            messages.success(self.request, 'Payment recorded successfully!')

        return response

    def get_success_url(self):
        """Redirect to unit detail page after successful payment"""
        return reverse_lazy('unit_detail', kwargs={'pk': self.get_unit().pk})

    def get_context_data(self, **kwargs):
        """Add unit and payment request to context"""
        context = super().get_context_data(**kwargs)
        unit = self.get_unit()
        payment_request = self.get_payment_request()

        context['unit'] = unit
        context['payment_request'] = payment_request

        # Add payment schedule for context
        context['payment_schedule'] = unit.get_payment_schedule()

        return context


# estate/views.py - Update PaymentTriggerListView
class PaymentTriggerListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = PaymentTriggerTask
    template_name = 'estate/payments/paymenttrigger_list.html'
    permission_required = 'estate.can_view_payment_triggers'
    context_object_name = 'payment_triggers'

    def get_queryset(self):
        project_pk = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_pk)
        return project.payment_triggers.filter(is_active=True).order_by('sequence')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project_pk = self.kwargs.get('project_pk')
        context['project'] = get_object_or_404(Project, pk=project_pk)
        return context


# estate/views.py - Update PaymentTriggerCreateView
class PaymentTriggerCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = PaymentTriggerTask
    form_class = PaymentTriggerTaskForm
    template_name = 'estate/payments/paymenttrigger_form.html'
    permission_required = 'estate.can_manage_payment_triggers'

    def form_valid(self, form):
        project_pk = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_pk)
        form.instance.project = project
        messages.success(self.request, 'Payment trigger created successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        project_pk = self.kwargs.get('project_pk')
        return reverse('paymenttrigger_list', kwargs={'project_pk': project_pk})

    # ADD THIS METHOD to pass project to template
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project_pk = self.kwargs.get('project_pk')
        context['project'] = get_object_or_404(Project, pk=project_pk)
        return context


# Unit Import View
class UnitImportView(LoginRequiredMixin, PermissionRequiredMixin, FormView):
    template_name = 'estate/units/unit_import.html'
    form_class = UnitImportForm
    permission_required = 'estate.can_bulk_import_units'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        project_pk = self.kwargs.get('project_pk')
        if project_pk:
            kwargs['project'] = get_object_or_404(Project, pk=project_pk)
        return kwargs

    def form_valid(self, form):
        project_pk = self.kwargs.get('project_pk')
        project = get_object_or_404(Project, pk=project_pk)
        template = form.cleaned_data['template']
        csv_file = form.cleaned_data['csv_file']

        try:
            # Read CSV file
            decoded_file = csv_file.read().decode('utf-8')
            io_string = io.StringIO(decoded_file)
            reader = csv.DictReader(io_string)

            units_created = 0
            errors = []

            for row_num, row in enumerate(reader, start=2):  # Start from 2 (header is row 1)
                try:
                    # Extract data based on template configuration
                    unit_number = row.get(template.unit_number_column, '').strip()
                    floor_number = row.get(template.floor_column, '0')
                    block_number = row.get(template.block_column, '')
                    area = row.get(template.area_column, '0')

                    # Find unit type
                    unit_type_name = row.get(template.unit_type_column, '').strip()
                    unit_type = UnitType.objects.filter(name__iexact=unit_type_name).first()

                    # Find price based on payment plan columns
                    price = None
                    if template.price_20_column and template.price_20_column in row:
                        price = row.get(template.price_20_column, '0')
                    elif template.price_30_column and template.price_30_column in row:
                        price = row.get(template.price_30_column, '0')
                    elif template.price_50_column and template.price_50_column in row:
                        price = row.get(template.price_50_column, '0')
                    elif template.price_75_column and template.price_75_column in row:
                        price = row.get(template.price_75_column, '0')
                    elif template.price_100_column and template.price_100_column in row:
                        price = row.get(template.price_100_column, '0')

                    if not unit_number:
                        errors.append(f"Row {row_num}: Missing unit number")
                        continue

                    # Create unit
                    unit = ProjectUnit(
                        project=project,
                        unit_number=unit_number,
                        floor_number=int(floor_number) if floor_number else 0,
                        block_number=block_number,
                        unit_area_sqft=Decimal(area) if area else Decimal('0'),
                        unit_type_ref=unit_type,
                        status='available',
                        created_by=self.request.user
                    )

                    # Set price if available
                    if price:
                        unit.price_per_spft = Decimal(
                            price) / unit.unit_area_sqft if unit.unit_area_sqft > 0 else Decimal('0')

                    unit.save()
                    units_created += 1

                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")

            if units_created > 0:
                messages.success(self.request, f'Successfully imported {units_created} units')

            if errors:
                for error in errors[:10]:  # Show first 10 errors
                    messages.warning(self.request, error)
                if len(errors) > 10:
                    messages.warning(self.request, f'... and {len(errors) - 10} more errors')

        except Exception as e:
            messages.error(self.request, f'Import failed: {str(e)}')

        return redirect('unit_list', project_pk=project.pk)


# AJAX Views
@login_required
def get_unit_type_prices(request):
    """AJAX endpoint to get prices for unit type"""
    unit_type_id = request.GET.get('unit_type_id')
    payment_plan_id = request.GET.get('payment_plan_id')

    try:
        unit_type = UnitType.objects.get(pk=unit_type_id)
        payment_plan = PaymentPlan.objects.get(pk=payment_plan_id)

        # Calculate prices based on your logic
        # This is a simplified example - adjust based on your actual pricing logic
        base_price = Decimal('100000')  # Example base price
        percentage = Decimal(payment_plan.percentage) / Decimal('100')
        advance_payment = base_price * percentage
        remaining_payment = base_price - advance_payment

        return JsonResponse({
            'success': True,
            'base_price': str(base_price),
            'advance_payment': str(advance_payment),
            'remaining_payment': str(remaining_payment)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


# In views.py - Update mark_task_complete function
@login_required
@permission_required('estate.can_mark_task_complete', raise_exception=True)
def mark_task_complete(request, pk):
    """Mark task as complete and trigger payments"""
    try:
        task = get_object_or_404(ProjectTask, pk=pk)

        if task.assigned_to != request.user and not request.user.has_perm('estate.can_approve_tasks'):
            messages.error(request, 'You are not authorized to complete this task')
            return redirect('task_list')

        # Handle both GET and POST for now
        # Get optional completed hours from request
        if request.method == 'POST':
            completed_hours = request.POST.get('completed_hours')
        else:
            completed_hours = request.GET.get('completed_hours')

        if completed_hours:
            try:
                # Validate and convert to Decimal
                completed_hours_decimal = Decimal(completed_hours)
                if completed_hours_decimal < 0 or completed_hours_decimal > task.planned_man_hours:
                    messages.error(request, f'Completed hours must be between 0 and {task.planned_man_hours}')
                    return redirect('task_detail', pk=task.pk)
                task.completed_hours = completed_hours_decimal
            except (ValueError, InvalidOperation, TypeError) as e:
                messages.error(request, f'Invalid hours value: {e}')
                return redirect('task_detail', pk=task.pk)

        # Check if task is already completed
        if task.is_completed:
            messages.warning(request, f'Task "{task.name}" is already marked as complete')
            return redirect('task_detail', pk=task.pk)

        try:
            # print(f"DEBUG: Starting to mark task {task.id} as complete")

            # Mark task as completed
            task.mark_as_completed()
            messages.success(request, f'Task "{task.name}" marked as complete')

            # Check if payments were triggered
            payment_requests_created = PaymentRequest.objects.filter(
                payment_trigger__project=task.project,
                created_at__gte=timezone.now() - timedelta(minutes=5)
            ).count()

            if payment_requests_created > 0:
                messages.info(request, f'{payment_requests_created} payment request(s) created')
            elif task.payment_trigger:
                messages.info(request, f'Payment trigger "{task.payment_trigger.name}" activated')

        except Exception as e:
            # Log the error for debugging
            # import logging
            # logger = logging.getLogger(__name__)
            # logger.error(f"Error marking task {task.id} as complete: {str(e)}", exc_info=True)

            messages.error(request, f'Error marking task as complete: {str(e)}')
            return redirect('task_detail', pk=task.pk)

        return redirect('task_detail', pk=task.pk)

    except Exception as e:
        import traceback
        traceback.print_exc()
        messages.error(request, f'An unexpected error occurred: {str(e)}')
        return redirect('task_list')


# Unit Dashboard View
@login_required
def unit_dashboard(request):
    """Dashboard for units overview"""
    # Get user's units if sales agent
    if request.user.is_sales:
        user_units = ProjectUnit.objects.filter(sales_agent=request.user)
    else:
        user_units = ProjectUnit.objects.all()

    # Statistics
    total_units = user_units.count()
    available_units = user_units.filter(status='available').count()
    sold_units = user_units.filter(status='sold').count()
    reserved_units = user_units.filter(status='reserved').count()

    # Financial statistics based on actual collected payments
    total_value = user_units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or Decimal('0.00')
    
    # Calculate sold value based on actual collected payments from ManualPaymentRequest
    sold_units = user_units.filter(status='sold')
    collected_amount = ManualPaymentRequest.objects.filter(
        unit__in=sold_units,
        status__in=['paid', 'partially_paid']
    ).aggregate(
        total=Sum('collected_amount')
    )['total'] or Decimal('0.00')
    sold_value = collected_amount
    
    available_value = user_units.filter(status='available').aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or Decimal(
        '0.00')

    # Recent units
    recent_units = user_units.order_by('-created_at')[:10]

    # Units needing attention (available but not featured, or with upcoming payments)
    units_needing_attention = user_units.filter(
        Q(status='available', is_featured=False) |
        Q(payment_requests__status='pending', payment_requests__due_date__lte=timezone.now().date() + timedelta(days=7))
    ).distinct()[:5]

    context = {
        'total_units': total_units,
        'available_units': available_units,
        'sold_units': sold_units,
        'reserved_units': reserved_units,
        'total_value': total_value,
        'sold_value': sold_value,
        'available_value': available_value,
        'recent_units': recent_units,
        'units_needing_attention': units_needing_attention,
        'is_sales': request.user.is_sales,
    }

    return render(request, 'estate/units/unit_dashboard.html', context)


# In views.py - Update the get_context_data method
class UnitProjectSelectionView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View to select project before creating/managing units"""
    model = Project
    template_name = 'estate/units/project_selection.html'
    permission_required = 'estate.can_manage_units'
    context_object_name = 'projects'

    def get_queryset(self):
        # Show only active projects that the user has access to
        queryset = Project.objects.filter(is_active=True)

        # If user is not superuser or manager, show only projects they created or are assigned to
        if not self.request.user.has_perm('estate.can_manage_project'):
            queryset = queryset.filter(
                Q(created_by=self.request.user) |
                Q(tasks__assigned_to=self.request.user) |
                Q(units__sales_agent=self.request.user)
            ).distinct()

        return queryset.order_by('created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        projects = context['projects']

        project_data = []
        total_units = 0
        total_sales_value = Decimal('0')
        total_collected_payments = Decimal('0')

        for project in projects:
            # Get unit statistics for each project
            units = project.units.all()
            unit_stats = {
                'total': units.count(),
                'available': units.filter(status='available').count(),
                'sold': units.filter(status='sold').count(),
                'reserved': units.filter(status='reserved').count(),
                'total_value': units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or Decimal('0'),
                'avg_price': units.aggregate(avg=Avg(F('unit_area_sqft') * F('price_per_spft')))['avg'] or Decimal('0'),
            }

            # Get manual payment requests for this project
            manual_payments = project.manual_payment_requests.all()
            payment_stats = {
                'total_requests': manual_payments.count(),
                'total_collected': manual_payments.aggregate(
                    total=Sum('amount_paid')
                )['total'] or Decimal('0'),
                'total_pending': manual_payments.aggregate(
                    total=Sum('outstanding_amount')
                )['total'] or Decimal('0'),
                'total_overdue': manual_payments.filter(
                    status__in=['pending', 'sent'],
                    original_due_date__lt=timezone.now().date()
                ).aggregate(
                    total=Sum('outstanding_amount')
                )['total'] or Decimal('0'),
            }

            # Calculate sales progress
            sales_progress = Decimal('0')
            if project.number_of_units and project.number_of_units > 0:
                sales_progress = Decimal(str(unit_stats['sold'])) / Decimal(str(project.number_of_units)) * Decimal(
                    '100')

            # Get project progress
            overall_progress = Decimal(str(project.overall_progress)) if project.overall_progress else Decimal('0')

            # Calculate performance score
            try:
                construction = overall_progress
                sales = sales_progress
                available = unit_stats['available']

                # Weighted calculation
                construction_weight = Decimal('0.4')
                sales_weight = Decimal('0.4')
                availability_weight = Decimal('0.2')

                construction_score = construction * construction_weight
                sales_score = sales * sales_weight
                availability_score = Decimal('100') if available > 0 else Decimal('0')
                availability_score = availability_score * availability_weight

                performance_score = construction_score + sales_score + availability_score
            except:
                performance_score = Decimal('0')

            # Add to totals
            total_units += unit_stats['total']
            total_sales_value += unit_stats['total_value']
            total_collected_payments += payment_stats['total_collected']

            project_data.append({
                'project': project,
                'unit_stats': unit_stats,
                'payment_stats': payment_stats,
                'sales_progress': sales_progress,
                'overall_progress': overall_progress,
                'available_units': unit_stats['available'],
                'performance_score': performance_score,
            })

        context['project_data'] = project_data
        context['total_units'] = total_units
        context['total_sales_value'] = total_sales_value
        context['total_collected_payments'] = total_collected_payments

        # Add user permissions
        context['can_create_units'] = self.request.user.has_perm('estate.can_manage_units')
        context['can_view_units'] = self.request.user.has_perm('estate.view_projectunit')
        context['can_import_units'] = self.request.user.has_perm('estate.can_bulk_import_units')
        context['can_manage_payment_triggers'] = self.request.user.has_perm('estate.can_manage_payment_triggers')

        return context



class TaskListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = ProjectTask
    template_name = 'estate/tasks/task_list.html'
    permission_required = 'estate.view_projecttask'
    context_object_name = 'tasks'
    paginate_by = 20

    def get_queryset(self):
        queryset = ProjectTask.objects.select_related(
            'project', 'assigned_to', 'created_by', 'payment_trigger'
        )

        # Apply filters
        project_id = self.request.GET.get('project')
        status = self.request.GET.get('status')
        priority = self.request.GET.get('priority')
        assigned_to = self.request.GET.get('assigned_to')
        search = self.request.GET.get('search')

        # Only show tasks if a project is selected
        if not project_id:
            return ProjectTask.objects.none()

        if project_id:
            queryset = queryset.filter(project_id=project_id)
        if status:
            queryset = queryset.filter(status=status)
        if priority:
            queryset = queryset.filter(priority=priority)
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )

        # Show user's tasks first if not manager
        if not self.request.user.has_perm('estate.can_assign_tasks'):
            queryset = queryset.filter(assigned_to=self.request.user)

        # Order by ID descending (newest first)
        return queryset.order_by('id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter options
        context['projects'] = Project.objects.filter(is_active=True)
        context['status_choices'] = ProjectTask.STATUS_CHOICES
        context['priority_choices'] = ProjectTask.PRIORITY_CHOICES
        context['users'] = CustomUser.objects.filter(is_active=True)

        # Statistics - only for selected project
        queryset = self.get_queryset()
        context['total_tasks'] = queryset.count()
        context['completed_tasks'] = queryset.filter(status='completed').count()
        context['overdue_tasks'] = queryset.filter(
            expected_completion_date__lt=timezone.now().date(),
            status__in=['not_started', 'in_progress']
        ).count()
        
        # Add selected project info
        project_id = self.request.GET.get('project')
        if project_id:
            try:
                context['selected_project'] = Project.objects.get(id=project_id)
            except Project.DoesNotExist:
                context['selected_project'] = None
        else:
            context['selected_project'] = None

        return context


class TaskDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = ProjectTask
    template_name = 'estate/tasks/task_detail.html'
    permission_required = 'estate.view_projecttask'
    context_object_name = 'task'


class TaskCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = ProjectTask
    form_class = ProjectTaskForm
    template_name = 'estate/tasks/task_form.html'
    permission_required = 'estate.add_projecttask'

    def get_initial(self):
        initial = super().get_initial()
        # Set default values for new tasks
        initial['hours_per_day'] = 8
        initial['working_days_schedule'] = '6_day'
        return initial

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Task created successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('task_detail', kwargs={'pk': self.object.pk})




class TaskUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ProjectTask
    form_class = ProjectTaskForm
    template_name = 'estate/tasks/task_form.html'
    permission_required = 'estate.change_projecttask'

    def form_valid(self, form):
        messages.success(self.request, 'Task updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('task_detail', kwargs={'pk': self.object.pk})


class TaskDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = ProjectTask
    template_name = 'estate/tasks/task_confirm_delete.html'
    permission_required = 'estate.delete_projecttask'
    success_url = reverse_lazy('task_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['task'] = self.object
        return context

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Task deleted successfully!')
        return super().delete(request, *args, **kwargs)


# Update your UpdateTaskHoursView in views.py:
class UpdateTaskHoursView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """View to update completed hours for a task"""
    permission_required = 'estate.change_projecttask'

    def post(self, request, pk):
        task = get_object_or_404(ProjectTask, pk=pk)

        # Get the completed hours from form
        completed_hours = request.POST.get('completed_hours')

        try:
            # Validate and convert to decimal
            hours_decimal = Decimal(completed_hours)

            # Validate hours are not negative and not more than planned
            if hours_decimal < 0:
                messages.error(request, 'Hours cannot be negative')
                return redirect('task_detail', pk=task.pk)

            if hours_decimal > task.planned_man_hours:
                messages.warning(request,
                                 f'Hours entered ({hours_decimal}) exceed planned hours ({task.planned_man_hours}). Task will be marked as over-completed.')

            # Update completed hours
            task.completed_hours = hours_decimal

            # If hours reach or exceed planned hours, mark as completed
            if hours_decimal >= task.planned_man_hours and not task.is_completed:
                task.status = 'completed'
                task.is_completed = True
                from django.utils import timezone
                task.actual_completion_date = timezone.now().date()

                # Trigger payment if configured
                task.mark_as_completed()

                messages.success(request, f'Task "{task.name}" has been marked as completed!')

            # Save the task (this will also update weight percentage)
            task.save()

            # Update project progress using weighted calculation
            project = task.project
            project.update_progress_from_tasks()

            messages.success(request, f'Updated completed hours to {hours_decimal} for task "{task.name}"')

        except (ValueError, TypeError):
            messages.error(request, 'Please enter a valid number for hours')

        # Redirect back to the referrer or task detail
        redirect_url = request.POST.get('redirect_url')
        if redirect_url and redirect_url.startswith('/'):
            # Use the full URL with query parameters
            return redirect(redirect_url)
        elif redirect_url == 'task_list':
            return redirect('task_list')
        else:
            return redirect('task_detail', pk=task.pk)


class AddTaskExpenseView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = TaskExpense
    form_class = TaskExpenseForm
    template_name = 'estate/tasks/add_expense.html'
    permission_required = 'estate.add_taskexpense'

    def form_valid(self, form):
        task_id = self.kwargs.get('pk')
        task = get_object_or_404(ProjectTask, pk=task_id)
        form.instance.task = task
        form.instance.created_by = self.request.user

        messages.success(self.request, 'Expense added successfully!')
        response = super().form_valid(form)
        
        # Check if we should redirect back to task list
        redirect_url = self.request.POST.get('redirect_url')
        if redirect_url and redirect_url.startswith('/'):
            return redirect(redirect_url)
        
        return response

    def get_success_url(self):
        # Check for redirect URL first
        redirect_url = self.request.POST.get('redirect_url')
        if redirect_url and redirect_url.startswith('/'):
            return redirect_url
        return reverse('task_detail', kwargs={'pk': self.kwargs.get('pk')})

class DeleteTaskExpenseView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = TaskExpense
    template_name = 'estate/tasks/delete_expense.html'
    permission_required = 'estate.delete_taskexpense'

    def get_success_url(self):
        return reverse('task_detail', kwargs={'pk': self.object.task.pk})

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Expense deleted successfully!')
        return super().delete(request, *args, **kwargs)


class TaskTemplateListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for Task Templates"""
    model = TaskTemplate
    template_name = 'estate/tasks/tasktemplate_list.html'
    permission_required = 'estate.view_tasktemplate'
    context_object_name = 'task_templates'

    def get_queryset(self):
        return TaskTemplate.objects.all().order_by('task_list__name', 'sequence')


class TaskTemplateCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for Task Templates"""
    model = TaskTemplate
    form_class = TaskTemplateForm
    template_name = 'estate/tasks/tasktemplate_form.html'
    permission_required = 'estate.add_tasktemplate'
    success_url = reverse_lazy('tasktemplate_list')

    def form_valid(self, form):
        messages.success(self.request, 'Task template created successfully!')
        return super().form_valid(form)


class TaskTemplateUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for Task Templates"""
    model = TaskTemplate
    form_class = TaskTemplateForm
    template_name = 'estate/tasks/tasktemplate_form.html'
    permission_required = 'estate.change_tasktemplate'
    success_url = reverse_lazy('tasktemplate_list')

    def form_valid(self, form):
        messages.success(self.request, 'Task template updated successfully!')
        return super().form_valid(form)


# Add these to views.py
class PaymentPlanListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    model = PaymentPlan
    template_name = 'estate/payments/paymentplan_list.html'
    permission_required = 'estate.can_view_payment_plans'
    context_object_name = 'payment_plans'

    def get_queryset(self):
        return PaymentPlan.objects.filter(is_active=True).order_by('percentage')


class PaymentPlanCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = PaymentPlan
    form_class = PaymentPlanForm
    template_name = 'estate/payments/paymentplan_form.html'
    permission_required = 'estate.can_manage_payment_plans'
    success_url = reverse_lazy('paymentplan_list')

    def form_valid(self, form):
        messages.success(self.request, 'Payment plan created successfully!')
        return super().form_valid(form)


class PaymentPlanUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = PaymentPlan
    form_class = PaymentPlanForm
    template_name = 'estate/payments/paymentplan_form.html'
    permission_required = 'estate.can_manage_payment_plans'
    success_url = reverse_lazy('paymentplan_list')

    def form_valid(self, form):
        messages.success(self.request, 'Payment plan updated successfully!')
        return super().form_valid(form)


class PaymentPlanDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = PaymentPlan
    template_name = 'estate/payments/paymentplan_confirm_delete.html'
    permission_required = 'estate.can_manage_payment_plans'
    success_url = reverse_lazy('paymentplan_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Payment plan deleted successfully!')
        return super().delete(request, *args, **kwargs)


@login_required
def get_payment_triggers(request):
    """AJAX endpoint to get payment triggers for a project"""
    project_id = request.GET.get('project_id')

    try:
        project = get_object_or_404(Project, pk=project_id)
        triggers = project.payment_triggers.filter(is_active=True).values('id', 'name', 'trigger_type')

        return JsonResponse({
            'success': True,
            'triggers': list(triggers)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


# In estate/views.py - Add these views

class TaskListListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for Task Lists"""
    model = TaskList
    template_name = 'estate/tasks/tasklist_list.html'
    permission_required = 'estate.view_tasklist'
    context_object_name = 'tasklists'
    paginate_by = 20

    def get_queryset(self):
        queryset = TaskList.objects.all().select_related('created_by')

        # Apply filters
        is_template = self.request.GET.get('is_template')
        search = self.request.GET.get('search')
        created_by = self.request.GET.get('created_by')

        if is_template == 'yes':
            queryset = queryset.filter(is_template=True)
        elif is_template == 'no':
            queryset = queryset.filter(is_template=False)

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(description__icontains=search)
            )

        if created_by:
            queryset = queryset.filter(created_by_id=created_by)

        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter options
        context['filter_form'] = TaskListFilterForm(self.request.GET)
        context['total_tasklists'] = self.get_queryset().count()
        context['template_count'] = TaskList.objects.filter(is_template=True).count()
        context['standard_count'] = TaskList.objects.filter(is_template=False).count()

        return context


class TaskListCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for Task Lists"""
    model = TaskList
    form_class = TaskListForm
    template_name = 'estate/tasks/tasklist_form.html'
    permission_required = 'estate.add_tasklist'
    success_url = reverse_lazy('tasklist_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Task list created successfully!')
        return super().form_valid(form)


class TaskListUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for Task Lists"""
    model = TaskList
    form_class = TaskListForm
    template_name = 'estate/tasks/tasklist_form.html'
    permission_required = 'estate.change_tasklist'
    success_url = reverse_lazy('tasklist_list')

    def form_valid(self, form):
        messages.success(self.request, 'Task list updated successfully!')
        return super().form_valid(form)


class TaskListDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for Task Lists"""
    model = TaskList
    template_name = 'estate/tasks/tasklist_confirm_delete.html'
    permission_required = 'estate.delete_tasklist'
    success_url = reverse_lazy('tasklist_list')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Task list deleted successfully!')
        return super().delete(request, *args, **kwargs)


class TaskListDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for Task Lists"""
    model = TaskList
    template_name = 'estate/tasks/tasklist_detail.html'
    permission_required = 'estate.view_tasklist'
    context_object_name = 'tasklist'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        tasklist = self.get_object()

        # Get task templates for this list
        context['task_templates'] = tasklist.templates.all().order_by('sequence')

        # Get tasks using this list as template (for templates only)
        if tasklist.is_template:
            context['tasks_using_template'] = ProjectTask.objects.filter(
                task_template__task_list=tasklist
            ).select_related('project', 'assigned_to')

        # Count statistics
        context['template_count'] = tasklist.templates.count()

        return context


###############################################################################
class ManualPaymentRequestListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for manual payment requests"""
    model = ManualPaymentRequest
    template_name = 'estate/manual_payments/paymentrequest_list.html'
    permission_required = 'estate.can_view_manual_payments'
    context_object_name = 'payment_requests'
    paginate_by = 20

    def get_queryset(self):
        queryset = ManualPaymentRequest.objects.select_related(
            'client', 'project', 'unit', 'created_by'
        ).all()

        # Apply filters
        form = ManualPaymentFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(reference_number__icontains=search_term) |
                    Q(title__icontains=search_term) |
                    Q(client__first_name__icontains=search_term) |
                    Q(client__last_name__icontains=search_term) |
                    Q(unit__unit_number__icontains=search_term) |
                    Q(project__name__icontains=search_term)
                )

            if data.get('status'):
                queryset = queryset.filter(status=data['status'])

            if data.get('payment_type'):
                queryset = queryset.filter(payment_type=data['payment_type'])

            if data.get('project'):
                queryset = queryset.filter(project=data['project'])

            if data.get('client'):
                queryset = queryset.filter(client=data['client'])

            if data.get('start_date'):
                queryset = queryset.filter(original_due_date__gte=data['start_date'])

            if data.get('end_date'):
                queryset = queryset.filter(original_due_date__lte=data['end_date'])

            if data.get('is_overdue'):
                queryset = queryset.filter(
                    status__in=['pending', 'sent'],
                    original_due_date__lt=timezone.now().date()
                )

        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = ManualPaymentFilterForm(self.request.GET)

        # Add summary statistics
        queryset = self.get_queryset()
        context['total_amount'] = queryset.aggregate(total=Sum('amount'))['total'] or 0
        context['total_paid'] = queryset.aggregate(total=Sum('amount_paid'))['total'] or 0
        context['total_outstanding'] = queryset.aggregate(total=Sum('outstanding_amount'))['total'] or 0

        # Status counts
        context['status_counts'] = queryset.values('status').annotate(
            count=Count('id'),
            amount=Sum('amount')
        ).order_by('status')

        return context


class ManualPaymentRequestCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for manual payment requests"""
    model = ManualPaymentRequest
    form_class = ManualPaymentRequestForm
    template_name = 'estate/manual_payments/paymentrequest_form.html'
    permission_required = 'estate.can_manage_manual_payments'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request  # Pass request to form
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.status = 'draft'

        messages.success(self.request, 'Payment request created successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('manual_payment_request_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Create'

        # Add query parameters to context for JavaScript
        context['prefilled_client_id'] = self.request.GET.get('client', '')
        context['prefilled_project_id'] = self.request.GET.get('project', '')
        context['prefilled_unit_id'] = self.request.GET.get('unit', '')

        return context


# Also update the UpdateView
class ManualPaymentRequestUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for manual payment requests"""
    model = ManualPaymentRequest
    form_class = ManualPaymentRequestForm
    template_name = 'estate/manual_payments/paymentrequest_form.html'
    permission_required = 'estate.can_manage_manual_payments'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request  # Pass request to form
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, 'Payment request updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('manual_payment_request_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Edit'
        return context


class ManualPaymentRequestDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for manual payment requests"""
    model = ManualPaymentRequest
    template_name = 'estate/manual_payments/paymentrequest_detail.html'
    permission_required = 'estate.can_view_manual_payments'
    context_object_name = 'payment_request'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related payments
        context['related_payments'] = UnitPayment.objects.filter(
            reference_number__icontains=self.object.reference_number
        ).order_by('-payment_date')

        # Add collection form if payment is not fully paid
        if self.object.status not in ['paid', 'cancelled']:
            context['collection_form'] = ManualPaymentCollectionForm(
                payment_request=self.object
            )

        return context


class ManualPaymentRequestDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for manual payment requests"""
    model = ManualPaymentRequest
    template_name = 'estate/manual_payments/paymentrequest_confirm_delete.html'
    permission_required = 'estate.can_manage_manual_payments'

    def get_success_url(self):
        messages.success(self.request, 'Payment request deleted successfully!')
        return reverse('manual_payment_request_list')


# In views.py - Update SendPaymentRequestView to handle GET requests too
class SendPaymentRequestView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """View to send payment request to client"""
    permission_required = 'estate.can_send_payment_requests'

    def get(self, request, pk):
        payment_request = get_object_or_404(ManualPaymentRequest, pk=pk)
        context = {
            'payment_request': payment_request,
        }
        return render(request, 'estate/manual_payments/paymentrequest_send_confirm.html', context)

    def post(self, request, pk):
        payment_request = get_object_or_404(ManualPaymentRequest, pk=pk)

        if payment_request.status == 'draft':
            # Send email to client - simple approach
            success = payment_request.send_to_client()

            if success:
                messages.success(request, f'Payment request sent to {payment_request.client.get_full_name()}')
            else:
                messages.warning(request, 'Payment request saved but email could not be sent. Please check the error logs.')
        else:
            messages.warning(request, 'Payment request has already been sent')

        return redirect('manual_payment_request_detail', pk=pk)


class MarkAsCollectedView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """View to mark payment as collected"""
    permission_required = 'estate.can_mark_payments_collected'

    def post(self, request, pk):
        payment_request = get_object_or_404(ManualPaymentRequest, pk=pk)

        if payment_request.status in ['paid', 'cancelled']:
            messages.warning(request, 'Payment has already been fully paid or cancelled')
            return redirect('manual_payment_request_detail', pk=pk)

        form = ManualPaymentCollectionForm(request.POST, request.FILES, payment_request=payment_request)

        if form.is_valid():
            # Collect payment
            payment_request.mark_as_collected(
                collected_amount=form.cleaned_data['collected_amount'],
                collected_date=form.cleaned_data['collected_date'],
                notes=form.cleaned_data['collection_notes'],
                receipt=form.cleaned_data.get('receipt_image')
            )

            messages.success(request,
                             f'Payment collected successfully! Amount: ${form.cleaned_data["collected_amount"]}')

            # Update payment method in the created UnitPayment
            last_payment = UnitPayment.objects.filter(
                reference_number__icontains=payment_request.reference_number
            ).last()

            if last_payment:
                last_payment.payment_method = form.cleaned_data['payment_method']
                last_payment.save()
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')

        return redirect('manual_payment_request_detail', pk=pk)


# AJAX Views
class GetUnitsByProjectView(LoginRequiredMixin, View):
    """AJAX view to get units by project"""

    def get(self, request):
        project_id = request.GET.get('project_id')

        if project_id:
            units = ProjectUnit.objects.filter(
                project_id=project_id
            ).order_by('unit_number').values('id', 'unit_number', 'base_price')

            unit_list = list(units)
            return JsonResponse({'units': unit_list})

        return JsonResponse({'units': []})


class CalculatePercentageView(LoginRequiredMixin, View):
    """AJAX view to calculate percentage based on amount and unit price"""

    def get(self, request):
        unit_id = request.GET.get('unit_id')
        amount = request.GET.get('amount')

        try:
            unit = ProjectUnit.objects.get(id=unit_id)
            amount_decimal = float(amount) if amount else 0

            if unit.base_price > 0 and amount_decimal > 0:
                percentage = (amount_decimal / float(unit.base_price)) * 100
                return JsonResponse({
                    'percentage': round(percentage, 2),
                    'unit_price': float(unit.base_price)
                })

            return JsonResponse({
                'percentage': 0,
                'unit_price': float(unit.base_price)
            })

        except (ProjectUnit.DoesNotExist, ValueError):
            return JsonResponse({
                'percentage': 0,
                'unit_price': 0
            })


# In views.py - Add a ClientListView
from django.db.models import Q, Prefetch, OuterRef
class ClientListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for clients"""
    model = CustomUser
    template_name = 'estate/users/client_list.html'
    permission_required = 'auth.view_user'
    context_object_name = 'clients'
    paginate_by = 20

    def get_queryset(self):
        queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).select_related('referred_by').order_by('id')

        # Apply filters
        form = ClientFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(first_name__icontains=search_term) |
                    Q(last_name__icontains=search_term) |
                    Q(email__icontains=search_term) |
                    Q(company_name__icontains=search_term) |
                    Q(contact__icontains=search_term)
                )

            if data.get('client_category'):
                queryset = queryset.filter(client_category=data['client_category'])

            if data.get('client_status'):
                queryset = queryset.filter(client_status=data['client_status'])

            if data.get('has_contract') == 'yes':
                queryset = queryset.exclude(client_contract='')
            elif data.get('has_contract') == 'no':
                queryset = queryset.filter(client_contract='')

            if data.get('created_date_from'):
                queryset = queryset.filter(date_joined__gte=data['created_date_from'])

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = ClientFilterForm(self.request.GET)

        # Add statistics
        clients = self.get_queryset()
        context['clients'] = clients
        context['total_clients'] = clients.count()
        context['active_clients'] = clients.filter(client_status='active').count()
        context['corporate_clients'] = clients.filter(client_category='corporate').count()
        context['vip_clients'] = clients.filter(client_category='vip').count()

        # Add units count for each client in the list
        context['client_units_dict'] = {
            client.id: ProjectUnit.objects.filter(client=client).count() 
            for client in clients
        }

        return context


# In views.py - Add a ClientDetailView
class ClientDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for client"""
    model = CustomUser
    template_name = 'estate/users/client_detail.html'
    permission_required = 'auth.view_user'
    context_object_name = 'client'

    def get_object(self):
        """Override to ensure we get the correct client by PK"""
        pk = self.kwargs.get('pk')
        try:
            client = CustomUser.objects.get(pk=pk, is_client=True)
            return client
        except CustomUser.DoesNotExist:
            raise Http404("Client not found")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related data
        client = self.object

        # Get units owned by this client
        context['client_units'] = ProjectUnit.objects.filter(
            client=client
        ).select_related('project')

        # Get manual payment requests for this client
        context['payment_requests'] = ManualPaymentRequest.objects.filter(
            client=client
        ).order_by('-created_at')

        # Get payments made by this client
        context['client_payments'] = UnitPayment.objects.filter(
            unit__in=context['client_units']
        ).order_by('-payment_date')

        # Get referred clients
        context['referred_clients'] = CustomUser.objects.filter(
            referred_by=client,
            is_client=True
        ).count()

        return context


# In views/manual_payment_views.py - Add this view
class GetUnitDetailsView(LoginRequiredMixin, View):
    """AJAX view to get unit details"""

    def get(self, request):
        unit_id = request.GET.get('unit_id')

        try:
            unit = ProjectUnit.objects.select_related('project').get(id=unit_id)

            # Get client info if available
            client_info = {}
            if unit.client_email:
                try:
                    client = CustomUser.objects.get(email=unit.client_email, is_client=True)
                    client_info = {
                        'id': client.id,
                        'name': client.get_full_name(),
                        'email': client.email
                    }
                except CustomUser.DoesNotExist:
                    pass

            return JsonResponse({
                'success': True,
                'unit': {
                    'id': unit.id,
                    'unit_number': unit.unit_number,
                    'base_price': float(unit.base_price),
                    'project_id': unit.project.id,
                    'project_name': unit.project.name,
                },
                'client': client_info
            })

        except ProjectUnit.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Unit not found'
            })


class PaymentScheduleCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for payment schedules"""
    model = PaymentSchedule
    form_class = PaymentScheduleForm  # Use the fixed form
    template_name = 'estate/payments/paymentschedule_form.html'
    permission_required = 'estate.can_manage_payment_schedules'
    success_url = reverse_lazy('paymentschedule_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, 'Payment schedule created successfully!')
        return super().form_valid(form)


@require_GET
def get_client_units(request, client_id):
    """Get units purchased by a specific client (AJAX endpoint)"""
    try:
        units = ProjectUnit.objects.filter(
            client_id=client_id,
            status__in=['sold', 'reserved']
        ).select_related('project').order_by('unit_number')

        units_data = [
            {
                'id': unit.id,
                'text': f"{unit.unit_number} - {unit.project.name} ({unit.get_status_display()})",
                'project_name': unit.project.name,
                'unit_number': unit.unit_number,
                'status': unit.status
            }
            for unit in units
        ]

        return JsonResponse({
            'success': True,
            'units': units_data
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


# Also update the existing GeneratePaymentScheduleView to handle form submission
class GeneratePaymentScheduleView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Generate payment schedule based on unit purchase"""
    permission_required = 'estate.can_generate_payment_schedules'

    def get(self, request, unit_id, client_id):
        unit = get_object_or_404(ProjectUnit, pk=unit_id)
        client = get_object_or_404(CustomUser, pk=client_id, is_client=True)

        # Check if unit already has a payment plan
        if not unit.payment_plan:
            messages.error(request, 'Unit does not have a payment plan selected')
            return redirect('unit_detail', pk=unit_id)

        # Check if schedule already exists
        existing_schedules = PaymentSchedule.objects.filter(unit=unit, client=client)
        if existing_schedules.exists():
            messages.warning(request, 'Payment schedule already exists for this client and unit')
            return redirect('unit_detail', pk=unit_id)

        # Generate schedule
        generator = PaymentScheduleGenerator(unit, client, unit.payment_plan)
        schedules = generator.generate_schedule()

        messages.success(request, f'Generated {len(schedules)} payment schedules for {client.get_full_name()}')
        return redirect('paymentschedule_list')

    def post(self, request, unit_id, client_id):
        # Handle form submission with custom parameters
        unit = get_object_or_404(ProjectUnit, pk=unit_id)
        client = get_object_or_404(CustomUser, pk=client_id, is_client=True)

        start_date = request.POST.get('start_date')
        interval_days = int(request.POST.get('interval_days', 30))
        num_installments = int(request.POST.get('num_installments', 8))

        # Parse start date
        from django.utils.dateparse import parse_date
        if start_date:
            start_date = parse_date(start_date)
        else:
            from django.utils import timezone
            start_date = timezone.now().date()

        # Generate schedule with custom parameters
        generator = PaymentScheduleGenerator(unit, client, unit.payment_plan)
        schedules = generator.generate_schedule(start_date, interval_days, num_installments)

        messages.success(request, f'Generated {len(schedules)} payment schedules for {client.get_full_name()}')
        return redirect('paymentschedule_list')


class CreatePaymentRequestFromScheduleView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Create payment request from schedule"""
    permission_required = 'estate.can_send_payment_requests'

    def post(self, request, schedule_id):
        schedule = get_object_or_404(PaymentSchedule, pk=schedule_id)

        if not schedule.can_create_payment_request():
            messages.warning(request, 'Cannot create payment request for this schedule')
            return redirect('paymentschedule_list')

        # Create payment request
        payment_request = schedule.create_payment_request(created_by=request.user)

        if payment_request:
            messages.success(request, f'Payment request created: {payment_request.reference_number}')
        else:
            messages.error(request, 'Failed to create payment request')

        return redirect('paymentschedule_list')


class ClientPaymentScheduleView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """View client's payment schedules"""
    model = CustomUser
    template_name = 'estate/payments/client_schedules.html'
    permission_required = 'estate.can_view_payment_plans'
    context_object_name = 'client'

    def get_queryset(self):
        return CustomUser.objects.filter(is_client=True, is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        client = self.get_object()

        # Get client's payment schedules
        schedules = PaymentSchedule.objects.filter(client=client).select_related(
            'unit', 'unit__project', 'payment_request'
        ).order_by('due_date')

        # Group by unit
        schedules_by_unit = {}
        for schedule in schedules:
            unit_key = schedule.unit.id
            if unit_key not in schedules_by_unit:
                schedules_by_unit[unit_key] = {
                    'unit': schedule.unit,
                    'schedules': [],
                    'total_amount': 0,
                    'paid_amount': 0,
                    'pending_amount': 0
                }

            schedules_by_unit[unit_key]['schedules'].append(schedule)
            schedules_by_unit[unit_key]['total_amount'] += schedule.amount

            if schedule.status == 'paid':
                schedules_by_unit[unit_key]['paid_amount'] += schedule.amount
            else:
                schedules_by_unit[unit_key]['pending_amount'] += schedule.amount

        context['schedules_by_unit'] = schedules_by_unit
        context['total_schedules'] = schedules.count()

        # Calculate totals
        context['total_amount'] = sum(item['total_amount'] for item in schedules_by_unit.values())
        context['paid_amount'] = sum(item['paid_amount'] for item in schedules_by_unit.values())
        context['pending_amount'] = sum(item['pending_amount'] for item in schedules_by_unit.values())

        return context


# In views.py - Update the PaymentScheduleDetailView
class PaymentScheduleDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for payment schedules"""
    model = PaymentSchedule
    template_name = 'estate/payments/paymentschedule_detail.html'
    permission_required = 'estate.can_view_payment_schedules'
    context_object_name = 'schedule'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        schedule = self.get_object()

        # Add today's date for timeline comparison
        from django.utils import timezone
        context['today'] = timezone.now().date()

        return context


class PaymentScheduleListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for payment schedules"""
    model = PaymentSchedule
    template_name = 'estate/payments/paymentschedule_list.html'
    permission_required = 'estate.can_view_payment_plans'
    context_object_name = 'schedules'
    paginate_by = 20

    def get_queryset(self):
        queryset = PaymentSchedule.objects.select_related(
            'unit', 'client', 'unit__project', 'payment_request'
        ).order_by('due_date', 'unit__unit_number')

        # Apply filters
        client_id = self.request.GET.get('client')
        project_id = self.request.GET.get('project')
        unit_id = self.request.GET.get('unit')
        floor = self.request.GET.get('floor')
        status = self.request.GET.get('status')
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')

        if client_id:
            queryset = queryset.filter(client_id=client_id)

        if project_id:
            queryset = queryset.filter(unit__project_id=project_id)

        if unit_id:
            queryset = queryset.filter(unit_id=unit_id)

        if floor:
            queryset = queryset.filter(unit__floor_number=floor)

        if status:
            queryset = queryset.filter(status=status)

        if date_from:
            queryset = queryset.filter(due_date__gte=date_from)

        if date_to:
            queryset = queryset.filter(due_date__lte=date_to)

        # Add is_overdue annotation for template
        from django.utils import timezone
        from django.db.models import Case, When, Value, BooleanField

        today = timezone.now().date()
        queryset = queryset.annotate(
            is_overdue=Case(
                When(
                    due_date__lt=today,
                    status__in=['pending', 'upcoming', 'due'],
                    then=Value(True)
                ),
                default=Value(False),
                output_field=BooleanField()
            )
        )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get filter values
        client_id = self.request.GET.get('client', '')
        project_id = self.request.GET.get('project', '')
        unit_id = self.request.GET.get('unit', '')

        # Add filter options based on current filters
        if client_id:
            # If client is selected, only show their projects and units
            context['clients'] = CustomUser.objects.filter(
                id=client_id, is_client=True, is_active=True
            )
            context['projects'] = Project.objects.filter(
                units__client_id=client_id,
                is_active=True
            ).distinct().order_by('name')
            context['units'] = ProjectUnit.objects.filter(
                client_id=client_id,
                payment_schedules__isnull=False
            ).distinct().order_by('unit_number')
        elif project_id:
            # If project is selected, show all clients with units in this project
            context['clients'] = CustomUser.objects.filter(
                purchased_units__project_id=project_id,
                is_client=True,
                is_active=True
            ).distinct().order_by('first_name', 'last_name')
            context['projects'] = Project.objects.filter(
                id=project_id, is_active=True
            )
            context['units'] = ProjectUnit.objects.filter(
                project_id=project_id,
                payment_schedules__isnull=False
            ).distinct().order_by('unit_number')
        else:
            # No filters selected, show all options
            context['clients'] = CustomUser.objects.filter(
                is_client=True, is_active=True
            ).order_by('first_name', 'last_name')
            context['projects'] = Project.objects.filter(
                is_active=True
            ).order_by('name')
            context['units'] = ProjectUnit.objects.filter(
                payment_schedules__isnull=False
            ).distinct().order_by('unit_number')

        context['status_choices'] = PaymentSchedule.PAYMENT_STATUS_CHOICES

        # Get filter values for template
        context['filter_client'] = client_id
        context['filter_project'] = project_id
        context['filter_unit'] = unit_id
        context['filter_floor'] = self.request.GET.get('floor', '')
        context['filter_status'] = self.request.GET.get('status', '')
        context['filter_date_from'] = self.request.GET.get('date_from', '')
        context['filter_date_to'] = self.request.GET.get('date_to', '')

        # Calculate statistics
        queryset = self.get_queryset()
        context['total_amount'] = queryset.aggregate(total=Sum('amount'))['total'] or 0
        context['paid_amount'] = queryset.filter(status='paid').aggregate(total=Sum('amount'))['total'] or 0
        context['pending_amount'] = queryset.filter(
            status__in=['pending', 'upcoming', 'due']
        ).aggregate(total=Sum('amount'))['total'] or 0
        context['overdue_count'] = queryset.filter(
            due_date__lt=timezone.now().date(),
            status__in=['pending', 'upcoming', 'due']
        ).count()

        # Add counts for badges
        context['total_count'] = queryset.count()
        context['paid_count'] = queryset.filter(status='paid').count()
        context['pending_count'] = queryset.filter(status__in=['pending', 'upcoming', 'due']).count()

        return context


class BulkPaymentScheduleView(LoginRequiredMixin, PermissionRequiredMixin, FormView):
    """View for bulk generating payment schedules"""
    template_name = 'estate/manual_payments/paymentschedule_bulk.html'
    form_class = BulkPaymentScheduleForm
    permission_required = 'estate.can_manage_manual_payments'

    def form_valid(self, form):
        payment_plan = form.cleaned_data['payment_plan']
        project = form.cleaned_data['project']
        units = form.cleaned_data['units']
        client = form.cleaned_data['client']
        use_floor_completion = form.cleaned_data['use_floor_completion']
        generate_advance_only = form.cleaned_data['generate_advance_only']

        created_count = 0
        error_count = 0

        for unit in units:
            try:
                # Create schedule generator
                schedule_generator = PaymentScheduleGenerator.objects.create(
                    payment_plan=payment_plan,
                    project=project,
                    unit=unit,
                    client=client,
                    total_payment_stages=payment_plan.default_total_stages,
                    advance_payment_stages=payment_plan.default_advance_stages,
                    remaining_payment_stages=payment_plan.get_remaining_stages_count(project),
                    use_floor_completion=use_floor_completion,
                    use_task_triggers=False,
                    created_by=self.request.user
                )

                # Generate schedule
                if schedule_generator.generate_payment_schedule():
                    created_count += 1
                else:
                    error_count += 1

            except Exception as e:
                error_count += 1
                print(f"Error creating schedule for unit {unit}: {e}")

        if created_count > 0:
            messages.success(self.request, f'Successfully created {created_count} payment schedules!')

        if error_count > 0:
            messages.warning(self.request, f'Failed to create {error_count} payment schedules.')

        return redirect('payment_schedule_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add project filter for AJAX unit loading
        context['projects'] = Project.objects.filter(is_active=True).order_by('name')

        return context


class ClientRegistrationView(CreateView):
    """View for client self-registration"""
    model = CustomUser
    form_class = ClientRegistrationForm
    template_name = 'estate/users/client_register_standalone.html'
    success_url = reverse_lazy('client_registration_success')

    # No permission required - this is public registration
    # But we can add custom logic to control access

    def dispatch(self, request, *args, **kwargs):
        # Check if client registration is enabled in settings
        if not getattr(settings, 'ALLOW_CLIENT_REGISTRATION', True):
            messages.error(request, 'Client registration is currently disabled.')
            return redirect('login')

        # Redirect if user is already logged in
        if request.user.is_authenticated:
            messages.info(request, 'You are already logged in.')
            return redirect('dashboard')

        # Check if user has permission to register
        if not request.user.has_perm('estate.can_access_client_registration'):
            # For public registration, we can allow everyone
            # Or we can check against a custom setting
            pass

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        # Save the user instance first
        user = form.save(commit=False)

        # Set client-specific fields
        user.is_client = True
        user.is_active = True  # Auto-activate clients
        user.client_status = 'active'
        user.client_category = 'individual'

        # If no username provided, use email as username
        if not user.username and user.email:
            user.username = user.email

        # Generate referral code if not provided
        if not user.referral_code:
            import uuid
            user.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        # Save the user
        user.save()

        # Save the many-to-many fields if needed
        form.save_m2m()

        # Log the user in after registration
        login(self.request, user)

        # Assign default permissions to client
        self.assign_client_permissions(user)

        # Send welcome email
        self.send_welcome_email(user)

        messages.success(
            self.request,
            f'Welcome {user.first_name}! Your account has been created successfully.'
        )

        return super().form_valid(form)

    def assign_client_permissions(self, user):
        """Assign default permissions to new client"""
        try:
            # Get client-specific permissions
            from django.contrib.auth.models import Permission

            # Basic client permissions
            client_permissions = [
                'can_view_client_dashboard',
                'can_view_own_units',
                'can_view_own_payments',
                'can_update_own_profile',
                'can_view_client_documents',
            ]

            for perm_codename in client_permissions:
                try:
                    perm = Permission.objects.get(
                        codename=perm_codename,
                        content_type__app_label='estate'
                    )
                    user.user_permissions.add(perm)
                except Permission.DoesNotExist:
                    print(f"Permission {perm_codename} not found")

            # Optionally add client to a "Clients" group
            from django.contrib.auth.models import Group
            try:
                client_group, created = Group.objects.get_or_create(name='Clients')
                user.groups.add(client_group)
            except Exception as e:
                print(f"Error adding to group: {e}")

        except Exception as e:
            print(f"Error assigning permissions: {e}")

    def send_welcome_email(self, user):
        """Send welcome email to new client"""
        try:
            from django.core.mail import send_mail
            from django.template.loader import render_to_string
            from django.conf import settings

            subject = f'Welcome to {settings.SITE_NAME} - Your Account is Ready!'

            context = {
                'user': user,
                'site_name': settings.SITE_NAME or 'EstatePro',
                'login_url': self.request.build_absolute_uri(reverse('login')),
                'dashboard_url': self.request.build_absolute_uri(reverse('client_dashboard')),
            }

            html_message = render_to_string('estate/email/welcome_client.html', context)
            plain_message = f"""Welcome {user.first_name}!

Thank you for registering with {context['site_name']}. Your account has been created successfully.

You can now:
- View available properties
- Schedule property visits
- Track your payments
- Access exclusive client features

Login to your account: {context['login_url']}
Go to your dashboard: {context['dashboard_url']}

If you have any questions, please contact our support team.

Best regards,
{context['site_name']} Team
"""

            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=True,
            )
        except Exception as e:
            # Log error but don't crash the registration
            print(f"Error sending welcome email: {e}")


class AddNewClientView(CreateView):
    """View for admin/staff to register new clients"""
    model = CustomUser
    form_class = AddNewClientForm
    template_name = 'estate/users/client_form.html'
    success_url = reverse_lazy('client_list')

    def dispatch(self, request, *args, **kwargs):
        # For admin/staff registration, require authentication and permission
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to register a new client.')
            return redirect('login')

        # Optional: Check if user has permission to add clients
        # if not request.user.has_perm('estate.add_customuser'):
        #     messages.error(request, 'You do not have permission to add clients.')
        #     return redirect('dashboard')

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Register New Client'
        context['page_subtitle'] = 'Add a new client to the system'
        return context

    def form_valid(self, form):
        # Save the user instance first
        user = form.save(commit=False)

        # Set client-specific fields
        user.is_client = True
        user.is_active = True  # Auto-activate clients
        user.client_status = 'active'

        # Get client-specific fields from form
        user.client_category = form.cleaned_data.get('client_category', 'individual')
        user.client_notes = form.cleaned_data.get('client_notes', '')

        # Set client status
        client_status = form.cleaned_data.get('client_status', 'active')
        if client_status:
            user.client_status = client_status

        # If no username provided, use email as username
        if not user.username and user.email:
            user.username = user.email

        # Generate referral code if not provided
        if not user.referral_code:
            import uuid
            user.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        # Save the user
        user.save()

        # Save the many-to-many fields if needed
        form.save_m2m()

        # Don't log in the user (admin is registering client, not becoming client)
        # login(self.request, user)  # Removed for admin registration

        # Assign default permissions to client
        self.assign_client_permissions(user)

        # Send welcome email to client
        self.send_welcome_email(user)

        # Add success message
        messages.success(
            self.request,
            f'Client {user.first_name} {user.last_name} has been registered successfully.'
        )

        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(
            self.request,
            'Please correct the errors below.'
        )
        return super().form_invalid(form)

    def assign_client_permissions(self, user):
        """Assign default permissions to new client"""
        try:
            # Get client-specific permissions
            from django.contrib.auth.models import Permission

            # Basic client permissions
            client_permissions = [
                'can_view_client_dashboard',
                'can_view_own_units',
                'can_view_own_payments',
                'can_update_own_profile',
            ]

            for perm_codename in client_permissions:
                try:
                    perm = Permission.objects.get(
                        codename=perm_codename,
                        content_type__app_label='estate'
                    )
                    user.user_permissions.add(perm)
                except Permission.DoesNotExist:
                    print(f"Permission {perm_codename} not found")

            # Optionally add client to a "Clients" group
            from django.contrib.auth.models import Group
            try:
                client_group, created = Group.objects.get_or_create(name='Clients')
                user.groups.add(client_group)
            except Exception as e:
                print(f"Error adding to group: {e}")

        except Exception as e:
            print(f"Error assigning permissions: {e}")

    def send_welcome_email(self, user):
        """Send welcome email to new client"""
        try:
            from django.core.mail import send_mail
            from django.template.loader import render_to_string
            from django.conf import settings

            subject = f'Welcome to {settings.SITE_NAME or "EstatePro"} - Your Account is Ready!'

            context = {
                'user': user,
                'site_name': settings.SITE_NAME or 'EstatePro',
                'login_url': self.request.build_absolute_uri(reverse('login')),
                'dashboard_url': self.request.build_absolute_uri(reverse('client_dashboard')),
            }

            html_message = render_to_string('estate/email/welcome_client.html', context)
            plain_message = f"""Welcome {user.first_name}!

Thank you for registering with {context['site_name']}. Your account has been created successfully.

Your login credentials:
Username: {user.username}
Email: {user.email}

You can now:
- View available properties
- Schedule property visits
- Track your payments
- Access exclusive client features

Login to your account: {context['login_url']}
Go to your dashboard: {context['dashboard_url']}

If you have any questions, please contact our support team.

Best regards,
{context['site_name']} Team
"""

            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=html_message,
                fail_silently=True,
            )
        except Exception as e:
            # Log error but don't crash the registration
            print(f"Error sending welcome email: {e}")


class UpdateClientView(UpdateView):
    """View for updating existing client information"""
    model = CustomUser
    form_class = UpdateClientForm
    template_name = 'estate/users/client_update_form.html'
    success_url = reverse_lazy('client_list')
    context_object_name = 'client'

    def dispatch(self, request, *args, **kwargs):
        # For admin/staff update, require authentication
        if not request.user.is_authenticated:
            messages.error(request, 'Please login to update client information.')
            return redirect('login')

        # Get the client object
        self.object = self.get_object()

        # Ensure the user is a client
        if not self.object.is_client:
            messages.error(request, 'This user is not a client.')
            return redirect('ClientListView')

        # Optional: Check if user has permission to update clients
        # if not request.user.has_perm('estate.change_customuser'):
        #     messages.error(request, 'You do not have permission to update clients.')
        #     return redirect('dashboard')

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = f'Update Client: {self.object.get_full_name()}'
        context['page_subtitle'] = 'Edit client information'
        context['client'] = self.object
        return context

    def form_valid(self, form):
        # Get cleaned data
        cleaned_data = form.cleaned_data

        # Check if any fields were actually changed
        changed_fields = []
        for field_name, new_value in cleaned_data.items():
            if field_name in ['profile_picture', 'id_document', 'client_contract', 'other_documents']:
                # For file fields, check if a new file was uploaded
                if new_value:
                    changed_fields.append(field_name)
            else:
                old_value = getattr(self.object, field_name, None)
                if old_value != new_value and new_value not in [None, '']:
                    changed_fields.append(field_name)

        # Save the form
        response = super().form_valid(form)

        # Add success message with details
        if changed_fields:
            fields_list = ', '.join(changed_fields[:5])  # Show first 5 fields
            if len(changed_fields) > 5:
                fields_list += f' and {len(changed_fields) - 5} more'

            messages.success(
                self.request,
                f'Client {self.object.get_full_name()} updated successfully. '
                f'Updated fields: {fields_list}'
            )
        else:
            messages.info(
                self.request,
                f'No changes were made to client {self.object.get_full_name()}.'
            )

        return response

    def form_invalid(self, form):
        messages.error(
            self.request,
            'Please correct the errors below.'
        )
        return super().form_invalid(form)

    def get_success_url(self):
        # Optionally redirect to client detail page instead of list
        # return reverse('client_detail', kwargs={'pk': self.object.pk})
        return super().get_success_url()


class ClientRegistrationSuccessView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Success page after client registration"""
    template_name = 'estate/users/client_registration_success.html'
    permission_required = 'estate.can_view_client_dashboard'

    def get(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.warning(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().get(request, *args, **kwargs)


class ClientProfileView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """View for clients to update their profile"""
    model = CustomUser
    form_class = ClientUpdateForm
    template_name = 'estate/users/client_profile.html'
    success_url = reverse_lazy('client_profile')
    permission_required = 'estate.can_update_own_profile'

    def get_object(self, queryset=None):
        user = self.request.user
        # Ensure user can only edit their own profile
        if queryset is None:
            queryset = self.get_queryset()
        return get_object_or_404(queryset, id=user.id, is_client=True)

    def get_queryset(self):
        # Only allow clients to access their own profile
        return CustomUser.objects.filter(id=self.request.user.id, is_client=True)

    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Add client-specific data
        context['is_client'] = user.is_client
        context['client_category'] = user.client_category
        context['client_status'] = user.client_status

        # Add related data
        context['client_units'] = ProjectUnit.objects.filter(
            Q(client_name__icontains=user.first_name) |
            Q(client_email=user.email)
        ).select_related('project')

        context['payment_requests'] = ManualPaymentRequest.objects.filter(
            client=user
        ).order_by('-created_at')[:5]

        return context

    def form_valid(self, form):
        messages.success(self.request, 'Your profile has been updated successfully!')
        return super().form_valid(form)


# Complete fixed ClientDashboardView with better debugging

class ClientDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Dashboard for clients - Fixed calculations"""
    template_name = 'estate/clients/dashboard.html'
    permission_required = 'estate.can_view_client_dashboard'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.now().date()

        # Get client's units - Simple and direct filtering by client_id
        client_units = ProjectUnit.objects.filter(
            client=user  # Direct client_id filtering
        ).select_related('project').order_by('-created_at')

        # Get ALL manual payment requests for this client
        all_payment_requests = ManualPaymentRequest.objects.filter(
            client=user
        ).select_related('unit', 'project')

        # CORRECTED: Calculate TOTAL PAID amount ONLY from paid/partially_paid ManualPaymentRequest
        total_paid = Decimal('0')

        # Calculate total paid from paid/partially_paid payment requests
        paid_requests = all_payment_requests.filter(
            status__in=['paid', 'partially_paid']
        )

        for payment in paid_requests:
            # Calculate amount for this payment
            if payment.collected_amount > 0:
                amount = payment.collected_amount
            elif payment.amount_paid > 0:
                amount = payment.amount_paid
            elif payment.status == 'paid':
                amount = payment.amount
            else:
                amount = Decimal('0')

            total_paid += amount

        # Calculate totals - use base_price for consistency with table display
        total_units = client_units.count()
        total_investment = sum(unit.base_price for unit in client_units if unit.base_price)

        # Calculate payment progress percentage (same as your original calculation)
        if total_investment > 0:
            payment_progress = (total_paid / total_investment) * 100
        else:
            payment_progress = Decimal('0')

        # Get PENDING payment requests for display
        payment_requests = all_payment_requests.filter(
            status__in=['pending', 'sent', 'overdue']
        ).order_by('original_due_date')[:5]

        # Get recent paid payments for display
        recent_paid_payments = all_payment_requests.filter(
            status__in=['paid', 'partially_paid']
        ).order_by('-collected_date', '-created_at')[:10]

        # CORRECTED: Pre-calculate payment totals for each unit
        client_units_with_payments = []
        for unit in client_units:  # Remove [:5] limit to show ALL units
            # Get payment requests specifically for this unit
            unit_payment_requests = all_payment_requests.filter(
                unit=unit,
                status__in=['paid', 'partially_paid']
            )

            # Calculate total paid for this unit using the SAME logic as above
            unit_total_paid = Decimal('0')
            for payment in unit_payment_requests:
                # Use the same calculation logic
                if payment.collected_amount > 0:
                    amount = payment.collected_amount
                elif payment.amount_paid > 0:
                    amount = payment.amount_paid
                elif payment.status == 'paid':
                    amount = payment.amount
                else:
                    amount = Decimal('0')

                unit_total_paid += amount

            # Calculate percentage for this unit
            if unit.base_price and unit.base_price > 0:
                unit_payment_percentage = (unit_total_paid / unit.base_price) * 100
            else:
                unit_payment_percentage = Decimal('0')

            client_units_with_payments.append({
                'unit': unit,
                'total_paid': unit_total_paid,
                'payment_percentage': unit_payment_percentage,
            })

        # Get payment schedules
        payment_schedule_items = PaymentSchedule.objects.filter(
            client=user,
            unit__in=client_units
        ).select_related('unit').order_by('due_date')[:10]

        # Additional calculations
        sold_units_count = client_units.filter(status='sold').count()
        available_units_count = client_units.filter(status='available').count()

        overdue_payments_count = all_payment_requests.filter(
            original_due_date__lt=today,
            status__in=['pending', 'sent']
        ).count()

        upcoming_schedules = PaymentSchedule.objects.filter(
            client=user,
            due_date__gte=today,
            status__in=['pending', 'upcoming']
        ).order_by('due_date')[:5]

        upcoming_payments_count = PaymentSchedule.objects.filter(
            client=user,
            due_date__gte=today,
            status__in=['pending', 'upcoming']
        ).count()

        context.update({
            'client_units_with_payments': client_units_with_payments,
            'payment_requests': payment_requests,
            'recent_payments': recent_paid_payments,
            'payment_schedule_items': payment_schedule_items,
            'upcoming_schedules': upcoming_schedules,
            'total_units': total_units,
            'total_investment': total_investment,
            'total_paid': total_paid,
            'balance_due': max(Decimal('0'), total_investment - total_paid),
            'sold_units_count': sold_units_count,
            'available_units_count': available_units_count,
            'overdue_payments_count': overdue_payments_count,
            'upcoming_payments_count': upcoming_payments_count,
            'avg_unit_price': total_investment / total_units if total_units > 0 else Decimal('0'),
            'payment_progress': payment_progress,
            'today': today,
        })

        return context


class ClientPaymentHistoryView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Client Payment History - All paid payments"""
    template_name = 'estate/clients/payment_history.html'
    permission_required = 'estate.can_view_client_dashboard'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        user = self.request.user

        # Check if this is an export request
        if self.request.GET.get('export'):
            # For export, get all payments without pagination
            return self._get_all_payments(user)
        else:
            # Regular view with pagination
            return self._get_all_payments(user)

    def _get_all_payments(self, user):
        """Get all payments for the user"""
        # Get all paid payment requests for this client
        paid_requests = ManualPaymentRequest.objects.filter(
            client=user,
            status__in=['paid', 'partially_paid']
        ).select_related('unit', 'unit__project', 'project').order_by('-collected_date', '-created_at')

        # Get actual payments from UnitPayment
        unit_payments = UnitPayment.objects.filter(
            unit__client=user
        ).select_related('unit', 'unit__project').order_by('-payment_date')

        # Combine and sort by date
        all_payments = list(paid_requests) + list(unit_payments)

        # Sort by date (most recent first)
        def get_payment_date(payment):
            if hasattr(payment, 'collected_date') and payment.collected_date:
                return payment.collected_date
            elif hasattr(payment, 'payment_date'):
                return payment.payment_date
            elif hasattr(payment, 'created_at'):
                return payment.created_at.date()
            return timezone.now().date()

        all_payments.sort(key=get_payment_date, reverse=True)
        
        # Apply filters if any
        all_payments = self._apply_filters(all_payments, user)
        
        return all_payments

    def _apply_filters(self, payments, user):
        """Apply date and type filters to payments"""
        # Date range filter
        date_range = self.request.GET.get('date_range')
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        payment_type = self.request.GET.get('payment_type')
        property_id = self.request.GET.get('property')
        sort = self.request.GET.get('sort', 'newest')

        filtered_payments = payments

        # Apply date range filter
        if date_range == 'custom' and start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                def is_in_date_range(payment):
                    payment_date = None
                    if hasattr(payment, 'collected_date') and payment.collected_date:
                        payment_date = payment.collected_date
                    elif hasattr(payment, 'payment_date'):
                        payment_date = payment.payment_date
                    elif hasattr(payment, 'created_at'):
                        payment_date = payment.created_at.date()
                    
                    return payment_date and start <= payment_date <= end if payment_date else False
                
                filtered_payments = [p for p in filtered_payments if is_in_date_range(p)]
                
            except (ValueError, TypeError):
                pass
        elif date_range and date_range != 'all' and date_range != 'custom':
            today = timezone.now().date()
            if date_range == 'today':
                start_date = today
                end_date = today
            elif date_range == 'week':
                start_date = today - timedelta(days=today.weekday())
                end_date = start_date + timedelta(days=6)
            elif date_range == 'month':
                start_date = today.replace(day=1)
                end_date = (start_date + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            elif date_range == 'year':
                start_date = today.replace(month=1, day=1)
                end_date = today.replace(month=12, day=31)
            
            if start_date and end_date:
                def is_in_date_range(payment):
                    payment_date = None
                    if hasattr(payment, 'collected_date') and payment.collected_date:
                        payment_date = payment.collected_date
                    elif hasattr(payment, 'payment_date'):
                        payment_date = payment.payment_date
                    elif hasattr(payment, 'created_at'):
                        payment_date = payment.created_at.date()
                    
                    return payment_date and start_date <= payment_date <= end_date if payment_date else False
                
                filtered_payments = [p for p in filtered_payments if is_in_date_range(p)]

        # Apply payment type filter
        if payment_type:
            filtered_payments = [
                p for p in filtered_payments 
                if hasattr(p, 'get_payment_type_display') and 
                p.get_payment_type_display() == payment_type
            ]

        # Apply property filter
        if property_id:
            try:
                property_id = int(property_id)
                filtered_payments = [
                    p for p in filtered_payments 
                    if hasattr(p, 'unit') and p.unit and p.unit.id == property_id
                ]
            except (ValueError, TypeError):
                pass

        # Apply sorting
        if sort == 'oldest':
            filtered_payments.reverse()
        elif sort == 'amount_high':
            filtered_payments.sort(key=lambda p: self._get_payment_amount(p), reverse=True)
        elif sort == 'amount_low':
            filtered_payments.sort(key=lambda p: self._get_payment_amount(p))

        return filtered_payments

    def _get_payment_amount(self, payment):
        """Helper to get payment amount"""
        if hasattr(payment, 'collected_amount') and payment.collected_amount:
            return float(payment.collected_amount)
        elif hasattr(payment, 'amount_paid') and payment.amount_paid:
            return float(payment.amount_paid)
        elif hasattr(payment, 'amount'):
            return float(payment.amount)
        return 0.0

    def get(self, request, *args, **kwargs):
        # Check if this is an export request
        if request.GET.get('export'):
            return self._handle_export(request)
        return super().get(request, *args, **kwargs)

    def _handle_export(self, request):
        """Handle export requests"""
        export_format = request.GET.get('export', 'csv')
        payments = self._get_all_payments(request.user)
        
        # Apply any filters from the export request
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        range_filter = request.GET.get('range')
        columns_param = request.GET.get('columns', 'date,reference,description,property,amount,type')
        
        # Apply date filtering
        if start_date and end_date:
            try:
                start = datetime.strptime(start_date, '%Y-%m-%d').date()
                end = datetime.strptime(end_date, '%Y-%m-%d').date()
                
                def is_in_date_range(payment):
                    payment_date = None
                    if hasattr(payment, 'collected_date') and payment.collected_date:
                        payment_date = payment.collected_date
                    elif hasattr(payment, 'payment_date'):
                        payment_date = payment.payment_date
                    elif hasattr(payment, 'created_at'):
                        payment_date = payment.created_at.date()
                    
                    return payment_date and start <= payment_date <= end if payment_date else False
                
                payments = [p for p in payments if is_in_date_range(p)]
            except (ValueError, TypeError):
                pass
        elif range_filter == 'year':
            today = timezone.now().date()
            start = today.replace(month=1, day=1)
            end = today.replace(month=12, day=31)
            
            def is_in_year(payment):
                payment_date = None
                if hasattr(payment, 'collected_date') and payment.collected_date:
                    payment_date = payment.collected_date
                elif hasattr(payment, 'payment_date'):
                    payment_date = payment.payment_date
                elif hasattr(payment, 'created_at'):
                    payment_date = payment.created_at.date()
                
                return payment_date and start <= payment_date <= end if payment_date else False
            
            payments = [p for p in payments if is_in_year(p)]
        elif range_filter == 'month':
            today = timezone.now().date()
            start = today.replace(day=1)
            end = (start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
            
            def is_in_month(payment):
                payment_date = None
                if hasattr(payment, 'collected_date') and payment.collected_date:
                    payment_date = payment.collected_date
                elif hasattr(payment, 'payment_date'):
                    payment_date = payment.payment_date
                elif hasattr(payment, 'created_at'):
                    payment_date = payment.created_at.date()
                
                return payment_date and start <= payment_date <= end if payment_date else False
            
            payments = [p for p in payments if is_in_month(p)]

        columns = columns_param.split(',') if columns_param else ['date', 'reference', 'description', 'property', 'amount', 'type']

        if export_format == 'csv':
            return self._export_csv(payments, columns)
        elif export_format == 'pdf':
            return self._export_pdf(payments, columns)
        elif export_format == 'print':
            return self._export_print(payments, columns)
        
        return redirect('client_payment_history')

    def _export_csv(self, payments, columns):
        """Export payments as CSV"""
        import csv
        from django.http import HttpResponse
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="payment_history_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
        
        writer = csv.writer(response)
        
        # Write headers
        headers = []
        header_map = {
            'date': 'Date',
            'reference': 'Reference Number',
            'description': 'Description',
            'property': 'Property',
            'amount': 'Amount (ETB)',
            'type': 'Payment Type'
        }
        
        for col in columns:
            if col in header_map:
                headers.append(header_map[col])
        writer.writerow(headers)
        
        # Write data
        for payment in payments:
            row = []
            for col in columns:
                if col == 'date':
                    if hasattr(payment, 'collected_date') and payment.collected_date:
                        row.append(payment.collected_date.strftime('%Y-%m-%d'))
                    elif hasattr(payment, 'payment_date'):
                        row.append(payment.payment_date.strftime('%Y-%m-%d'))
                    elif hasattr(payment, 'created_at'):
                        row.append(payment.created_at.strftime('%Y-%m-%d'))
                    else:
                        row.append('')
                elif col == 'reference':
                    row.append(payment.reference_number if hasattr(payment, 'reference_number') else f'#{payment.id}')
                elif col == 'description':
                    if hasattr(payment, 'title') and payment.title:
                        row.append(payment.title)
                    elif hasattr(payment, 'description') and payment.description:
                        row.append(payment.description)
                    else:
                        row.append(f'Payment #{payment.id}')
                elif col == 'property':
                    if hasattr(payment, 'unit') and payment.unit:
                        row.append(f"Unit {payment.unit.unit_number} - {payment.unit.project.name}")
                    elif hasattr(payment, 'project') and payment.project:
                        row.append(payment.project.name)
                    else:
                        row.append('')
                elif col == 'amount':
                    if hasattr(payment, 'collected_amount') and payment.collected_amount:
                        row.append(f"{payment.collected_amount:.2f}")
                    elif hasattr(payment, 'amount_paid') and payment.amount_paid:
                        row.append(f"{payment.amount_paid:.2f}")
                    elif hasattr(payment, 'amount'):
                        row.append(f"{payment.amount:.2f}")
                    else:
                        row.append('0.00')
                elif col == 'type':
                    if hasattr(payment, 'get_payment_type_display'):
                        row.append(payment.get_payment_type_display())
                    else:
                        row.append('Payment')
            writer.writerow(row)
        
        # Add summary row
        writer.writerow([])
        writer.writerow(['SUMMARY', '', '', '', '', ''])
        
        total_amount = sum(self._get_payment_amount(p) for p in payments)
        writer.writerow(['Total Payments:', len(payments), '', '', f'ETB {total_amount:.2f}', ''])
        
        return response

    def _export_pdf(self, payments, columns):
        """Export payments as PDF"""
        from django.http import HttpResponse
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.pdfgen import canvas
        import io
        
        # Create a file-like buffer to receive PDF data
        buffer = io.BytesIO()
        
        # Create the PDF object, using the buffer as its "file"
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
        elements = []
        
        # Styles
        styles = getSampleStyleSheet()
        title_style = styles['Heading1']
        normal_style = styles['Normal']
        
        # Title
        title = Paragraph(f"Payment History - {timezone.now().strftime('%B %d, %Y')}", title_style)
        elements.append(title)
        elements.append(Spacer(1, 0.25*inch))
        
        # Prepare table data
        header_map = {
            'date': 'Date',
            'reference': 'Reference',
            'description': 'Description',
            'property': 'Property',
            'amount': 'Amount (ETB)',
            'type': 'Type'
        }
        
        # Headers
        table_data = [[header_map.get(col, col) for col in columns]]
        
        # Data rows
        for payment in payments:
            row = []
            for col in columns:
                if col == 'date':
                    if hasattr(payment, 'collected_date') and payment.collected_date:
                        row.append(payment.collected_date.strftime('%Y-%m-%d'))
                    elif hasattr(payment, 'payment_date'):
                        row.append(payment.payment_date.strftime('%Y-%m-%d'))
                    elif hasattr(payment, 'created_at'):
                        row.append(payment.created_at.strftime('%Y-%m-%d'))
                    else:
                        row.append('')
                elif col == 'reference':
                    row.append(payment.reference_number if hasattr(payment, 'reference_number') else f'#{payment.id}')
                elif col == 'description':
                    if hasattr(payment, 'title') and payment.title:
                        row.append(payment.title[:50])
                    elif hasattr(payment, 'description') and payment.description:
                        row.append(payment.description[:50])
                    else:
                        row.append(f'Payment #{payment.id}')
                elif col == 'property':
                    if hasattr(payment, 'unit') and payment.unit:
                        row.append(f"Unit {payment.unit.unit_number}")
                    elif hasattr(payment, 'project') and payment.project:
                        row.append(payment.project.name[:30])
                    else:
                        row.append('')
                elif col == 'amount':
                    amount = 0
                    if hasattr(payment, 'collected_amount') and payment.collected_amount:
                        amount = payment.collected_amount
                    elif hasattr(payment, 'amount_paid') and payment.amount_paid:
                        amount = payment.amount_paid
                    elif hasattr(payment, 'amount'):
                        amount = payment.amount
                    row.append(f"ETB {amount:,.2f}")
                elif col == 'type':
                    if hasattr(payment, 'get_payment_type_display'):
                        row.append(payment.get_payment_type_display())
                    else:
                        row.append('Payment')
            table_data.append(row)
        
        # Add summary row
        total_amount = sum(self._get_payment_amount(p) for p in payments)
        table_data.append([])
        table_data.append(['', '', '', 'TOTAL:', f"ETB {total_amount:,.2f}", ''])
        table_data.append(['', '', '', 'COUNT:', str(len(payments)), ''])
        
        # Create table
        table = Table(table_data)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -3), colors.beige),
            ('GRID', (0, 0), (-1, -3), 1, colors.black),
            ('BACKGROUND', (2, -2), (-1, -1), colors.lightgrey),
            ('FONTNAME', (2, -2), (-1, -1), 'Helvetica-Bold'),
        ]))
        
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        
        # Get the value of the buffer
        pdf = buffer.getvalue()
        buffer.close()
        
        # Create response
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="payment_history_{timezone.now().strftime("%Y%m%d_%H%M%S")}.pdf"'
        response.write(pdf)
        
        return response

    def _export_print(self, payments, columns):
        """Return a print-friendly version"""
        context = {
            'payments': payments,
            'columns': columns,
            'export_date': timezone.now(),
            'total_amount': sum(self._get_payment_amount(p) for p in payments),
        }
        return render(self.request, 'estate/clients/payment_history_print.html', context)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Calculate totals using a simpler approach
        paid_requests = ManualPaymentRequest.objects.filter(
            client=user,
            status__in=['paid', 'partially_paid']
        )

        total_paid = Decimal('0')
        payment_type_totals = {}

        for payment in paid_requests:
            # Calculate amount for this payment
            if payment.collected_amount > 0:
                amount = payment.collected_amount
            elif payment.amount_paid > 0:
                amount = payment.amount_paid
            elif payment.status == 'paid':
                amount = payment.amount
            else:
                amount = Decimal('0')

            total_paid += amount

            # Group by payment type
            payment_type = payment.get_payment_type_display()
            if payment_type not in payment_type_totals:
                payment_type_totals[payment_type] = {
                    'count': 0,
                    'total': Decimal('0')
                }
            payment_type_totals[payment_type]['count'] += 1
            payment_type_totals[payment_type]['total'] += amount

        # Get all units for filter dropdown
        units = ProjectUnit.objects.filter(
            Q(client_email=user.email) |
            Q(client_name__icontains=user.first_name) |
            Q(client=user)
        ).select_related('project')

        # Convert to list for template
        payment_types = [
            {
                'payment_type': payment_type,
                'count': data['count'],
                'total': data['total']
            }
            for payment_type, data in payment_type_totals.items()
        ]

        # Sort by total amount (highest first)
        payment_types.sort(key=lambda x: x['total'], reverse=True)

        context.update({
            'total_paid': total_paid,
            'payment_count': paid_requests.count(),
            'payment_types': payment_types,
            'units': units,
            'today': timezone.now().date(),
        })

        return context


class ClientPaymentScheduleListView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Client Payment Schedule - Only non-collected payments"""
    template_name = 'estate/clients/payment_schedule.html'
    permission_required = 'estate.can_view_client_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.now().date()

        # Get client's units - Simple direct filtering
        client_units = ProjectUnit.objects.filter(
            client=user
        ).select_related('project')

        # Get ALL payment schedules (including paid ones) - order by sent status priority first
        payment_schedules = PaymentSchedule.objects.filter(
            client=user,
            unit__in=client_units
        ).select_related('unit', 'unit__project', 'payment_request').order_by(
            # First order by sent status (sent schedules first)
            Case(
                When(payment_request__status='sent', then=Value(0)),
                When(payment_request__status='paid', then=Value(1)),
                When(status='paid', then=Value(2)),
                When(status='completed', then=Value(3)),
                When(status='overdue', then=Value(4)),
                default=Value(5),
                output_field=IntegerField(),
            ),
            # Then order by due date
            'due_date'
        )

        # Get pending payment requests
        pending_requests = ManualPaymentRequest.objects.filter(
            client=user
        ).select_related('unit', 'project').order_by('original_due_date')

        # Calculate percentage for each schedule and check payment request status
        for schedule in payment_schedules:
            if schedule.unit and schedule.unit.base_price:
                schedule.percentage = (schedule.amount / schedule.unit.base_price) * 100
            else:
                schedule.percentage = 0
            
            # Check if linked payment request is paid
            if schedule.payment_request and schedule.payment_request.status == 'paid':
                schedule.actual_status = 'paid'
            elif schedule.status == 'completed':
                schedule.actual_status = 'completed'
            else:
                schedule.actual_status = schedule.status

        # Calculate percentage for payment requests
        for request in pending_requests:
            if request.unit and request.unit.base_price:
                request.percentage = (request.amount / request.unit.base_price) * 100
            else:
                request.percentage = 0

        # Find current schedule (one with 'sent' payment request or next due)
        current_schedule = None
        sent_schedules = []
        
        # First check for schedules with sent payment requests
        for schedule in payment_schedules:
            if schedule.payment_request and schedule.payment_request.status == 'sent':
                sent_schedules.append(schedule)
        
        # If no sent requests, find next due schedule
        if not sent_schedules:
            for schedule in payment_schedules:
                if schedule.status not in ['paid', 'completed']:
                    current_schedule = schedule
                    break

        context.update({
            'payment_schedules': payment_schedules,
            'pending_requests': pending_requests,
            'current_schedule': current_schedule,
            'sent_schedules': sent_schedules,
            'today': today,
        })

        return context


class ClientUpcomingPaymentsListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """Client Upcoming Payments Only"""
    template_name = 'estate/clients/upcoming_payments.html'
    permission_required = 'estate.can_view_client_dashboard'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        user = self.request.user
        today = timezone.now().date()

        # Get upcoming payment schedules (not paid, not overdue)
        upcoming_schedules = PaymentSchedule.objects.filter(
            client=user,
            status__in=['pending', 'upcoming', 'due'],
            due_date__gte=today
        ).select_related('unit', 'unit__project').order_by('due_date')

        # Get pending payment requests (not overdue)
        pending_requests = ManualPaymentRequest.objects.filter(
            client=user,
            status__in=['pending', 'sent'],
            original_due_date__gte=today
        ).select_related('unit', 'project').order_by('original_due_date')

        # Combine results - we need to annotate them to distinguish
        all_upcoming = []

        for schedule in upcoming_schedules:
            schedule.item_type = 'schedule'
            all_upcoming.append(schedule)

        for request in pending_requests:
            request.item_type = 'request'
            all_upcoming.append(request)

        # Sort by due date
        def get_due_date(item):
            if item.item_type == 'schedule':
                return item.due_date
            else:  # request
                return item.original_due_date

        all_upcoming.sort(key=get_due_date)
        return all_upcoming

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.now().date()

        # Calculate totals for the next 30 days
        thirty_days_later = today + timedelta(days=30)

        upcoming_30_days = PaymentSchedule.objects.filter(
            client=user,
            due_date__range=[today, thirty_days_later],
            status__in=['pending', 'upcoming', 'due']
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        pending_30_days = ManualPaymentRequest.objects.filter(
            client=user,
            original_due_date__range=[today, thirty_days_later],
            status__in=['pending', 'sent']
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0')

        total_30_days = upcoming_30_days + pending_30_days

        context.update({
            'today': today,
            'thirty_days_later': thirty_days_later,
            'total_30_days': total_30_days,
        })

        return context


class ClientUnitsView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for clients to see their units"""
    model = ProjectUnit
    template_name = 'estate/clients/my_units.html'
    context_object_name = 'units'
    permission_required = 'estate.can_view_own_units'
    paginate_by = 12

    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user
        # Clients can only see their own units - Simple direct filtering
        queryset = ProjectUnit.objects.filter(
            client=user  # Direct client_id filtering
        ).select_related('project', 'unit_type_ref', 'payment_plan').order_by('-created_at')

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Get all units for this client (without pagination) - separate query
        all_units = ProjectUnit.objects.filter(
            client=user  # Direct client_id filtering
        )

        # Calculate financial totals
        total_investment = Decimal('0')
        total_paid = Decimal('0')

        # Using aggregation for better performance
        from django.db.models import Sum, F
        financials = all_units.aggregate(
            total_investment=Sum(F('unit_area_sqft') * F('price_per_spft')),
            total_paid=Sum('total_paid')
        )

        total_investment = financials['total_investment'] or Decimal('0')
        total_paid = financials['total_paid'] or Decimal('0')
        balance_due = max(Decimal('0'), total_investment - total_paid)

        # Calculate payment progress for each unit in paginated set
        for unit in context['units']:
            if unit.base_price > 0:
                unit.payment_progress = (unit.total_paid / unit.base_price) * 100
            else:
                unit.payment_progress = 0

        # Calculate overall progress
        if total_investment > 0:
            overall_progress = (total_paid / total_investment) * 100
        else:
            overall_progress = 0

        # Get unique projects for filter - use a separate query
        project_ids = all_units.values('project_id').distinct()
        projects = Project.objects.filter(id__in=[item['project_id'] for item in project_ids])

        context.update({
            'total_investment': total_investment,
            'total_paid': total_paid,
            'balance_due': balance_due,
            'overall_progress': overall_progress,
            'projects': projects,
            'today': timezone.now().date(),
        })

        return context


# estate/views.py - Add this after ClientUnitsView

class ClientUnitDetailView2(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """View for clients to see detailed information about their unit"""
    model = ProjectUnit
    template_name = 'estate/clients/client_unit_detail.html'
    context_object_name = 'unit'
    permission_required = 'estate.can_view_own_units'

    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user
        # Clients can only see their own units
        return ProjectUnit.objects.filter(
            Q(client_email=user.email) |
            Q(client_name__icontains=user.first_name) |
            Q(client=user)
        ).select_related('project', 'unit_type_ref', 'payment_plan')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit = self.object

        # Add all media grouped by type
        context['all_media'] = unit.media.all().order_by('-is_featured', 'sequence')
        context['photos'] = unit.media.filter(media_type='photo').order_by('-is_featured', 'sequence')
        context['featured_photos'] = unit.media.filter(media_type='photo', is_featured=True).order_by('sequence')
        context['floor_plans'] = unit.media.filter(is_floor_plan=True).order_by('sequence')
        context['videos'] = unit.media.filter(media_type='video').order_by('sequence')
        context['documents'] = unit.media.filter(media_type='document').order_by('sequence')
        context['other_media'] = unit.media.filter(media_type='other').order_by('sequence')

        # Add amenities
        context['unit_amenities'] = unit.amenities.filter(is_available=True)
        context['amenities'] = context['unit_amenities']  # For backward compatibility

        # DIRECT VALUES - No conversion needed
        # unit_area_sqft field actually stores area in m² (misnamed)
        # price_per_spft field actually stores price per m² (misnamed)
        context['unit_area_m2'] = unit.unit_area_sqft  # Direct value - already in m²
        context['price_per_m2'] = unit.price_per_spft  # Direct value - already in m²
        
        # Keep these for backward compatibility
        context['unit_area_sqm'] = unit.unit_area_sqft
        context['price_per_sqm'] = unit.price_per_spft
        context['price_per_sqft'] = unit.price_per_spft

        # Get project features
        if unit.project.amenities:
            import json
            try:
                context['project_amenities'] = json.loads(unit.project.amenities)
            except:
                context['project_amenities'] = [a.strip() for a in unit.project.amenities.split(',') if a.strip()]
        else:
            context['project_amenities'] = []

        # Get featured media count
        context['featured_media_count'] = unit.media.filter(is_featured=True).count()
        context['total_media_count'] = unit.media.count()

        # Get payment progress
        if unit.base_price > 0:
            context['payment_progress'] = (unit.total_paid / unit.base_price) * 100
        else:
            context['payment_progress'] = 0

        # Get payment schedule
        context['payment_schedule'] = unit.get_payment_schedule()

        # Get related payment requests
        context['payment_requests'] = unit.payment_requests.all().order_by('-created_at')[:10]

        # Get actual payments
        context['actual_payments'] = unit.payments.all().order_by('-payment_date')[:10]

        # Get upcoming payments
        from django.utils import timezone
        today = timezone.now().date()
        context['upcoming_payments'] = unit.payment_schedules.filter(
            due_date__gte=today,
            status__in=['pending', 'upcoming', 'due']
        ).order_by('due_date')[:5]

        # Get client info (for display)
        context['client_info'] = {
            'name': unit.client_name or unit.client.get_full_name() if unit.client else 'Not assigned',
            'email': unit.client_email or unit.client.email if unit.client else 'Not available',
            'contact': unit.client_contact or unit.client.contact if unit.client else 'Not available'
        }

        # Add today's date for reference
        context['today'] = today

        return context


class ClientPaymentsView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for clients to see their payments"""
    model = UnitPayment
    template_name = 'estate/clients/my_payments.html'
    context_object_name = 'payments'
    permission_required = 'estate.can_view_own_payments'

    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user

        # Get client's units
        client_units = ProjectUnit.objects.filter(
            Q(client_email=user.email) |
            Q(client_name__icontains=user.first_name)
        )

        # Get payments for these units
        return UnitPayment.objects.filter(
            unit__in=client_units
        ).select_related('unit', 'unit__project').order_by('-payment_date')


# Simple test view to check client access
@login_required
def client_test_view(request):
    """Simple view to test client access"""
    if not request.user.is_client:
        messages.error(request, 'This page is for clients only.')
        return redirect('dashboard')
    
    return render(request, 'estate/client_test.html')

@login_required
def test_telegram_page(request):
    """Test page for Telegram integration"""
    return render(request, 'estate/test_telegram.html'), {
        'user': request.user,
        'is_client': request.user.is_client,
    }
class GeneratePaymentScheduleFormView(LoginRequiredMixin, PermissionRequiredMixin, FormView):
    """Initial form view for generating payment schedules"""
    template_name = 'estate/payments/generate_schedule_form.html'
    form_class = GeneratePaymentScheduleForm
    permission_required = 'estate.can_generate_payment_schedules'

    def form_valid(self, form):
        # Redirect to the actual generation view with the selected unit and client
        unit = form.cleaned_data['unit']
        client = form.cleaned_data['client']

        return redirect('generate_payment_schedule', unit_id=unit.id, client_id=client.id)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Generate Payment Schedule'
        context['page_subtitle'] = 'Create payment schedule for client and unit'
        return context


# In views.py - Add this AJAX view
class GetClientDetailsView(LoginRequiredMixin, View):
    """AJAX view to get client details"""

    def get(self, request, client_id):
        try:
            client = CustomUser.objects.get(id=client_id, is_client=True)

            return JsonResponse({
                'success': True,
                'client': {
                    'id': client.id,
                    'name': client.get_full_name(),
                    'first_name': client.first_name,
                    'last_name': client.last_name,
                    'email': client.email,
                    'contact': client.contact or '',
                    'secondary_phone': client.secondary_phone or '',
                    'whatsapp_number': client.whatsapp_number or '',
                    'company_name': client.company_name or '',
                    'address': client.get_full_address() or '',
                    'client_category': client.client_category or 'individual',
                }
            })
        except CustomUser.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Client not found'
            })


# In views.py - Add these AJAX views
class GetClientProjectsView(LoginRequiredMixin, View):
    """AJAX view to get projects for a specific client"""

    def get(self, request, client_id):
        try:
            client = CustomUser.objects.get(id=client_id, is_client=True)

            # Get projects where this client has purchased units
            projects = Project.objects.filter(
                units__client=client,
                is_active=True
            ).distinct().order_by('name')

            projects_data = [
                {'id': project.id, 'name': f"{project.name} ({project.code})"}
                for project in projects
            ]

            return JsonResponse({
                'success': True,
                'projects': projects_data
            })
        except CustomUser.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Client not found'
            })


class GetAllProjectsView(LoginRequiredMixin, View):
    """AJAX view to get all active projects"""

    def get(self, request):
        projects = Project.objects.filter(is_active=True).order_by('name')

        projects_data = [
            {'id': project.id, 'name': f"{project.name} ({project.code})"}
            for project in projects
        ]

        return JsonResponse({
            'success': True,
            'projects': projects_data
        })


class GetUnitsView(LoginRequiredMixin, View):
    """AJAX view to get units based on filters"""

    def get(self, request):
        client_id = request.GET.get('client_id')
        project_id = request.GET.get('project_id')

        units = ProjectUnit.objects.all()

        if client_id:
            units = units.filter(client_id=client_id)

        if project_id:
            units = units.filter(project_id=project_id)

        # Only show units with payment schedules
        units = units.filter(payment_schedules__isnull=False).distinct().order_by('unit_number')

        units_data = [
            {'id': unit.id, 'name': f"{unit.unit_number} - {unit.project.name}"}
            for unit in units
        ]

        return JsonResponse({
            'success': True,
            'units': units_data
        })


# In views.py - Add this view
class PaymentScheduleUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for payment schedules"""
    model = PaymentSchedule
    form_class = PaymentScheduleEditForm
    template_name = 'estate/payments/paymentschedule_edit.html'
    permission_required = 'estate.can_edit_payment_schedules'
    context_object_name = 'schedule'

    def get_success_url(self):
        messages.success(self.request, 'Payment schedule updated successfully!')
        return reverse('paymentschedule_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        schedule = self.get_object()

        # Add additional context
        context['page_title'] = f'Edit Payment Schedule #{schedule.schedule_number}'
        context['page_subtitle'] = f'Edit payment details for {schedule.client.get_full_name()}'
        context['can_update_status'] = self.request.user.has_perm('estate.can_update_payment_schedule_status')

        return context

    def form_valid(self, form):
        schedule = form.save(commit=False)

        # Calculate percentage if amount is changed
        if schedule.amount and schedule.unit.base_price > 0:
            schedule.percentage_of_total = (schedule.amount / schedule.unit.base_price) * 100

        # Check if payment request needs to be updated
        if schedule.payment_request:
            payment_request = schedule.payment_request
            old_amount = payment_request.amount

            # Update payment request if amount changed
            if schedule.amount != old_amount:
                payment_request.amount = schedule.amount
                payment_request.save()
                messages.info(self.request, f'Linked payment request amount updated to ${schedule.amount}')

        return super().form_valid(form)

    def dispatch(self, request, *args, **kwargs):
        schedule = self.get_object()

        # Check if schedule can be edited
        if not self.can_edit_schedule(schedule):
            messages.error(request, 'This payment schedule cannot be edited.')
            return redirect('paymentschedule_list')

        return super().dispatch(request, *args, **kwargs)

    def can_edit_schedule(self, schedule):
        """Check if schedule can be edited"""
        # Can edit if status is pending, upcoming, or due
        # Cannot edit if status is paid or cancelled
        return schedule.status in ['pending', 'upcoming', 'due']


# In views.py - Add this view
class PaymentScheduleUpdateStatusView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Quick update for payment schedule status"""
    permission_required = 'estate.can_update_payment_schedule_status'

    def post(self, request, pk):
        schedule = get_object_or_404(PaymentSchedule, pk=pk)
        new_status = request.POST.get('status')

        # Validate status
        valid_statuses = [choice[0] for choice in PaymentSchedule.PAYMENT_STATUS_CHOICES]

        if new_status not in valid_statuses:
            messages.error(request, 'Invalid status selected.')
            return redirect('paymentschedule_list')

        # Update status
        old_status = schedule.status
        schedule.status = new_status
        schedule.save()

        messages.success(request, f'Payment schedule status updated from {old_status} to {new_status}.')

        return redirect('paymentschedule_list')


# In views.py - Add ResendPaymentRequestView
class ResendPaymentRequestView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """View to resend payment request to client"""
    permission_required = 'estate.can_send_payment_requests'

    def post(self, request, pk):
        payment_request = get_object_or_404(ManualPaymentRequest, pk=pk)

        # Check if payment request can be resent
        if payment_request.status not in ['sent', 'pending']:
            messages.error(request, 'Cannot resend payment request in current status')
            return redirect('manual_payment_request_detail', pk=pk)

        # Get additional notes from request
        additional_notes = request.POST.get('additional_notes', '')

        # Resend email to client
        success = payment_request.send_to_client(request)

        if success:
            # Add notification about resend
            from django.utils import timezone
            payment_request.email_sent_date = timezone.now()
            payment_request.save(update_fields=['email_sent_date'])

            messages.success(request, f'Payment request resent to {payment_request.client.get_full_name()}')

            # Log the resend activity
            from .models import PaymentActivityLog
            PaymentActivityLog.objects.create(
                payment_request=payment_request,
                action='resent',
                user=request.user,
                notes=f"Payment request resent. Additional notes: {additional_notes}" if additional_notes else "Payment request resent"
            )
        else:
            messages.warning(request, 'Payment request saved but email could not be sent')

        return redirect('manual_payment_request_detail', pk=pk)


class ClientExploreProjectsView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for clients to explore available projects"""
    model = Project
    template_name = 'estate/clients/explore_projects.html'
    # Permission is now on CustomUser model, so we need to use app.model format:
    permission_required = 'estate.can_explore_projects'  # This should work now
    context_object_name = 'projects'
    paginate_by = 12

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        # Ensure only clients can access
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        # Show only active projects with available units
        queryset = Project.objects.filter(
            is_active=True,
            status__in=['active', 'planning'],
            units__status='available'
        ).distinct().order_by('-created_at')

        # Apply filters
        project_type = self.request.GET.get('project_type')
        location = self.request.GET.get('location')
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')

        if project_type and project_type != 'all':
            queryset = queryset.filter(project_type=project_type)

        if location:
            queryset = queryset.filter(
                Q(city__name__icontains=location) |
                Q(area__name__icontains=location) |
                Q(address__icontains=location)
            )

        if min_price:
            try:
                min_price_decimal = Decimal(min_price)
                # Filter projects where min unit price >= min_price
                queryset = queryset.filter(
                    units__base_price__gte=min_price_decimal,
                    units__status='available'
                ).distinct()
            except (ValueError, InvalidOperation):
                pass

        if max_price:
            try:
                max_price_decimal = Decimal(max_price)
                # Filter projects where max unit price <= max_price
                queryset = queryset.filter(
                    units__base_price__lte=max_price_decimal,
                    units__status='available'
                ).distinct()
            except (ValueError, InvalidOperation):
                pass

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Annotate projects with available and sold units count
        from django.db.models import Count, Case, When, IntegerField, F
        
        projects = context['projects']
        
        # Calculate available and sold units for each project
        for project in projects:
            # Get all units for this project
            total_units = project.units.all()
            available_units = total_units.filter(status='available').count()
            sold_units = total_units.filter(status='sold').count()
            
            # Add annotations to project object
            project.available_units = available_units
            project.sold_units = sold_units
        
        return context


class ClientProjectUnitsView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """View for clients to see units in a specific project"""
    model = Project
    template_name = 'estate/clients/project_units_new.html'
    permission_required = 'estate.can_explore_projects'  # Same permission
    context_object_name = 'project'

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        # Ensure only clients can access
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        # Only show active projects with available units
        return Project.objects.filter(
            is_active=True,
            status__in=['active', 'planning']
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project = self.get_object()

        # Get project photos for gallery
        context['project_photos'] = project.photos.all()

        return context


class ClientUnitDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detailed view of a unit for clients"""
    model = ProjectUnit
    template_name = 'estate/clients/unit_detail.html'
    permission_required = 'estate.can_view_unit_details'
    context_object_name = 'unit'

    @method_decorator(login_required)
    def dispatch(self, request, *args, **kwargs):
        # Ensure only clients can access
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')

        # Check if unit is available (clients can only view available units)
        unit = self.get_object()
        if unit.status != 'available':
            messages.error(request, 'This unit is not available for viewing.')
            return redirect('client_explore_projects')

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unit = self.get_object()

        # Add all media grouped by type
        context['all_media'] = unit.media.all().order_by('-is_featured', 'sequence')
        context['unit_photos'] = unit.media.filter(media_type='photo').order_by('-is_featured', 'sequence')
        context['featured_photos'] = unit.media.filter(media_type='photo', is_featured=True).order_by('sequence')
        context['floor_plans'] = unit.media.filter(is_floor_plan=True).order_by('sequence')
        context['unit_videos'] = unit.media.filter(media_type='video').order_by('sequence')
        context['documents'] = unit.media.filter(media_type='document').order_by('sequence')
        context['other_media'] = unit.media.filter(media_type='other').order_by('sequence')

        # Get unit amenities
        context['unit_amenities'] = unit.amenities.filter(is_available=True).order_by('name')
        # Keep 'amenities' for backward compatibility with template
        context['amenities'] = context['unit_amenities']

        # Get project amenities
        if unit.project.amenities:
            import json
            try:
                # Try to parse as JSON first
                context['project_amenities'] = json.loads(unit.project.amenities)
            except (json.JSONDecodeError, TypeError):
                # Fall back to comma-separated string
                context['project_amenities'] = [a.strip() for a in unit.project.amenities.split(',') if a.strip()]
        else:
            context['project_amenities'] = []

        # IMPORTANT: unit_area_sqft field actually stores area in m² (misnamed field)
        # So we use it directly as the area in m²
        context['unit_area_m2'] = unit.unit_area_sqft
        
        # IMPORTANT: price_per_spft field actually stores price per m² (misnamed field)
        # Use it directly as price per m²
        context['price_per_m2'] = unit.price_per_spft
        
        # Keep these for backward compatibility but they're the same values
        context['unit_area_sqm'] = unit.unit_area_sqft
        context['price_per_sqm'] = unit.price_per_spft
        context['price_per_sqft'] = unit.price_per_spft

        # Get featured media count
        context['featured_media_count'] = unit.media.filter(is_featured=True).count()
        context['total_media_count'] = unit.media.count()

        # Get payment progress (if applicable)
        if unit.base_price > 0:
            context['payment_progress'] = (unit.total_paid / unit.base_price) * 100
        else:
            context['payment_progress'] = 0

        # Get similar units in the same project
        context['similar_units'] = ProjectUnit.objects.filter(
            project=unit.project,
            status='available',
            unit_type_ref=unit.unit_type_ref
        ).exclude(id=unit.id)[:4]

        # Add today's date for reference
        from django.utils import timezone
        context['today'] = timezone.now().date()

        return context


# Update your ClientInterestFormView in views.py:

class ClientInterestFormView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Handle client interest form submission"""
    permission_required = 'estate.can_explore_projects'

    def post(self, request, unit_id):
        try:
            unit = ProjectUnit.objects.get(id=unit_id, status='available')
            client = request.user

            # Get form data
            message = request.POST.get('message', '').strip()
            contact_preference = request.POST.get('contact_preference', 'email')
            preferred_time = request.POST.get('preferred_time', '')
            additional_notes = request.POST.get('additional_notes', '')

            # Validate message
            if not message:
                return JsonResponse({
                    'success': False,
                    'error': 'Please enter a message.'
                })

            # Check for duplicate interest requests (last 24 hours)
            recent_interest = ClientInterestRequest.objects.filter(
                client=client,
                unit=unit,
                created_at__gte=timezone.now() - timedelta(hours=24)
            ).exists()

            if recent_interest:
                return JsonResponse({
                    'success': False,
                    'error': 'You have already expressed interest in this unit in the last 24 hours. Please wait or contact sales directly.'
                })

            # Create interest request
            interest_request = ClientInterestRequest.objects.create(
                unit=unit,
                client=client,
                message=message,
                contact_preference=contact_preference,
                preferred_time=preferred_time,
                additional_notes=additional_notes,
                status='pending',
            )

            # Auto-assign to sales agent if unit has one
            if unit.sales_agent:
                interest_request.assigned_to = unit.sales_agent
                interest_request.save()

            # Send email notification to sales team
            email_sent = interest_request.send_email_notification()


            return JsonResponse({
                'success': True,
                'message': 'Your interest has been registered. Our sales team will contact you soon.',
                'reference_number': interest_request.reference_number,
            })

        except ProjectUnit.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Unit not found or not available.'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': f'An error occurred: {str(e)}'
            })


class InterestRequestListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for interest requests (for sales staff)"""
    model = ClientInterestRequest
    template_name = 'estate/interest_requests/interest_list.html'
    permission_required = 'estate.can_view_interest_requests'  # This should work now
    context_object_name = 'interest_requests'
    paginate_by = 20

    def get_queryset(self):
        queryset = ClientInterestRequest.objects.select_related(
            'unit', 'client', 'unit__project', 'assigned_to'
        ).order_by('-created_at')

        # Filter by status
        status = self.request.GET.get('status')
        priority = self.request.GET.get('priority')
        assigned_to = self.request.GET.get('assigned_to')
        project_id = self.request.GET.get('project')

        if status and status != 'all':
            queryset = queryset.filter(status=status)

        if priority and priority != 'all':
            queryset = queryset.filter(priority=priority)

        if assigned_to and assigned_to != 'all':
            if assigned_to == 'me':
                queryset = queryset.filter(assigned_to=self.request.user)
            else:
                queryset = queryset.filter(assigned_to_id=assigned_to)

        if project_id:
            queryset = queryset.filter(unit__project_id=project_id)

        # For sales agents, only show assigned or unassigned requests
        if self.request.user.is_sales and not self.request.user.has_perm('estate.can_manage_interest_requests'):
            queryset = queryset.filter(
                Q(assigned_to=self.request.user) |
                Q(assigned_to__isnull=True)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter options
        context['status_choices'] = ClientInterestRequest.STATUS_CHOICES
        context['priority_choices'] = ClientInterestRequest.PRIORITY_CHOICES
        context['sales_agents'] = CustomUser.objects.filter(
            is_sales=True, is_active=True
        ).order_by('first_name')
        context['projects'] = Project.objects.filter(is_active=True)

        # Add statistics
        queryset = self.get_queryset()
        context['total_requests'] = queryset.count()
        context['pending_requests'] = queryset.filter(status='pending').count()
        context['urgent_requests'] = queryset.filter(is_urgent=True).count()
        context['my_requests'] = queryset.filter(assigned_to=self.request.user).count()

        return context


class InterestRequestDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for interest request"""
    model = ClientInterestRequest
    template_name = 'estate/interest_requests/interest_detail.html'
    permission_required = 'estate.can_view_interest_requests'
    context_object_name = 'interest_request'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        interest_request = self.get_object()

        # Add action form
        context['action_form'] = InterestActionForm(
            initial={'status': interest_request.status}
        )

        # Add sales agents for assignment
        context['sales_agents'] = CustomUser.objects.filter(
            is_sales=True, is_active=True
        ).order_by('first_name')

        return context


class InterestRequestUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update interest request status"""
    model = ClientInterestRequest
    form_class = InterestActionForm
    template_name = 'estate/interest_requests/interest_update.html'
    permission_required = 'estate.can_manage_interest_requests'

    def form_valid(self, form):
        interest_request = form.save(commit=False)

        # Update resolved_at if status is converted or rejected
        if interest_request.status in ['converted', 'rejected', 'spam']:
            interest_request.resolved_at = timezone.now()

        interest_request.save()

        messages.success(self.request, f'Interest request {interest_request.reference_number} updated successfully.')
        return redirect('interest_request_detail', pk=interest_request.pk)


class AssignInterestRequestView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Assign interest request to sales agent"""
    permission_required = 'estate.can_assign_interest_requests'

    def post(self, request, pk):
        interest_request = get_object_or_404(ClientInterestRequest, pk=pk)
        agent_id = request.POST.get('agent_id')

        if agent_id:
            try:
                agent = CustomUser.objects.get(id=agent_id, is_sales=True)
                interest_request.assigned_to = agent
                interest_request.save()

                messages.success(request, f'Request assigned to {agent.get_full_name()}')
            except CustomUser.DoesNotExist:
                messages.error(request, 'Invalid sales agent selected.')
        else:
            interest_request.assigned_to = None
            interest_request.save()
            messages.success(request, 'Assignment removed.')

        return redirect('interest_request_detail', pk=pk)


class SubContractorPaymentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for sub-contractor payments"""
    model = SubContractorPayment
    template_name = 'estate/subcontractor_payments/payment_list.html'
    permission_required = 'estate.can_view_subcontractor_payments'
    context_object_name = 'payments'
    paginate_by = 20

    def get_queryset(self):
        queryset = SubContractorPayment.objects.select_related(
            'project', 'project_unit', 'created_by'
        ).filter(is_active=True)

        # Apply filters
        form = SubContractorPaymentFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(sub_contractor_name__icontains=search_term) |
                    Q(work_description__icontains=search_term) |
                    Q(phone__icontains=search_term) |
                    Q(payment_reference__icontains=search_term) |
                    Q(notes__icontains=search_term)
                )

            if data.get('project'):
                queryset = queryset.filter(project=data['project'])

            if data.get('project_unit'):
                queryset = queryset.filter(project_unit=data['project_unit'])

            if data.get('service_type'):
                queryset = queryset.filter(service_type=data['service_type'])

            if data.get('status'):
                queryset = queryset.filter(status=data['status'])

            if data.get('start_date_from'):
                queryset = queryset.filter(start_date__gte=data['start_date_from'])

            if data.get('start_date_to'):
                queryset = queryset.filter(start_date__lte=data['start_date_to'])

            if data.get('end_date_from'):
                queryset = queryset.filter(end_date__gte=data['end_date_from'])

            if data.get('end_date_to'):
                queryset = queryset.filter(end_date__lte=data['end_date_to'])

        return queryset.order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = SubContractorPaymentFilterForm(self.request.GET)

        # Add summary statistics
        queryset = self.get_queryset()

        # Financial summary
        context['total_contract_amount'] = queryset.aggregate(total=Sum('contract_amount'))['total'] or 0
        context['total_paid_amount'] = queryset.aggregate(total=Sum('actual_paid_amount'))['total'] or 0
        context['total_balance_due'] = context['total_contract_amount'] - context['total_paid_amount']

        # Status counts
        context['status_counts'] = queryset.values('status').annotate(
            count=Count('id'),
            contract_total=Sum('contract_amount'),
            paid_total=Sum('actual_paid_amount')
        ).order_by('status')

        # Service type counts
        context['service_type_counts'] = queryset.values('service_type').annotate(
            count=Count('id')
        ).order_by('-count')

        # Overdue payments
        context['overdue_payments'] = queryset.filter(
            status='active',
            end_date__lt=timezone.now().date()
        ).count()

        # Recent payments (last 30 days)
        thirty_days_ago = timezone.now().date() - timedelta(days=30)
        context['recent_payments'] = queryset.filter(
            payment_date__gte=thirty_days_ago
        ).count()

        # Project summary
        context['project_summary'] = queryset.values(
            'project__name', 'project__code'
        ).annotate(
            count=Count('id'),
            total_contract=Sum('contract_amount'),
            total_paid=Sum('actual_paid_amount')
        ).order_by('-total_contract')

        return context


class SubContractorPaymentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for sub-contractor payments"""
    model = SubContractorPayment
    form_class = SubContractorPaymentForm
    template_name = 'subcontractor_payments/payment_form.html'
    permission_required = 'estate.can_manage_subcontractor_payments'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user

        messages.success(self.request, 'Sub-contractor payment record created successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('subcontractor_payment_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Create'

        # Add query parameters for pre-filling
        context['prefilled_project_id'] = self.request.GET.get('project', '')
        context['prefilled_unit_id'] = self.request.GET.get('unit', '')

        return context


class SubContractorPaymentUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for sub-contractor payments"""
    model = SubContractorPayment
    form_class = SubContractorPaymentForm
    template_name = 'subcontractor_payments/payment_form.html'
    permission_required = 'estate.can_manage_subcontractor_payments'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):

        messages.success(self.request, 'Sub-contractor payment record updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('subcontractor_payment_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Edit'
        return context


class SubContractorPaymentDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for sub-contractor payments"""
    model = SubContractorPayment
    template_name = 'subcontractor_payments/payment_detail.html'
    permission_required = 'estate.can_view_subcontractor_payments'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related payments for the same sub-contractor
        context['related_payments'] = SubContractorPayment.objects.filter(
            sub_contractor_name=self.object.sub_contractor_name
        ).exclude(pk=self.object.pk).order_by('-created_at')[:5]

        # Add project summary
        context['project_payments'] = SubContractorPayment.objects.filter(
            project=self.object.project
        ).exclude(pk=self.object.pk).order_by('-contract_amount')[:10]

        # Add financial timeline
        context['payment_history'] = [
            {
                'date': self.object.start_date,
                'event': 'Contract Started',
                'amount': self.object.contract_amount,
                'type': 'contract'
            }
        ]

        if self.object.actual_paid_amount > 0:
            context['payment_history'].append({
                'date': self.object.payment_date or self.object.updated_at.date(),
                'event': 'Payment Made',
                'amount': self.object.actual_paid_amount,
                'type': 'payment'
            })

        if self.object.end_date:
            context['payment_history'].append({
                'date': self.object.end_date,
                'event': 'Contract Ended',
                'amount': 0,
                'type': 'completion'
            })

        context['payment_history'].sort(key=lambda x: x['date'])

        return context


class SubContractorPaymentDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for sub-contractor payments"""
    model = SubContractorPayment
    template_name = 'subcontractor_payments/payment_confirm_delete.html'
    permission_required = 'estate.can_manage_subcontractor_payments'
    success_url = reverse_lazy('subcontractor_payment_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Sub-contractor payment record deleted successfully!')
        return super().delete(request, *args, **kwargs)


class SubContractorPaymentExportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export sub-contractor payments to CSV"""
    permission_required = 'estate.can_export_subcontractor_payments'

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="subcontractor_payments.csv"'

        writer = csv.writer(response)

        # Write headers
        writer.writerow([
            'ID', 'Sub-Contractor Name', 'Service Type', 'Phone',
            'Project', 'Project Unit', 'Work Description',
            'Contract Amount', 'Paid Amount', 'Balance Due',
            'Start Date', 'End Date', 'Status',
            'Payment Date', 'Payment Method', 'Payment Reference',
            'Created By', 'Created At', 'Updated At'
        ])

        # Apply filters
        form = SubContractorPaymentFilterForm(request.GET)
        if form.is_valid():
            queryset = SubContractorPayment.objects.select_related(
                'project', 'project_unit', 'created_by'
            ).filter(is_active=True)

            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(sub_contractor_name__icontains=search_term) |
                    Q(work_description__icontains=search_term)
                )

            if data.get('project'):
                queryset = queryset.filter(project=data['project'])

            if data.get('status'):
                queryset = queryset.filter(status=data['status'])

            if data.get('start_date_from'):
                queryset = queryset.filter(start_date__gte=data['start_date_from'])

            if data.get('start_date_to'):
                queryset = queryset.filter(start_date__lte=data['start_date_to'])

            # Write data
            for payment in queryset:
                writer.writerow([
                    payment.id,
                    payment.sub_contractor_name,
                    payment.get_service_type_display(),
                    payment.phone or '',
                    payment.project.name if payment.project else '',
                    payment.project_unit.unit_number if payment.project_unit else '',
                    payment.work_description or '',
                    payment.contract_amount,
                    payment.actual_paid_amount,
                    payment.balance_due,
                    payment.start_date,
                    payment.end_date,
                    payment.get_status_display(),
                    payment.payment_date or '',
                    payment.payment_method or '',
                    payment.payment_reference or '',
                    payment.created_by.get_full_name() if payment.created_by else '',
                    payment.created_at,
                    payment.updated_at
                ])

        return response


# In your views.py, update the get_units_by_project2 function:
def get_units_by_project2(request):
    """AJAX view to get units by project - FIXED"""
    project_id = request.GET.get('project_id')
    if project_id:
        try:
            units = ProjectUnit.objects.filter(
                project_id=project_id,
                status__in=['available', 'reserved', 'sold', 'under_construction', 'completed']  # Added more statuses
            ).values('id', 'unit_number', 'base_price')

            # Convert Decimal to string for JSON serialization
            units_list = []
            for unit in units:
                units_list.append({
                    'id': unit['id'],
                    'unit_number': unit['unit_number'],
                    'base_price': str(unit['base_price']) if unit['base_price'] else '0.00'
                })

            return JsonResponse(units_list, safe=False)
        except Exception as e:
            # print(f"Error loading units: {e}")  # Debug log
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse([], safe=False)


# Sales Team Views
class SalesTeamListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for sales teams"""
    model = SalesTeam
    template_name = 'estate/sales_teams/team_list.html'
    permission_required = 'estate.can_view_team_performance'
    context_object_name = 'teams'
    paginate_by = 20

    def get_queryset(self):
        queryset = SalesTeam.objects.select_related(
            'team_leader', 'created_by'
        ).prefetch_related('members')

        # Apply filters
        form = SalesTeamFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(name__icontains=search_term) |
                    Q(code__icontains=search_term) |
                    Q(description__icontains=search_term) |
                    Q(team_leader__first_name__icontains=search_term) |
                    Q(team_leader__last_name__icontains=search_term)
                )

            if data.get('team_name'):
                queryset = queryset.filter(name=data['team_name'])

            if data.get('is_active') == 'true':
                queryset = queryset.filter(is_active=True)
            elif data.get('is_active') == 'false':
                queryset = queryset.filter(is_active=False)

        return queryset.order_by('name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = SalesTeamFilterForm(self.request.GET)

        # Add summary statistics
        queryset = self.get_queryset()

        context['total_teams'] = queryset.count()
        context['active_teams'] = queryset.filter(is_active=True).count()

        # Performance summary
        context['total_target_sales'] = queryset.aggregate(
            total=Sum('target_sales_units')
        )['total'] or 0

        context['total_achieved_sales'] = queryset.aggregate(
            total=Sum('achieved_sales_units')
        )['total'] or 0

        # Team leader counts
        context['team_leaders'] = CustomUser.objects.filter(
            leading_teams__isnull=False,
            is_active_employee=True
        ).distinct().count()

        # Member distribution
        context['member_distribution'] = queryset.annotate(
            member_count=Count('members')
        ).values('name', 'member_count').order_by('-member_count')

        return context


class SalesTeamCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for sales teams"""
    model = SalesTeam
    form_class = SalesTeamForm
    template_name = 'estate/sales_teams/team_form.html'
    permission_required = 'estate.can_manage_sales_teams'
    success_url = reverse_lazy('sales_team_list')

    def form_valid(self, form):
        form.instance.created_by = self.request.user

        messages.success(self.request, 'Sales team created successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Create'
        return context


class SalesTeamUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for sales teams"""
    model = SalesTeam
    form_class = SalesTeamForm
    template_name = 'estate/sales_teams/team_form.html'
    permission_required = 'estate.can_manage_sales_teams'
    success_url = reverse_lazy('sales_team_list')

    def form_valid(self, form):
        messages.success(self.request, 'Sales team updated successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Edit'
        return context


class SalesTeamDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for sales teams"""
    model = SalesTeam
    template_name = 'estate/sales_teams/team_detail.html'
    permission_required = 'estate.can_view_team_performance'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related data
        context['team_assignments'] = TeamProjectAssignment.objects.filter(
            sales_team=self.object,
            is_active=True
        ).select_related('project').order_by('-assigned_date')

        # Performance logs
        context['performance_logs'] = TeamPerformanceLog.objects.filter(
            sales_team=self.object
        ).select_related('project', 'unit', 'user').order_by('-created_at')[:10]

        # Sales statistics
        context['total_units_sold'] = self.object.total_units_sold
        context['total_target_units'] = self.object.target_sales_units
        context['total_achieved_units'] = self.object.achieved_sales_units
        context['total_sales_value'] = self.object.total_sales_value

        # Member performance
        context['member_performance'] = []
        for member in self.object.get_all_members():
            units_sold = ProjectUnit.objects.filter(
                sales_agent=member,
                status='sold'
            ).count()

            sales_value = ProjectUnit.objects.filter(
                sales_agent=member,
                status='sold'
            ).aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

            context['member_performance'].append({
                'member': member,
                'units_sold': units_sold,
                'sales_value': sales_value,
                'is_leader': member == self.object.team_leader
            })

        return context


class SalesTeamDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for sales teams"""
    model = SalesTeam
    template_name = 'estate/sales_teams/team_confirm_delete.html'
    permission_required = 'estate.can_manage_sales_teams'
    success_url = reverse_lazy('sales_team_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Sales team deleted successfully!')
        return super().delete(request, *args, **kwargs)


# Team Project Assignment Views
class TeamProjectAssignmentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for team project assignments"""
    model = TeamProjectAssignment
    template_name = 'estate/sales_teams/assignment_list.html'
    permission_required = 'estate.can_view_team_assignments'
    context_object_name = 'assignments'
    paginate_by = 20

    def get_queryset(self):
        queryset = TeamProjectAssignment.objects.select_related(
            'sales_team', 'project', 'assigned_by'
        ).filter(is_active=True)

        # Apply filters
        form = TeamAssignmentFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(notes__icontains=search_term) |
                    Q(sales_team__name__icontains=search_term) |
                    Q(project__name__icontains=search_term)
                )

            if data.get('sales_team'):
                queryset = queryset.filter(sales_team=data['sales_team'])

            if data.get('project'):
                queryset = queryset.filter(project=data['project'])

            if data.get('status'):
                queryset = queryset.filter(status=data['status'])

            if data.get('priority'):
                queryset = queryset.filter(priority=data['priority'])

            if data.get('assigned_date_from'):
                queryset = queryset.filter(assigned_date__gte=data['assigned_date_from'])

            if data.get('assigned_date_to'):
                queryset = queryset.filter(assigned_date__lte=data['assigned_date_to'])

        return queryset.order_by('-assigned_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = TeamAssignmentFilterForm(self.request.GET)

        # Add summary statistics
        queryset = self.get_queryset()

        context['total_assignments'] = queryset.count()
        context['active_assignments'] = queryset.filter(status='active').count()
        context['overdue_assignments'] = sum(1 for a in queryset if a.is_overdue)

        # Performance summary
        context['total_target_units'] = queryset.aggregate(
            total=Sum('target_units')
        )['total'] or 0

        context['total_units_sold'] = queryset.aggregate(
            total=Sum('units_sold')
        )['total'] or 0

        # Status distribution
        context['status_distribution'] = queryset.values(
            'status'
        ).annotate(
            count=Count('id'),
            total_target_units=Sum('target_units'),
            total_units_sold=Sum('units_sold')
        ).order_by('status')

        return context


class TeamProjectAssignmentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for team project assignments"""
    model = TeamProjectAssignment
    form_class = TeamProjectAssignmentForm
    template_name = 'estate/sales_teams/assignment_form.html'
    permission_required = 'estate.can_assign_team_projects'
    success_url = reverse_lazy('team_assignment_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        # Set assigned_by to current user
        form.instance.assigned_by = self.request.user

        # Create performance log
        TeamPerformanceLog.objects.create(
            sales_team=form.instance.sales_team,
            action='project_assigned',
            project=form.instance.project,
            description=f"Project '{form.instance.project.name}' assigned to team {form.instance.sales_team}",
            created_by=self.request.user
        )

        messages.success(self.request, 'Project assigned to team successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Assign'

        # Add pre-filled data
        context['prefilled_team_id'] = self.request.GET.get('team_id', '')
        context['prefilled_project_id'] = self.request.GET.get('project_id', '')

        return context


class TeamProjectAssignmentUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for team project assignments"""
    model = TeamProjectAssignment
    form_class = TeamProjectAssignmentForm
    template_name = 'estate/sales_teams/assignment_form.html'
    permission_required = 'estate.can_assign_team_projects'
    success_url = reverse_lazy('team_assignment_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        # Create performance log for updates
        if form.has_changed():
            changes = []
            for field in form.changed_data:
                old_value = getattr(form.instance, field)
                new_value = form.cleaned_data[field]
                changes.append(f"{field}: {old_value} → {new_value}")

            if changes:
                TeamPerformanceLog.objects.create(
                    sales_team=form.instance.sales_team,
                    action='performance_review',
                    project=form.instance.project,
                    description=f"Assignment updated: {', '.join(changes)}",
                    created_by=self.request.user
                )

        messages.success(self.request, 'Team assignment updated successfully!')
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Edit'
        return context


class TeamProjectAssignmentDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for team project assignments"""
    model = TeamProjectAssignment
    template_name = 'estate/sales_teams/assignment_detail.html'
    permission_required = 'estate.can_view_team_assignments'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related data
        context['team_members'] = self.object.sales_team.get_all_members()

        # Project units sold by team members
        context['team_sales'] = ProjectUnit.objects.filter(
            sales_agent__in=context['team_members'],
            project=self.object.project,
            status='sold'
        ).select_related('sales_agent').order_by('-sale_date')

        # Performance logs for this assignment
        context['assignment_logs'] = TeamPerformanceLog.objects.filter(
            sales_team=self.object.sales_team,
            project=self.object.project
        ).order_by('-created_at')

        return context


class TeamProjectAssignmentDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for team project assignments"""
    model = TeamProjectAssignment
    template_name = 'estate/sales_teams/assignment_confirm_delete.html'
    permission_required = 'estate.can_assign_team_projects'
    success_url = reverse_lazy('team_assignment_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Team assignment deleted successfully!')
        return super().delete(request, *args, **kwargs)


# AJAX Views
def get_sales_team_members(request):
    """AJAX view to get team members"""
    team_id = request.GET.get('team_id')
    if team_id:
        try:
            team = SalesTeam.objects.get(id=team_id)
            members = team.get_all_members()

            members_data = []
            for member in members:
                members_data.append({
                    'id': member.id,
                    'name': f"{member.first_name} {member.last_name}",
                    'email': member.email,
                    'is_leader': member == team.team_leader
                })

            return JsonResponse(members_data, safe=False)
        except SalesTeam.DoesNotExist:
            return JsonResponse([], safe=False)
    return JsonResponse([], safe=False)


def get_team_assignments(request):
    """AJAX view to get team assignments"""
    team_id = request.GET.get('team_id')
    if team_id:
        try:
            assignments = TeamProjectAssignment.objects.filter(
                sales_team_id=team_id,
                is_active=True
            ).select_related('project')

            assignments_data = []
            for assignment in assignments:
                assignments_data.append({
                    'id': assignment.id,
                    'project_name': assignment.project.name,
                    'project_code': assignment.project.code,
                    'assigned_date': assignment.assigned_date.strftime('%Y-%m-%d'),
                    'status': assignment.status,
                    'progress': assignment.progress_percentage,
                    'units_sold': assignment.units_sold,
                    'target_units': assignment.target_units
                })

            return JsonResponse(assignments_data, safe=False)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse([], safe=False)


def get_team_details(request, team_id):
    """AJAX view to get team details"""
    if team_id:
        try:
            team = SalesTeam.objects.get(id=team_id)
            
            team_data = {
                'success': True,
                'team': {
                    'leader_name': team.team_leader.get_full_name() if team.team_leader else 'Not set',
                    'member_count': team.members.count(),
                    'active_projects': team.active_projects_count
                }
            }
            
            return JsonResponse(team_data)
        except SalesTeam.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Team not found'})
    return JsonResponse({'success': False, 'error': 'No team ID provided'})


def get_project_details(request, project_id):
    """AJAX view to get project details"""
    if project_id:
        try:
            project = Project.objects.get(id=project_id)
            
            project_data = {
                'success': True,
                'project': {
                    'status': project.get_status_display(),
                    'total_units': project.number_of_units or 0,
                    'total_value': float(project.total_project_value or 0),
                    'project_type': project.get_project_type_display()
                }
            }
            
            return JsonResponse(project_data)
        except Project.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Project not found'})
    return JsonResponse({'success': False, 'error': 'No project ID provided'})


# Sales Lead Views
class LeadFollowUpListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for lead follow-ups - Shows follow-ups for selected lead"""
    model = LeadFollowUp
    template_name = 'estate/sales_leads/lead_followup_list.html'
    permission_required = 'estate.can_manage_sales_leads'
    context_object_name = 'followups'
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Get selected lead ID from request
        lead_id = self.request.GET.get('lead_id')
        
        if lead_id:
            # Filter follow-ups for specific lead
            queryset = queryset.filter(lead_id=lead_id)
        else:
            # If no lead selected, return empty queryset
            queryset = queryset.none()
        
        # Order by follow-up date (newest first)
        return queryset.order_by('-followup_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Check user role and filter leads accordingly
        if (self.request.user.is_superuser or 
            self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
            # Supervisors, managers, and superusers can see all leads
            user_leads = SalesLead.objects.filter(is_active=True).order_by('-id')
        else:
            # Regular users only see their assigned leads
            user_leads = SalesLead.objects.filter(
                assigned_to=self.request.user,
                is_active=True
            ).order_by('-id')
        
        # Get selected lead ID
        selected_lead_id = self.request.GET.get('lead_id')
        
        context['available_leads'] = user_leads
        context['selected_lead_id'] = selected_lead_id
        
        # Get selected lead details
        if selected_lead_id:
            try:
                if (self.request.user.is_superuser or 
                    self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
                    # Supervisors/managers/superusers can access any lead
                    selected_lead = SalesLead.objects.get(id=selected_lead_id)
                else:
                    # Regular users can only access their assigned leads
                    selected_lead = user_leads.get(id=selected_lead_id)
                context['selected_lead'] = selected_lead
            except SalesLead.DoesNotExist:
                context['selected_lead'] = None
        
        return context

class SalesLeadListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for sales leads - Shows only leads assigned to logged-in sales user"""
    model = SalesLead
    template_name = 'estate/sales_leads/lead_list.html'
    permission_required = 'estate.can_manage_sales_leads'  # Changed to sales-specific permission
    context_object_name = 'leads'
    paginate_by = 25

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Default: only show leads assigned to logged-in user
        queryset = queryset.filter(assigned_to=self.request.user)
        
        # Exception: supervisors, managers, and superusers can see all leads
        if (self.request.user.is_superuser or 
            self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
            # Remove the assigned_to filter to show all leads
            queryset = super().get_queryset()
        
        # Always filter by logged-in user for follow-ups and related data
        queryset = queryset.select_related(
            'interested_in', 'assigned_to', 'assigned_team', 'created_by'
        ).prefetch_related('followups')

        overdue = self.request.GET.get('overdue')
        if overdue:
            today = timezone.now().date()
            queryset = queryset.filter(
                follow_up_date__lt=today,
                status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
            )

        # Apply filters - but limit assigned_to filter to only show current user for sales users
        form = SalesLeadFilterForm(self.request.GET)
        if form.is_valid():
            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(first_name__icontains=search_term) |
                    Q(last_name__icontains=search_term) |
                    Q(email__icontains=search_term) |
                    Q(phone__icontains=search_term) |
                    Q(company_name__icontains=search_term) |
                    Q(lead_number__icontains=search_term)
                )

            if data.get('status'):
                queryset = queryset.filter(status__in=data['status'])

            if data.get('priority'):
                queryset = queryset.filter(priority__in=data['priority'])

            if data.get('source'):
                queryset = queryset.filter(source__in=data['source'])

            # For assigned_to filter
            if data.get('assigned_to'):
                if (self.request.user.is_superuser or 
                    self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
                    # Managers/Supervisors/Superusers can filter by any user
                    queryset = queryset.filter(assigned_to=data['assigned_to'])
                elif data['assigned_to'] == self.request.user:
                    # Regular users can only filter by themselves
                    queryset = queryset.filter(assigned_to=self.request.user)

            if data.get('assigned_team'):
                queryset = queryset.filter(assigned_team=data['assigned_team'])

            if data.get('interested_in'):
                queryset = queryset.filter(interested_in=data['interested_in'])

            if data.get('created_date_from'):
                queryset = queryset.filter(created_date__date__gte=data['created_date_from'])

            if data.get('created_date_to'):
                queryset = queryset.filter(created_date__date__lte=data['created_date_to'])

            if data.get('follow_up_date_from'):
                queryset = queryset.filter(follow_up_date__gte=data['follow_up_date_from'])

            if data.get('follow_up_date_to'):
                queryset = queryset.filter(follow_up_date__lte=data['follow_up_date_to'])

            if data.get('lead_due_date_from'):
                queryset = queryset.filter(lead_due_date__gte=data['lead_due_date_from'])

            if data.get('lead_due_date_to'):
                queryset = queryset.filter(lead_due_date__lte=data['lead_due_date_to'])

            if data.get('show_overdue'):
                today = timezone.now().date()
                queryset = queryset.filter(
                    follow_up_date__lt=today,
                    status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
                )

            if data.get('show_active_only', True):
                queryset = queryset.filter(is_active=True)

        return queryset.order_by('id')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = SalesLeadFilterForm(self.request.GET)

        # Get the filtered queryset (already filtered by logged-in user)
        queryset = self.get_queryset()

        # Add summary statistics - all based on logged-in user's leads
        context['total_leads'] = queryset.count()
        context['new_leads'] = queryset.filter(status='new').count()
        context['qualified_leads'] = queryset.filter(status='qualified').count()
        context['converted_leads'] = queryset.filter(status='won').count()

        # Overdue leads for logged-in user
        today = timezone.now().date()
        context['overdue_leads'] = queryset.filter(
            follow_up_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Lead due date statistics for logged-in user
        context['due_today_leads'] = queryset.filter(lead_due_date=today).count()
        context['overdue_due_leads'] = queryset.filter(
            lead_due_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Lead value for logged-in user's converted leads
        context['total_lead_value'] = queryset.filter(
            status='won'
        ).aggregate(total=Sum('conversion_value'))['total'] or 0

        # Source distribution for logged-in user's leads
        context['source_distribution'] = queryset.values(
            'source'
        ).annotate(
            count=Count('id'),
            converted=Count('id', filter=Q(status='won'))
        ).order_by('-count')

        # Add user context for template
        context['is_sales_user'] = hasattr(self.request.user, 'is_sales') and self.request.user.is_sales
        context['can_view_all_leads'] = (self.request.user.is_superuser or 
                                        self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists())

        # Status distribution
        context['status_distribution'] = queryset.values(
            'status'
        ).annotate(count=Count('id')).order_by('status')

        # Performance by team
        context['team_performance'] = queryset.filter(
            assigned_team__isnull=False
        ).values(
            'assigned_team__name'
        ).annotate(
            total=Count('id'),
            converted=Count('id', filter=Q(status='won')),
            conversion_rate=Avg('id', filter=Q(status='won'))  # This needs improvement
        ).order_by('-converted')

        return context


class SalesLeadCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for sales leads"""
    model = SalesLead
    form_class = SalesLeadForm
    template_name = 'estate/sales_leads/lead_form.html'
    permission_required = 'estate.can_manage_sales_leads'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user

        # FIRST save the form to get the lead instance with a PK
        response = super().form_valid(form)

        # NOW create activity log after the lead is saved
        LeadActivityLog.objects.create(
            lead=self.object,  # Use self.object which is the saved instance
            action='created',
            description=f"Lead created by {self.request.user.get_full_name()}",
            user=self.request.user
        )

        messages.success(self.request, 'Sales lead created successfully!')
        return response

    def get_success_url(self):
        return reverse_lazy('lead_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Create'
        return context


class SalesLeadUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for sales leads"""
    model = SalesLead
    form_class = SalesLeadForm
    template_name = 'estate/sales_leads/lead_form.html'
    permission_required = 'estate.can_manage_sales_leads'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs

    def form_valid(self, form):
        # Check for changes
        if form.has_changed():
            changes = []
            for field in form.changed_data:
                old_value = getattr(self.object, field)
                new_value = form.cleaned_data[field]
                changes.append(f"{field}: {old_value} → {new_value}")

            # Create activity log
            if changes:
                LeadActivityLog.objects.create(
                    lead=form.instance,
                    action='status_changed' if 'status' in form.changed_data else 'note_added',
                    description=f"Lead updated: {', '.join(changes)}",
                    user=self.request.user
                )

        messages.success(self.request, 'Sales lead updated successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['action'] = 'Edit'
        return context


class SalesLeadDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for sales leads"""
    model = SalesLead
    template_name = 'estate/sales_leads/lead_detail.html'
    permission_required = 'estate.can_view_all_leads'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add follow-up form
        context['followup_form'] = LeadFollowUpForm(
            request=self.request,
            lead=self.object
        )

        # Add document form
        context['document_form'] = LeadDocumentForm()

        # Add convert form if lead is qualified
        if self.object.status in ['qualified', 'proposal_sent', 'negotiation', 'converted_to_contract']:
            context['convert_form'] = LeadConvertForm(lead=self.object)

        # Get follow-ups
        context['followups'] = self.object.followups.select_related(
            'performed_by'
        ).order_by('-followup_date')

        # Get documents
        context['documents'] = self.object.documents.all()

        # Get activity logs
        context['activity_logs'] = self.object.activity_logs.select_related(
            'user'
        ).order_by('-created_at')[:20]

        # Get similar leads
        context['similar_leads'] = SalesLead.objects.filter(
            Q(email=self.object.email) |
            Q(phone=self.object.phone) |
            Q(company_name=self.object.company_name)
        ).exclude(pk=self.object.pk).order_by('-created_date')[:5]

        # Get team members if lead is assigned to a team
        if self.object.assigned_team:
            context['team_members'] = self.object.assigned_team.get_all_members()

        return context


class SalesLeadDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    """Delete view for sales leads"""
    model = SalesLead
    template_name = 'estate/sales_leads/lead_confirm_delete.html'
    permission_required = 'estate.can_manage_sales_leads'
    success_url = reverse_lazy('lead_list')

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Sales lead deleted successfully!')
        return super().delete(request, *args, **kwargs)


class LeadFollowUpDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for lead follow-up"""
    model = LeadFollowUp
    template_name = 'estate/sales_leads/lead_followup_detail.html'
    permission_required = 'estate.can_manage_sales_leads'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        followup = self.get_object()
        
        # Check if user has permission to view this follow-up
        if not (self.request.user.is_superuser or 
                self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
            # Regular users can only view follow-ups of their assigned leads
            if followup.lead.assigned_to != self.request.user:
                raise PermissionDenied("You don't have permission to view this follow-up.")
        
        context['lead'] = followup.lead
        return context

class LeadFollowUpUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """Update view for lead follow-up"""
    model = LeadFollowUp
    form_class = LeadFollowUpForm
    template_name = 'estate/sales_leads/lead_followup_update.html'
    permission_required = 'estate.can_manage_sales_leads'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        followup = self.get_object()
        
        # Check if user has permission to edit this follow-up
        if not (self.request.user.is_superuser or 
                self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
            # Regular users can only edit follow-ups of their assigned leads
            if followup.lead.assigned_to != self.request.user:
                raise PermissionDenied("You don't have permission to edit this follow-up.")
        
        context['lead'] = followup.lead
        return context
    
    def get_success_url(self):
        return reverse_lazy('lead_followup_list') + f'?lead_id={self.object.lead.id}'

class LeadFollowUpCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for lead follow-ups"""
    model = LeadFollowUp
    form_class = LeadFollowUpForm
    template_name = 'estate/sales_leads/followup_form.html'
    permission_required = 'estate.can_manage_sales_leads'  # Add this line

    def dispatch(self, request, *args, **kwargs):
        self.lead = get_object_or_404(SalesLead, pk=kwargs['lead_pk'])

        # Check permissions - allow assigned user even without can_manage_sales_leads
        if (request.user.has_perm('estate.can_manage_sales_leads') or
                (self.lead.assigned_to == request.user)):
            return super().dispatch(request, *args, **kwargs)

        return self.handle_no_permission()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        kwargs['lead'] = self.lead
        return kwargs

    def form_valid(self, form):
        form.instance.lead = self.lead
        form.instance.performed_by = self.request.user

        # Create activity log
        LeadActivityLog.objects.create(
            lead=self.lead,
            action='followup_added',
            description=f"Follow-up added: {form.instance.get_method_display()} - {form.instance.get_outcome_display()}",
            user=self.request.user
        )

        messages.success(self.request, 'Follow-up added successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_detail', kwargs={'pk': self.lead.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['lead'] = self.lead
        context['action'] = 'Add'
        return context


class LeadDocumentCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """Create view for lead documents"""
    model = LeadDocument
    form_class = LeadDocumentForm
    template_name = 'estate/sales_leads/document_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.lead = get_object_or_404(SalesLead, pk=kwargs['lead_pk'])

        # Check permissions
        if not (request.user.has_perm('estate.can_manage_sales_leads') or
                (self.lead.assigned_to == request.user)):
            return self.handle_no_permission()

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        form.instance.lead = self.lead
        form.instance.uploaded_by = self.request.user

        # Create activity log
        LeadActivityLog.objects.create(
            lead=self.lead,
            action='file_uploaded',
            description=f"Document uploaded: {form.instance.title}",
            user=self.request.user
        )

        messages.success(self.request, 'Document uploaded successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_detail', kwargs={'pk': self.lead.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['lead'] = self.lead
        context['action'] = 'Upload'
        return context


class LeadConvertView(LoginRequiredMixin, PermissionRequiredMixin, FormView):
    """Convert lead to client"""
    form_class = LeadConvertForm
    template_name = 'estate/sales_leads/lead_convert.html'
    permission_required = 'estate.can_convert_lead'

    def dispatch(self, request, *args, **kwargs):
        self.lead = get_object_or_404(SalesLead, pk=kwargs['pk'])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['lead'] = self.lead
        return kwargs

    def form_valid(self, form):
        unit = form.cleaned_data['unit']
        notes = form.cleaned_data.get('notes', '')

        # Convert lead to client
        client, created = self.lead.convert_to_client(self.request.user, unit)

        # Create activity log
        LeadActivityLog.objects.create(
            lead=self.lead,
            action='converted',
            description=f"Lead converted to client: {client.get_full_name()} - Unit: {unit.unit_number}",
            user=self.request.user
        )

        # Update unit status
        unit.status = 'reserved'
        unit.client = client
        unit.client_name = client.get_full_name()
        unit.client_email = client.email
        unit.client_contact = client.contact or ''
        unit.save()

        if created:
            messages.success(self.request, f'Lead converted to new client successfully! Client ID: {client.id}')
        else:
            messages.success(self.request, f'Lead converted to existing client successfully!')

        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_detail', kwargs={'pk': self.lead.pk})

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['lead'] = self.lead
        return context

class LeadBulkAssignView(LoginRequiredMixin, PermissionRequiredMixin, FormView):
    """Bulk assign leads"""
    form_class = LeadBulkAssignForm
    template_name = 'estate/sales_leads/lead_bulk_assign.html'
    permission_required = 'estate.can_assign_sales_leads'

    def dispatch(self, request, *args, **kwargs):
        # Get selected lead IDs from query parameters
        lead_ids = request.GET.getlist('lead_ids')
        if not lead_ids:
            messages.warning(request, 'No leads selected for bulk assignment.')
            return redirect('lead_list')

        self.selected_leads = SalesLead.objects.filter(
            id__in=lead_ids,
            is_active=True
        )

        if not self.selected_leads.exists():
            messages.warning(request, 'No valid leads found for assignment.')
            return redirect('lead_list')

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        assigned_to = form.cleaned_data['assigned_to']
        assigned_team = form.cleaned_data['assigned_team']
        update_followup = form.cleaned_data['update_followup_date']
        follow_up_date = form.cleaned_data.get('follow_up_date')

        updated_count = 0

        for lead in self.selected_leads:
            # Update assignment
            lead.assigned_to = assigned_to
            lead.assigned_team = assigned_team
            lead.assigned_date = timezone.now()

            if update_followup and follow_up_date:
                lead.follow_up_date = follow_up_date

            lead.save()

            # Create activity log
            assignment_description = f"Lead assigned to {assigned_to.get_full_name()}"
            if assigned_team:
                assignment_description += f" and {assigned_team.name}"
            
            LeadActivityLog.objects.create(
                lead=lead,
                action='assigned',
                description=assignment_description,
                user=self.request.user
            )

            updated_count += 1

        # Create success message
        success_message = f'Successfully assigned {updated_count} leads to {assigned_to.get_full_name()}'
        if assigned_team:
            success_message += f' and {assigned_team.name}'
        
        messages.success(self.request, success_message)
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_leads'] = self.selected_leads
        context['lead_count'] = self.selected_leads.count()
        return context


class LeadExportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export leads to CSV - User-specific filtering"""
    permission_required = 'estate.can_export_leads'

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="sales_leads.csv"'

        writer = csv.writer(response)

        # Write headers
        writer.writerow([
            'Lead Number', 'First Name', 'Last Name', 'Email', 'Phone',
            'Company', 'Job Title', 'Source', 'Status', 'Priority',
            'Project', 'Unit Type', 'Budget Min', 'Budget Max',
            'Assigned To', 'Assigned Team', 'Created Date', 'Follow-up Date',
            'Age (Days)', 'Requirements'
        ])

        # Apply filters
        form = SalesLeadFilterForm(request.GET)
        if form.is_valid():
            queryset = SalesLead.objects.select_related(
                'interested_in', 'assigned_to', 'assigned_team'
            ).filter(is_active=True)

            # User-specific filtering
            # Default: only show leads assigned to logged-in user
            queryset = queryset.filter(assigned_to=request.user)
            
            # Exception: supervisors, managers, and superusers can see all leads
            if (request.user.is_superuser or 
                request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
                # Remove the assigned_to filter to show all leads
                queryset = SalesLead.objects.select_related(
                    'interested_in', 'assigned_to', 'assigned_team'
                ).filter(is_active=True)

            data = form.cleaned_data

            if data.get('search'):
                search_term = data['search']
                queryset = queryset.filter(
                    Q(first_name__icontains=search_term) |
                    Q(last_name__icontains=search_term) |
                    Q(email__icontains=search_term)
                )

            if data.get('status'):
                queryset = queryset.filter(status__in=data['status'])

            # For assigned_to filter
            if data.get('assigned_to'):
                if (request.user.is_superuser or 
                    request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
                    # Managers/Supervisors/Superusers can filter by any user
                    queryset = queryset.filter(assigned_to=data['assigned_to'])
                elif data['assigned_to'] == request.user:
                    # Regular users can only filter by themselves
                    queryset = queryset.filter(assigned_to=request.user)

            # Write data
            for lead in queryset:
                writer.writerow([
                    lead.lead_number,
                    lead.first_name,
                    lead.last_name,
                    lead.email,
                    lead.phone,
                    lead.company_name or '',
                    lead.job_title or '',
                    lead.get_source_display(),
                    lead.get_status_display(),
                    lead.get_priority_display(),
                    lead.interested_in.name if lead.interested_in else '',
                    lead.interested_unit_type.name if lead.interested_unit_type else '',
                    lead.budget_range_min or '',
                    lead.budget_range_max or '',
                    lead.assigned_to.get_full_name() if lead.assigned_to else '',
                    lead.assigned_team.name if lead.assigned_team else '',
                    lead.created_date.strftime('%Y-%m-%d %H:%M'),
                    lead.follow_up_date.strftime('%Y-%m-%d') if lead.follow_up_date else '',
                    lead.age_in_days,
                    lead.requirements[:100] if lead.requirements else ''
                ])

        return response


class LeadDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Lead dashboard view - User-specific filtering"""
    template_name = 'estate/sales_leads/lead_dashboard.html'
    permission_required = 'estate.can_manage_sales_leads'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get date range (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)
        
        # User-specific filtering
        # Default: only show leads assigned to logged-in user
        user_filter = Q(assigned_to=self.request.user)
        
        # Exception: supervisors, managers, and superusers can see all leads
        if (self.request.user.is_superuser or 
            self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists()):
            user_filter = Q()  # No filter - show all leads

        # Overall statistics
        context['total_leads'] = SalesLead.objects.filter(user_filter, is_active=True).count()
        context['new_leads'] = SalesLead.objects.filter(
            user_filter,
            is_active=True,
            status='new'
        ).count()

        context['converted_leads'] = SalesLead.objects.filter(
            user_filter,
            is_active=True,
            status='won'
        ).count()

        context['total_conversion_value'] = SalesLead.objects.filter(
            user_filter,
            status='won'
        ).aggregate(total=Sum('conversion_value'))['total'] or 0

        # Recent leads
        context['recent_leads'] = SalesLead.objects.filter(
            user_filter,
            is_active=True
        ).select_related('assigned_to', 'interested_in').order_by('-created_date')[:10]

        # Overdue follow-ups with more details
        today = timezone.now().date()
        overdue_leads_qs = SalesLead.objects.filter(
            user_filter,
            is_active=True,
            follow_up_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).select_related('assigned_to').order_by('follow_up_date')

        context['overdue_leads'] = overdue_leads_qs[:10]
        context['overdue_leads_count'] = overdue_leads_qs.count()

        # Calculate how many days overdue for each lead
        overdue_with_days = []
        for lead in context['overdue_leads']:
            if lead.follow_up_date:
                days_overdue = (today - lead.follow_up_date).days
                overdue_with_days.append({
                    'lead': lead,
                    'days_overdue': days_overdue
                })
        context['overdue_with_days'] = overdue_with_days

        # Performance by source
        from django.db.models import Count, F, FloatField, ExpressionWrapper
        from django.db.models.functions import Cast

        context['source_performance'] = SalesLead.objects.filter(
            user_filter
        ).values(
            'source'
        ).annotate(
            total=Count('id'),
            converted=Count('id', filter=Q(status='won'))
        ).annotate(
            conversion_rate=ExpressionWrapper(
                Cast('converted', FloatField()) * 100.0 / Cast('total', FloatField()),
                output_field=FloatField()
            )
        ).order_by('-total')
        
        context['today_followups'] = SalesLead.objects.filter(
            user_filter,
            follow_up_date=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation'],
            is_active=True
        ).select_related('assigned_to').order_by('priority')[:5]
        
        # Performance by status
        context['status_breakdown'] = SalesLead.objects.filter(
            user_filter,
            is_active=True
        ).values('status').annotate(count=Count('id')).order_by('status')

        # Performance by team - FIXED: Remove avg_conversion_time since age_in_days is a property
        context['team_performance'] = SalesLead.objects.filter(
            user_filter,
            assigned_team__isnull=False,
            is_active=True
        ).values(
            'assigned_team__name'
        ).annotate(
            total=Count('id'),
            converted=Count('id', filter=Q(status='won'))
        ).order_by('-converted')

        # Lead trend (last 30 days)
        from django.db.models.functions import TruncDate
        lead_trend = SalesLead.objects.filter(
            user_filter,
            created_date__gte=thirty_days_ago,
            is_active=True
        ).annotate(date=TruncDate('created_date')).values('date').annotate(
            count=Count('id')
        ).order_by('date')

        context['lead_trend'] = list(lead_trend)

        # Conversion trend
        conversion_trend = SalesLead.objects.filter(
            user_filter,
            converted_date__gte=thirty_days_ago,
            status='won'
        ).annotate(date=TruncDate('converted_date')).values('date').annotate(
            count=Count('id'),
            value=Sum('conversion_value')
        ).order_by('date')

        context['conversion_trend'] = list(conversion_trend)

        # Top performing agents
        from django.db.models import Count, FloatField, ExpressionWrapper
        from django.db.models.functions import Cast

        context['top_agents'] = SalesLead.objects.filter(
            user_filter,
            assigned_to__isnull=False,
            is_active=True
        ).values(
            'assigned_to__first_name',
            'assigned_to__last_name'
        ).annotate(
            total=Count('id'),
            converted=Count('id', filter=Q(status='won'))
        ).annotate(
            conversion_rate=ExpressionWrapper(
                Cast('converted', FloatField()) * 100.0 / Cast('total', FloatField()),
                output_field=FloatField()
            )
        ).order_by('-converted')[:10]

        # Add user context for template
        context['can_view_all_leads'] = (self.request.user.is_superuser or 
                                        self.request.user.groups.filter(name__in=['Manager', 'Supervisor']).exists())

        return context


# AJAX Views
def get_lead_stats(request):
    """AJAX view to get lead statistics"""
    if not request.user.has_perm('estate.can_view_all_leads'):
        return JsonResponse({'error': 'Permission denied'}, status=403)

    stats = {
        'total_leads': SalesLead.objects.filter(is_active=True).count(),
        'new_leads': SalesLead.objects.filter(is_active=True, status='new').count(),
        'converted_leads': SalesLead.objects.filter(is_active=True, status='won').count(),
        'overdue_leads': SalesLead.objects.filter(
            is_active=True,
            follow_up_date__lt=timezone.now().date(),
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count(),
    }

    return JsonResponse(stats)


def update_lead_status(request, pk):
    """AJAX view to update lead status and priority"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        try:
            lead = get_object_or_404(SalesLead, pk=pk)

            # Check permissions
            if not (request.user.has_perm('estate.can_manage_sales_leads') or
                    (lead.assigned_to == request.user)):
                return JsonResponse({'error': 'Permission denied'}, status=403)

            new_status = request.POST.get('status')
            new_priority = request.POST.get('priority')
            
            updated_fields = []
            old_status = lead.status
            old_priority = lead.priority

            # Update status if provided and valid
            if new_status and new_status in dict(SalesLead.STATUS_CHOICES):
                if new_status != old_status:
                    lead.status = new_status
                    updated_fields.append(f"status: {old_status} → {new_status}")

            # Update priority if provided and valid
            if new_priority and new_priority in dict(SalesLead.PRIORITY_CHOICES):
                if new_priority != old_priority:
                    lead.priority = new_priority
                    updated_fields.append(f"priority: {old_priority} → {new_priority}")

            if updated_fields:
                lead.save()

                # Create activity log with error handling
                try:
                    LeadActivityLog.objects.create(
                        lead=lead,
                        action='status_changed',
                        description=", ".join(updated_fields),
                        user=request.user,
                        old_value=f"{old_status}|{old_priority}",
                        new_value=f"{lead.status}|{lead.priority}"
                    )
                except Exception as log_error:
                    # Log the error but don't fail the whole operation
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.error(f"Failed to create activity log: {log_error}")

                return JsonResponse({
                    'success': True,
                    'new_status': lead.status,
                    'status_display': lead.get_status_display(),
                    'new_priority': lead.priority,
                    'priority_display': lead.get_priority_display()
                })
            else:
                return JsonResponse({'error': 'No changes made'}, status=400)

        except Exception as e:
            # Log the error for debugging
            # import logging
            # logger = logging.getLogger(__name__)
            # logger.error(f"Error in update_lead_status: {str(e)}")
            
            return JsonResponse({'error': f'Server error: {str(e)}'}, status=500)

    return JsonResponse({'error': 'Invalid request'}, status=400)


def get_leads_by_project(request):
    """AJAX view to get leads by project"""
    project_id = request.GET.get('project_id')
    if project_id:
        leads = SalesLead.objects.filter(
            interested_in_id=project_id,
            is_active=True
        ).values('id', 'lead_number', 'first_name', 'last_name', 'status', 'assigned_to__first_name')

        return JsonResponse(list(leads), safe=False)
    return JsonResponse([], safe=False)


def get_leads_by_team(request):
    """AJAX view to get leads by team"""
    team_id = request.GET.get('team_id')
    if team_id:
        leads = SalesLead.objects.filter(
            assigned_team_id=team_id,
            is_active=True
        ).select_related('assigned_to', 'interested_in')

        leads_data = []
        for lead in leads:
            leads_data.append({
                'id': lead.id,
                'lead_number': lead.lead_number,
                'name': lead.full_name,
                'status': lead.get_status_display(),
                'project': lead.interested_in.name if lead.interested_in else 'Not specified',
                'assigned_to': lead.assigned_to.get_full_name() if lead.assigned_to else 'Unassigned',
                'follow_up_date': lead.follow_up_date.strftime('%Y-%m-%d') if lead.follow_up_date else '',
                'is_overdue': lead.is_overdue_for_followup
            })

        return JsonResponse(leads_data, safe=False)
    return JsonResponse([], safe=False)

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
import json

@csrf_exempt
@login_required
def followup_reminders(request):
    """API endpoint for follow-up reminders"""
    if request.method == 'GET':
        # Get follow-ups for the current user's assigned leads
        from datetime import date
        today = timezone.now().date()
        
        # Get leads assigned to current user or their teams
        user_leads = SalesLead.objects.filter(
            Q(assigned_to=request.user) | Q(assigned_team__in=request.user.sales_teams.all()),
            is_active=True,
            followup_date__gte=today  # Only upcoming follow-ups
        ).select_related('assigned_to').prefetch_related('followups')
        
        reminders = []
        for lead in user_leads:
            # Get the most recent follow-up for each lead
            last_followup = lead.followups.order_by('-followup_date').first()
            
            # Check if there's a follow-up in the next 24 hours
            if last_followup:
                time_diff = today - last_followup.followup_date.date()
                if time_diff.days <= 1:  # Within 24 hours
                    reminders.append({
                        'id': f'followup_{lead.id}_{last_followup.id}',
                        'lead_id': lead.id,
                        'lead_name': f'{lead.lead_number} - {lead.full_name}',
                        'followup_date': last_followup.followup_date.date().isoformat(),
                        'followup_date_display': last_followup.followup_date.strftime('%B %d, %Y'),
                        'created_at': last_followup.created_at.isoformat()
                    })
        
        return JsonResponse({'reminders': reminders})

@csrf_exempt
@login_required
def check_followup_reminders(request):
    """Check for new follow-up reminders (AJAX endpoint)"""
    if request.method == 'POST':
        # This would be called by JavaScript to check for new reminders
        # For now, just return success
        return JsonResponse({'success': True, 'message': 'Checking for reminders...'})

@login_required
@require_POST
def mark_notification_read(request, pk):
    try:
        notification = Notification.objects.get(pk=pk, user=request.user)
        notification.is_read = True
        notification.save()
        return JsonResponse({'success': True})
    except Notification.DoesNotExist:
        return JsonResponse({'success': False}, status=404)

@login_required
@require_POST
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'success': True})


class SalesPerformanceDashboard(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Main dashboard for sales performance reports"""
    template_name = 'estate/sales_performance/dashboard.html'
    permission_required = ['estate.can_view_sales_performance']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get date filters
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        context['start_date'] = start_date
        context['end_date'] = end_date

        # Overall stats
        overall_stats = self.get_overall_stats(start_date, end_date)
        context.update(overall_stats)

        # Top performers
        context['top_performers'] = self.get_top_performers(start_date, end_date)
        context['top_teams'] = self.get_top_teams(start_date, end_date)

        # Conversion funnel
        context['conversion_funnel'] = self.get_conversion_funnel(start_date, end_date)

        return context

    def get_overall_stats(self, start_date, end_date):
        """Get overall sales performance statistics"""
        stats = {}

        # Total units sold
        units_sold = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        )
        stats['total_units_sold'] = units_sold.count()
        stats['total_sales_value'] = units_sold.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

        # Total leads
        leads = SalesLead.objects.filter(created_date__date__range=[start_date, end_date])
        stats['total_leads'] = leads.count()

        # Conversion rate
        converted_leads = leads.filter(status='won').count()
        stats['conversion_rate'] = (converted_leads / leads.count() * 100) if leads.count() > 0 else 0

        # Average deal size
        if units_sold.count() > 0:
            stats['average_deal_size'] = stats['total_sales_value'] / units_sold.count()
        else:
            stats['average_deal_size'] = 0

        # Active sales staff
        stats['active_sales_staff'] = CustomUser.objects.filter(
            is_sales=True,
            is_active_employee=True
        ).count()

        return stats

    def get_top_performers(self, start_date, end_date, limit=5):
        """Get top performing sales individuals"""
        performers = []

        sales_staff = CustomUser.objects.filter(is_sales=True, is_active_employee=True)

        for staff in sales_staff:
            # Units sold by this staff
            units_sold = ProjectUnit.objects.filter(
                sales_agent=staff,
                status='sold',
                sale_date__range=[start_date, end_date]
            )

            total_units = units_sold.count()
            total_value = units_sold.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

            # Leads assigned
            leads_assigned = SalesLead.objects.filter(
                assigned_to=staff,
                created_date__date__range=[start_date, end_date]
            )
            leads_converted = leads_assigned.filter(status='won').count()

            # Lead conversion rate
            conversion_rate = (leads_converted / leads_assigned.count() * 100) if leads_assigned.count() > 0 else 0

            # Follow-up compliance
            overdue_followups = leads_assigned.filter(
                follow_up_date__lt=date.today(),
                status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
            ).count()

            performers.append({
                'staff': staff,
                'total_units': total_units,
                'total_value': total_value,
                'leads_assigned': leads_assigned.count(),
                'leads_converted': leads_converted,
                'conversion_rate': conversion_rate,
                'overdue_followups': overdue_followups,
                'avg_deal_size': total_value / total_units if total_units > 0 else 0
            })

        # Sort by total value
        performers.sort(key=lambda x: x['total_value'], reverse=True)
        return performers[:limit]

    def get_top_teams(self, start_date, end_date, limit=3):
        """Get top performing sales teams"""
        teams = []

        for team in SalesTeam.objects.filter(is_active=True):
            # Get all team members
            team_members = team.get_all_members()

            # Team performance
            team_units = ProjectUnit.objects.filter(
                sales_agent__in=team_members,
                status='sold',
                sale_date__range=[start_date, end_date]
            )

            total_units = team_units.count()
            total_value = team_units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

            # Team leads
            team_leads = SalesLead.objects.filter(
                assigned_team=team,
                created_date__date__range=[start_date, end_date]
            )

            teams.append({
                'team': team,
                'total_units': total_units,
                'total_value': total_value,
                'total_members': team.total_members,
                'leads_assigned': team_leads.count(),
                'leads_converted': team_leads.filter(status='won').count(),
                'success_rate': team.success_rate
            })

        # Sort by total value
        teams.sort(key=lambda x: x['total_value'], reverse=True)
        return teams[:limit]

    def get_conversion_funnel(self, start_date, end_date):
        """Get conversion funnel data"""
        funnel = {
            'new': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='new'
            ).count(),
            'contacted': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='contacted'
            ).count(),
            'qualified': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='qualified'
            ).count(),
            'proposal_sent': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='proposal_sent'
            ).count(),
            'negotiation': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='negotiation'
            ).count(),
            'won': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='won'
            ).count(),
            'lost': SalesLead.objects.filter(
                created_date__date__range=[start_date, end_date],
                status='lost'
            ).count(),
        }

        # Calculate conversion percentages
        total = funnel['new']
        if total > 0:
            funnel['contacted_pct'] = (funnel['contacted'] / total * 100)
            funnel['qualified_pct'] = (funnel['qualified'] / total * 100)
            funnel['proposal_pct'] = (funnel['proposal_sent'] / total * 100)
            funnel['negotiation_pct'] = (funnel['negotiation'] / total * 100)
            funnel['won_pct'] = (funnel['won'] / total * 100)
        else:
            funnel['contacted_pct'] = funnel['qualified_pct'] = funnel['proposal_pct'] = funnel['negotiation_pct'] = \
            funnel['won_pct'] = 0

        return funnel


class IndividualSalesReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Individual sales staff performance report"""
    template_name = 'estate/sales_performance/individual_report.html'
    permission_required = ['estate.can_view_sales_performance']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        staff_id = self.request.GET.get('staff_id')
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')

        if staff_id:
            staff = get_object_or_404(CustomUser, id=staff_id, is_sales=True)
        elif self.request.user.is_sales:
            staff = self.request.user
        else:
            staff = None

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        context['staff'] = staff
        context['start_date'] = start_date
        context['end_date'] = end_date

        if staff:
            context['performance_data'] = self.get_staff_performance(staff, start_date, end_date)
            context['lead_analysis'] = self.get_lead_analysis(staff, start_date, end_date)
            context['sales_timeline'] = self.get_sales_timeline(staff, start_date, end_date)
            context['followup_status'] = self.get_followup_status(staff)
            context['commission_data'] = self.get_commission_data(staff, start_date, end_date)

        # All sales staff for dropdown
        context['all_sales_staff'] = CustomUser.objects.filter(
            is_sales=True,
            is_active_employee=True
        ).order_by('first_name', 'last_name')

        return context

    def get_staff_performance(self, staff, start_date, end_date):
        """Get detailed performance data for a sales staff"""
        performance = {}

        # Units sold
        units_sold = ProjectUnit.objects.filter(
            sales_agent=staff,
            status='sold',
            sale_date__range=[start_date, end_date]
        )

        performance['total_units'] = units_sold.count()
        performance['total_value'] = units_sold.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0
        performance['average_deal_size'] = performance['total_value'] / performance['total_units'] if performance[
                                                                                                          'total_units'] > 0 else 0

        # Lead metrics
        leads = SalesLead.objects.filter(
            assigned_to=staff,
            created_date__date__range=[start_date, end_date]
        )

        performance['total_leads'] = leads.count()
        performance['leads_converted'] = leads.filter(status='won').count()
        performance['conversion_rate'] = (performance['leads_converted'] / performance['total_leads'] * 100) if \
        performance['total_leads'] > 0 else 0

        # Follow-up metrics
        performance['overdue_followups'] = leads.filter(
            follow_up_date__lt=date.today(),
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        performance['avg_response_time'] = self.calculate_avg_response_time(staff, start_date, end_date)

        # Project distribution
        performance['projects_worked'] = units_sold.values(
            'project__name'
        ).annotate(
            count=Count('id'),
            value=Sum(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('-count')

        return performance

    def get_lead_analysis(self, staff, start_date, end_date):
        """Analyze lead performance - SIMPLIFIED VERSION"""
        analysis = {}

        leads = SalesLead.objects.filter(
            assigned_to=staff,
            created_date__date__range=[start_date, end_date]
        )

        # Lead source analysis - SIMPLIFIED
        lead_sources_data = []
        for source_value, source_display in SalesLead.SOURCE_CHOICES:
            leads_by_source = leads.filter(source=source_value)
            total = leads_by_source.count()
            converted = leads_by_source.filter(status='won').count()
            conversion_rate = (converted / total * 100) if total > 0 else 0

            lead_sources_data.append({
                'source': source_display,  # Use display value
                'total': total,
                'converted': converted,
                'conversion_rate': conversion_rate
            })

        analysis['lead_sources'] = [source for source in lead_sources_data if source['total'] > 0]

        # Status analysis - SIMPLIFIED
        status_data = []
        for status_value, status_display in SalesLead.STATUS_CHOICES:
            count = leads.filter(status=status_value).count()
            if count > 0:
                status_data.append({
                    'status': status_display,  # Use display value
                    'count': count
                })

        analysis['lead_statuses'] = status_data

        # Lead termination reasons (for lost leads) - SIMPLIFIED
        lost_leads = leads.filter(status='lost')
        lost_by_source = {}

        for lead in lost_leads:
            source_display = dict(SalesLead.SOURCE_CHOICES).get(lead.source, lead.source)
            if source_display not in lost_by_source:
                lost_by_source[source_display] = 0
            lost_by_source[source_display] += 1

        lost_analysis = [
            {'source': source, 'count': count}
            for source, count in lost_by_source.items()
        ]
        lost_analysis.sort(key=lambda x: x['count'], reverse=True)

        analysis['lost_leads_by_source'] = lost_analysis

        return analysis

    def get_sales_timeline(self, staff, start_date, end_date):
        """Get sales timeline data"""
        timeline = ProjectUnit.objects.filter(
            sales_agent=staff,
            status='sold',
            sale_date__range=[start_date, end_date]
        ).annotate(
            month=TruncMonth('sale_date')
        ).values(
            'month'
        ).annotate(
            units_sold=Count('id'),
            sales_value=Sum(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('month')

        return timeline

    def get_followup_status(self, staff):
        """Get follow-up status analysis"""
        followup_status = {}

        # Current overdue follow-ups
        followup_status['current_overdue'] = SalesLead.objects.filter(
            assigned_to=staff,
            follow_up_date__lt=date.today(),
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Follow-ups due today
        followup_status['due_today'] = SalesLead.objects.filter(
            assigned_to=staff,
            follow_up_date=date.today(),
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Follow-ups scheduled for this week
        week_start = date.today()
        week_end = date.today() + timedelta(days=7)
        followup_status['due_this_week'] = SalesLead.objects.filter(
            assigned_to=staff,
            follow_up_date__range=[week_start, week_end],
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Follow-up compliance rate (based on completed follow-ups vs scheduled)
        total_followups = LeadFollowUp.objects.filter(
            performed_by=staff,
            followup_date__date__gte=date.today() - timedelta(days=30)
        ).count()

        scheduled_followups = SalesLead.objects.filter(
            assigned_to=staff,
            follow_up_date__gte=date.today() - timedelta(days=30)
        ).count()

        followup_status['compliance_rate'] = (
                    total_followups / scheduled_followups * 100) if scheduled_followups > 0 else 0

        return followup_status

    def get_commission_data(self, staff, start_date, end_date):
        """Get commission data for staff"""
        commission_data = {}

        commissions = CommissionRecord.objects.filter(
            agent=staff,
            sale_date__range=[start_date, end_date]
        )

        commission_data['total_commission'] = commissions.aggregate(
            total=Sum('calculated_commission')
        )['total'] or 0

        commission_data['collected_commission'] = commissions.aggregate(
            collected=Sum('collected_amount')
        )['collected'] or 0

        commission_data['outstanding_commission'] = commissions.aggregate(
            outstanding=Sum('outstanding_amount')
        )['outstanding'] or 0

        commission_data['collection_rate'] = (
                commission_data['collected_commission'] / commission_data['total_commission'] * 100
        ) if commission_data['total_commission'] > 0 else 0

        return commission_data

    def calculate_avg_response_time(self, staff, start_date, end_date):
        """Calculate average response time to new leads"""
        leads = SalesLead.objects.filter(
            assigned_to=staff,
            status__in=['contacted', 'qualified', 'proposal_sent', 'negotiation', 'won', 'lost'],
            created_date__date__range=[start_date, end_date]
        )

        total_response_time = timedelta()
        count = 0

        for lead in leads:
            first_followup = lead.followups.order_by('followup_date').first()
            if first_followup and lead.created_date:
                response_time = first_followup.followup_date - lead.created_date
                total_response_time += response_time
                count += 1

        if count > 0:
            avg_seconds = total_response_time.total_seconds() / count
            return timedelta(seconds=avg_seconds)
        return timedelta()


class TeamSalesReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Team-based sales performance report"""
    template_name = 'estate/sales_performance/team_report.html'
    permission_required = ['estate.can_view_sales_performance']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        team_id = self.request.GET.get('team_id')
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')

        if team_id:
            team = get_object_or_404(SalesTeam, id=team_id)
        else:
            team = None

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        context['team'] = team
        context['start_date'] = start_date
        context['end_date'] = end_date

        if team:
            context['team_performance'] = self.get_team_performance(team, start_date, end_date)
            context['member_performance'] = self.get_member_performance(team, start_date, end_date)
            context['team_lead_analysis'] = self.get_team_lead_analysis(team, start_date, end_date)
            context['project_performance'] = self.get_project_performance(team, start_date, end_date)

        # All teams for dropdown
        context['all_teams'] = SalesTeam.objects.filter(is_active=True).order_by('name')

        return context

    def get_team_performance(self, team, start_date, end_date):
        """Get overall team performance"""
        performance = {}
        team_members = team.get_all_members()

        # Units sold by team
        units_sold = ProjectUnit.objects.filter(
            sales_agent__in=team_members,
            status='sold',
            sale_date__range=[start_date, end_date]
        )

        performance['total_units'] = units_sold.count()
        performance['total_value'] = units_sold.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0
        performance['average_deal_size'] = performance['total_value'] / performance['total_units'] if performance[
                                                                                                          'total_units'] > 0 else 0

        # Team leads
        team_leads = SalesLead.objects.filter(
            assigned_team=team,
            created_date__date__range=[start_date, end_date]
        )

        performance['total_leads'] = team_leads.count()
        performance['leads_converted'] = team_leads.filter(status='won').count()
        performance['conversion_rate'] = (performance['leads_converted'] / performance['total_leads'] * 100) if \
        performance['total_leads'] > 0 else 0

        # Team follow-up status
        performance['overdue_followups'] = team_leads.filter(
            follow_up_date__lt=date.today(),
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Team target vs achievement - FIXED SUCCESS RATE CALCULATION
        team_assignments = TeamProjectAssignment.objects.filter(
            sales_team=team,
            status='active'
        )

        performance['total_target_units'] = team_assignments.aggregate(target=Sum('target_units'))['target'] or 0
        performance['units_achievement_rate'] = (performance['total_units_sold'] / performance['total_target_units'] * 100) if \
        performance['total_target_units'] > 0 else 0

        # Calculate actual success rate based on leads converted vs total leads
        # This is more meaningful than target achievement
        if performance['total_leads'] > 0:
            performance['success_rate'] = (performance['leads_converted'] / performance['total_leads'] * 100)
        else:
            performance['success_rate'] = 0

        return performance

    def get_member_performance(self, team, start_date, end_date):
        """Get performance of individual team members"""
        members = []
        team_members = team.get_all_members()

        for member in team_members:
            # Units sold
            units_sold = ProjectUnit.objects.filter(
                sales_agent=member,
                status='sold',
                sale_date__range=[start_date, end_date]
            )

            total_units = units_sold.count()
            total_value = units_sold.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

            # Lead metrics
            leads = SalesLead.objects.filter(
                assigned_to=member,
                created_date__date__range=[start_date, end_date]
            )

            leads_assigned = leads.count()
            leads_converted = leads.filter(status='won').count()

            # Calculate conversion rate
            if leads_assigned > 0:
                conversion_rate = (leads_converted / leads_assigned * 100)
            else:
                conversion_rate = 0

            members.append({
                'member': member,
                'total_units': total_units,
                'total_value': total_value,
                'leads_assigned': leads_assigned,
                'leads_converted': leads_converted,
                'conversion_rate': conversion_rate,  # This is the success rate
                'overdue_followups': leads.filter(
                    follow_up_date__lt=date.today(),
                    status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
                ).count(),
                'role': 'Team Leader' if team.team_leader == member else 'Member'
            })

        # Sort by total value
        members.sort(key=lambda x: x['total_value'], reverse=True)
        return members

    def get_team_lead_analysis(self, team, start_date, end_date):
        """Analyze team lead performance - SIMPLIFIED VERSION"""
        analysis = {}

        team_leads = SalesLead.objects.filter(
            assigned_team=team,
            created_date__date__range=[start_date, end_date]
        )

        # Lead source analysis - SIMPLIFIED
        lead_sources_data = []
        for source_value, source_display in SalesLead.SOURCE_CHOICES:
            leads_by_source = team_leads.filter(source=source_value)
            total = leads_by_source.count()
            converted = leads_by_source.filter(status='won').count()
            conversion_rate = (converted / total * 100) if total > 0 else 0

            lead_sources_data.append({
                'source': source_display,  # Use display value instead of code
                'total': total,
                'converted': converted,
                'conversion_rate': conversion_rate
            })

        analysis['lead_sources'] = [source for source in lead_sources_data if source['total'] > 0]

        # Status distribution - SIMPLIFIED
        status_data = []
        for status_value, status_display in SalesLead.STATUS_CHOICES:
            count = team_leads.filter(status=status_value).count()
            if count > 0:
                status_data.append({
                    'status': status_display,  # Use display value
                    'count': count
                })

        analysis['status_distribution'] = status_data

        # Lead termination analysis - SIMPLIFIED
        lost_leads = team_leads.filter(status='lost')
        lost_by_source = {}

        for lead in lost_leads:
            source_display = dict(SalesLead.SOURCE_CHOICES).get(lead.source, lead.source)
            if source_display not in lost_by_source:
                lost_by_source[source_display] = 0
            lost_by_source[source_display] += 1

        lost_analysis = [
            {'source': source, 'count': count}
            for source, count in lost_by_source.items()
        ]
        lost_analysis.sort(key=lambda x: x['count'], reverse=True)

        analysis['lost_leads_analysis'] = lost_analysis

        # Lead aging analysis
        analysis['lead_aging'] = {
            '0_3_days': team_leads.filter(
                created_date__date__gte=date.today() - timedelta(days=3)
            ).count(),
            '4_7_days': team_leads.filter(
                created_date__date__range=[
                    date.today() - timedelta(days=7),
                    date.today() - timedelta(days=4)
                ]
            ).count(),
            '8_14_days': team_leads.filter(
                created_date__date__range=[
                    date.today() - timedelta(days=14),
                    date.today() - timedelta(days=8)
                ]
            ).count(),
            '15_30_days': team_leads.filter(
                created_date__date__range=[
                    date.today() - timedelta(days=30),
                    date.today() - timedelta(days=15)
                ]
            ).count(),
            '30_plus_days': team_leads.filter(
                created_date__date__lt=date.today() - timedelta(days=30)
            ).count(),
        }

        return analysis

    def get_project_performance(self, team, start_date, end_date):
        """Get team performance by project"""
        team_members = team.get_all_members()

        project_performance = ProjectUnit.objects.filter(
            sales_agent__in=team_members,
            status='sold',
            sale_date__range=[start_date, end_date]
        ).values(
            'project__name',
            'project__code'
        ).annotate(
            units_sold=Count('id'),
            sales_value=Sum(F('unit_area_sqft') * F('price_per_spft')),
            avg_deal_size=Avg(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('-sales_value')

        return project_performance


class ExportSalesReportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export sales reports to CSV or Excel"""
    permission_required = ['estate.can_view_sales_performance']

    def get(self, request, *args, **kwargs):
        report_type = request.GET.get('type', 'individual')
        format_type = request.GET.get('format', 'csv')
        staff_id = request.GET.get('staff_id')
        team_id = request.GET.get('team_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        if report_type == 'individual' and staff_id:
            return self.export_individual_report(staff_id, start_date, end_date, format_type)
        elif report_type == 'team' and team_id:
            return self.export_team_report(team_id, start_date, end_date, format_type)
        else:
            return HttpResponse('Invalid export parameters', status=400)

    def export_individual_report(self, staff_id, start_date, end_date, format_type):
        """Export individual sales report"""
        staff = get_object_or_404(CustomUser, id=staff_id, is_sales=True)

        # Get performance data
        performance_view = IndividualSalesReportView()
        performance_view.request = self.request
        context = performance_view.get_context_data()

        if format_type == 'excel':
            return self.export_to_excel(staff, context, 'individual')
        else:
            return self.export_to_csv(staff, context, 'individual')

    def export_team_report(self, team_id, start_date, end_date, format_type):
        """Export team sales report"""
        team = get_object_or_404(SalesTeam, id=team_id)

        # Get performance data
        performance_view = TeamSalesReportView()
        performance_view.request = self.request
        context = performance_view.get_context_data()

        if format_type == 'excel':
            return self.export_to_excel(team, context, 'team')
        else:
            return self.export_to_csv(team, context, 'team')

    def export_to_csv(self, obj, context, report_type):
        """Export report to CSV"""
        response = HttpResponse(content_type='text/csv')

        if report_type == 'individual':
            filename = f"sales_report_{obj.first_name}_{obj.last_name}_{date.today()}.csv".replace(' ', '_')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            writer = csv.writer(response)

            # Write header
            writer.writerow(['INDIVIDUAL SALES PERFORMANCE REPORT'])
            writer.writerow([f'Staff: {obj.get_full_name()}'])
            writer.writerow([f'Period: {context["start_date"]} to {context["end_date"]}'])
            writer.writerow([])

            # Performance Summary
            writer.writerow(['PERFORMANCE SUMMARY'])
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['Total Units Sold', context['performance_data']['total_units']])
            writer.writerow(['Total Sales Value', context['performance_data']['total_value']])
            writer.writerow(['Average Deal Size', context['performance_data']['average_deal_size']])
            writer.writerow(['Total Leads', context['performance_data']['total_leads']])
            writer.writerow(['Leads Converted', context['performance_data']['leads_converted']])
            writer.writerow(['Conversion Rate (%)', context['performance_data']['conversion_rate']])
            writer.writerow(['Overdue Follow-ups', context['performance_data']['overdue_followups']])
            writer.writerow([])

            # Lead Analysis
            writer.writerow(['LEAD SOURCE ANALYSIS'])
            writer.writerow(['Source', 'Total Leads', 'Converted', 'Conversion Rate (%)'])
            for source in context['lead_analysis']['lead_sources']:
                writer.writerow([
                    source['source'],
                    source['total'],
                    source['converted'],
                    source['conversion_rate']
                ])
            writer.writerow([])

            # Sales Timeline
            writer.writerow(['SALES TIMELINE'])
            writer.writerow(['Month', 'Units Sold', 'Sales Value'])
            for timeline in context['sales_timeline']:
                writer.writerow([
                    timeline['month'].strftime('%B %Y'),
                    timeline['units_sold'],
                    timeline['sales_value']
                ])
            writer.writerow([])

            # Commission Data
            writer.writerow(['COMMISSION DATA'])
            writer.writerow(['Total Commission', context['commission_data']['total_commission']])
            writer.writerow(['Collected Commission', context['commission_data']['collected_commission']])
            writer.writerow(['Outstanding Commission', context['commission_data']['outstanding_commission']])
            writer.writerow(['Collection Rate (%)', context['commission_data']['collection_rate']])


        else:  # team report - FIXED THIS SECTION

            # Use get_name_display() to get the display value

            team_display_name = obj.get_name_display().replace(' ', '_')

            filename = f"team_sales_report_{team_display_name}_{date.today()}.csv"

            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            writer = csv.writer(response)

            # Write header - FIXED: Use get_name_display()

            writer.writerow(['TEAM SALES PERFORMANCE REPORT'])

            writer.writerow([f'Team: {obj.get_name_display()}'])  # CHANGED HERE

            writer.writerow([f'Period: {context["start_date"]} to {context["end_date"]}'])

            writer.writerow([])

            # Team Performance
            writer.writerow(['TEAM PERFORMANCE SUMMARY'])
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['Total Units Sold', context['team_performance']['total_units']])
            writer.writerow(['Total Sales Value', context['team_performance']['total_value']])
            writer.writerow(['Total Leads', context['team_performance']['total_leads']])
            writer.writerow(['Leads Converted', context['team_performance']['leads_converted']])
            writer.writerow(['Conversion Rate (%)', context['team_performance']['conversion_rate']])
            writer.writerow(['Target Achievement (%)', context['team_performance']['target_achievement']])
            writer.writerow([])

            # Member Performance
            writer.writerow(['TEAM MEMBER PERFORMANCE'])
            writer.writerow(
                ['Member', 'Role', 'Units Sold', 'Sales Value', 'Leads', 'Conversion Rate (%)', 'Overdue Follow-ups'])
            for member in context['member_performance']:
                writer.writerow([
                    member['member'].get_full_name(),
                    member['role'],
                    member['total_units'],
                    member['total_value'],
                    member['leads_assigned'],
                    member['conversion_rate'],
                    member['overdue_followups']
                ])
            writer.writerow([])

            # Lead Analysis
            writer.writerow(['LEAD ANALYSIS'])
            writer.writerow(['Source', 'Total Leads', 'Converted', 'Conversion Rate (%)'])
            for source in context['team_lead_analysis']['lead_sources']:
                writer.writerow([
                    source['source'],
                    source['total'],
                    source['converted'],
                    source['conversion_rate']
                ])

        return response

    def export_to_excel(self, obj, context, report_type):
        """Export report to Excel"""
        response = HttpResponse(content_type='application/ms-excel')

        if report_type == 'individual':
            filename = f"sales_report_{obj.get_full_name().replace(' ', '_')}_{date.today()}.xls"
            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            wb = xlwt.Workbook(encoding='utf-8')
            ws = wb.add_sheet('Sales Report')

            row_num = 0

            # Header
            ws.write(row_num, 0, 'INDIVIDUAL SALES PERFORMANCE REPORT', xlwt.easyxf('font: bold on'))
            row_num += 1
            ws.write(row_num, 0, f'Staff: {obj.get_full_name()}')
            row_num += 1
            ws.write(row_num, 0, f'Period: {context["start_date"]} to {context["end_date"]}')
            row_num += 2

            # Performance Summary
            ws.write(row_num, 0, 'PERFORMANCE SUMMARY', xlwt.easyxf('font: bold on'))
            row_num += 1

            headers = ['Metric', 'Value']
            for col_num, header in enumerate(headers):
                ws.write(row_num, col_num, header, xlwt.easyxf('font: bold on'))
            row_num += 1

            performance_data = [
                ['Total Units Sold', context['performance_data']['total_units']],
                ['Total Sales Value', context['performance_data']['total_value']],
                ['Average Deal Size', context['performance_data']['average_deal_size']],
                ['Total Leads', context['performance_data']['total_leads']],
                ['Leads Converted', context['performance_data']['leads_converted']],
                ['Conversion Rate (%)', context['performance_data']['conversion_rate']],
                ['Overdue Follow-ups', context['performance_data']['overdue_followups']],
            ]

            for data in performance_data:
                for col_num, value in enumerate(data):
                    ws.write(row_num, col_num, value)
                row_num += 1

            row_num += 1

            # Save workbook
            wb.save(response)


        else:  # team report - FIXED THIS SECTION

            # Use get_name_display() to get the display value

            team_display_name = obj.get_name_display().replace(' ', '_')

            filename = f"team_sales_report_{team_display_name}_{date.today()}.xls"

            response['Content-Disposition'] = f'attachment; filename="{filename}"'

            wb = xlwt.Workbook(encoding='utf-8')

            ws = wb.add_sheet('Team Report')

            row_num = 0

            # Header
            ws.write(row_num, 0, 'TEAM SALES PERFORMANCE REPORT', xlwt.easyxf('font: bold on'))
            row_num += 1
            ws.write(row_num, 0, f'Team: {obj.name}')
            row_num += 1
            ws.write(row_num, 0, f'Period: {context["start_date"]} to {context["end_date"]}')
            row_num += 2

            # Team Performance
            ws.write(row_num, 0, 'TEAM PERFORMANCE SUMMARY', xlwt.easyxf('font: bold on'))
            row_num += 1

            headers = ['Metric', 'Value']
            for col_num, header in enumerate(headers):
                ws.write(row_num, col_num, header, xlwt.easyxf('font: bold on'))
            row_num += 1

            team_data = [
                ['Total Units Sold', context['team_performance']['total_units']],
                ['Total Sales Value', context['team_performance']['total_value']],
                ['Total Leads', context['team_performance']['total_leads']],
                ['Leads Converted', context['team_performance']['leads_converted']],
                ['Conversion Rate (%)', context['team_performance']['conversion_rate']],
                ['Target Achievement (%)', context['team_performance']['target_achievement']],
            ]

            for data in team_data:
                for col_num, value in enumerate(data):
                    ws.write(row_num, col_num, value)
                row_num += 1

            wb.save(response)

        return response


class SalesPerformanceAPIView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """API endpoint for sales performance data (for charts)"""
    permission_required = ['estate.can_view_sales_performance']

    def get(self, request, *args, **kwargs):
        chart_type = request.GET.get('chart', 'overall')
        staff_id = request.GET.get('staff_id')
        team_id = request.GET.get('team_id')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        data = {}

        if chart_type == 'overall':
            data = self.get_overall_chart_data(start_date, end_date)
        elif chart_type == 'individual' and staff_id:
            data = self.get_individual_chart_data(staff_id, start_date, end_date)
        elif chart_type == 'team' and team_id:
            data = self.get_team_chart_data(team_id, start_date, end_date)
        elif chart_type == 'conversion_funnel':
            data = self.get_conversion_funnel_data(start_date, end_date)

        return JsonResponse(data)

    def get_overall_chart_data(self, start_date, end_date):
        """Get data for overall performance charts"""
        data = {}

        # Monthly sales trend
        monthly_sales = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        ).annotate(
            month=TruncMonth('sale_date')
        ).values(
            'month'
        ).annotate(
            units=Count('id'),
            value=Sum(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('month')

        data['monthly_sales'] = {
            'labels': [item['month'].strftime('%b %Y') for item in monthly_sales],
            'units': [item['units'] for item in monthly_sales],
            'value': [float(item['value']) for item in monthly_sales]
        }

        # Sales by project
        project_sales = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        ).values(
            'project__name'
        ).annotate(
            value=Sum(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('-value')[:10]

        data['project_sales'] = {
            'labels': [item['project__name'] for item in project_sales],
            'data': [float(item['value']) for item in project_sales]
        }

        # Lead source distribution
        lead_sources = SalesLead.objects.filter(
            created_date__date__range=[start_date, end_date]
        ).values(
            'source'
        ).annotate(
            count=Count('id')
        ).order_by('-count')

        data['lead_sources'] = {
            'labels': [item['source'] for item in lead_sources],
            'data': [item['count'] for item in lead_sources]
        }

        return data

    def get_individual_chart_data(self, staff_id, start_date, end_date):
        """Get data for individual performance charts"""
        staff = get_object_or_404(CustomUser, id=staff_id, is_sales=True)
        data = {}

        # Weekly performance
        weekly_sales = ProjectUnit.objects.filter(
            sales_agent=staff,
            status='sold',
            sale_date__range=[start_date, end_date]
        ).annotate(
            week=TruncWeek('sale_date')
        ).values(
            'week'
        ).annotate(
            units=Count('id'),
            value=Sum(F('unit_area_sqft') * F('price_per_spft'))
        ).order_by('week')

        data['weekly_performance'] = {
            'labels': [item['week'].strftime('%W') for item in weekly_sales],
            'units': [item['units'] for item in weekly_sales],
            'value': [float(item['value']) for item in weekly_sales]
        }

        # Lead status distribution
        lead_statuses = SalesLead.objects.filter(
            assigned_to=staff,
            created_date__date__range=[start_date, end_date]
        ).values(
            'status'
        ).annotate(
            count=Count('id')
        ).order_by('status')

        data['lead_statuses'] = {
            'labels': [item['status'] for item in lead_statuses],
            'data': [item['count'] for item in lead_statuses]
        }

        return data

    def get_team_chart_data(self, team_id, start_date, end_date):
        """Get data for team performance charts"""
        team = get_object_or_404(SalesTeam, id=team_id)
        team_members = team.get_all_members()
        data = {}

        # Team member performance
        member_performance = []
        for member in team_members:
            units_sold = ProjectUnit.objects.filter(
                sales_agent=member,
                status='sold',
                sale_date__range=[start_date, end_date]
            ).count()

            sales_value = ProjectUnit.objects.filter(
                sales_agent=member,
                status='sold',
                sale_date__range=[start_date, end_date]
            ).aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0

            member_performance.append({
                'name': member.get_full_name(),
                'units': units_sold,
                'value': float(sales_value)
            })

        data['member_performance'] = {
            'labels': [item['name'] for item in member_performance],
            'units': [item['units'] for item in member_performance],
            'value': [item['value'] for item in member_performance]
        }

        # Team lead conversion funnel
        team_leads = SalesLead.objects.filter(
            assigned_team=team,
            created_date__date__range=[start_date, end_date]
        )

        funnel = {
            'new': team_leads.filter(status='new').count(),
            'contacted': team_leads.filter(status='contacted').count(),
            'qualified': team_leads.filter(status='qualified').count(),
            'proposal_sent': team_leads.filter(status='proposal_sent').count(),
            'negotiation': team_leads.filter(status='negotiation').count(),
            'won': team_leads.filter(status='won').count(),
        }

        data['team_funnel'] = funnel

        return data

    def get_conversion_funnel_data(self, start_date, end_date):
        """Get conversion funnel data"""
        leads = SalesLead.objects.filter(created_date__date__range=[start_date, end_date])

        funnel = {
            'labels': ['New', 'Contacted', 'Qualified', 'Proposal Sent', 'Negotiation', 'Won'],
            'data': [
                leads.filter(status='new').count(),
                leads.filter(status='contacted').count(),
                leads.filter(status='qualified').count(),
                leads.filter(status='proposal_sent').count(),
                leads.filter(status='negotiation').count(),
                leads.filter(status='won').count(),
            ]
        }

        return {'conversion_funnel': funnel}


class FinancialSalesReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Financial Sales Report with detailed payment information"""
    template_name = 'estate/financial_reports/sales_report.html'
    permission_required = ['estate.can_view_sales_reports']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get filter parameters
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        client_id = self.request.GET.get('client')
        project_id = self.request.GET.get('project')
        unit_type_id = self.request.GET.get('unit_type')
        payment_status = self.request.GET.get('payment_status')

        # Set default dates if not provided
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        # Build filter query
        filters = Q()

        # Date filter on sale date
        filters &= Q(sale_date__range=[start_date, end_date]) | Q(sale_date__isnull=True)

        if client_id:
            filters &= Q(client_id=client_id)

        if project_id:
            filters &= Q(project_id=project_id)

        if unit_type_id:
            filters &= Q(unit_type_ref_id=unit_type_id)

        # Payment status filter
        if payment_status:
            if payment_status == 'fully_paid':
                filters &= Q(total_paid__gte=F('base_price'))
            elif payment_status == 'partially_paid':
                filters &= Q(total_paid__gt=0, total_paid__lt=F('base_price'))
            elif payment_status == 'not_paid':
                filters &= Q(total_paid=0)
            elif payment_status == 'overdue':
                # Check for overdue payment schedules
                unit_ids = PaymentSchedule.objects.filter(
                    due_date__lt=date.today(),
                    status__in=['pending', 'due', 'overdue']
                ).values_list('unit_id', flat=True)
                filters &= Q(id__in=unit_ids)

        # Get sold units
        sold_units = ProjectUnit.objects.filter(
            filters,
            status='sold'
        ).select_related(
            'client', 'project', 'unit_type_ref', 'payment_plan', 'sales_agent'
        ).prefetch_related(
            'payments', 'manual_payment_requests', 'payment_schedules'
        ).order_by('-sale_date', '-created_at')

        # Calculate financial metrics
        total_sales = sold_units.aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft')),
            paid=Sum('total_paid'),
            outstanding=Sum('balance_due')
        )

        # Get all clients for filter dropdown
        context['all_clients'] = CustomUser.objects.filter(
            is_client=True,
            purchased_units__isnull=False
        ).distinct().order_by('first_name', 'last_name')

        # Get all projects for filter dropdown
        context['all_projects'] = Project.objects.filter(
            units__status='sold'
        ).distinct().order_by('name')

        # Get all unit types for filter dropdown
        context['all_unit_types'] = UnitType.objects.filter(
            units__status='sold'
        ).distinct().order_by('name')

        # Get payment plans for reference
        context['payment_plans'] = PaymentPlan.objects.filter(is_active=True)

        # Add data to context
        context['sold_units'] = sold_units
        context['start_date'] = start_date
        context['end_date'] = end_date
        context['selected_client'] = client_id
        context['selected_project'] = project_id
        context['selected_unit_type'] = unit_type_id
        context['selected_payment_status'] = payment_status
        context['total_sales'] = total_sales['total'] or 0
        context['total_paid'] = total_sales['paid'] or 0
        context['total_outstanding'] = total_sales['outstanding'] or 0
        context['payment_completion_rate'] = (total_sales['paid'] / total_sales['total'] * 100) if total_sales[
            'total'] else 0

        # Payment status distribution
        context['payment_status_distribution'] = {
            'fully_paid': sold_units.filter(total_paid__gte=F('base_price')).count(),
            'partially_paid': sold_units.filter(total_paid__gt=0, total_paid__lt=F('base_price')).count(),
            'not_paid': sold_units.filter(total_paid=0).count(),
        }

        return context


class ExportFinancialSalesReportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export financial sales report to CSV or PDF"""
    permission_required = ['estate.can_view_sales_reports']

    def get(self, request, *args, **kwargs):
        export_format = request.GET.get('format', 'csv')

        if export_format == 'pdf':
            return self.export_to_pdf(request)
        else:
            return self.export_to_csv(request)

    def export_to_csv(self, request):
        """Export report to CSV"""
        # Get filter parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        client_id = request.GET.get('client')
        project_id = request.GET.get('project')

        # Build filter query (same as in main view)
        filters = Q(status='sold')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            filters &= Q(sale_date__gte=start_date)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            filters &= Q(sale_date__lte=end_date)

        if client_id:
            filters &= Q(client_id=client_id)

        if project_id:
            filters &= Q(project_id=project_id)

        # Get sold units
        sold_units = ProjectUnit.objects.filter(filters).select_related(
            'client', 'project', 'unit_type_ref', 'payment_plan'
        ).order_by('-sale_date')

        # Create HTTP response
        response = HttpResponse(content_type='text/csv')
        filename = f"financial_sales_report_{date.today()}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)

        # Write header
        writer.writerow(['FINANCIAL SALES REPORT'])
        writer.writerow(['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        if start_date or end_date:
            writer.writerow(['Period:',
                             f'{start_date} to {end_date}' if start_date and end_date else f'Up to {end_date}' if end_date else f'From {start_date}'])
        writer.writerow([])

        # Write column headers
        writer.writerow([
            'Sale Date', 'Client', 'Project', 'Unit Number', 'Unit Type',
            'Size (sqft)', 'Price/sqft', 'Base Price', 'Payment Plan',
            'Advance Paid', 'Total Paid', 'Balance Due', 'Payment Status',
            'Last Payment Date', 'Sales Agent'
        ])

        # Write data rows
        for unit in sold_units:
            # Calculate price per sqft
            price_per_sqft = unit.price_per_spft if unit.price_per_spft > 0 else (
                unit.base_price / unit.unit_area_sqft if unit.unit_area_sqft > 0 else 0)

            # Determine payment status
            if unit.total_paid >= unit.base_price:
                payment_status = 'Fully Paid'
            elif unit.total_paid > 0:
                payment_status = 'Partially Paid'
            else:
                payment_status = 'Not Paid'

            # Get last payment date
            last_payment = unit.payments.order_by('-payment_date').first()
            last_payment_date = last_payment.payment_date if last_payment else ''

            writer.writerow([
                unit.sale_date.strftime('%Y-%m-%d') if unit.sale_date else '',
                unit.client.get_full_name() if unit.client else '',
                unit.project.name if unit.project else '',
                unit.unit_number,
                unit.unit_type_ref.name if unit.unit_type_ref else '',
                f"{unit.unit_area_sqft:.2f}" if unit.unit_area_sqft else '',
                f"{price_per_sqft:.2f}",
                f"{unit.base_price:.2f}",
                unit.payment_plan.get_percentage_display() if unit.payment_plan else '',
                'Yes' if unit.advance_paid else 'No',
                f"{unit.total_paid:.2f}",
                f"{unit.balance_due:.2f}",
                payment_status,
                last_payment_date.strftime('%Y-%m-%d') if last_payment_date else '',
                unit.sales_agent.get_full_name() if unit.sales_agent else ''
            ])

        # Write summary
        writer.writerow([])
        writer.writerow(['SUMMARY'])
        total_sales = sold_units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')), paid=Sum('total_paid'))
        writer.writerow(['Total Sales Value:', f"{total_sales['total'] or 0:.2f}"])
        writer.writerow(['Total Amount Paid:', f"{total_sales['paid'] or 0:.2f}"])
        writer.writerow(['Total Outstanding:', f"{(total_sales['total'] or 0) - (total_sales['paid'] or 0):.2f}"])
        writer.writerow(['Number of Units:', sold_units.count()])

        return response

    def export_to_pdf(self, request):
        """Export report to PDF"""
        # Get filter parameters
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        client_id = request.GET.get('client')
        project_id = request.GET.get('project')

        # Build filter query
        filters = Q(status='sold')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            filters &= Q(sale_date__gte=start_date)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            filters &= Q(sale_date__lte=end_date)

        if client_id:
            filters &= Q(client_id=client_id)

        if project_id:
            filters &= Q(project_id=project_id)

        # Get sold units
        sold_units = ProjectUnit.objects.filter(filters).select_related(
            'client', 'project', 'unit_type_ref', 'payment_plan'
        ).order_by('-sale_date')

        # Calculate totals
        totals = sold_units.aggregate(
            total_sales=Sum(F('unit_area_sqft') * F('price_per_spft')),
            total_paid=Sum('total_paid'),
            total_outstanding=Sum('balance_due')
        )

        # Create PDF
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(letter),
                                rightMargin=72, leftMargin=72,
                                topMargin=72, bottomMargin=72)

        elements = []
        styles = getSampleStyleSheet()

        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        elements.append(Paragraph("FINANCIAL SALES REPORT", title_style))

        # Report info
        info_style = ParagraphStyle(
            'CustomInfo',
            parent=styles['Normal'],
            fontSize=10,
            spaceAfter=20,
            alignment=1
        )

        info_text = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
        if start_date or end_date:
            period = f"{start_date} to {end_date}" if start_date and end_date else f"Up to {end_date}" if end_date else f"From {start_date}"
            info_text += f"Period: {period}<br/>"
        info_text += f"Total Units: {sold_units.count()}"

        elements.append(Paragraph(info_text, info_style))
        elements.append(Spacer(1, 20))

        # Create table data
        table_data = []

        # Table headers
        headers = [
            'Sale Date', 'Client', 'Project', 'Unit', 'Type',
            'Size (sqft)', 'Price/sqft', 'Base Price', 'Paid', 'Due', 'Status'
        ]
        table_data.append(headers)

        # Table rows
        for unit in sold_units:
            price_per_sqft = unit.price_per_spft if unit.price_per_spft > 0 else (
                unit.base_price / unit.unit_area_sqft if unit.unit_area_sqft > 0 else 0)

            if unit.total_paid >= unit.base_price:
                payment_status = 'Fully Paid'
            elif unit.total_paid > 0:
                payment_status = 'Partially Paid'
            else:
                payment_status = 'Not Paid'

            row = [
                unit.sale_date.strftime('%Y-%m-%d') if unit.sale_date else '',
                unit.client.get_full_name() if unit.client else '',
                unit.project.name if unit.project else '',
                unit.unit_number,
                unit.unit_type_ref.name if unit.unit_type_ref else '',
                f"{unit.unit_area_sqft:.2f}" if unit.unit_area_sqft else '',
                f"{price_per_sqft:.2f}",
                f"ETB {unit.base_price:,.2f}",
                f"ETB {unit.total_paid:,.2f}",
                f"ETB {unit.balance_due:,.2f}",
                payment_status
            ]
            table_data.append(row)

        # Create table
        table = Table(table_data, repeatRows=1)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ALIGN', (5, 1), (10, -1), 'RIGHT'),  # Right align numeric columns
        ]))

        elements.append(table)
        elements.append(Spacer(1, 30))

        # Summary section
        summary_style = ParagraphStyle(
            'CustomSummary',
            parent=styles['Heading2'],
            fontSize=12,
            spaceAfter=10
        )
        elements.append(Paragraph("SUMMARY", summary_style))

        summary_data = [
            ['Total Sales Value:', f"ETB {totals['total_sales'] or 0:,.2f}"],
            ['Total Amount Paid:', f"ETB {totals['total_paid'] or 0:,.2f}"],
            ['Total Outstanding:', f"ETB {totals['total_outstanding'] or 0:,.2f}"],
            ['Payment Completion Rate:',
             f"{(totals['total_paid'] / totals['total_sales'] * 100):.1f}%" if totals['total_sales'] else "0%"]
        ]

        summary_table = Table(summary_data, colWidths=[200, 150])
        summary_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ]))

        elements.append(summary_table)

        # Build PDF
        doc.build(elements)

        # Get PDF value and create response
        pdf = buffer.getvalue()
        buffer.close()

        response = HttpResponse(content_type='application/pdf')
        filename = f"financial_sales_report_{date.today()}.pdf"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.write(pdf)

        return response


class SalesReportAPIView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """API endpoint for sales report data (for charts)"""
    permission_required = ['estate.can_view_sales_reports']

    def get(self, request, *args, **kwargs):
        chart_type = request.GET.get('chart', 'sales_trend')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')

        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = date.today() - timedelta(days=30)

        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = date.today()

        data = {}

        if chart_type == 'sales_trend':
            data = self.get_sales_trend_data(start_date, end_date)
        elif chart_type == 'payment_status':
            data = self.get_payment_status_data(start_date, end_date)
        elif chart_type == 'project_performance':
            data = self.get_project_performance_data(start_date, end_date)
        elif chart_type == 'revenue_by_month':
            data = self.get_revenue_by_month_data()

        return JsonResponse(data)

    def get_sales_trend_data(self, start_date, end_date):
        """Get sales trend data"""
        from django.db.models.functions import TruncDate

        sales_data = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        ).annotate(
            date=TruncDate('sale_date')
        ).values('date').annotate(
            units=Count('id'),
            revenue=Sum(F('unit_area_sqft') * F('price_per_spft')),
            collections=Sum('total_paid')
        ).order_by('date')

        return {
            'labels': [item['date'].strftime('%Y-%m-%d') for item in sales_data],
            'units': [item['units'] for item in sales_data],
            'revenue': [float(item['revenue'] or 0) for item in sales_data],
            'collections': [float(item['collections'] or 0) for item in sales_data]
        }

    def get_payment_status_data(self, start_date, end_date):
        """Get payment status distribution"""
        sold_units = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        )

        fully_paid = sold_units.filter(total_paid__gte=F('base_price')).count()
        partially_paid = sold_units.filter(total_paid__gt=0, total_paid__lt=F('base_price')).count()
        not_paid = sold_units.filter(total_paid=0).count()

        return {
            'labels': ['Fully Paid', 'Partially Paid', 'Not Paid'],
            'data': [fully_paid, partially_paid, not_paid],
            'colors': ['#28a745', '#ffc107', '#dc3545']
        }

    def get_project_performance_data(self, start_date, end_date):
        """Get sales performance by project"""
        project_data = ProjectUnit.objects.filter(
            status='sold',
            sale_date__range=[start_date, end_date]
        ).values('project__name').annotate(
            units=Count('id'),
            revenue=Sum(F('unit_area_sqft') * F('price_per_spft')),
            collections=Sum('total_paid'),
            outstanding=Sum('balance_due')
        ).order_by('-revenue')[:10]

        return {
            'labels': [item['project__name'] for item in project_data],
            'revenue': [float(item['revenue'] or 0) for item in project_data],
            'collections': [float(item['collections'] or 0) for item in project_data],
            'outstanding': [float(item['outstanding'] or 0) for item in project_data]
        }

    def get_revenue_by_month_data(self):
        """Get revenue data by month for the last 12 months"""
        from django.db.models.functions import TruncMonth

        twelve_months_ago = date.today() - timedelta(days=365)

        monthly_data = ProjectUnit.objects.filter(
            status='sold',
            sale_date__gte=twelve_months_ago
        ).annotate(
            month=TruncMonth('sale_date')
        ).values('month').annotate(
            revenue=Sum(F('unit_area_sqft') * F('price_per_spft')),
            collections=Sum('total_paid')
        ).order_by('month')

        return {
            'labels': [item['month'].strftime('%b %Y') for item in monthly_data],
            'revenue': [float(item['revenue'] or 0) for item in monthly_data],
            'collections': [float(item['collections'] or 0) for item in monthly_data]
        }


class InventoryReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Inventory Report - Simple unit listing with status"""
    template_name = 'estate/inventory_reports/inventory_report.html'
    permission_required = ['estate.view_projectunit']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get filter parameters
        project_id = self.request.GET.get('project')
        unit_type_id = self.request.GET.get('unit_type')
        floor_number = self.request.GET.get('floor_number')
        status = self.request.GET.get('status')
        client_name = self.request.GET.get('client_name')  # Add client name filter

        # Build filter query
        filters = Q()

        if project_id:
            filters &= Q(project_id=project_id)

        if unit_type_id:
            filters &= Q(unit_type_ref_id=unit_type_id)

        if floor_number and floor_number.strip():  # Only filter if floor_number is not empty
            try:
                floor_int = int(floor_number)
                filters &= Q(floor_number=floor_int)
            except ValueError:
                pass  # Skip invalid floor numbers

        if status:
            filters &= Q(status=status)

        # Add client name filtering
        if client_name:
            filters &= Q(
                Q(client__first_name__icontains=client_name) |
                Q(client__last_name__icontains=client_name) |
                Q(client_email__icontains=client_name) |
                Q(client_name__icontains=client_name)
            )

        # Get all units with filters
        units = ProjectUnit.objects.filter(filters).select_related(
            'project', 'unit_type_ref', 'client', 'sales_agent'
        ).order_by('project__name', 'block_number', 'floor_number', 'unit_number')

        # Get summary statistics
        total_units = units.count()
        available_units = units.filter(status='available').count()
        sold_units = units.filter(status='sold').count()
        reserved_units = units.filter(status='reserved').count()

        # Get unique floor numbers for filter dropdown - Show ALL floors from ALL projects
        floor_numbers_query = ProjectUnit.objects.all()
        
        # Apply project filter if specified
        if project_id:
            floor_numbers_query = floor_numbers_query.filter(project_id=project_id)
            
        # Get floor numbers safely - avoid empty string issues
        floor_numbers = list(floor_numbers_query
            .filter(floor_number__isnull=False)
            .values_list('floor_number', flat=True)
            .distinct()
            .order_by('floor_number'))

        # Get all projects for filter dropdown
        context['all_projects'] = Project.objects.filter(
            is_active=True
        ).order_by('name')

        # Get all unit types for filter dropdown
        context['all_unit_types'] = UnitType.objects.filter(
            is_active=True
        ).order_by('name')

        # Add data to context
        context['units'] = units
        context['total_units'] = total_units
        context['available_units'] = available_units
        context['sold_units'] = sold_units
        context['reserved_units'] = reserved_units
        context['floor_numbers'] = floor_numbers
        context['selected_project'] = project_id
        context['selected_unit_type'] = unit_type_id
        context['selected_floor'] = floor_number
        context['selected_status'] = status
        context['selected_client_name'] = client_name  # Add selected client name to context

        # Status options for filter
        context['status_options'] = [
            ('available', 'Available'),
            ('sold', 'Sold'),
            ('reserved', 'Reserved'),
            ('under_construction', 'Under Construction'),
            ('completed', 'Completed'),
            ('rented', 'Rented'),
        ]

        return context


class ExportInventoryReportView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Export inventory report to CSV"""
    permission_required = ['estate.view_projectunit']

    def get(self, request, *args, **kwargs):
        # Get filter parameters
        project_id = request.GET.get('project')
        unit_type_id = request.GET.get('unit_type')
        floor_number = request.GET.get('floor_number')
        status = request.GET.get('status')

        # Build filter query
        filters = Q()

        if project_id:
            filters &= Q(project_id=project_id)

        if unit_type_id:
            filters &= Q(unit_type_ref_id=unit_type_id)

        if floor_number:
            filters &= Q(floor_number=floor_number)

        if status:
            filters &= Q(status=status)

        # Get units
        units = ProjectUnit.objects.filter(filters).select_related(
            'project', 'unit_type_ref', 'client'
        ).order_by('project__name', 'block_number', 'floor_number', 'unit_number')

        # Create CSV response
        response = HttpResponse(content_type='text/csv')
        filename = f"inventory_report_{date.today()}.csv"
        response['Content-Disposition'] = f'attachment; filename="{filename}"'

        writer = csv.writer(response)

        # Write header
        writer.writerow(['INVENTORY REPORT'])
        writer.writerow(['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
        writer.writerow(['Total Units:', units.count()])
        writer.writerow([])

        # Write column headers
        writer.writerow([
            'No.', 'Project', 'Block', 'Floor', 'Unit Number', 'Unit Type',
            'Size (sqft)', 'Base Price', 'Status', 'Client', 'Sales Agent',
            'Sale Date', 'Created Date'
        ])

        # Write data rows
        for index, unit in enumerate(units, 1):
            writer.writerow([
                index,
                unit.project.name if unit.project else '',
                unit.block_number,
                unit.floor_number,
                unit.unit_number,
                unit.unit_type_ref.name if unit.unit_type_ref else '',
                f"{unit.unit_area_sqft:.2f}" if unit.unit_area_sqft else '',
                f"{unit.base_price:.2f}" if unit.base_price else '',
                unit.get_status_display(),
                unit.client.get_full_name() if unit.client else '',
                unit.sales_agent.get_full_name() if unit.sales_agent else '',
                unit.sale_date.strftime('%Y-%m-%d') if unit.sale_date else '',
                unit.created_at.strftime('%Y-%m-%d') if unit.created_at else ''
            ])

        # Write summary
        writer.writerow([])
        writer.writerow(['SUMMARY'])
        writer.writerow(['Total Units:', units.count()])
        writer.writerow(['Available:', units.filter(status='available').count()])
        writer.writerow(['Sold:', units.filter(status='sold').count()])
        writer.writerow(['Reserved:', units.filter(status='reserved').count()])
        writer.writerow(['Under Construction:', units.filter(status='under_construction').count()])

        return response


@login_required
@require_GET
def get_project_floors(request, project_id):
    """Get unique floor numbers for a project"""
    floors = ProjectUnit.objects.filter(
        project_id=project_id
    ).values_list('floor_number', flat=True).distinct().order_by('floor_number')

    return JsonResponse({'floors': list(floors)})


@login_required
@require_GET
def get_project_blocks(request, project_id):
    """Get unique block numbers for a project"""
    blocks = ProjectUnit.objects.filter(
        project_id=project_id
    ).exclude(block_number='').values_list('block_number', flat=True).distinct().order_by('block_number')

    return JsonResponse({'blocks': list(blocks)})


class UserProfileView(LoginRequiredMixin, DetailView):
    """User profile view for staff users"""
    model = CustomUser
    template_name = 'estate/users/profile.html'
    context_object_name = 'profile_user'

    def get_object(self):
        # Users can view their own profile or admins can view any
        if self.kwargs.get('pk'):
            return get_object_or_404(CustomUser, pk=self.kwargs['pk'])
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.get_object()

        # Only show tasks and projects for staff users (not clients)
        if not user.is_client:
            # Get assigned tasks
            context['assigned_tasks'] = ProjectTask.objects.filter(
                assigned_to=user
            ).select_related('project').order_by('-start_date')[:10]

            context['assigned_tasks_count'] = ProjectTask.objects.filter(
                assigned_to=user
            ).count()

            # Get created tasks
            context['created_tasks'] = ProjectTask.objects.filter(
                created_by=user
            ).select_related('project').order_by('-created_at')[:5]

            context['created_tasks_count'] = ProjectTask.objects.filter(
                created_by=user
            ).count()

            # Get created projects
            context['created_projects'] = Project.objects.filter(
                created_by=user
            ).order_by('-created_at')[:10]

            context['created_projects_count'] = Project.objects.filter(
                created_by=user
            ).count()

        # Check if user can edit this profile
        context['can_edit'] = self.request.user == user or self.request.user.has_perm('auth.change_user')

        return context

    def test_func(self):
        # Users can view their own profile or admins can view any
        user = self.get_object()
        return self.request.user == user or self.request.user.has_perm('auth.view_user')


class UserProfileUpdateView(LoginRequiredMixin, UserPassesTestMixin, SuccessMessageMixin, UpdateView):
    """Update user profile - only editable fields"""
    model = CustomUser
    form_class = UserProfileUpdateForm
    template_name = 'estate/users/profile_update.html'
    success_url = reverse_lazy('user_profile')
    success_message = "Your profile has been updated successfully."

    def get_object(self):
        # Users can only update their own profile
        if self.kwargs.get('pk'):
            # Check if user is trying to edit their own profile or has permission
            user = get_object_or_404(CustomUser, pk=self.kwargs['pk'])
            if self.request.user != user and not self.request.user.has_perm('auth.change_user'):
                raise PermissionDenied("You can only edit your own profile.")
            return user
        return self.request.user

    def test_func(self):
        # Users can edit their own profile or admins can edit any
        user = self.get_object()
        return self.request.user == user or self.request.user.has_perm('auth.change_user')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs


from decimal import Decimal, InvalidOperation
from datetime import datetime

class BulkTaskCreateView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'estate/tasks/task_bulk_create.html'
    permission_required = 'estate.add_projecttask'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['projects'] = Project.objects.filter(is_active=True).order_by('name')
        
        # Only show staff users (exclude clients and sales people)
        context['users'] = CustomUser.objects.filter(
            is_active=True, 
            is_client=False,
            is_sales=False,
            is_salesagent=False
        ).order_by('first_name', 'last_name')
        
        # Add working hours choices for display in template
        context['hours_per_day_choices'] = [
            (8, '8 Hours (Standard)'),
            (12, '12 Hours (Extended)'),
            (24, '24 Hours (Round-the-clock)')
        ]
        
        context['working_days_choices'] = [
            ('6_day', '6 Days/Week (Excluding Sunday)'),
            ('7_day', '7 Days/Week (Full Week)')
        ]
        
        return context

    def post(self, request, *args, **kwargs):
        project_id = request.POST.get('project')
        task_total = int(request.POST.get('task_total_count', 1))

        if not project_id:
            messages.error(request, 'Please select a project.')
            return redirect('bulk_task_create')

        try:
            project = Project.objects.get(pk=project_id)
        except Project.DoesNotExist:
            messages.error(request, 'Selected project does not exist.')
            return redirect('bulk_task_create')

        created_count = 0
        errors = []

        for i in range(task_total):
            prefix = f'tasks-{i}-'
            name = request.POST.get(f'{prefix}name', '').strip()
            description = request.POST.get(f'{prefix}description', '').strip()
            start_date = request.POST.get(f'{prefix}start_date')
            expected_completion_date = request.POST.get(f'{prefix}expected_completion_date')
            hours_per_day = request.POST.get(f'{prefix}hours_per_day', 8)
            working_days_schedule = request.POST.get(f'{prefix}working_days_schedule', '6_day')
            priority = request.POST.get(f'{prefix}priority', 'medium')
            status = request.POST.get(f'{prefix}status', 'not_started')
            assigned_to_id = request.POST.get(f'{prefix}assigned_to') or None

            # Let the model calculate planned_man_hours using the new flexible settings
            if not name or not start_date or not expected_completion_date:
                errors.append(f'Task {i + 1}: Name, Start Date, and Expected Completion Date are required.')
                continue

            try:
                # Create task instance first (not saved yet)
                task = ProjectTask(
                    project=project,
                    name=name,
                    description=description,
                    start_date=start_date,
                    expected_completion_date=expected_completion_date,
                    hours_per_day=int(hours_per_day) if hours_per_day else 8,
                    working_days_schedule=working_days_schedule,
                    allocated_budget=Decimal(request.POST.get(f'{prefix}allocated_budget', '0') or '0'),
                    priority=priority,
                    status=status,
                    created_by=request.user,
                )

                # The planned_man_hours will be automatically calculated in the model's save method
                # using the new hours_per_day and working_days_schedule fields

                if assigned_to_id:
                    task.assigned_to_id = int(assigned_to_id)

                task.save()
                created_count += 1

            except Exception as e:
                errors.append(f'Task {i + 1} ("{name}"): {str(e)}')

        if created_count > 0:
            messages.success(request, f'{created_count} task(s) created successfully!')
            project.update_progress_from_tasks()

        for error in errors:
            messages.error(request, error)

        if created_count > 0 and not errors:
            return redirect('task_list')

        return redirect('bulk_task_create')


class StaffListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for staff members only (non-client users)"""
    model = CustomUser
    template_name = 'estate/users/staff_list.html'
    context_object_name = 'staff_members'
    permission_required = 'auth.view_user'
    paginate_by = 20

    def get_queryset(self):
        queryset = CustomUser.objects.filter(
            is_active=True,
            is_client=False,
            is_salesagent=False
        ).select_related('position')

        search = self.request.GET.get('search')
        department = self.request.GET.get('department')
        is_active_employee = self.request.GET.get('is_active_employee')
        start_date_from = self.request.GET.get('start_date_from')
        start_date_to = self.request.GET.get('start_date_to')

        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(contact__icontains=search) |
                Q(username__icontains=search)
            )

        if department and department != 'all':
            queryset = queryset.filter(position__department__icontains=department)

        if is_active_employee:
            if is_active_employee == 'active':
                queryset = queryset.filter(is_active_employee=True)
            elif is_active_employee == 'inactive':
                queryset = queryset.filter(is_active_employee=False)

        if start_date_from:
            queryset = queryset.filter(start_date__gte=start_date_from)
        if start_date_to:
            queryset = queryset.filter(start_date__lte=start_date_to)

        return queryset.order_by('first_name', 'last_name')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from django.contrib.auth.models import Group

        queryset = self.get_queryset()
        context['total_staff'] = queryset.count()
        context['active_employees'] = queryset.filter(is_active_employee=True).count()
        context['sales_staff'] = queryset.filter(is_sales=True).count()

        try:
            manager_group = Group.objects.get(name='Manager')
            context['manager_count'] = manager_group.customuser_set.filter(
                is_active=True, is_client=False
            ).count()
        except Group.DoesNotExist:
            context['manager_count'] = 0

        context['departments'] = Position.objects.filter(
            is_active=True,
            department__isnull=False
        ).values_list('department', flat=True).distinct()

        context['search_value'] = self.request.GET.get('search', '')
        context['department_value'] = self.request.GET.get('department', 'all')
        context['is_active_employee_value'] = self.request.GET.get('is_active_employee', '')

        return context
# ==================== PROJECT STAFF DASHBOARD ====================

class ProjectStaffDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Dashboard for project staff - focused on projects, tasks, and units"""
    template_name = 'estate/project_staff/dashboard.html'
    permission_required = 'estate.can_view_project_staff_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)
        user = self.request.user
        
        # DEBUG: Print user info
        # print(f"DEBUG: ProjectStaff User = {user.username}, ID = {user.id}")
        # print(f"DEBUG: User is_superuser = {user.is_superuser}")
        # print(f"DEBUG: User groups = {[group.name for group in user.groups.all()]}")
        
        # Check if user should see all data (superuser, supervisor, or manager)
        can_view_all_data = (
            user.is_superuser or 
            user.groups.filter(name__in=['Supervisor', 'Manager']).exists()
        )
        
        # print(f"DEBUG: Can view all project data = {can_view_all_data}")

        # Get tasks and projects based on user permissions
        if can_view_all_data:
            # Show all tasks for superusers, supervisors, and managers
            user_tasks_queryset = ProjectTask.objects.select_related('project').order_by('-created_at')
            
            # Get all active projects
            user_projects = Project.objects.filter(
                is_active=True
            ).distinct().select_related('country', 'city')
            
            # Get all units from all projects
            user_project_units = ProjectUnit.objects.select_related('project', 'client')
            
            # print(f"DEBUG: Showing ALL tasks - Count: {user_tasks_queryset.count()}")
            # print(f"DEBUG: Showing ALL projects - Count: {user_projects.count()}")
            # print(f"DEBUG: Showing ALL units - Count: {user_project_units.count()}")
        else:
            # Show only assigned tasks/projects for regular users
            user_tasks_queryset = ProjectTask.objects.filter(
                assigned_to=user
            ).select_related('project').order_by('-created_at')

            # Get projects that the user has tasks assigned to
            user_projects = Project.objects.filter(
                tasks__assigned_to=user,
                is_active=True
            ).distinct().select_related('country', 'city')

            # Get units from user's projects
            user_project_units = ProjectUnit.objects.filter(
                project__in=user_projects
            ).select_related('project', 'client')
            
            # print(f"DEBUG: Showing assigned tasks only - Count: {user_tasks_queryset.count()}")
            # print(f"DEBUG: Showing user's projects only - Count: {user_projects.count()}")
            # print(f"DEBUG: Showing units from user's projects only - Count: {user_project_units.count()}")

        # 1. PROJECT STATISTICS (all projects or user's projects based on permissions)
        context['total_projects'] = user_projects.count()
        context['active_projects'] = user_projects.filter(status='active').count()
        context['completed_projects'] = user_projects.filter(status='completed').count()

        # 2. UNIT STATISTICS (all units or user's project units based on permissions)
        context['total_units'] = user_project_units.count()
        context['sold_units'] = user_project_units.filter(status='sold').count()
        context['available_units'] = user_project_units.filter(status='available').count()
        context['reserved_units'] = user_project_units.filter(status='reserved').count()
        context['under_construction_units'] = user_project_units.filter(status='under_construction').count()

        # Unit status for chart (all units or user's project units based on permissions)
        unit_status_distribution = user_project_units.values('status').annotate(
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

        # 3. TASK STATISTICS (all tasks or user's tasks based on permissions)
        context['active_tasks'] = user_tasks_queryset.filter(status='in_progress').count()
        context['completed_tasks'] = user_tasks_queryset.filter(status='completed').count()
        context['in_progress_tasks'] = user_tasks_queryset.filter(status='in_progress').count()
        context['overdue_tasks'] = user_tasks_queryset.filter(
            expected_completion_date__lt=today,
            status__in=['not_started', 'in_progress']
        ).count()

        # 4. RECENT PROJECTS (all projects or user's projects based on permissions)
        context['recent_projects'] = user_projects.annotate(
            units_sold_count=Count('units', filter=Q(units__status='sold')),
            total_units_count=Count('units')
        ).order_by('-created_at')[:5]

        # 5. TASKS SUMMARY (all tasks or user's tasks based on permissions)
        # Get counts before slicing
        context['my_tasks_count'] = user_tasks_queryset.count()
        context['my_completed_tasks'] = user_tasks_queryset.filter(status='completed').count()
        context['my_pending_tasks'] = user_tasks_queryset.filter(status__in=['not_started', 'in_progress']).count()
        
        # Get top 5 not completed tasks ordered by start date
        not_completed_tasks = user_tasks_queryset.exclude(status='completed').order_by('-start_date')[:5]
        context['my_tasks'] = not_completed_tasks

        # 6. UNITS RECENTLY UPDATED (all units or user's project units based on permissions)
        context['recent_units'] = user_project_units.order_by('-updated_at')[:10]

        # 7. UPCOMING DEADLINES (all tasks or user's tasks based on permissions)
        upcoming_deadlines = user_tasks_queryset.filter(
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

        # 8. OVERDUE TASKS (all tasks or user's tasks based on permissions)
        overdue_tasks = user_tasks_queryset.filter(
            expected_completion_date__lt=today,
            status__in=['not_started', 'in_progress']
        ).select_related('project', 'assigned_to').order_by('expected_completion_date')[:10]
        
        for task in overdue_tasks:
            task.days_overdue = (today - task.expected_completion_date).days
            if task.days_overdue <= 3:
                task.overdue_urgency = 'recent'
            elif task.days_overdue <= 7:
                task.overdue_urgency = 'moderate'
            else:
                task.overdue_urgency = 'critical'
        
        context['overdue_tasks'] = overdue_tasks
        context['overdue_tasks_count'] = overdue_tasks.count()

        # 9. OVER BUDGET TASKS (all tasks or user's tasks based on permissions)
        over_budget_tasks = user_tasks_queryset.filter(
            allocated_budget__lt=F('completed_hours') * 50,  # Assuming 50 ETB per hour as standard rate
            status__in=['in_progress', 'completed']
        ).select_related('project').order_by('-allocated_budget')[:10]
        
        for task in over_budget_tasks:
            # Calculate actual cost based on completed hours
            task.actual_cost = task.completed_hours * 50  # Standard rate
            task.budget_variance = task.actual_cost - task.allocated_budget
            task.budget_variance_percentage = (task.budget_variance / task.allocated_budget * 100) if task.allocated_budget > 0 else 0
        
        context['over_budget_tasks'] = over_budget_tasks
        context['over_budget_tasks_count'] = over_budget_tasks.count()

        return context


class SalesDashboardView(LoginRequiredMixin, TemplateView):
    """Sales Dashboard View - Filtered by logged-in sales user"""
    template_name = 'estate/sales/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # DEBUG: Print user info
        # print(f"DEBUG: User = {user.username}, ID = {user.id}")
        # print(f"DEBUG: User is_superuser = {user.is_superuser}")
        # print(f"DEBUG: User groups = {[group.name for group in user.groups.all()]}")
        
        # Get current date
        today = timezone.now().date()
        
        # Check if user should see all leads (superuser, supervisor, or manager)
        can_view_all_leads = (
            user.is_superuser or 
            user.groups.filter(name__in=['Supervisor', 'Manager']).exists()
        )
        
        # print(f"DEBUG: Can view all leads = {can_view_all_leads}")
        
        # 1. LEAD STATISTICS
        if can_view_all_leads:
            # Show all leads for superusers, supervisors, and managers
            user_leads = SalesLead.objects.filter(
                is_active=True
            ).select_related('interested_in', 'interested_unit_type', 'converted_unit')
            # print(f"DEBUG: Showing ALL leads - Count: {user_leads.count()}")
        else:
            # Show only assigned leads for regular sales users
            user_leads = SalesLead.objects.filter(
                assigned_to=user,
                is_active=True
            ).select_related('interested_in', 'interested_unit_type', 'converted_unit')
            # print(f"DEBUG: Showing assigned leads only - Count: {user_leads.count()}")
        
        # Lead counts by status
        context['total_leads'] = user_leads.count()
        context['new_leads'] = user_leads.filter(status='new').count()
        context['contacted_leads'] = user_leads.filter(status='contacted').count()
        context['qualified_leads'] = user_leads.filter(status='qualified').count()
        context['proposal_sent_leads'] = user_leads.filter(status='proposal_sent').count()
        context['negotiation_leads'] = user_leads.filter(status='negotiation').count()
        context['won_leads'] = user_leads.filter(status='won').count()
        context['lost_leads'] = user_leads.filter(status='lost').count()
        
        # DEBUG: Print status counts
        # print(f"DEBUG: Status counts - New: {context['new_leads']}, Contacted: {context['contacted_leads']}, Qualified: {context['qualified_leads']}")
        
        # Lead counts by priority
        context['high_priority_leads'] = user_leads.filter(priority='high').count()
        context['urgent_leads'] = user_leads.filter(priority='urgent').count()
        context['medium_priority_leads'] = user_leads.filter(priority='medium').count()
        context['low_priority_leads'] = user_leads.filter(priority='low').count()
        
        # Conversion statistics
        context['converted_leads'] = user_leads.filter(converted_to_client__isnull=False).count()
        context['total_conversion_value'] = user_leads.filter(
            converted_to_client__isnull=False
        ).aggregate(total=Sum('conversion_value'))['total'] or 0
        
        # 2. FOLLOW-UP STATISTICS
        if can_view_all_leads:
            # Show all follow-ups for superusers, supervisors, and managers
            user_followups = LeadFollowUp.objects.all().select_related('lead')
            # print(f"DEBUG: Showing ALL follow-ups - Count: {user_followups.count()}")
        else:
            # Show only user's follow-ups for regular sales users
            user_followups = LeadFollowUp.objects.filter(
                lead__assigned_to=user
            ).select_related('lead')
            # print(f"DEBUG: Showing assigned follow-ups only - Count: {user_followups.count()}")
        
        context['total_followups'] = user_followups.count()
        context['followups_today'] = user_followups.filter(followup_date__date=today).count()
        context['followups_this_week'] = user_followups.filter(
            followup_date__date__gte=today - timezone.timedelta(days=7)
        ).count()
        context['followups_this_month'] = user_followups.filter(
            followup_date__date__gte=today - timezone.timedelta(days=30)
        ).count()
        
        # Upcoming follow-ups
        upcoming_followups = user_followups.filter(
            next_followup_date__gte=today
        ).order_by('next_followup_date')[:10]
        context['upcoming_followups'] = upcoming_followups
        context['upcoming_followups_count'] = upcoming_followups.count()
        
        # Overdue follow-ups
        overdue_followups = user_followups.filter(
            next_followup_date__lt=today
        ).order_by('next_followup_date')[:10]
        context['overdue_followups'] = overdue_followups
        context['overdue_followups_count'] = overdue_followups.count()
        
        # 3. RECENT LEADS (user's leads only)
        recent_leads = user_leads.order_by('-created_date')[:10]
        context['recent_leads'] = recent_leads
        
        # 4. LEADS BY SOURCE (user's leads only)
        leads_by_source = user_leads.values('source').annotate(
            count=Count('id')
        ).order_by('-count')
        context['leads_by_source'] = list(leads_by_source)
        
        # 5. LEADS BY PROJECT (user's leads only)
        leads_by_project = user_leads.filter(
            interested_in__isnull=False
        ).values('interested_in__name').annotate(
            count=Count('id')
        ).order_by('-count')
        context['leads_by_project'] = list(leads_by_project)
        
        # 6. MONTHLY PERFORMANCE (last 6 months)
        monthly_performance = []
        for i in range(6):
            month_start = today.replace(day=1) - timezone.timedelta(days=30*i)
            month_end = (month_start + timezone.timedelta(days=32)).replace(day=1) - timezone.timedelta(days=1)
            
            month_leads = user_leads.filter(
                created_date__date__gte=month_start,
                created_date__date__lte=month_end
            )
            
            monthly_performance.append({
                'month': month_start.strftime('%b %Y'),
                'leads_created': month_leads.count(),
                'leads_converted': month_leads.filter(converted_to_client__isnull=False).count(),
                'conversion_value': month_leads.filter(
                    converted_to_client__isnull=False
                ).aggregate(total=Sum('conversion_value'))['total'] or 0
            })
        
        context['monthly_performance'] = list(reversed(monthly_performance))
        
        # 7. TODAY'S ACTIVITIES
        today_activities = user_followups.filter(
            followup_date__date=today
        ).order_by('-followup_date')[:10]
        context['today_activities'] = today_activities
        context['today_activities_count'] = today_activities.count()
        
        # 8. HOT LEADS (high priority + recent activity)
        hot_leads = user_leads.filter(
            priority__in=['high', 'urgent'],
            status__in=['new', 'contacted', 'qualified']
        ).order_by('-created_date')[:10]
        context['hot_leads'] = hot_leads
        context['hot_leads_count'] = hot_leads.count()
        
        # 9. STALLED LEADS (no follow-up for 14+ days)
        stalled_cutoff = today - timezone.timedelta(days=14)
        stalled_leads = user_leads.filter(
            status__in=['contacted', 'qualified', 'proposal_sent'],
            followups__followup_date__lt=stalled_cutoff
        ).distinct().order_by('-created_date')[:10]
        context['stalled_leads'] = stalled_leads
        context['stalled_leads_count'] = stalled_leads.count()
        
        # 10. SALES TARGETS (placeholder - can be made configurable)
        monthly_target = 5  # Can be made user-specific
        monthly_achieved = user_leads.filter(
            created_date__date__gte=today.replace(day=1),
            status='won'
        ).count()
        context['monthly_target'] = monthly_target
        context['monthly_achieved'] = monthly_achieved
        context['target_percentage'] = (monthly_achieved / monthly_target * 100) if monthly_target > 0 else 0
        
        return context


class FinanceDashboardView(LoginRequiredMixin, TemplateView):
    """Finance Dashboard View - Company-wide payment data from main dashboard and ManualPaymentRequest model"""
    template_name = 'estate/finance/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Get current date
        today = timezone.now().date()
        
        # 1. MAIN DASHBOARD PAYMENT DATA (from main dashboard logic)
        # Total Units and Payments (company-wide)
        total_units = ProjectUnit.objects.count()
        sold_units = ProjectUnit.objects.filter(status='sold').count()
        available_units = ProjectUnit.objects.filter(status='available').count()
        reserved_units = ProjectUnit.objects.filter(status='reserved').count()
        under_construction_units = ProjectUnit.objects.filter(status='under_construction').count()
        
        context['total_units'] = total_units
        context['sold_units'] = sold_units
        context['available_units'] = available_units
        context['reserved_units'] = reserved_units
        context['under_construction_units'] = under_construction_units
        
        # Collections Data (company-wide)
        from django.db.models import Sum, Count, Q, F, Avg
        from .models import UnitPayment, PaymentSchedule
        
        # Total collected from unit payments
        total_collected = UnitPayment.objects.aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Today's collection
        collected_today = UnitPayment.objects.filter(
            payment_date=today
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Payment counts
        paid_payments_count = UnitPayment.objects.filter(
            payment_date__isnull=False
        ).count()
        
        sent_payments_count = PaymentSchedule.objects.filter(
            status='sent'
        ).count()
        
        pending_payments_count = PaymentSchedule.objects.filter(
            status='pending'
        ).count()
        
        context['total_collected'] = total_collected
        context['collected_today'] = collected_today
        context['paid_payments_count'] = paid_payments_count
        context['sent_payments_count'] = sent_payments_count
        context['pending_payments_count'] = pending_payments_count
        
        # 2. MANUAL PAYMENT REQUEST DATA (company-wide)
        manual_requests = ManualPaymentRequest.objects.all().select_related(
            'client', 'project', 'unit', 'payment_plan'
        )
        
        # Outstanding Payments (company-wide) - Calculate from project financial summary
        total_outstanding = 0
        # Calculate from PaymentSchedule (main dashboard data)
        schedule_outstanding = PaymentSchedule.objects.filter(
            status__in=['pending', 'overdue']
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Calculate from ManualPaymentRequest outstanding amounts
        manual_outstanding = manual_requests.aggregate(total=Sum('outstanding_amount'))['total'] or 0
        
        total_outstanding = schedule_outstanding + manual_outstanding
        
        # Overdue payments (company-wide) - Count from both PaymentSchedule and ManualPaymentRequest
        overdue_schedule_count = PaymentSchedule.objects.filter(
            due_date__lt=today,
            status__in=['pending', 'overdue']
        ).count()
        
        overdue_manual_count = manual_requests.filter(
            original_due_date__lt=today,
            status__in=['pending', 'sent', 'partially_paid']
        ).count()
        
        overdue_payments_count = overdue_schedule_count + overdue_manual_count
        
        # For table display - get PaymentSchedule overdue items
        overdue_payments_list = PaymentSchedule.objects.filter(
            due_date__lt=today,
            status__in=['pending', 'overdue']
        ).order_by('due_date')
        
        # Calculate average overdue days
        avg_overdue_days = 0
        if overdue_payments_list.exists():
            total_overdue_days = sum(
                (today - payment.due_date).days 
                for payment in overdue_payments_list
            )
            avg_overdue_days = total_overdue_days // overdue_payments_list.count()
        
        context['total_outstanding'] = total_outstanding
        context['overdue_payments_count'] = overdue_payments_count
        context['avg_overdue_days'] = avg_overdue_days
        context['overdue_payments_list'] = overdue_payments_list[:10]  # Top 10 overdue
        
        # Schedule Payments (company-wide)
        total_schedule_amount = PaymentSchedule.objects.aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        upcoming_schedules_count = PaymentSchedule.objects.filter(
            due_date__gte=today,
            status__in=['pending', 'sent']
        ).count()
        
        total_schedule_count = PaymentSchedule.objects.count()
        
        # Next 7 days schedule
        next_7_days = today + timezone.timedelta(days=7)
        upcoming_schedules = PaymentSchedule.objects.filter(
            due_date__gte=today,
            due_date__lte=next_7_days,
            status__in=['pending', 'sent']
        ).order_by('due_date')[:10]
        
        context['total_schedule_amount'] = total_schedule_amount
        context['upcoming_schedules_count'] = upcoming_schedules_count
        context['total_schedule_count'] = total_schedule_count
        context['upcoming_schedules'] = upcoming_schedules
        
        # Manual Payment Statistics
        context['total_manual_requests'] = manual_requests.count()
        context['manual_requests_draft'] = manual_requests.filter(status='draft').count()
        context['manual_requests_pending'] = manual_requests.filter(status='pending').count()
        context['manual_requests_sent'] = manual_requests.filter(status='sent').count()
        context['manual_requests_partially_paid'] = manual_requests.filter(status='partially_paid').count()
        context['manual_requests_paid'] = manual_requests.filter(status='paid').count()
        context['manual_requests_overdue'] = manual_requests.filter(status='overdue').count()
        context['manual_requests_cancelled'] = manual_requests.filter(status='cancelled').count()
        
        # Manual Payment Amounts
        total_manual_amount = manual_requests.aggregate(total=Sum('amount'))['total'] or 0
        total_manual_paid = manual_requests.aggregate(total=Sum('amount_paid'))['total'] or 0
        total_manual_outstanding = manual_requests.aggregate(total=Sum('outstanding_amount'))['total'] or 0
        
        context['total_manual_amount'] = total_manual_amount
        context['total_manual_paid'] = total_manual_paid
        context['total_manual_outstanding'] = total_manual_outstanding
        
        # Manual Payment Types
        manual_by_type = manual_requests.values('payment_type').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('-total_amount')
        context['manual_by_type'] = list(manual_by_type)
        
        # Manual Payments by Project
        manual_by_project = manual_requests.values('project__name').annotate(
            count=Count('id'),
            total_amount=Sum('amount')
        ).order_by('-total_amount')
        context['manual_by_project'] = list(manual_by_project)
        
        # Recent Manual Payment Requests
        recent_manual_requests = manual_requests.order_by('-created_at')[:5]
        context['recent_manual_requests'] = recent_manual_requests
        
        # Overdue Manual Payments
        overdue_manual_requests = manual_requests.filter(
            original_due_date__lt=today,
            status__in=['pending', 'sent', 'partially_paid']
        ).order_by('original_due_date')[:10]
        
        # Add days_overdue calculation to each request
        for request in overdue_manual_requests:
            if request.original_due_date:
                request.days_overdue = (today - request.original_due_date).days
            else:
                request.days_overdue = 0
        
        context['overdue_manual_requests'] = overdue_manual_requests
        context['overdue_manual_requests_count'] = overdue_manual_requests.count()
        
        # Manual Payments Due This Week
        week_end = today + timezone.timedelta(days=7)
        due_this_week_manual = manual_requests.filter(
            original_due_date__gte=today,
            original_due_date__lte=week_end,
            status__in=['draft', 'pending', 'sent']
        ).order_by('original_due_date')[:10]
        context['due_this_week_manual'] = due_this_week_manual
        context['due_this_week_manual_count'] = due_this_week_manual.count()
        
        # 3. MONTHLY FINANCIAL PERFORMANCE (last 6 months)
        monthly_financial = []
        for i in range(6):
            month_start = today.replace(day=1) - timezone.timedelta(days=30*i)
            month_end = (month_start + timezone.timedelta(days=32)).replace(day=1) - timezone.timedelta(days=1)
            
            # Unit payments in this month
            month_unit_payments = UnitPayment.objects.filter(
                payment_date__gte=month_start,
                payment_date__lte=month_end
            )
            
            # Manual payments in this month
            month_manual_payments = manual_requests.filter(
                collected_date__gte=month_start,
                collected_date__lte=month_end
            )
            
            monthly_financial.append({
                'month': month_start.strftime('%b %Y'),
                'unit_collected': month_unit_payments.aggregate(total=Sum('amount'))['total'] or 0,
                'manual_collected': month_manual_payments.aggregate(total=Sum('amount_paid'))['total'] or 0,
                'total_collected': (month_unit_payments.aggregate(total=Sum('amount'))['total'] or 0) + 
                                 (month_manual_payments.aggregate(total=Sum('amount_paid'))['total'] or 0),
                'manual_requests_count': month_manual_payments.count(),
                'unit_payments_count': month_unit_payments.count()
            })
        
        context['monthly_financial'] = list(reversed(monthly_financial))
        
        # 4. PAYMENT EFFICIENCY METRICS
        # Average collection time for manual payments
        collected_manual_requests = manual_requests.filter(
            collected_date__isnull=False,
            created_at__isnull=False
        )
        
        avg_collection_days = 0
        if collected_manual_requests.exists():
            total_collection_days = sum(
                (req.collected_date - req.created_at.date()).days
                for req in collected_manual_requests
            )
            avg_collection_days = total_collection_days // collected_manual_requests.count()
        
        context['avg_collection_days'] = avg_collection_days
        
        # Payment request efficiency (sent vs paid)
        payment_efficiency = 0
        if context['manual_requests_sent'] > 0:
            payment_efficiency = (context['manual_requests_paid'] / context['manual_requests_sent']) * 100
        
        context['payment_efficiency'] = round(payment_efficiency, 1)
        
        # 5. PROJECT FINANCIAL SUMMARY
        project_financial_summary = []
        projects = Project.objects.annotate(
            manual_request_count=Count('manual_payment_requests'),
            manual_request_total=Sum('manual_payment_requests__amount'),
            manual_paid_total=Sum('manual_payment_requests__amount_paid')
        ).order_by('-manual_request_total')[:10]
        
        for project in projects:
            project_financial_summary.append({
                'name': project.name,
                'manual_request_count': project.manual_request_count or 0,
                'manual_request_total': project.manual_request_total or 0,
                'manual_paid_total': project.manual_paid_total or 0,
                'manual_outstanding': (project.manual_request_total or 0) - (project.manual_paid_total or 0)
            })
        
        context['project_financial_summary'] = project_financial_summary
        
        return context


class ProjectProgressView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for project progress with gallery, progress bars, and completed tasks"""
    model = ProjectTask
    template_name = 'estate/clients/project_progress.html'
    context_object_name = 'tasks'
    paginate_by = 20
    permission_required = 'estate.can_view_own_units'
    
    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('client_dashboard')
        return super().dispatch(request, *args, **kwargs)
    
    def get_queryset(self):
        """Get tasks for the specific project"""
        project_pk = self.kwargs.get('pk')
        self.project = get_object_or_404(Project, pk=project_pk)
        
        # Check if client has any units in this project
        user = self.request.user
        has_access = ProjectUnit.objects.filter(
            Q(project=self.project) & 
            (Q(client_email=user.email) | 
             Q(client_name__icontains=user.first_name) | 
             Q(client=user))
        ).exists()
        
        if not has_access:
            messages.error(self.request, 'You do not have access to this project.')
            return ProjectTask.objects.none()
        
        # Get tasks for this project, ordered by priority and start date
        queryset = ProjectTask.objects.filter(
            project=self.project
        ).select_related(
            'task_template', 'assigned_to', 'created_by', 'payment_trigger'
        ).order_by('-is_completed', 'priority', 'start_date')
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project = self.project
        
        # Basic project info
        context['project'] = project
        
        # Project photos for gallery
        context['photos'] = ProjectPhoto.objects.filter(
            project=project
        ).order_by('-uploaded_at')
        
        # Get overall progress from project
        context['overall_progress'] = float(project.overall_progress or 0)
        
        # Get tasks for statistics (using the queryset)
        tasks_queryset = self.get_queryset()
        
        # Task statistics
        total_tasks = tasks_queryset.count()
        completed_tasks = tasks_queryset.filter(is_completed=True).count()
        in_progress_tasks = tasks_queryset.filter(status='in_progress').count()
        on_hold_tasks = tasks_queryset.filter(status='on_hold').count()
        not_started_tasks = tasks_queryset.filter(status='not_started').count()
        
        # Calculate completion percentage
        completion_percentage = 0
        if total_tasks > 0:
            completion_percentage = (completed_tasks / total_tasks) * 100
        
        context.update({
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'in_progress_tasks': in_progress_tasks,
            'on_hold_tasks': on_hold_tasks,
            'not_started_tasks': not_started_tasks,
            'completion_percentage': completion_percentage,
        })
        
        # Task breakdown by priority
        priority_stats = {}
        for priority in ['critical', 'high', 'medium', 'low']:
            count = tasks_queryset.filter(priority=priority).count()
            priority_stats[priority] = count
        
        context['priority_stats'] = priority_stats
        
        # Budget information
        total_budget = Decimal(str(project.total_budget or 0))
        spent_budget = Decimal(str(project.spent_budget or 0))
        allocated_budget = Decimal(str(project.allocated_budget or 0))
        
        # Calculate budget utilization
        budget_utilization = 0
        if total_budget > 0:
            budget_utilization = (spent_budget / total_budget * 100)
        
        context.update({
            'total_budget': total_budget,
            'spent_budget': spent_budget,
            'allocated_budget': allocated_budget,
            'budget_utilization': budget_utilization,
            'remaining_budget': total_budget - spent_budget,
        })
        
        # Get completed tasks for display (already in context['tasks'])
        
        return context


# Sales Agent Management Views
class SalesAgentRegistrationView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    """View for registering new sales agents"""
    model = CustomUser
    form_class = SalesAgentRegistrationForm
    template_name = 'estate/users/sales_agent_form.html'
    success_url = reverse_lazy('sales_agent_list')
    permission_required = 'auth.add_user'

    def form_valid(self, form):
        response = super().form_valid(form)
        # Add sales agent to sales group if it exists
        try:
            from django.contrib.auth.models import Group
            sales_group = Group.objects.get(name='Sales Agents')
            form.instance.groups.add(sales_group)
            messages.success(self.request, f'Sales agent {form.instance.get_full_name()} has been registered successfully!')
        except Group.DoesNotExist:
            messages.warning(self.request, 'Sales agent created but no "Sales Agents" group found. Please create the group and assign permissions.')
        except Exception as e:
            messages.warning(self.request, f'Sales agent created but group assignment failed: {str(e)}')
        
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Register Sales Agent'
        context['subtitle'] = 'Create a new sales agent account'
        return context


class SalesAgentListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for listing all sales agents"""
    model = CustomUser
    template_name = 'estate/users/sales_agent_list.html'
    context_object_name = 'sales_agents'
    permission_required = 'auth.view_user'
    paginate_by = 20

    def get_queryset(self):
        return CustomUser.objects.filter(is_salesagent=True).order_by('-date_joined')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Sales Agents'
        context['subtitle'] = 'Manage sales agents'
        context['total_agents'] = self.get_queryset().count()
        return context


class SalesAgentDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """View for viewing sales agent details"""
    model = CustomUser
    template_name = 'estate/users/sales_agent_detail.html'
    context_object_name = 'agent'
    permission_required = 'auth.view_user'

    def get_queryset(self):
        return CustomUser.objects.filter(is_salesagent=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        agent = self.get_object()
        
        # Get agent's commission records
        from estate.models import CommissionRecord
        agent_commissions = CommissionRecord.objects.filter(agent=agent).order_by('-created_at')
        
        # Calculate commission statistics
        total_commission = agent_commissions.aggregate(
            total=Sum('net_commission'))['total'] or Decimal('0')
        total_calculated = agent_commissions.aggregate(
            total=Sum('calculated_commission'))['total'] or Decimal('0')
        total_withholding = agent_commissions.aggregate(
            total=Sum('withholding_tax_amount'))['total'] or Decimal('0')
        
        # Status breakdown
        fully_collected = agent_commissions.filter(status='fully_collected').count()
        partially_collected = agent_commissions.filter(status='partially_collected').count()
        pending_collection = agent_commissions.filter(status='pending_collection').count()
        
        # Average commission per deal
        avg_commission = agent_commissions.aggregate(
            avg=Sum('net_commission'))['avg'] or Decimal('0')
        
        context['title'] = f'Sales Agent - {agent.get_full_name()}'
        context['subtitle'] = 'Agent details and commission history'
        context['agent_commissions'] = agent_commissions
        context['total_commission'] = total_commission
        context['total_calculated'] = total_calculated
        context['total_withholding'] = total_withholding
        context['commission_count'] = agent_commissions.count()
        context['fully_collected_count'] = fully_collected
        context['partially_collected_count'] = partially_collected
        context['pending_collection_count'] = pending_collection
        context['avg_commission'] = avg_commission
        return context


class SalesAgentUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    """View for updating sales agent information"""
    model = CustomUser
    form_class = SalesAgentRegistrationForm
    template_name = 'estate/users/sales_agent_form.html'
    success_url = reverse_lazy('sales_agent_list')
    permission_required = 'auth.change_user'

    def get_queryset(self):
        return CustomUser.objects.filter(is_salesagent=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Update Sales Agent'
        context['subtitle'] = 'Edit sales agent information'
        context['is_edit'] = True
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # For editing, we don't need to set password as required
        kwargs['initial'] = {
            'username': self.object.username,
            'email': self.object.email,
            'first_name': self.object.first_name,
            'last_name': self.object.last_name,
            'gender': getattr(self.object, 'gender', ''),
            'contact': getattr(self.object, 'contact', ''),
            'company_name': getattr(self.object, 'company_name', ''),
            'company_website': getattr(self.object, 'company_website', ''),
            'city': getattr(self.object, 'city', ''),
            'state': getattr(self.object, 'state', ''),
            'country': getattr(self.object, 'country', ''),
        }
        return kwargs

    def form_valid(self, form):
        # Don't update password if it's not provided
        if form.cleaned_data.get('password1') and form.cleaned_data.get('password2'):
            form.instance.set_password(form.cleaned_data['password1'])
        else:
            # Keep existing password
            form.instance.password = self.object.password
        
        response = super().form_valid(form)
        messages.success(self.request, f'Sales agent {form.instance.get_full_name()} has been updated successfully!')
        return response
