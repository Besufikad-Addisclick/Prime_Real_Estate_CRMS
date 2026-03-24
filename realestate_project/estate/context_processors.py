
from django.db.models import F, Q, Sum
from django.utils import timezone
from .models import Project, ProjectTask, CustomUser, ProjectUnit, PaymentRequest, UnitPayment, SalesLead
from datetime import timedelta


# estate/context_processors.py - Update user_permissions function
def user_permissions(request):
    """
    Add user permissions to template context
    """
    context = {}

    if request.user.is_authenticated:
        # Check if user is in specific groups
        context['is_manager'] = request.user.groups.filter(name='Manager').exists()
        context['is_supervisor'] = request.user.groups.filter(name='Supervisor').exists()
        context['is_sales'] = getattr(request.user, 'is_sales', False)

        # Add permission flags
        context['can_manage_users'] = request.user.has_perm('auth.view_user')
        context['can_manage_projects'] = request.user.has_perm('estate.view_project')
        context['can_manage_tasks'] = request.user.has_perm('estate.view_projecttask')
        context['can_view_financials'] = request.user.has_perm('estate.can_view_project_financials')

        # Unit permissions
        context['can_manage_units'] = request.user.has_perm('estate.can_manage_units')
        context['can_view_unit_financials'] = request.user.has_perm('estate.can_view_unit_financials')
        context['can_upload_unit_media'] = request.user.has_perm('estate.can_upload_unit_media')
        context['can_record_payments'] = request.user.has_perm('estate.can_record_payments')
        context['can_manage_payment_triggers'] = request.user.has_perm('estate.can_manage_payment_triggers')
        context['can_manage_unit_types'] = request.user.has_perm('estate.can_manage_unit_types')
        context['can_manage_payments'] = request.user.has_perm('estate.can_manage_payments')
        context['can_manage_payment_plans'] = request.user.has_perm('estate.can_manage_payment_plans')
        context['can_import_units'] = request.user.has_perm('estate.can_bulk_import_units')

        # Task permissions
        context['can_assign_tasks'] = request.user.has_perm('estate.can_assign_tasks')
        context['can_approve_tasks'] = request.user.has_perm('estate.can_approve_tasks')
        context['can_trigger_payments'] = request.user.has_perm('estate.can_trigger_payments')
        context['can_mark_task_complete'] = request.user.has_perm('estate.can_mark_task_complete')

        # Payment permissions - ADD THESE
        context['can_view_payment_triggers'] = request.user.has_perm('estate.can_view_payment_triggers')
        context['can_view_payment_requests'] = request.user.has_perm('estate.can_view_payment_requests')
        context['can_view_payments'] = request.user.has_perm('estate.can_view_payments')
        context['can_view_payment_plans'] = request.user.has_perm('estate.can_view_payment_plans')
        context['can_manage_payment_requests'] = request.user.has_perm('estate.can_manage_payment_requests')

        # Add manual payment permissions
        context['can_manage_manual_payments'] = request.user.has_perm('estate.can_manage_manual_payments')
        context['can_view_manual_payments'] = request.user.has_perm('estate.can_view_manual_payments')
        context['can_send_payment_requests'] = request.user.has_perm('estate.can_send_payment_requests')
        context['can_mark_payments_collected'] = request.user.has_perm('estate.can_mark_payments_collected')

        # Add client check
        context['is_client'] = getattr(request.user, 'is_client', False)
        # Add client permissions
        context['can_manage_clients'] = request.user.has_perm('auth.view_user')
        context['can_view_client_details'] = request.user.has_perm('auth.view_user')
        # Payment schedule permissions
        context['can_view_payment_schedules'] = request.user.has_perm('estate.can_view_payment_schedules')
        context['can_manage_payment_schedules'] = request.user.has_perm('estate.can_manage_payment_schedules')
        context['can_generate_payment_schedules'] = request.user.has_perm('estate.can_generate_payment_schedules')
        context['can_edit_payment_schedules'] = request.user.has_perm('estate.can_edit_payment_schedules')  # ADD THIS
        context['can_update_payment_schedule_status'] = request.user.has_perm(
            'estate.can_update_payment_schedule_status')
        # Add sub-contractor payment permissions
        context['can_manage_subcontractor_payments'] = request.user.has_perm('estate.can_manage_subcontractor_payments')
        context['can_view_subcontractor_payments'] = request.user.has_perm('estate.can_view_subcontractor_payments')
        context['can_approve_subcontractor_payments'] = request.user.has_perm('estate.can_approve_subcontractor_payments')
        context['can_export_subcontractor_payments'] = request.user.has_perm('estate.can_export_subcontractor_payments')
        # Add these permissions after existing ones:
        context['can_manage_sales_teams'] = request.user.has_perm('estate.can_manage_sales_teams')
        context['can_assign_sales_teams'] = request.user.has_perm('estate.can_assign_sales_teams')
        context['can_view_team_performance'] = request.user.has_perm('estate.can_view_team_performance')
        context['can_assign_team_members'] = request.user.has_perm('estate.can_assign_team_members')
        context['can_assign_team_projects'] = request.user.has_perm('estate.can_assign_team_projects')
        context['can_view_team_assignments'] = request.user.has_perm('estate.can_view_team_assignments')

        context['can_manage_sales_leads'] = request.user.has_perm('estate.can_manage_sales_leads')
        context['can_assign_sales_leads'] = request.user.has_perm('estate.can_assign_sales_leads')
        context['can_view_all_leads'] = request.user.has_perm('estate.can_view_all_leads')
        context['can_convert_lead'] = request.user.has_perm('estate.can_convert_lead')
        context['can_export_leads'] = request.user.has_perm('estate.can_export_leads')

        context['can_view_commissions'] = request.user.has_perm('estate.can_view_commissions')
        context['can_manage_commissions'] = request.user.has_perm('estate.can_manage_commissions')
        context['can_collect_commissions'] = request.user.has_perm('estate.can_collect_commissions')

        context['can_view_sales_performance'] = request.user.has_perm('estate.can_view_sales_performance')
        context['can_view_sales_reports'] = request.user.has_perm('estate.can_view_sales_reports')
        context['can_export_sales_reports'] = request.user.has_perm('estate.can_export_sales_reports')
        context['can_view_financial_reports'] = request.user.has_perm('estate.can_view_financial_reports')
        context['can_export_financial_reports'] = request.user.has_perm('estate.can_export_financial_reports')
        context['can_view_inventory_reports'] = request.user.has_perm('estate.can_view_inventory_reports')
        context['can_view_inventory_reports'] = request.user.has_perm('estate.can_view_inventory_reports')
        context['can_export_inventory_reports'] = request.user.has_perm('estate.can_export_inventory_reports')
        
        # Project Staff Dashboard permission
        context['can_view_project_staff_dashboard'] = request.user.has_perm('estate.can_view_project_staff_dashboard')
        
        # Sales Dashboard permission
        context['can_view_sales_dashboard'] = request.user.has_perm('estate.can_view_sales_dashboard')
        
        # Finance Dashboard permission
        context['can_view_finance_dashboard'] = request.user.has_perm('estate.can_view_finance_dashboard')
        
        # Main Dashboard permission
        context['can_view_main_dashboard'] = request.user.has_perm('estate.can_view_main_dashboard')
        
        # Add client-specific data if user is a client
        if context['is_client']:
            context['can_view_client_dashboard'] = request.user.has_perm('estate.can_view_client_dashboard')
            context['can_view_own_units'] = request.user.has_perm('estate.can_view_own_units')
            context['can_view_own_payments'] = request.user.has_perm('estate.can_view_own_payments')
            context['can_update_own_profile'] = request.user.has_perm('estate.can_update_own_profile')
            context['can_view_client_documents'] = request.user.has_perm('estate.can_view_client_documents')
            # Add exploration permission
            context['can_explore_projects'] = request.user.has_perm('estate.can_explore_projects')
            context['can_view_interest_requests'] = request.user.has_perm('estate.can_view_interest_requests')
            context['can_manage_interest_requests'] = request.user.has_perm('estate.can_manage_interest_requests')
            context['can_assign_interest_requests'] = request.user.has_perm('estate.can_assign_interest_requests')

            # Add client-specific data
            context['client_category'] = getattr(request.user, 'client_category', 'individual')
            context['client_status'] = getattr(request.user, 'client_status', 'active')
            context['client_referral_code'] = getattr(request.user, 'referral_code', '')


        # User-specific data
        if hasattr(request.user, 'position'):
            context['user_position'] = request.user.position
        else:
            context['user_position'] = 'User'

    return context


