from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .views import CustomLoginView, ProjectDetailView, UnitDetailView, UnitUpdateView, UnitDeleteView, UnitListView, \
    UnitCreateView, UnitProjectSelectionView, UnitTypeDeleteView, UnitMediaCreateView, UnitPaymentCreateView, \
    PaymentTriggerListView, PaymentTriggerCreateView, UnitImportView, get_unit_type_prices, mark_task_complete, \
    unit_dashboard, UnitTypeListView, UnitTypeCreateView, UnitTypeUpdateView, PaymentPlanListView, \
    PaymentPlanCreateView, PaymentPlanUpdateView, PaymentPlanDeleteView, get_payment_triggers, TaskTemplateListView, \
    TaskTemplateCreateView, TaskTemplateUpdateView, ManualPaymentRequestListView, ManualPaymentRequestCreateView, \
    ManualPaymentRequestUpdateView, ManualPaymentRequestDetailView, ManualPaymentRequestDeleteView, \
    SendPaymentRequestView, MarkAsCollectedView, GetUnitsByProjectView, CalculatePercentageView, ClientDetailView, \
    ClientListView, GetUnitDetailsView, PaymentScheduleDetailView, PaymentScheduleListView, PaymentScheduleCreateView, \
    BulkPaymentScheduleView, GeneratePaymentScheduleView, CreatePaymentRequestFromScheduleView, \
    ClientPaymentScheduleView, GeneratePaymentScheduleFormView, GetClientDetailsView, GetUnitsView, GetAllProjectsView, \
    GetClientProjectsView, ResendPaymentRequestView, get_team_assignments, get_sales_team_members, \
    get_team_details, get_project_details, TeamProjectAssignmentDeleteView, TeamProjectAssignmentUpdateView, \
    TeamProjectAssignmentDetailView, TeamProjectAssignmentCreateView, TeamProjectAssignmentListView, SalesTeamDeleteView, \
    SalesTeamUpdateView, SalesTeamDetailView, SalesTeamCreateView, SalesTeamListView, SalesLeadListView, LeadFollowUpListView, LeadFollowUpDetailView, LeadFollowUpUpdateView, \
    SalesLeadCreateView, SalesLeadDetailView, SalesLeadDeleteView, LeadFollowUpCreateView, LeadDocumentCreateView, \
    SalesLeadUpdateView, LeadConvertView, LeadBulkAssignView, LeadExportView, LeadDashboardView, get_lead_stats, \
    update_lead_status, get_leads_by_project, get_leads_by_team, UpdateTaskHoursView, AddTaskExpenseView, \
    DeleteTaskExpenseView, mark_notification_read, mark_all_notifications_read, CommissionRecordListView, \
    CommissionRecordDetailView, CollectCommissionView, SalesPerformanceAPIView, ExportSalesReportView, \
    TeamSalesReportView, IndividualSalesReportView, SalesPerformanceDashboard, SalesReportAPIView, \
    ExportFinancialSalesReportView, FinancialSalesReportView, InventoryReportView, ExportInventoryReportView, \
    get_project_blocks, get_project_floors, UserProfileView, UserProfileUpdateView, ClientUpcomingPaymentsListView, \
    ClientPaymentScheduleListView, ClientPaymentHistoryView, ClientUnitDetailView, ClientUnitDetailView2, followup_reminders, check_followup_reminders, \
    UnitAmenityCreateView, UnitAmenityUpdateView, UnitAmenityDeleteView

