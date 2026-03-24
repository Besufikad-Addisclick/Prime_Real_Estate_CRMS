# admin.py - COMPLETELY REVISED AND TESTED VERSION
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from .models import (
    CustomUser, Project, ProjectTask, TaskList, TaskTemplate,
    ProjectDocument, ProjectPhoto, Country, City, Area, CommissionType, UnitType, PaymentPlan, Position
)


# ==================== POSITION ADMIN ====================
@admin.register(Position)
class PositionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'department', 'level', 'is_active', 'get_salary_range', 'employee_count')
    list_filter = ('is_active', 'department', 'level')
    search_fields = ('name', 'code', 'description', 'department')
    list_editable = ('level', 'is_active')
    ordering = ('level', 'name')
    list_select_related = ()
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'code', 'description', 'department')
        }),
        ('Hierarchy & Status', {
            'fields': ('level', 'is_active')
        }),
        ('Salary Information', {
            'fields': ('base_salary_range_min', 'base_salary_range_max'),
            'description': 'Optional salary range for this position'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at', 'get_salary_range')
    
    def get_salary_range(self, obj):
        """Display formatted salary range"""
        return obj.get_salary_range_display()
    get_salary_range.short_description = 'Salary Range'
    
    def employee_count(self, obj):
        """Count employees with this position"""
        count = CustomUser.objects.filter(position=obj).count()
        if count > 0:
            url = reverse('admin:estate_customuser_changelist')
            filter_url = f"{url}?position__id__exact={obj.id}"
            return format_html('<a href="{}">{} employees</a>', filter_url, count)
        return "0 employees"
    employee_count.short_description = 'Employees'


# ==================== USER MANAGEMENT ====================
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'full_name', 'position', 'is_active_employee', 'is_client', 'is_staff')
    list_filter = ('is_active_employee', 'is_client', 'is_sales', 'is_staff', 'is_superuser', 'gender')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'position__name', 'contact')
    list_editable = ('is_active_employee', 'is_client', 'position')
    ordering = ('-date_joined',)

    fieldsets = UserAdmin.fieldsets + (
        ('Personal Information', {
            'fields': ('grand_father_name', 'gender', 'profile_picture')
        }),
        ('Employment Information', {
            'fields': ('position', 'salary', 'working_hours_per_day',
                       'working_days_per_week', 'start_date', 'contract_type',
                       'contract_notes', 'is_sales', 'is_active_employee')
        }),
        ('Client Information', {
            'fields': ('is_client', 'company_name', 'company_registration_number', 'company_tax_number',
                       'company_website', 'secondary_phone', 'whatsapp_number',
                       'address_line1', 'address_line2', 'city', 'state', 
                       'postal_code', 'country', 'date_of_birth', 'nationality',
                       'occupation', 'employer', 'id_type', 'id_number', 
                       'id_expiry_date', 'id_document', 'client_contract', 
                       'other_documents', 'client_category', 'client_status', 
                       'client_notes', 'preferred_contact_method', 'referred_by', 
                       'referral_code')
        }),
        ('Contact Information', {
            'fields': ('location', 'contact', 'emergency_contact', 'emergency_details')
        }),
        ('Documents', {
            'fields': ('cv',)
        }),
    )

    def full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    full_name.short_description = 'Full Name'


# ==================== TASK LIST ADMIN ====================
class TaskTemplateInline(admin.TabularInline):
    model = TaskTemplate
    extra = 1
    fields = ('name', 'description', 'default_duration_days', 'default_man_hours', 'default_budget', 'sequence')
    ordering = ['sequence']
    classes = ('collapse',)