def sidebar_data(request):
    """
    Add sidebar data to template context
    """
    context = {}

    if request.user.is_authenticated:
        try:
            # Count tasks assigned to user
            context['my_tasks_count'] = ProjectTask.objects.filter(
                assigned_to=request.user,
                status__in=['not_started', 'in_progress']
            ).count()

            context['overdue_tasks_count'] = ProjectTask.objects.filter(
                assigned_to=request.user,
                expected_completion_date__lt=timezone.now().date(),
                status__in=['not_started', 'in_progress']
            ).count()

            # Count active projects
            context['active_projects_count'] = Project.objects.filter(
                status='active',
                is_active=True
            ).count()

            # Count today's tasks
            today = timezone.now().date()
            context['todays_tasks_count'] = ProjectTask.objects.filter(
                assigned_to=request.user,
                start_date__lte=today,
                expected_completion_date__gte=today,
                status__in=['not_started', 'in_progress']
            ).count()

            # Add unit-related counts for sales users
            if hasattr(request.user, 'is_sales') and request.user.is_sales:
                context['my_sales_units'] = ProjectUnit.objects.filter(
                    sales_agent=request.user,
                    status__in=['available', 'reserved']
                ).count()
                context['my_sold_units'] = ProjectUnit.objects.filter(
                    sales_agent=request.user,
                    status='sold'
                ).count()

            # Count pending payment requests for managers/supervisors
            if request.user.has_perm('estate.can_manage_payments'):
                context['pending_payments'] = PaymentRequest.objects.filter(
                    status='pending'
                ).count()
                context['overdue_payments'] = PaymentRequest.objects.filter(
                    status='overdue'
                ).count()

            # Count units requiring attention
            context['units_needing_attention'] = ProjectUnit.objects.filter(
                Q(status='available') | Q(status='reserved'),
                project__is_active=True
            ).count()

            # Count pending payments for users
            if hasattr(request.user, 'units_sold'):
                context['my_pending_payments'] = PaymentRequest.objects.filter(
                    unit__sales_agent=request.user,
                    status='pending'
                ).count()

            # Add lead counts
            if request.user.has_perm('estate.can_view_all_leads'):
                # All leads for managers
                context['total_leads_count'] = SalesLead.objects.filter(is_active=True).count()
                context['new_leads_count'] = SalesLead.objects.filter(
                    is_active=True,
                    status='new'
                ).count()
                context['overdue_followup_leads'] = SalesLead.objects.filter(
                    is_active=True,
                    follow_up_date__lt=timezone.now().date(),
                    status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
                ).count()
            elif request.user.has_perm('estate.can_manage_sales_leads'):
                # Leads assigned to user
                context['my_leads_count'] = SalesLead.objects.filter(
                    assigned_to=request.user,
                    is_active=True
                ).count()
                context['my_overdue_leads'] = SalesLead.objects.filter(
                    assigned_to=request.user,
                    follow_up_date__lt=timezone.now().date(),
                    is_active=True,
                    status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation']
                ).count()

        except Exception as e:
            # If there's an error, set defaults
            context['my_tasks_count'] = 0
            context['overdue_tasks_count'] = 0
            context['active_projects_count'] = 0
            context['todays_tasks_count'] = 0
            context['my_sales_units'] = 0
            context['my_sold_units'] = 0
            context['pending_payments'] = 0
            context['overdue_payments'] = 0
            context['units_needing_attention'] = 0
            context['my_pending_payments'] = 0

            context['total_leads_count'] = 0
            context['new_leads_count'] = 0
            context['overdue_followup_leads'] = 0
            context['my_leads_count'] = 0
            context['my_overdue_leads'] = 0

    return context