urlpatterns = [
    # Authentication
    #     redirect_authenticated_user=True
    # ), name='login'),
    path('login/', CustomLoginView.as_view(), name='login'),

    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # Dashboard
    path('', views.dashboard, name='dashboard'),
    path('project-staff/dashboard/', views.ProjectStaffDashboardView.as_view(), name='project_staff_dashboard'),
    path('sales/dashboard/', views.SalesDashboardView.as_view(), name='sales_dashboard'),
    path('finance/dashboard/', views.FinanceDashboardView.as_view(), name='finance_dashboard'),
    # User URLs
    
    path('users/', views.UserListView.as_view(), name='user_list'),
    path('users/create/', views.UserCreateView.as_view(), name='user_create'),
    path('users/<int:pk>/', views.UserDetailView.as_view(), name='user_detail'),
    path('users/<int:pk>/update/', views.UserUpdateView.as_view(), name='user_update'),
    path('users/<int:pk>/delete/', views.UserDeleteView.as_view(), name='user_delete'),
    path('staff/', views.StaffListView.as_view(), name='staff_list'),  # NEW

    # Sales Agent URLs
    path('sales-agents/', views.SalesAgentListView.as_view(), name='sales_agent_list'),
    path('sales-agents/register/', views.SalesAgentRegistrationView.as_view(), name='sales_agent_register'),
    path('sales-agents/<int:pk>/', views.SalesAgentDetailView.as_view(), name='sales_agent_detail'),
    path('sales-agents/<int:pk>/edit/', views.SalesAgentUpdateView.as_view(), name='sales_agent_edit'),

    # Project URLs
    path('projects/', views.ProjectListView.as_view(), name='project_list'),
    path('projects/create/', views.ProjectCreateView.as_view(), name='project_create'),
    path('projects/<int:pk>/', views.ProjectDetailView.as_view(), name='project_detail'),
    path('projects/<int:pk>/update/', views.ProjectUpdateView.as_view(), name='project_update'),
    path('projects/<int:pk>/delete/', views.ProjectDeleteView.as_view(), name='project_delete'),
    path('units/by-type/<int:pk>/', views.UnitListByTypeView.as_view(), name='unit_list_by_type'),

    # Unit Dashboard
    path('units/dashboard/', unit_dashboard, name='unit_dashboard'),

    # Unit Types
    path('unit-types/', UnitTypeListView.as_view(), name='unittype_list'),
    path('unit-types/create/', UnitTypeCreateView.as_view(), name='unittype_create'),
    path('unit-types/<int:pk>/update/', UnitTypeUpdateView.as_view(), name='unittype_update'),
    path('unit-types/<int:pk>/delete/', UnitTypeDeleteView.as_view(), name='unittype_delete'),

    # Unit Project Selection
    path('units/select-project/', UnitProjectSelectionView.as_view(), name='unit_project_selection'),

    # Units by Project
    path('projects/<int:project_pk>/units/', UnitListView.as_view(), name='unit_list'),
    path('projects/<int:project_pk>/units/create/', UnitCreateView.as_view(), name='unit_create'),
    path('units/<int:pk>/', UnitDetailView.as_view(), name='unit_detail'),
    path('units/<int:pk>/update/', UnitUpdateView.as_view(), name='unit_update'),
    path('units/<int:pk>/delete/', UnitDeleteView.as_view(), name='unit_delete'),
    
    # Unit Amenities
    path('units/<int:unit_pk>/amenities/create/', UnitAmenityCreateView.as_view(), name='unit_amenity_create'),
    path('amenities/<int:pk>/update/', UnitAmenityUpdateView.as_view(), name='unit_amenity_update'),
    path('amenities/<int:pk>/delete/', UnitAmenityDeleteView.as_view(), name='unit_amenity_delete'),
    # Commission AJAX URLs
#     path('ajax/get-commission-agents/<int:commission_type_id>/', views.get_commission_agents, name='get_commission_agents'),

    path('ajax/get-commission-type/<int:commission_type_id>/',views.get_commission_type_details,name='get_commission_type_details'),
    path('ajax/get-commission-type/<int:type_id>/', views.get_commission_type, name='get_commission_type'),
    path('ajax/get-commission-agents/<int:type_id>/', views.get_commission_agents, name='get_commission_agents'),
    # Commission URLs
    path('commissions/', CommissionRecordListView.as_view(), name='commission_list'),
    path('commissions/<int:pk>/', CommissionRecordDetailView.as_view(), name='commission_detail'),
    path('commissions/<int:pk>/collect/', CollectCommissionView.as_view(), name='collect_commission'),

    # Unit Media
    path('units/<int:unit_pk>/media/create/', UnitMediaCreateView.as_view(), name='unitmedia_create'),
    path('units/<int:unit_pk>/media/bulk-upload/',
         views.UnitMediaBulkUploadView.as_view(),
         name='unitmedia_bulk_upload'),
    # Unit Payments
    path('units/<int:unit_pk>/payments/create/', UnitPaymentCreateView.as_view(), name='unitpayment_create'),

    # Payment Triggers
    path('projects/<int:project_pk>/payment-triggers/', PaymentTriggerListView.as_view(), name='paymenttrigger_list'),
    path('projects/<int:project_pk>/payment-triggers/create/', PaymentTriggerCreateView.as_view(),
         name='paymenttrigger_create'),

    # Unit Import
    path('projects/<int:project_pk>/units/import/', UnitImportView.as_view(), name='unit_import'),

    # Payment Plans
    path('payment-plans/', PaymentPlanListView.as_view(), name='paymentplan_list'),
    path('payment-plans/create/', PaymentPlanCreateView.as_view(), name='paymentplan_create'),
    path('payment-plans/<int:pk>/update/', PaymentPlanUpdateView.as_view(), name='paymentplan_update'),
    path('payment-plans/<int:pk>/delete/', PaymentPlanDeleteView.as_view(), name='paymentplan_delete'),

    # Task URLs
    path('tasks/', views.TaskListView.as_view(), name='task_list'),
    path('tasks/create/', views.TaskCreateView.as_view(), name='task_create'),
    path('tasks/<int:pk>/', views.TaskDetailView.as_view(), name='task_detail'),
    path('tasks/<int:pk>/update/', views.TaskUpdateView.as_view(), name='task_update'),
    path('tasks/<int:pk>/delete/', views.TaskDeleteView.as_view(), name='task_delete'),
    path('task/<int:pk>/update-hours/', UpdateTaskHoursView.as_view(), name='update_task_hours'),
    path('task/<int:pk>/expense/add/', AddTaskExpenseView.as_view(), name='add_task_expense'),
    path('expense/<int:pk>/delete/', DeleteTaskExpenseView.as_view(), name='delete_task_expense'),
    # AJAX Endpoints
    path('ajax/get-unit-type-prices/', get_unit_type_prices, name='get_unit_type_prices'),
    path('tasks/<int:pk>/mark-complete/', mark_task_complete, name='mark_task_complete'),
    path('ajax/get-payment-triggers/', get_payment_triggers, name='get_payment_triggers'),
    # Task Template URLs
    path('task-templates/', TaskTemplateListView.as_view(), name='tasktemplate_list'),
    path('task-templates/create/', TaskTemplateCreateView.as_view(), name='tasktemplate_create'),
    path('task-templates/<int:pk>/update/', TaskTemplateUpdateView.as_view(), name='tasktemplate_update'),

    # Task List URLs
    path('tasklists/', views.TaskListListView.as_view(), name='tasklist_list'),
    path('tasklists/create/', views.TaskListCreateView.as_view(), name='tasklist_create'),
    path('tasklists/<int:pk>/', views.TaskListDetailView.as_view(), name='tasklist_detail'),
    path('tasklists/<int:pk>/update/', views.TaskListUpdateView.as_view(), name='tasklist_update'),
    path('tasklists/<int:pk>/delete/', views.TaskListDeleteView.as_view(), name='tasklist_delete'),

    # Manual Payment Request URLs
    path('manual-payments/', ManualPaymentRequestListView.as_view(), name='manual_payment_request_list'),
    path('manual-payments/create/', ManualPaymentRequestCreateView.as_view(), name='manual_payment_request_create'),
    path('manual-payments/<int:pk>/', ManualPaymentRequestDetailView.as_view(), name='manual_payment_request_detail'),
    path('manual-payments/<int:pk>/update/', ManualPaymentRequestUpdateView.as_view(),
         name='manual_payment_request_update'),
    path('manual-payments/<int:pk>/delete/', ManualPaymentRequestDeleteView.as_view(),
         name='manual_payment_request_delete'),
    path('manual-payments/<int:pk>/send/', SendPaymentRequestView.as_view(), name='manual_payment_request_send'),
    path('manual-payments/<int:pk>/collect/', MarkAsCollectedView.as_view(), name='manual_payment_request_collect'),
    path('manual-payments/<int:pk>/resend/', ResendPaymentRequestView.as_view(), name='manual_payment_request_resend'),

    # AJAX URLs
    path('ajax/get-units-by-project/', GetUnitsByProjectView.as_view(), name='get_units_by_project'),
    path('ajax/calculate-percentage/', CalculatePercentageView.as_view(), name='calculate_percentage'),
    path('ajax/get-unit-details/', GetUnitDetailsView.as_view(), name='get_unit_details'),

    path('clients/', ClientListView.as_view(), name='client_list'),
    path('clients/<int:pk>/', ClientDetailView.as_view(), name='client_detail'),

    # Payment Schedule URLs
    path('payment-schedules/bulk/', BulkPaymentScheduleView.as_view(), name='payment_schedule_bulk'),
    path('payment-schedules/<int:pk>/', views.PaymentScheduleDetailView.as_view(), name='paymentschedule_detail'),
    path('payment-schedules/', PaymentScheduleListView.as_view(), name='paymentschedule_list'),
    path('payment-schedules/create/', PaymentScheduleCreateView.as_view(), name='paymentschedule_create'),
    path('payment-schedules/<int:pk>/edit/', views.PaymentScheduleUpdateView.as_view(), name='paymentschedule_edit'),
    path('payment-schedules/<int:pk>/update-status/', views.PaymentScheduleUpdateStatusView.as_view(),
         name='paymentschedule_update_status'),
    # Two paths for payment schedule generation:
    path('payment-schedules/generate/', GeneratePaymentScheduleFormView.as_view(),
         name='generate_payment_schedule_form'),
    path('payment-schedules/generate/<int:unit_id>/<int:client_id>/', GeneratePaymentScheduleView.as_view(),
         name='generate_payment_schedule'),

    path('payment-schedules/<int:schedule_id>/create-request/', CreatePaymentRequestFromScheduleView.as_view(),
         name='create_payment_request_from_schedule'),
    path('ajax/get-client-units/<int:client_id>/', views.get_client_units, name='get_client_units'),
    path('clients/<int:pk>/schedules/', ClientPaymentScheduleView.as_view(), name='client_payment_schedules'),
    # Client Dashboard and Features
    path('client/dashboard/', views.ClientDashboardView.as_view(), name='client_dashboard'),
    path('client/profile/', views.ClientProfileView.as_view(), name='client_profile'),
    path('clients/<int:pk>/project-progress/', views.ProjectProgressView.as_view(), name='client_project_progress'),
    path('client/units/', views.ClientUnitsView.as_view(), name='client_units'),
    path('client/units/<int:pk>/', ClientUnitDetailView2.as_view(), name='client_unit_detail2'),
    path('client/payments/', views.ClientPaymentsView.as_view(), name='client_payments'),
    path('register/client/', views.ClientRegistrationView.as_view(), name='client_register'),
    path('new/client/', views.AddNewClientView.as_view(), name='new_client'),
    path('client/<int:pk>/update/', views.UpdateClientView.as_view(), name='update_client'),

    path('register/client/success/', views.ClientRegistrationSuccessView.as_view(), name='client_registration_success'),
    path('ajax/get-client-details/<int:client_id>/', GetClientDetailsView.as_view(), name='get_client_details'),

    path('ajax/get-client-projects/<int:client_id>/', GetClientProjectsView.as_view(), name='get_client_projects'),
    path('ajax/get-all-projects/', GetAllProjectsView.as_view(), name='get_all_projects'),
    path('ajax/get-units/', GetUnitsView.as_view(), name='get_units'),

    # Client Exploration URLs
    path('client/explore/', views.ClientExploreProjectsView.as_view(), name='client_explore_projects'),
    path('client/explore/project/<int:pk>/', views.ClientProjectUnitsView.as_view(), name='client_project_units'),
    path('client/explore/unit/<int:pk>/', views.ClientUnitDetailView.as_view(), name='client_unit_detail'),
    path('client/express-interest/<int:unit_id>/', views.ClientInterestFormView.as_view(), name='client_express_interest'),
    path('interest-requests/', views.InterestRequestListView.as_view(), name='interest_request_list'),
    path('interest-requests/<int:pk>/', views.InterestRequestDetailView.as_view(), name='interest_request_detail'),
    path('interest-requests/<int:pk>/update/', views.InterestRequestUpdateView.as_view(), name='interest_request_update'),
    path('interest-requests/<int:pk>/assign/', views.AssignInterestRequestView.as_view(), name='interest_request_assign'),
    # Sub-Contractor Payment URLs
    path('subcontractor-payments/', views.SubContractorPaymentListView.as_view(),
         name='subcontractor_payment_list'),
    path('subcontractor-payments/create/', views.SubContractorPaymentCreateView.as_view(),
         name='subcontractor_payment_create'),
    path('subcontractor-payments/<int:pk>/', views.SubContractorPaymentDetailView.as_view(),
         name='subcontractor_payment_detail'),
    path('subcontractor-payments/<int:pk>/update/', views.SubContractorPaymentUpdateView.as_view(),
         name='subcontractor_payment_update'),
    path('subcontractor-payments/<int:pk>/delete/', views.SubContractorPaymentDeleteView.as_view(),
         name='subcontractor_payment_delete'),
    path('subcontractor-payments/export/', views.SubContractorPaymentExportView.as_view(),
         name='subcontractor_payment_export'),
    # AJAX URLs
    path('ajax/get-units-by-project/', views.get_units_by_project2,
         name='ajax_get_units_by_project2'),
    # Sales Team URLs
    path('sales-teams/', SalesTeamListView.as_view(), name='sales_team_list'),
    path('sales-teams/create/', SalesTeamCreateView.as_view(), name='sales_team_create'),
    path('sales-teams/<int:pk>/', SalesTeamDetailView.as_view(), name='sales_team_detail'),
    path('sales-teams/<int:pk>/edit/', SalesTeamUpdateView.as_view(), name='sales_team_update'),
    path('sales-teams/<int:pk>/delete/', SalesTeamDeleteView.as_view(), name='sales_team_delete'),

    # Team Project Assignment URLs
    path('team-assignments/', TeamProjectAssignmentListView.as_view(), name='team_assignment_list'),
    path('team-assignments/create/', TeamProjectAssignmentCreateView.as_view(), name='team_assignment_create'),
    path('team-assignments/<int:pk>/', TeamProjectAssignmentDetailView.as_view(), name='team_assignment_detail'),
    path('team-assignments/<int:pk>/edit/', TeamProjectAssignmentUpdateView.as_view(), name='team_assignment_update'),
    path('team-assignments/<int:pk>/delete/', TeamProjectAssignmentDeleteView.as_view(), name='team_assignment_delete'),

    # AJAX URLs
    path('ajax/get-sales-team-members/', get_sales_team_members, name='get_sales_team_members'),
    path('ajax/get-team-assignments/', get_team_assignments, name='get_team_assignments'),
    path('ajax/get-team-details/<int:team_id>/', views.get_team_details, name='get_team_details'),
    path('ajax/get-project-details/<int:project_id>/', views.get_project_details, name='get_project_details'),

    # Sales Lead URLs
    path('leads/', SalesLeadListView.as_view(), name='lead_list'),
    path('leads/followups/', LeadFollowUpListView.as_view(), name='lead_followup_list'),
    path('leads/create/', SalesLeadCreateView.as_view(), name='lead_create'),
    path('leads/<int:pk>/', SalesLeadDetailView.as_view(), name='lead_detail'),
    path('leads/<int:pk>/edit/', SalesLeadUpdateView.as_view(), name='lead_update'),
    path('leads/<int:pk>/delete/', SalesLeadDeleteView.as_view(), name='lead_delete'),
    path('leads/<int:pk>/convert/', LeadConvertView.as_view(), name='lead_convert'),
    path('notification/<int:pk>/read/', mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', mark_all_notifications_read, name='mark_all_notifications_read'),

    # Lead Follow-up URLs
    path('leads/<int:pk>/followup/', LeadFollowUpDetailView.as_view(), name='lead_followup_detail'),
    path('leads/<int:pk>/followup/update/', LeadFollowUpUpdateView.as_view(), name='lead_followup_update'),
    path('leads/<int:lead_pk>/followup/create/', LeadFollowUpCreateView.as_view(), name='lead_followup_create'),
    path('api/followup-reminders/', followup_reminders, name='followup_reminders'),
    path('api/check-followup-reminders/', check_followup_reminders, name='check_followup_reminders'),

    # Lead Document URLs
    path('leads/<int:lead_pk>/document/create/', LeadDocumentCreateView.as_view(), name='lead_document_create'),

    # Bulk Actions
    path('leads/bulk-assign/', LeadBulkAssignView.as_view(), name='lead_bulk_assign'),
    path('leads/export/', LeadExportView.as_view(), name='lead_export'),

    # Dashboard
    path('leads/dashboard/', LeadDashboardView.as_view(), name='lead_dashboard'),
    path('ajax/get-all-sales-agents/', views.get_all_sales_agents, name='get_all_sales_agents'),
    path('sales-performance/', SalesPerformanceDashboard.as_view(),
         name='sales_performance_dashboard'),
     
    path('sales-performance/individual/', IndividualSalesReportView.as_view(),
         name='individual_sales_report'),

    path('sales-performance/team/', TeamSalesReportView.as_view(),
         name='team_sales_report'),

    path('sales-performance/export/', ExportSalesReportView.as_view(),
         name='export_sales_report'),

    path('api/sales-performance/', SalesPerformanceAPIView.as_view(),
         name='sales_performance_api'),

    # Financial Reports
    path('reports/financial-sales/', FinancialSalesReportView.as_view(),
         name='financial_sales_report'),
    path('reports/financial-sales/export/', ExportFinancialSalesReportView.as_view(),
         name='export_financial_sales_report'),
    path('api/financial-sales/', SalesReportAPIView.as_view(),
         name='financial_sales_api'),

    # Inventory Reports
    path('reports/inventory/', InventoryReportView.as_view(),
         name='inventory_report'),
    path('reports/inventory/export/', ExportInventoryReportView.as_view(),
         name='export_inventory_report'),
    # API endpoints
    path('api/project/<int:project_id>/floors/', get_project_floors, name='api_project_floors'),
    path('api/project/<int:project_id>/blocks/', get_project_blocks, name='api_project_blocks'),

    # User Profile URLs
    path('profile/', UserProfileView.as_view(), name='user_profile'),
    path('profile/<int:pk>/', UserProfileView.as_view(), name='user_profile_detail'),
    path('profile/update/', UserProfileUpdateView.as_view(), name='user_profile_update'),
    path('profile/<int:pk>/update/', UserProfileUpdateView.as_view(), name='user_profile_update_pk'),

    # AJAX URLs
    path('ajax/get-lead-stats/', get_lead_stats, name='get_lead_stats'),
    path('ajax/update-lead-status/<int:pk>/', update_lead_status, name='update_lead_status'),
    path('ajax/get-leads-by-project/', get_leads_by_project, name='get_leads_by_project'),
    path('ajax/get-leads-by-team/', get_leads_by_team, name='get_leads_by_team'),


    # Client Payment URLs
    path('client/payment-history/', ClientPaymentHistoryView.as_view(), name='client_payment_history'),
    path('client/payment-schedule/', ClientPaymentScheduleListView.as_view(), name='client_payment_schedule'),
    path('client/upcoming-payments/', ClientUpcomingPaymentsListView.as_view(), name='client_upcoming_payments'),

     path('tasks/bulk-create/', views.BulkTaskCreateView.as_view(), name='bulk_task_create'),  # NEW
    # Password Reset URLs
    path('password-reset/',
         auth_views.PasswordResetView.as_view(
             template_name='estate/auth/password_reset.html',
             email_template_name='estate/auth/password_reset_email.html',
             subject_template_name='estate/auth/password_reset_subject.txt',
             success_url='/password-reset/done/'
         ),
         name='password_reset'),

    path('password-reset/done/',
         auth_views.PasswordResetDoneView.as_view(
             template_name='estate/auth/password_reset_done.html'
         ),
         name='password_reset_done'),

    path('password-reset-confirm/<uidb64>/<token>/',
         auth_views.PasswordResetConfirmView.as_view(
             template_name='estate/auth/password_reset_confirm.html',
             success_url='/password-reset-complete/'
         ),
         name='password_reset_confirm'),

    path('password-reset-complete/',
         auth_views.PasswordResetCompleteView.as_view(
             template_name='estate/auth/password_reset_complete.html'
         ),
         name='password_reset_complete'),
]