class TaskListAdmin(admin.ModelAdmin):
    list_display = ('name', 'template_status', 'created_by_display', 'template_count', 'created_at')
    list_filter = ('is_template', 'created_at', 'created_by')
    search_fields = ('name', 'description', 'created_by__username', 'created_by__first_name')
    ordering = ('-is_template', 'name')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'template_count_display')

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'is_template')
        }),
        ('Creation Info', {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    inlines = [TaskTemplateInline]

    def template_status(self, obj):
        if obj.is_template:
            return "Template"
        return "Regular"

    template_status.short_description = 'Type'

    def created_by_display(self, obj):
        if obj.created_by:
            return obj.created_by.get_full_name() or obj.created_by.username
        return "-"

    created_by_display.short_description = 'Created By'

    def template_count(self, obj):
        count = obj.templates.count()
        return count

    template_count.short_description = 'Templates'

    def template_count_display(self, obj):
        return obj.templates.count()

    template_count_display.short_description = 'Number of Templates'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related('created_by').prefetch_related('templates')

    def save_model(self, request, obj, form, change):
        if not change:  # Only set created_by for new objects
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# ==================== TASK TEMPLATE ADMIN ====================
class TaskTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'task_list', 'default_duration_days', 'default_man_hours', 'default_budget', 'sequence')
    list_filter = ('task_list', 'task_list__is_template')
    search_fields = ('name', 'description', 'task_list__name')
    list_editable = ('default_duration_days', 'default_man_hours', 'default_budget', 'sequence')
    ordering = ('task_list__name', 'sequence')
    list_select_related = ('task_list',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('task_list', 'name', 'description')
        }),
        ('Defaults', {
            'fields': ('default_duration_days', 'default_man_hours', 'default_budget', 'sequence')
        }),
    )


# ==================== PROJECT TASK ADMIN ====================
class ProjectTaskAdmin(admin.ModelAdmin):
    list_display = ('project', 'name', 'assigned_to', 'status', 'priority',
                    'start_date', 'expected_completion_date', 'progress_display', 'task_template')
    list_filter = ('status', 'priority', 'project', 'task_template__task_list')
    search_fields = ('name', 'description', 'project__name', 'assigned_to__username')
    list_editable = ('status', 'priority')
    list_select_related = ('project', 'assigned_to', 'task_template')

    def progress_display(self, obj):
        progress = obj.task_completion_percentage
        return f"{progress:.1f}%"

    progress_display.short_description = 'Progress'

    def task_template(self, obj):
        if obj.task_template:
            return obj.task_template.name
        return "-"

    task_template.short_description = 'Template'


# ==================== GEOGRAPHICAL DATA ====================
class CountryAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'city_count', 'project_count')
    list_filter = ('name',)
    search_fields = ('name', 'code')
    list_editable = ('code',)
    ordering = ('name',)

    def city_count(self, obj):
        count = obj.cities.count()
        return count

    city_count.short_description = 'Cities'

    def project_count(self, obj):
        count = Project.objects.filter(country=obj).count()
        return count

    project_count.short_description = 'Projects'


class CityInline(admin.TabularInline):
    model = City
    extra = 1
    fields = ('name',)


class CityAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'area_count', 'project_count')
    list_filter = ('country',)
    search_fields = ('name', 'country__name')
    ordering = ('name',)
    list_select_related = ('country',)

    def area_count(self, obj):
        count = obj.areas.count()
        return count

    area_count.short_description = 'Areas'

    def project_count(self, obj):
        count = Project.objects.filter(city=obj).count()
        return count

    project_count.short_description = 'Projects'


class AreaInline(admin.TabularInline):
    model = Area
    extra = 1
    fields = ('name',)


class AreaAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'country_name', 'project_count')
    list_filter = ('city__country', 'city')
    search_fields = ('name', 'city__name', 'city__country__name')
    ordering = ('name',)
    list_select_related = ('city', 'city__country')

    def country_name(self, obj):
        return obj.city.country.name

    country_name.short_description = 'Country'

    def project_count(self, obj):
        count = Project.objects.filter(area=obj).count()
        return count

    project_count.short_description = 'Projects'


# ==================== PROJECT MANAGEMENT ====================
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'project_type', 'status', 'country', 'city',
                    'total_units', 'units_sold', 'progress_display', 'is_active')
    list_filter = ('status', 'project_type', 'is_active', 'country', 'city')
    search_fields = ('name', 'description', 'developer_name', 'address')
    list_editable = ('status', 'is_active')
    list_select_related = ('country', 'city', 'area')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'project_type', 'status', 'description', 'is_active')
        }),
        ('Location', {
            'fields': ('country', 'city', 'area', 'sub_city', 'address', 'latitude', 'longitude')
        }),
        ('Building Details', {
            'fields': ('total_blocks', 'number_of_floors', 'number_of_units',
                       'construction_phase', 'total_phases')
        }),
        ('Financial Information', {
            'fields': ('price_per_sqft', 'total_budget')
        }),
        ('Sales Information', {
            'fields': ('sales_start_date', 'sales_end_date', 'developer_name', 'developer_contact')
        }),
        ('Timeline', {
            'fields': ('start_date', 'expected_completion_date', 'actual_completion_date')
        }),
        ('Media', {
            'fields': ('main_image', 'video_url', 'amenities')
        }),
    )

    def total_units(self, obj):
        return obj.number_of_units

    total_units.short_description = 'Units'

    def units_sold(self, obj):
        sold = obj.units.filter(status='sold').count()
        return sold

    units_sold.short_description = 'Sold'

    def progress_display(self, obj):
        return f"{obj.overall_progress:.1f}%"

    progress_display.short_description = 'Progress'