def system_stats(request):
    """
    Add system statistics to template context
    """
    context = {}

    if request.user.is_authenticated:
        try:
            # Get counts for the dashboard
            context['total_projects'] = Project.objects.filter(is_active=True).count()
            context['total_users'] = CustomUser.objects.filter(is_active=True).count()
            context['active_tasks'] = ProjectTask.objects.filter(status='in_progress').count()

            # Unit statistics
            context['total_units'] = ProjectUnit.objects.count()
            context['available_units'] = ProjectUnit.objects.filter(status='available').count()
            context['sold_units'] = ProjectUnit.objects.filter(status='sold').count()
            context['reserved_units'] = ProjectUnit.objects.filter(status='reserved').count()

            # Get budget alerts
            context['budget_alerts'] = Project.objects.filter(
                is_active=True,
                spent_budget__gt=F('allocated_budget')
            ).count()

            # Get payment alerts
            from .models import PaymentRequest
            context['pending_payment_requests'] = PaymentRequest.objects.filter(status='pending').count()
            context['overdue_payment_requests'] = PaymentRequest.objects.filter(status='overdue').count()

            # Financial summary using m² calculations
            from django.db.models import Sum, F
            total_sales_value = ProjectUnit.objects.filter(status='sold').aggregate(
                total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0
            context['total_sales_value'] = total_sales_value

            available_sales_value = ProjectUnit.objects.filter(status='available').aggregate(
                total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0
            context['available_sales_value'] = available_sales_value

        except Exception as e:
            # If there's an error (models might not exist during migrations), set defaults
            context['total_projects'] = 0
            context['total_users'] = 0
            context['active_tasks'] = 0
            context['total_units'] = 0
            context['available_units'] = 0
            context['sold_units'] = 0
            context['reserved_units'] = 0
            context['budget_alerts'] = 0
            context['pending_payment_requests'] = 0
            context['overdue_payment_requests'] = 0
            context['total_sales_value'] = 0
            context['available_sales_value'] = 0

    return context


def theme_settings(request):
    """
    Add theme settings to template context
    """
    return {
        'theme': {
            'primary_color': '#FFD700',  # Golden
            'secondary_color': '#B8860B',  # Dark Golden
            'background_color': '#1a1a2e',  # Dark Blue
            'text_color': '#ffffff',
            'accent_color': '#0f3460',
        }
    }


def current_year(request):
    """
    Add current year to template context
    """
    from datetime import datetime
    return {
        'current_year': datetime.now().year
    }


def navigation(request):
    """
    Add navigation data to template context
    """
    context = {}

    if request.user.is_authenticated:
        # Determine user role for navigation
        if request.user.is_superuser:
            context['user_role'] = 'Administrator'
        elif request.user.groups.filter(name='Manager').exists():
            context['user_role'] = 'Manager'
        elif request.user.groups.filter(name='Supervisor').exists():
            context['user_role'] = 'Supervisor'
        elif getattr(request.user, 'is_sales', False):
            context['user_role'] = 'Sales'
        else:
            context['user_role'] = 'User'

    return context


from django.utils import timezone
from .models import Notification, SalesLead


def notifications_processor(request):
    """Check for today's follow-ups and create notifications if needed"""
    if request.user.is_authenticated:
        # Check if user has leads with follow-ups today
        if hasattr(request.user, 'is_sales') and request.user.is_sales:
            today = timezone.now().date()

            # Get leads assigned to user with follow-up today
            today_followups = SalesLead.objects.filter(
                assigned_to=request.user,
                follow_up_date=today,
                status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation'],
                is_active=True
            )

            # Create notifications for each lead without existing notification today
            for lead in today_followups:
                if not Notification.objects.filter(
                        user=request.user,
                        lead=lead,
                        created_at__date=today
                ).exists():
                    Notification.objects.create(
                        user=request.user,
                        title=f"Today: Follow-up with {lead.full_name}",
                        message=f"You have a follow-up scheduled today with {lead.full_name}. Lead status: {lead.get_status_display()}",
                        lead=lead
                    )

        # Get unread notifications for the user
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()

        # Get recent notifications
        recent_notifications = Notification.objects.filter(
            user=request.user
        ).order_by('-created_at')[:5]

        return {
            'unread_notification_count': unread_count,
            'recent_notifications': recent_notifications,
        }

    return {}


def lead_notifications_processor(request):
    """Check for overdue leads and create notifications"""
    if request.user.is_authenticated:
        today = timezone.now().date()

        # Get overdue leads for this user
        overdue_leads = SalesLead.objects.filter(
            assigned_to=request.user,
            follow_up_date__lt=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation'],
            is_active=True
        ).count()

        # Get today's follow-ups
        today_followups = SalesLead.objects.filter(
            assigned_to=request.user,
            follow_up_date=today,
            status__in=['new', 'contacted', 'qualified', 'proposal_sent', 'negotiation'],
            is_active=True
        ).count()
        return {
            'overdue_leads_count': overdue_leads,
            'today_followups_count': today_followups,
        }

    return {}
