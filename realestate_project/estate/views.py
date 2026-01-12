# estate/views.py - Simplified version without API
import csv
import io
import re
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash, login
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView, TemplateView, FormView
from django.urls import reverse_lazy, reverse
from django.db.models import Q, Sum, Count, Avg, F, Min, Max
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.http import JsonResponse, HttpResponseRedirect, HttpResponse
import json

from .models import (
    CustomUser, Project, ProjectTask, TaskList, TaskTemplate,
    ProjectDocument, ProjectPhoto, Country, City, Area, ProjectUnit, UnitStatusUpdate, UnitMedia, Position,
    PaymentPlan, UnitType, UnitImportTemplate, PaymentTriggerTask, PaymentRequest, UnitPayment, ManualPaymentRequest,
    PaymentScheduleGenerator, PaymentPlan2, PaymentSchedule, ClientInterestRequest, SubContractorPayment,
    TeamProjectAssignment, SalesTeam, TeamPerformanceLog, SalesLead, LeadDocument, LeadActivityLog, LeadFollowUp
)
from .forms import (
    CustomUserCreationForm, CustomUserChangeForm, ProjectDocumentForm, ProjectFilterForm, ProjectPhotoForm, ProjectForm,
    UnitMediaForm, UnitPaymentForm, UnitImportForm, ProjectUnitForm, PaymentTriggerTaskForm, ProjectTaskForm,
    UnitTypeForm, PaymentPlanForm, TaskTemplateForm, TaskListForm, TaskListFilterForm, ManualPaymentFilterForm,
    ManualPaymentRequestForm, ManualPaymentCollectionForm, ClientFilterForm, BulkPaymentScheduleForm,
    PaymentScheduleForm, ClientRegistrationForm, ClientUpdateForm, GeneratePaymentScheduleForm, PaymentScheduleEditForm,
    InterestActionForm, UnitMediaSimpleForm, SubContractorPaymentFilterForm, SubContractorPaymentForm, SalesTeamForm,
    SalesTeamFilterForm, TeamProjectAssignmentForm, TeamAssignmentFilterForm, LeadDocumentForm, SalesLeadFilterForm,
    SalesLeadForm, LeadConvertForm, LeadFollowUpForm, LeadBulkAssignForm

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



# Dashboard View
@login_required
def dashboard(request):
    # Get summary statistics
    total_projects = Project.objects.filter(is_active=True).count()
    active_projects = Project.objects.filter(status='active', is_active=True).count()
    completed_projects = Project.objects.filter(status='completed', is_active=True).count()
    total_users = CustomUser.objects.filter(is_active=True).count()
    active_tasks = ProjectTask.objects.filter(status='in_progress').count()
    overdue_tasks = ProjectTask.objects.filter(
        expected_completion_date__lt=timezone.now().date(),
        status__in=['not_started', 'in_progress']
    ).count()

    # Get projects with budget issues
    budget_overrun_projects = Project.objects.filter(
        is_active=True,
        spent_budget__gt=F('allocated_budget')
    ).count()

    # Recent activities
    recent_projects = Project.objects.filter(is_active=True).order_by('-created_at')[:5]
    recent_tasks = ProjectTask.objects.select_related('project').order_by('-created_at')[:5]

    # Project progress summary
    progress_data = Project.objects.filter(is_active=True).values('status').annotate(
        count=Count('id'),
        avg_progress=Avg('overall_progress')
    )

    context = {
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'total_users': total_users,
        'active_tasks': active_tasks,
        'overdue_tasks': overdue_tasks,
        'budget_overrun_projects': budget_overrun_projects,
        'recent_projects': recent_projects,
        'recent_tasks': recent_tasks,
        'progress_data': progress_data,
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

        return queryset.order_by('first_name', 'last_name')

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

    def form_valid(self, form):
        messages.success(self.request, 'User updated successfully!')
        return super().form_valid(form)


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

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = ProjectFilterForm(self.request.GET)

        # Summary statistics
        queryset = self.get_queryset()
        context['total_projects'] = queryset.count()
        context['total_value'] = Project.get_total_value_for_queryset(queryset)
        context['active_projects'] = queryset.filter(status='active').count()
        context['avg_progress'] = queryset.aggregate(Avg('overall_progress'))['overall_progress__avg'] or 0

        # Calculate total units across all projects
        total_units = queryset.aggregate(total=Sum('number_of_units'))['total'] or 0
        context['total_units'] = total_units

        # Calculate units sold (from ProjectUnit model)
        from django.db.models import Q

        # Get all project IDs in the queryset
        project_ids = queryset.values_list('id', flat=True)

        # Count sold units for these projects
        sold_units = ProjectUnit.objects.filter(
            project_id__in=project_ids,
            status='sold'
        ).count()
        context['units_sold'] = sold_units

        # Calculate available units (total - sold)
        # Note: This assumes 'available' status, but you might want to count other statuses too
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
        context = super().get_context_data(**kwargs)
        project_pk = self.kwargs.get('project_pk')

        if project_pk:
            context['project'] = get_object_or_404(Project, pk=project_pk)

        # Add statistics
        queryset = self.get_queryset()
        context['total_units'] = queryset.count()
        context['total_value'] = queryset.aggregate(total=Sum('base_price'))['total'] or 0
        context['sold_value'] = queryset.filter(status='sold').aggregate(total=Sum('base_price'))['total'] or 0

        # Add filter options
        context['unit_types'] = UnitType.objects.filter(is_active=True)
        context['status_choices'] = ProjectUnit.UNIT_STATUS_CHOICES

        return context


# In views.py - Update UnitCreateView form_valid method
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

        # Client info will be automatically filled in the model's save() method
        # from the linked client object

        messages.success(self.request, 'Unit created successfully!')

        # If client is selected and unit is sold/reserved, suggest creating payment schedule
        if form.instance.client and form.instance.status in ['sold', 'reserved']:
            messages.info(
                self.request,
                f'Client {form.instance.client.get_full_name()} assigned. '
                f'You can now generate a payment schedule for this unit.'
            )

        return super().form_valid(form)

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

        # Add amenities
        context['amenities'] = unit.amenities.filter(is_available=True)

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
            print(f"DEBUG: Starting to mark task {task.id} as complete")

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
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error marking task {task.id} as complete: {str(e)}", exc_info=True)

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

    # Financial statistics
    total_value = user_units.aggregate(total=Sum('base_price'))['total'] or Decimal('0.00')
    sold_value = user_units.filter(status='sold').aggregate(total=Sum('base_price'))['total'] or Decimal('0.00')
    available_value = user_units.filter(status='available').aggregate(total=Sum('base_price'))['total'] or Decimal(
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

        return queryset.order_by('-created_at')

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
                'total_value': units.aggregate(total=Sum('base_price'))['total'] or Decimal('0'),
                'avg_price': units.aggregate(avg=Avg('base_price'))['avg'] or Decimal('0'),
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

        return queryset.order_by('-start_date', 'priority')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter options
        context['projects'] = Project.objects.filter(is_active=True)
        context['status_choices'] = ProjectTask.STATUS_CHOICES
        context['priority_choices'] = ProjectTask.PRIORITY_CHOICES
        context['users'] = CustomUser.objects.filter(is_active=True)

        # Statistics
        queryset = self.get_queryset()
        context['total_tasks'] = queryset.count()
        context['completed_tasks'] = queryset.filter(status='completed').count()
        context['overdue_tasks'] = queryset.filter(
            expected_completion_date__lt=timezone.now().date(),
            status__in=['not_started', 'in_progress']
        ).count()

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

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Task deleted successfully!')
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
            # Send email to client
            success = payment_request.send_to_client(request)

            if success:
                messages.success(request, f'Payment request sent to {payment_request.client.get_full_name()}')
            else:
                messages.warning(request, 'Payment request saved but email could not be sent')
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
        ).select_related('referred_by').order_by('-date_joined')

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

            if data.get('created_date_to'):
                queryset = queryset.filter(date_joined__lte=data['created_date_to'])

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = ClientFilterForm(self.request.GET)

        # Add statistics
        clients = self.get_queryset()
        context['total_clients'] = clients.count()
        context['active_clients'] = clients.filter(client_status='active').count()
        context['corporate_clients'] = clients.filter(client_category='corporate').count()
        context['vip_clients'] = clients.filter(client_category='vip').count()

        return context


# In views.py - Add a ClientDetailView
class ClientDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detail view for client"""
    model = CustomUser
    template_name = 'estate/users/client_detail.html'
    permission_required = 'auth.view_user'
    context_object_name = 'client'

    def get_queryset(self):
        return CustomUser.objects.filter(is_client=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add related data
        client = self.object

        # Get units owned by this client
        context['client_units'] = ProjectUnit.objects.filter(
            Q(client_name__icontains=client.first_name) |
            Q(client_email=client.email)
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
    template_name = 'estate/users/client_register.html'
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


# Add more client-specific views with permissions

class ClientDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    """Dashboard for clients"""
    template_name = 'estate/clients/dashboard.html'
    permission_required = 'estate.can_view_client_dashboard'

    def dispatch(self, request, *args, **kwargs):
        # Additional check to ensure user is a client
        if not request.user.is_client:
            messages.error(request, 'This page is for clients only.')
            return redirect('dashboard')
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Get client's units
        context['client_units'] = ProjectUnit.objects.filter(
            Q(client_email=user.email) |
            Q(client_name__icontains=user.first_name)
        ).select_related('project').order_by('-created_at')[:5]

        # Get payment requests for client
        context['payment_requests'] = ManualPaymentRequest.objects.filter(
            client=user
        ).order_by('-created_at')[:5]

        # Get recent payments
        context['recent_payments'] = UnitPayment.objects.filter(
            unit__in=context['client_units']
        ).order_by('-payment_date')[:5]

        # Calculate totals
        total_units = context['client_units'].count()
        total_investment = sum(unit.base_price for unit in context['client_units'])
        total_paid = sum(payment.amount for payment in context['recent_payments'])

        context.update({
            'total_units': total_units,
            'total_investment': total_investment,
            'total_paid': total_paid,
            'balance_due': total_investment - total_paid,
        })

        return context


class ClientUnitsView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """View for clients to see their units"""
    model = ProjectUnit
    template_name = 'estate/clients/my_units.html'
    context_object_name = 'units'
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
            Q(client_name__icontains=user.first_name)
        ).select_related('project').order_by('-created_at')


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

    return render(request, 'estate/clients/test.html', {
        'user': request.user,
        'is_client': request.user.is_client,
    })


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

        # Get project types as tuples (code, display_name)
        context['project_types'] = Project.PROJECT_TYPE_CHOICES

        # Get unique cities for filter
        context['cities'] = City.objects.filter(
            projects__is_active=True
        ).distinct().order_by('name')

        # Add filter values for template
        context['current_filters'] = {
            'project_type': self.request.GET.get('project_type', ''),
            'location': self.request.GET.get('location', ''),
            'min_price': self.request.GET.get('min_price', ''),
            'max_price': self.request.GET.get('max_price', ''),
        }

        # Get statistics for display
        total_projects = self.get_queryset().count()
        total_available_units = ProjectUnit.objects.filter(
            project__in=self.get_queryset(),
            status='available'
        ).count()

        context.update({
            'total_projects': total_projects,
            'total_available_units': total_available_units,
        })

        return context


class ClientProjectUnitsView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """View for clients to see units in a specific project"""
    model = Project
    template_name = 'estate/clients/project_units.html'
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

        # Get available units for this project
        units = project.units.filter(
            status='available'
        ).select_related('unit_type_ref').order_by('floor_number', 'unit_number')

        # Apply filters if any
        unit_type = self.request.GET.get('unit_type')
        min_price = self.request.GET.get('min_price')
        max_price = self.request.GET.get('max_price')
        floor = self.request.GET.get('floor')

        if unit_type and unit_type != 'all':
            units = units.filter(unit_type_ref_id=unit_type)

        if min_price:
            try:
                min_price_decimal = Decimal(min_price)
                units = units.filter(base_price__gte=min_price_decimal)
            except (ValueError, InvalidOperation):
                pass

        if max_price:
            try:
                max_price_decimal = Decimal(max_price)
                units = units.filter(base_price__lte=max_price_decimal)
            except (ValueError, InvalidOperation):
                pass

        if floor and floor != 'all':
            units = units.filter(floor_number=floor)

        context['units'] = units
        context['total_units'] = units.count()

        # Get unique unit types for filter
        context['unit_types'] = UnitType.objects.filter(
            units__project=project,
            units__status='available'
        ).distinct().order_by('name')

        # Get unique floors for filter
        context['floors'] = project.units.filter(
            status='available'
        ).values_list('floor_number', flat=True).distinct().order_by('floor_number')

        # Get project amenities
        context['project_amenities'] = project.amenities.split(',') if project.amenities else []

        # Get project photos
        context['project_photos'] = project.photos.all()[:5]

        # Get project documents
        context['project_documents'] = project.documents.filter(
            document_type__in=['plan', 'permit']
        )[:3]

        # Add current filters
        context['current_filters'] = {
            'unit_type': self.request.GET.get('unit_type', ''),
            'min_price': self.request.GET.get('min_price', ''),
            'max_price': self.request.GET.get('max_price', ''),
            'floor': self.request.GET.get('floor', ''),
        }

        return context


class ClientUnitDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    """Detailed view of a unit for clients"""
    model = ProjectUnit
    template_name = 'estate/clients/unit_detail.html'
    permission_required = 'estate.can_view_unit_details'  # Different permission for details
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

        # Get all media for the unit
        context['unit_photos'] = unit.media.filter(
            media_type='photo'
        ).order_by('sequence', '-uploaded_at')

        context['floor_plans'] = unit.media.filter(
            is_floor_plan=True
        ).order_by('sequence')

        context['unit_videos'] = unit.media.filter(
            media_type='video'
        ).order_by('sequence')

        # Get unit amenities
        context['unit_amenities'] = unit.amenities.filter(
            is_available=True
        ).order_by('name')

        # Calculate price per square meter
        if unit.unit_area_sqft:
            context['price_per_sqm'] = unit.price_per_sqft * Decimal('10.7639')
            context['unit_area_sqm'] = unit.unit_area_sqft * Decimal('0.092903')
        else:
            context['price_per_sqm'] = Decimal('0')
            context['unit_area_sqm'] = Decimal('0')

        # Get similar units in the same project
        context['similar_units'] = ProjectUnit.objects.filter(
            project=unit.project,
            status='available',
            unit_type_ref=unit.unit_type_ref
        ).exclude(id=unit.id)[:4]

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

            # Log the action
            print(f"Client interest registered:")
            print(f"  Reference: {interest_request.reference_number}")
            print(f"  Client: {client.get_full_name()} ({client.email})")
            print(f"  Unit: {unit.unit_number} - {unit.project.name}")
            print(f"  Message: {message}")
            print(f"  Email sent: {email_sent}")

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
            print(f"Error creating interest request: {e}")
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
            print(f"Error loading units: {e}")  # Debug log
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
            total=Sum('target_sales')
        )['total'] or 0

        context['total_achieved_sales'] = queryset.aggregate(
            total=Sum('achieved_sales')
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
            ).aggregate(total=Sum('base_price'))['total'] or 0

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

        context['total_target_value'] = queryset.aggregate(
            total=Sum('target_value')
        )['total'] or 0

        context['total_achieved_value'] = queryset.aggregate(
            total=Sum('achieved_value')
        )['total'] or 0

        # Status distribution
        context['status_distribution'] = queryset.values(
            'status'
        ).annotate(
            count=Count('id'),
            total_target=Sum('target_value'),
            total_achieved=Sum('achieved_value')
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


# Sales Lead Views
class SalesLeadListView(LoginRequiredMixin, PermissionRequiredMixin, ListView):
    """List view for sales leads"""
    model = SalesLead
    template_name = 'estate/sales_leads/lead_list.html'
    permission_required = 'estate.can_view_all_leads'
    context_object_name = 'leads'
    paginate_by = 25

    def get_queryset(self):
        queryset = SalesLead.objects.select_related(
            'interested_in', 'assigned_to', 'assigned_team', 'created_by'
        ).prefetch_related('followups')

        # Check if user can view all leads or only assigned ones
        if not self.request.user.has_perm('estate.can_view_all_leads'):
            if self.request.user.has_perm('estate.can_manage_sales_leads'):
                queryset = queryset.filter(assigned_to=self.request.user)
            else:
                queryset = queryset.none()

        # Apply filters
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

            if data.get('assigned_to'):
                queryset = queryset.filter(assigned_to=data['assigned_to'])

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

            if data.get('show_overdue'):
                today = timezone.now().date()
                queryset = queryset.filter(
                    follow_up_date__lt=today,
                    status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
                )

            if data.get('show_active_only', True):
                queryset = queryset.filter(is_active=True)

        return queryset.order_by('-created_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Add filter form
        context['filter_form'] = SalesLeadFilterForm(self.request.GET)

        # Add summary statistics
        queryset = self.get_queryset()

        context['total_leads'] = queryset.count()
        context['new_leads'] = queryset.filter(status='new').count()
        context['qualified_leads'] = queryset.filter(status='qualified').count()
        context['converted_leads'] = queryset.filter(status='won').count()

        # Overdue leads
        today = timezone.now().date()
        context['overdue_leads'] = queryset.filter(
            follow_up_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).count()

        # Lead value
        context['total_lead_value'] = queryset.filter(
            status='won'
        ).aggregate(total=Sum('conversion_value'))['total'] or 0

        # Source distribution
        context['source_distribution'] = queryset.values(
            'source'
        ).annotate(
            count=Count('id'),
            converted=Count('id', filter=Q(status='won'))
        ).order_by('-count')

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
        if self.object.status in ['qualified', 'proposal_sent', 'negotiation']:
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

    def get(self, request, *args, **kwargs):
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
            LeadActivityLog.objects.create(
                lead=lead,
                action='assigned',
                description=f"Lead assigned to {assigned_to.get_full_name()}",
                user=self.request.user
            )

            updated_count += 1

        messages.success(self.request, f'Successfully assigned {updated_count} leads to {assigned_to.get_full_name()}')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('lead_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['selected_leads'] = self.selected_leads
        context['lead_count'] = self.selected_leads.count()
        return context


class LeadExportView(LoginRequiredMixin, PermissionRequiredMixin, View):
    """Export leads to CSV"""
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

            if data.get('assigned_to'):
                queryset = queryset.filter(assigned_to=data['assigned_to'])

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
    """Lead dashboard view"""
    template_name = 'estate/sales_leads/lead_dashboard.html'
    permission_required = 'estate.can_view_all_leads'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Get date range (last 30 days)
        thirty_days_ago = timezone.now() - timedelta(days=30)

        # Overall statistics
        context['total_leads'] = SalesLead.objects.filter(is_active=True).count()
        context['new_leads'] = SalesLead.objects.filter(
            is_active=True,
            status='new'
        ).count()

        context['converted_leads'] = SalesLead.objects.filter(
            is_active=True,
            status='won'
        ).count()

        context['total_conversion_value'] = SalesLead.objects.filter(
            status='won'
        ).aggregate(total=Sum('conversion_value'))['total'] or 0

        # Recent leads
        context['recent_leads'] = SalesLead.objects.filter(
            is_active=True
        ).select_related('assigned_to', 'interested_in').order_by('-created_date')[:10]

        # Overdue follow-ups
        today = timezone.now().date()
        context['overdue_leads'] = SalesLead.objects.filter(
            is_active=True,
            follow_up_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
        ).select_related('assigned_to').order_by('follow_up_date')[:10]

        # Performance by source
        from django.db.models import Count, F, FloatField, ExpressionWrapper
        from django.db.models.functions import Cast

        context['source_performance'] = SalesLead.objects.values(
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

        # Performance by status
        context['status_breakdown'] = SalesLead.objects.filter(
            is_active=True
        ).values('status').annotate(count=Count('id')).order_by('status')

        # Performance by team - FIXED: Remove avg_conversion_time since age_in_days is a property
        context['team_performance'] = SalesLead.objects.filter(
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
            created_date__gte=thirty_days_ago,
            is_active=True
        ).annotate(date=TruncDate('created_date')).values('date').annotate(
            count=Count('id')
        ).order_by('date')

        context['lead_trend'] = list(lead_trend)

        # Conversion trend
        conversion_trend = SalesLead.objects.filter(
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
    """AJAX view to update lead status"""
    if request.method == 'POST' and request.is_ajax():
        lead = get_object_or_404(SalesLead, pk=pk)

        # Check permissions
        if not (request.user.has_perm('estate.can_manage_sales_leads') or
                (lead.assigned_to == request.user)):
            return JsonResponse({'error': 'Permission denied'}, status=403)

        new_status = request.POST.get('status')

        if new_status in dict(SalesLead.STATUS_CHOICES):
            old_status = lead.status
            lead.status = new_status
            lead.save()

            # Create activity log
            LeadActivityLog.objects.create(
                lead=lead,
                action='status_changed',
                description=f"Status changed: {old_status} → {new_status}",
                user=request.user,
                old_value=old_status,
                new_value=new_status
            )

            return JsonResponse({
                'success': True,
                'new_status': new_status,
                'status_display': lead.get_status_display()
            })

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