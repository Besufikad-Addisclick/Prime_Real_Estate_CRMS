# permissions.py - UPDATE with correct permissions
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from .models import Project, ProjectTask, CustomUser, ProjectUnit, UnitStatusUpdate, UnitMedia, UnitAmenity, \
    ClientUnitAccess, UnitStatusType, PaymentTriggerTask, PaymentRequest, UnitPayment, PaymentPlan, UnitType, \
    UnitImportTemplate, TaskList, ManualPaymentRequest, PaymentSchedule, SubContractorPayment, TeamPerformanceLog, \
    TeamProjectAssignment, SalesTeam, LeadDocument, LeadActivityLog, LeadSource, LeadFollowUp, SalesLead, \
    CommissionType, CommissionRecord


def create_custom_permissions():
    """
    Create custom permissions for the estate app
    """
    # Get content types
    project_ct = ContentType.objects.get_for_model(Project)
    task_ct = ContentType.objects.get_for_model(ProjectTask)
    user_ct = ContentType.objects.get_for_model(CustomUser)
    projectunit_ct = ContentType.objects.get_for_model(ProjectUnit)
    unitstatusupdate_ct = ContentType.objects.get_for_model(UnitStatusUpdate)
    unitmedia_ct = ContentType.objects.get_for_model(UnitMedia)
    unitamenity_ct = ContentType.objects.get_for_model(UnitAmenity)
    clientunitaccess_ct = ContentType.objects.get_for_model(ClientUnitAccess)
    unitstatustype_ct = ContentType.objects.get_for_model(UnitStatusType)
    paymenttriggertask_ct = ContentType.objects.get_for_model(PaymentTriggerTask)
    paymentrequest_ct = ContentType.objects.get_for_model(PaymentRequest)
    unitpayment_ct = ContentType.objects.get_for_model(UnitPayment)
    paymentplan_ct = ContentType.objects.get_for_model(PaymentPlan)
    unittype_ct = ContentType.objects.get_for_model(UnitType)
    unitimporttemplate_ct = ContentType.objects.get_for_model(UnitImportTemplate)
    tasklist_ct = ContentType.objects.get_for_model(TaskList)
    manualpaymentrequest_ct = ContentType.objects.get_for_model(ManualPaymentRequest)
    paymentschedule_ct = ContentType.objects.get_for_model(PaymentSchedule)
    subcontractorpayment_ct = ContentType.objects.get_for_model(SubContractorPayment)
    sales_team_ct = ContentType.objects.get_for_model(SalesTeam)
    teamprojectassignment_ct = ContentType.objects.get_for_model(TeamProjectAssignment)
    teamperformancelog_ct = ContentType.objects.get_for_model(TeamPerformanceLog)
    saleslead_ct = ContentType.objects.get_for_model(SalesLead)
    leadfollowup_ct = ContentType.objects.get_for_model(LeadFollowUp)
    leadsource_ct = ContentType.objects.get_for_model(LeadSource)
    leadactivitylog_ct = ContentType.objects.get_for_model(LeadActivityLog)
    leaddocument_ct = ContentType.objects.get_for_model(LeadDocument)
    # ADD Commission related content types
    commissionrecord_ct = ContentType.objects.get_for_model(CommissionRecord)
    commissiontype_ct = ContentType.objects.get_for_model(CommissionType)  # Add if you have CommissionType model

    # Define custom permissions
    custom_permissions = [
        # Project permissions
        ('can_view_project_financials', 'Can view project financials', project_ct),
        ('can_manage_project_budget', 'Can manage project budget', project_ct),
        ('can_export_reports', 'Can export reports', project_ct),

        # Financial Report permissions
        ('can_view_financial_reports', 'Can view financial reports', project_ct),
        ('can_export_financial_reports', 'Can export financial reports', project_ct),

        # Inventory Report permissions
        ('can_view_inventory_reports', 'Can view inventory reports', projectunit_ct),
        ('can_export_inventory_reports', 'Can export inventory reports', projectunit_ct),

        # Task permissions
        ('can_assign_tasks', 'Can assign tasks to users', task_ct),
        ('can_approve_tasks', 'Can approve completed tasks', task_ct),
        ('can_trigger_payments', 'Can trigger payments from tasks', task_ct),
        ('can_mark_task_complete', 'Can mark tasks as complete', task_ct),

        # User permissions
        ('can_view_salary_info', 'Can view salary information', user_ct),
        ('can_manage_contracts', 'Can manage employee contracts', user_ct),

        # Unit permissions
        ('can_manage_units', 'Can manage project units', projectunit_ct),
        ('can_view_unit_financials', 'Can view unit financials', projectunit_ct),
        ('can_update_unit_status', 'Can update unit status', unitstatusupdate_ct),
        ('can_upload_unit_media', 'Can upload unit media', unitmedia_ct),
        ('can_manage_unit_amenities', 'Can manage unit amenities', unitamenity_ct),
        ('can_manage_client_access', 'Can manage client unit access', clientunitaccess_ct),
        ('can_manage_status_types', 'Can manage unit status types', unitstatustype_ct),
        ('can_bulk_import_units', 'Can bulk import units', projectunit_ct),
        ('can_manage_payments', 'Can manage unit payments', projectunit_ct),
        ('can_export_units', 'Can export unit data', projectunit_ct),
        ('can_view_unit_reports', 'Can view unit reports', projectunit_ct),

        # Unit Type permissions
        ('can_manage_unit_types', 'Can manage unit types', unittype_ct),
        ('can_view_unit_types', 'Can view unit types', unittype_ct),

        # Payment permissions
        ('can_manage_payment_triggers', 'Can manage payment triggers', paymenttriggertask_ct),
        ('can_view_payment_triggers', 'Can view payment triggers', paymenttriggertask_ct),
        ('can_manage_payment_requests', 'Can manage payment requests', paymentrequest_ct),
        ('can_view_payment_requests', 'Can view payment requests', paymentrequest_ct),
        ('can_record_payments', 'Can record unit payments', unitpayment_ct),
        ('can_view_payments', 'Can view payment records', unitpayment_ct),
        ('can_manage_payment_plans', 'Can manage payment plans', paymentplan_ct),
        ('can_view_payment_plans', 'Can view payment plans', paymentplan_ct),

        # Import/Export permissions
        ('can_use_import_templates', 'Can use import templates', unitimporttemplate_ct),

        # TaskList permissions
        ('can_view_tasklist', 'Can view task lists', tasklist_ct),
        ('can_add_tasklist', 'Can add task lists', tasklist_ct),
        ('can_change_tasklist', 'Can change task lists', tasklist_ct),
        ('can_delete_tasklist', 'Can delete task lists', tasklist_ct),
        # Manual Payment Request permissions
        ('can_manage_manual_payments', 'Can manage manual payment requests', manualpaymentrequest_ct),
        ('can_view_manual_payments', 'Can view manual payment requests', manualpaymentrequest_ct),
        ('can_send_payment_requests', 'Can send payment requests to clients', manualpaymentrequest_ct),
        ('can_mark_payments_collected', 'Can mark payments as collected', manualpaymentrequest_ct),

        # CLIENT SPECIFIC PERMISSIONS
        ('can_self_register', 'Can self-register as client', user_ct),
        ('can_view_client_dashboard', 'Can view client dashboard', user_ct),
        ('can_view_own_units', 'Can view own purchased units', user_ct),
        ('can_view_own_payments', 'Can view own payment history', user_ct),
        ('can_update_own_profile', 'Can update own client profile', user_ct),
        ('can_view_client_documents', 'Can view client documents', user_ct),

        # Client registration permissions (for public access)
        ('can_access_client_registration', 'Can access client registration page', user_ct),

        # Payment Schedule permissions - FIXED
        ('can_view_payment_schedules', 'Can view payment schedules', paymentschedule_ct),
        ('can_manage_payment_schedules', 'Can manage payment schedules', paymentschedule_ct),
        ('can_generate_payment_schedules', 'Can generate payment schedules', paymentschedule_ct),

        ('can_edit_payment_schedules', 'Can edit payment schedules', paymentschedule_ct),
        ('can_update_payment_schedule_status', 'Can update payment schedule status', paymentschedule_ct),
        # In permissions.py, add this to custom_permissions list:
        ('can_explore_projects', 'Can explore available projects', project_ct),
        ('can_view_unit_details', 'Can view unit details', projectunit_ct),
        ('can_view_interest_requests', 'Can view client interest requests', projectunit_ct),
        ('can_manage_interest_requests', 'Can manage client interest requests', projectunit_ct),
        ('can_assign_interest_requests', 'Can assign interest requests to sales agents',
         projectunit_ct),
        # Sub-Contractor Payment permissions
        ('can_manage_subcontractor_payments', 'Can manage sub-contractor payments', subcontractorpayment_ct),
        ('can_view_subcontractor_payments', 'Can view sub-contractor payments', subcontractorpayment_ct),
        ('can_approve_subcontractor_payments', 'Can approve sub-contractor payments', subcontractorpayment_ct),
        ('can_export_subcontractor_payments', 'Can export sub-contractor payments', subcontractorpayment_ct),
        # Sales Team permissions
        ('can_manage_sales_teams', 'Can manage sales teams', sales_team_ct),
        ('can_assign_sales_teams', 'Can assign sales teams to projects', sales_team_ct),
        ('can_view_team_performance', 'Can view team performance', sales_team_ct),
        ('can_assign_team_members', 'Can assign members to sales teams', sales_team_ct),

        # Team Project Assignment permissions
        ('can_assign_team_projects', 'Can assign projects to sales teams', teamprojectassignment_ct),
        ('can_view_team_assignments', 'Can view team project assignments', teamprojectassignment_ct),
        # Lead Management permissions
        ('can_manage_sales_leads', 'Can manage sales leads', saleslead_ct),
        ('can_assign_sales_leads', 'Can assign sales leads', saleslead_ct),
        ('can_view_all_leads', 'Can view all leads', saleslead_ct),
        ('can_convert_lead', 'Can convert lead to client', saleslead_ct),
        ('can_export_leads', 'Can export leads data', saleslead_ct),

        # Commission Record permissions (from your model's Meta class)
        ('can_manage_commissions', 'Can manage commission records', commissionrecord_ct),
        ('can_view_commissions', 'Can view commission records', commissionrecord_ct),
        ('can_collect_commissions', 'Can collect commission payments', commissionrecord_ct),

        ('can_view_project_staff_dashboard', 'Can view project staff dashboard', project_ct),
        ('can_view_sales_dashboard', 'Can view sales dashboard', project_ct),
        ('can_view_finance_dashboard', 'Can view finance dashboard', project_ct),
        ('can_view_main_dashboard', 'Can view main dashboard', project_ct),

    ]
    # Create permissions
    for codename, name, content_type in custom_permissions:
        Permission.objects.get_or_create(
            codename=codename,
            name=name,
            content_type=content_type
        )

    print(f"Created/updated {len(custom_permissions)} custom permissions")