# ==================== PROJECT DOCUMENTS & PHOTOS ====================
class ProjectDocumentAdmin(admin.ModelAdmin):
    list_display = ('project', 'document_type', 'title', 'uploaded_at')
    list_filter = ('document_type', 'project')
    search_fields = ('title', 'description', 'project__name')
    list_select_related = ('project',)
    date_hierarchy = 'uploaded_at'

    def file_type(self, obj):
        if obj.file:
            ext = obj.file.name.split('.')[-1].upper()
            return ext
        return '-'

    file_type.short_description = 'File Type'


class ProjectPhotoAdmin(admin.ModelAdmin):
    list_display = ('project', 'title', 'taken_at', 'uploaded_at')
    list_filter = ('project',)
    search_fields = ('title', 'description', 'project__name')
    list_select_related = ('project',)
    date_hierarchy = 'uploaded_at'


@admin.register(CommissionType)
class CommissionTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'commission_type', 'percentage', 'is_active')
    list_filter = ('commission_type', 'is_active')
    search_fields = ('name', 'description')


class UnitTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active', 'unit_count', 'available_count', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'code', 'description')
    list_editable = ('is_active',)
    ordering = ('name',)
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'code', 'description', 'is_active')
        }),
        ('Statistics', {
            'fields': ('unit_count_display', 'available_count_display'),
            'classes': ('collapse',)
        }),
    )

    readonly_fields = ('unit_count_display', 'available_count_display')

    # Custom method displays for admin
    def unit_count_display(self, obj):
        count = obj.unit_count()
        url = reverse('admin:estate_projectunit_changelist')
        filter_url = f"{url}?unit_type_ref__id__exact={obj.id}"
        return format_html('<a href="{}">{} units</a>', filter_url, count)

    unit_count_display.short_description = 'Total Units'

    def available_count_display(self, obj):
        count = obj.available_count()
        url = reverse('admin:estate_projectunit_changelist')
        filter_url = f"{url}?unit_type_ref__id__exact={obj.id}&status__exact=available"
        return format_html('<a href="{}">{} available</a>', filter_url, count)

    available_count_display.short_description = 'Available Units'

    # For list display (not clickable links)
    def unit_count(self, obj):
        return obj.unit_count()

    unit_count.short_description = 'Total Units'

    def available_count(self, obj):
        return obj.available_count()

    available_count.short_description = 'Available'

    def get_queryset(self, request):
        # Optimize query by annotating counts if you prefer
        qs = super().get_queryset(request)
        return qs


# ==================== PAYMENT PLAN ADMIN ====================
@admin.register(PaymentPlan)
class PaymentPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_percentage_display', 'is_active')
    list_filter = ('is_active', 'percentage')
    search_fields = ('name', 'percentage')
    list_editable = ('is_active',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'percentage', 'description')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )

# ==================== REGISTER ALL MODELS ====================
# User Management
admin.site.register(CustomUser, CustomUserAdmin)

# Task Management
admin.site.register(TaskList, TaskListAdmin)
admin.site.register(TaskTemplate, TaskTemplateAdmin)
admin.site.register(ProjectTask, ProjectTaskAdmin)

# Geographical Data
admin.site.register(Country, CountryAdmin)
admin.site.register(City, CityAdmin)
admin.site.register(Area, AreaAdmin)

# Project Management
admin.site.register(Project, ProjectAdmin)
admin.site.register(ProjectDocument, ProjectDocumentAdmin)
admin.site.register(ProjectPhoto, ProjectPhotoAdmin)

# ==================== ADMIN SITE CUSTOMIZATION ====================
admin.site.site_header = "EstatePro Administration"
admin.site.site_title = "EstatePro Admin Portal"
admin.site.index_title = "Welcome to EstatePro Real Estate Management System"
admin.site.register(UnitType, UnitTypeAdmin)