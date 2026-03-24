
import uuid
from datetime import timezone

from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.translation import gettext_lazy as _
from decimal import Decimal
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings


# Add this to your models.py in the CustomUser model

class Position(models.Model):
    """Position model for user roles"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    code = models.CharField(max_length=20, unique=True)
    is_active = models.BooleanField(default=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    level = models.IntegerField(default=1, help_text="Position hierarchy level")
    base_salary_range_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    base_salary_range_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['level', 'name']
        verbose_name = 'Position'
        verbose_name_plural = 'Positions'

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_salary_range_display(self):
        if self.base_salary_range_min and self.base_salary_range_max:
            return f"ETB {self.base_salary_range_min:,.2f} - ETB {self.base_salary_range_max:,.2f}"
        elif self.base_salary_range_min:
            return f"From ETB {self.base_salary_range_min:,.2f}"
        elif self.base_salary_range_max:
            return f"Up to ETB {self.base_salary_range_max:,.2f}"
        return "Not specified"

# Update the CustomUser model to use the Position model
class CustomUser(AbstractUser):
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )

    CONTRACT_CHOICES = (
        ('3', '3 Months'),
        ('6', '6 Months'),
        ('12', '12 Months'),
        ('24', '24 Months'),
        ('permanent', 'Permanent'),
    )

    # Additional fields
    grand_father_name = models.CharField(max_length=100, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True)
    # Update position field to ForeignKey
    position = models.ForeignKey(Position, on_delete=models.SET_NULL, null=True, blank=True, related_name='users')
    salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    working_hours_per_day = models.PositiveIntegerField(default=8)
    working_days_per_week = models.PositiveIntegerField(default=6)
    start_date = models.DateField(null=True, blank=True)
    contract_type = models.CharField(max_length=20, choices=CONTRACT_CHOICES, blank=True, null=True)
    contract_notes = models.TextField(blank=True, null=True)
    is_sales = models.BooleanField(default=False)
    is_salesagent = models.BooleanField(default=False, help_text="Check if the user is a sales agent (external)")
    location = models.CharField(max_length=200, blank=True, null=True)
    contact = models.CharField(max_length=20, blank=True, null=True)
    emergency_contact = models.CharField(max_length=20, blank=True, null=True)
    emergency_details = models.TextField(blank=True, null=True)
    cv = models.FileField(upload_to='cvs/', blank=True, null=True)
    is_active_employee = models.BooleanField(default=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', blank=True, null=True)
    is_client = models.BooleanField(default=False, help_text="Check if the user is a client")

    # Company Information (for corporate clients)
    company_name = models.CharField(max_length=200, blank=True, null=True, verbose_name="Company Name")
    company_registration_number = models.CharField(max_length=100, blank=True, null=True,
                                                   verbose_name="Company Registration Number")
    company_tax_number = models.CharField(max_length=100, blank=True, null=True,
                                          verbose_name="Company Tax Number")
    company_website = models.URLField(blank=True, null=True, verbose_name="Company Website")

    # Contact Information
    secondary_phone = models.CharField(max_length=20, blank=True, null=True, verbose_name="Secondary Phone")
    whatsapp_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="WhatsApp Number")
    telegram_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="Telegram Phone Number")

    # Address Information
    address_line1 = models.CharField(max_length=200, blank=True, null=True, verbose_name="Address Line 1")
    address_line2 = models.CharField(max_length=200, blank=True, null=True, verbose_name="Address Line 2")
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name="City")
    state = models.CharField(max_length=100, blank=True, null=True, verbose_name="State/Province")
    postal_code = models.CharField(max_length=20, blank=True, null=True, verbose_name="Postal Code")
    country = models.CharField(max_length=100, blank=True, null=True, verbose_name="Country")

    # Client Details
    date_of_birth = models.DateField(null=True, blank=True, verbose_name="Date of Birth")
    nationality = models.CharField(max_length=100, blank=True, null=True, verbose_name="Nationality")
    occupation = models.CharField(max_length=200, blank=True, null=True, verbose_name="Occupation")
    employer = models.CharField(max_length=200, blank=True, null=True, verbose_name="Employer")

    # Identification
    id_type = models.CharField(max_length=50, blank=True, null=True,
                               choices=[('passport', 'Passport'), ('drivers_license', "Driver's License"),
                                        ('national_id', 'National ID'), ('other', 'Other')],
                               verbose_name="ID Type")
    id_number = models.CharField(max_length=100, blank=True, null=True, verbose_name="ID Number")
    id_expiry_date = models.DateField(null=True, blank=True, verbose_name="ID Expiry Date")
    id_document = models.FileField(upload_to='client_ids/', blank=True, null=True,
                                   verbose_name="ID Document")

    # Client Documents
    client_contract = models.FileField(upload_to='client_contracts/', blank=True, null=True,
                                       verbose_name="Client Contract")
    other_documents = models.FileField(upload_to='client_documents/', blank=True, null=True,
                                       verbose_name="Other Documents")

    # Client Category
    client_category = models.CharField(max_length=50, blank=True, null=True,
                                       choices=[('individual', 'Individual'), ('corporate', 'Corporate'),
                                                ('vip', 'VIP'), ('regular', 'Regular')],
                                       default='individual',
                                       verbose_name="Client Category")

    # Client Status
    client_status = models.CharField(max_length=50, blank=True, null=True,
                                     choices=[('active', 'Active'), ('inactive', 'Inactive'),
                                              ('suspended', 'Suspended'), ('blacklisted', 'Blacklisted')],
                                     default='active',
                                     verbose_name="Client Status")

    # Client Notes
    client_notes = models.TextField(blank=True, null=True, verbose_name="Client Notes")
    preferred_contact_method = models.CharField(max_length=50, blank=True, null=True,
                                                choices=[('email', 'Email'), ('phone', 'Phone'),
                                                         ('whatsapp', 'WhatsApp'), ('sms', 'SMS')],
                                                verbose_name="Preferred Contact Method")

    # Referral Information
    referred_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='referred_clients', verbose_name="Referred By")
    referral_code = models.CharField(max_length=50, blank=True, null=True, unique=True,
                                     verbose_name="Referral Code")

    # Fix the reverse accessor clashes
    groups = models.ManyToManyField(
        Group,
        verbose_name=_('groups'),
        blank=True,
        help_text=_(
            'The groups this user belongs to. A user will get all permissions '
            'granted to each of their groups.'
        ),
        related_name="customuser_set",
        related_query_name="customuser",
    )

    user_permissions = models.ManyToManyField(
        Permission,
        verbose_name=_('user permissions'),
        blank=True,
        help_text=_('Specific permissions for this user.'),
        related_name="customuser_set",
        related_query_name="customuser",
    )

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    def get_client_display_name(self):
        """Get display name for client"""
        if self.company_name and self.is_client:
            return f"{self.company_name} ({self.first_name} {self.last_name})"
        return f"{self.first_name} {self.last_name}"

    def get_full_address(self):
        """Get complete address as string"""
        parts = []
        if self.address_line1:
            parts.append(self.address_line1)
        if self.address_line2:
            parts.append(self.address_line2)
        if self.city:
            parts.append(self.city)
        if self.state:
            parts.append(self.state)
        if self.postal_code:
            parts.append(self.postal_code)
        if self.country:
            parts.append(self.country)
        return ", ".join(parts)

    def get_primary_contact(self):
        """Get primary contact information"""
        if self.preferred_contact_method == 'email' and self.email:
            return f"Email: {self.email}"
        elif self.preferred_contact_method == 'phone' and self.contact:
            return f"Phone: {self.contact}"
        elif self.preferred_contact_method == 'whatsapp' and self.whatsapp_number:
            return f"WhatsApp: {self.whatsapp_number}"
        elif self.email:
            return f"Email: {self.email}"
        elif self.contact:
            return f"Phone: {self.contact}"
        return "No contact information"

    def save(self, *args, **kwargs):
        # Generate referral code for clients if not set
        if self.is_client and not self.referral_code:
            import uuid
            self.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        # Set email as username if not set (for clients)
        if self.is_client and not self.username and self.email:
            self.username = self.email

        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-date_joined']
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        permissions = [
            # Add these to existing permissions
            ('can_register_as_client', 'Can register as client'),
            ('can_view_client_dashboard', 'Can view client dashboard'),
            ('can_view_own_units', 'Can view own purchased units'),
            ('can_view_own_payments', 'Can view own payment history'),
            ('can_update_own_profile', 'Can update client profile'),
            ('can_explore_projects', 'Can explore available projects'),
            ('can_view_unit_details', 'Can view unit details'),
            ('can_view_sales_reports', 'Can view sales reports'),
            ('can_view_sales_performance', 'Can view sales performance'),


        ]


# Country, City, Area Models
class Country(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=10, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = "Countries"

    def __str__(self):
        return self.name


class City(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='cities')
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['name']
        verbose_name_plural = "Cities"
        unique_together = ['country', 'name']

    def __str__(self):
        return f"{self.name}, {self.country.code}"


class Area(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name='areas')
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ['name']
        unique_together = ['city', 'name']

    def __str__(self):
        return f"{self.name}, {self.city.name}"


# Project Model (Simplified and Optimized)
class Project(models.Model):
    PROJECT_TYPE_CHOICES = (
        ('residential', 'Residential'),
        ('commercial', 'Commercial'),
        ('mixed', 'Mixed Use'),
        ('industrial', 'Industrial'),
        ('hospitality', 'Hospitality'),
    )

    STATUS_CHOICES = (
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    # Basic Information
    name = models.CharField(max_length=200, null=True, blank=True)
    code = models.CharField(max_length=20, unique=True, editable=False)
    description = models.TextField(blank=True, null=True)

    # Location Details
    country = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, related_name='projects')
    city = models.ForeignKey(City, on_delete=models.SET_NULL, null=True, related_name='projects')
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects')
    sub_city = models.CharField(max_length=100, blank=True)
    address = models.TextField()
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # Project Specifications
    project_type = models.CharField(max_length=20, choices=PROJECT_TYPE_CHOICES, default='residential')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planning')

    # Building Details
    total_blocks = models.PositiveIntegerField(default=1)
    number_of_floors = models.PositiveIntegerField(null=True, blank=True)
    number_of_units = models.PositiveIntegerField(null=True, blank=True)

    # Pricing (Removed unit-specific fields - they belong to ProjectUnit)
    price_per_sqft = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_budget = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    # Financial Tracking
    allocated_budget = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    spent_budget = models.DecimalField(max_digits=20, decimal_places=2, default=0)

    # Sales Information
    sales_start_date = models.DateField(null=True, blank=True)
    sales_end_date = models.DateField(null=True, blank=True)
    developer_name = models.CharField(max_length=200, null=True, blank=True)
    developer_contact = models.CharField(max_length=20, null=True, blank=True)

    # Media
    main_image = models.ImageField(upload_to='project_images/', null=True, blank=True)
    video_url = models.URLField(null=True, blank=True)

    # Timeline
    start_date = models.DateField(null=True, blank=True)
    expected_completion_date = models.DateField(null=True, blank=True)
    actual_completion_date = models.DateField(null=True, blank=True)

    # Progress Tracking
    overall_progress = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Project Features
    amenities = models.TextField(blank=True, help_text="Separate amenities by commas", null=True)
    construction_phase = models.CharField(max_length=50, default='Phase 1', blank=True, null=True)
    total_phases = models.PositiveIntegerField(default=1)

    # Metadata
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='projects_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['created_at']
        permissions = [
            ('can_manage_project', 'Can manage project'),
            ('can_view_project_financials', 'Can view project financials'),
            ('can_view_sales_reports', 'Can view sales reports'),
            ('can_view_sales_performance', 'Can view sales performance'),
        ]

    def save(self, *args, **kwargs):
        # Generate project code if new
        if not self.code:
            last_project = Project.objects.order_by('-id').first()
            if last_project:
                last_num = int(last_project.code.split('_')[1]) if last_project.code else 0
                self.code = f"PRO_{str(last_num + 1).zfill(3)}"
            else:
                self.code = "PRO_001"
        
        # Auto-calculate allocated budget from tasks if not set
        # Only do this if the project already exists (has primary key)
        if (not self.allocated_budget or self.allocated_budget == 0) and self.pk:
            task_budget_total = self.tasks.aggregate(total=Sum('allocated_budget'))['total'] or 0
            if task_budget_total > 0:
                self.allocated_budget = task_budget_total
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"

    def get_progress_color(self):
        if self.overall_progress < 30:
            return 'danger'
        elif self.overall_progress < 70:
            return 'warning'
        else:
            return 'success'

    def get_budget_status(self):
        """
        Simplified budget status based on budget utilization vs project progress:
        - If budget utilization > project progress: Over budget risk (Critical)
        - If budget utilization < project progress: Under budget (Good)
        - If budget utilization ≈ project progress: Healthy Project
        """
        financial = self.get_financial_summary()
        
        # Get key metrics
        budget_utilization = financial['budget_utilization']
        project_progress = self.overall_progress or 0
        
        # Calculate the difference between budget utilization and project progress
        difference = abs(budget_utilization - project_progress)
        
        # Determine status based on comparison
        status_reasons = []
        
        # Check if over budget (budget utilization higher than project progress)
        if budget_utilization > project_progress:
            status = 'critical'
            status_reasons.append(f'Over budget risk: spent {budget_utilization:.1f}% vs {project_progress:.1f}% progress')
        # Check if under budget (budget utilization lower than project progress)
        elif budget_utilization < project_progress:
            status = 'good'
            status_reasons.append(f'Under budget: spent {budget_utilization:.1f}% vs {project_progress:.1f}% progress')
        # Check if healthy (small difference)
        else:
            if difference <= 5:  # Within 5% difference
                status = 'good'
                status_reasons.append(f'Healthy Project: budget {budget_utilization:.1f}% matches progress {project_progress:.1f}%')
            else:  # Small but noticeable difference
                status = 'warning'
                status_reasons.append(f'Budget and progress close: {budget_utilization:.1f}% vs {project_progress:.1f}%')
        
        return {
            'status': status,
            'reasons': status_reasons,
            'metrics': {
                'budget_utilization': budget_utilization,
                'project_progress': project_progress,
                'difference': difference,
            }
        }

    @property
    def total_project_value(self):
        """Calculate total project value from units using m² calculations"""
        from django.db.models import Sum, F
        total = self.units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total']
        return total or Decimal('0.00')

    @property
    def units_sold(self):
        """Count sold units"""
        return self.units.filter(status='sold').count()

    @property
    def sales_progress(self):
        """Calculate sales progress percentage"""
        if self.number_of_units > 0:
            return (self.units_sold / self.number_of_units) * 100
        return 0

    @property
    def min_unit_area_sqft(self):
        """Get minimum unit area"""
        min_area = self.units.aggregate(min=models.Min('unit_area_sqft'))['min']
        return min_area or 0

    @property
    def max_unit_area_sqft(self):
        """Get maximum unit area"""
        max_area = self.units.aggregate(max=models.Max('unit_area_sqft'))['max']
        return max_area or 0

    @property
    def avg_unit_area_sqft(self):
        """Get average unit area"""
        avg_area = self.units.aggregate(avg=models.Avg('unit_area_sqft'))['avg']
        return avg_area or 0

    @property
    def price_per_sqm(self):
        """Calculate price per square meter"""
        if self.price_per_sqft > 0:
            return self.price_per_sqft * Decimal('10.7639')
        return Decimal('0.00')

    @property
    def total_project_value_calculated(self):
        """Calculate total project value from units - optimized version using m² calculations"""
        # This uses database aggregation for better performance
        from django.db.models import Sum, F
        total = self.units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total']
        return total or Decimal('0.00')

    @classmethod
    def get_total_value_for_queryset(cls, queryset):
        """Get total value for a queryset of projects"""

        # Get all project IDs in the queryset
        project_ids = queryset.values_list('id', flat=True)

        # Sum all unit prices for these projects using m² calculations
        from django.db.models import Sum, F
        total = ProjectUnit.objects.filter(
            project_id__in=project_ids
        ).aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft'))
        )['total']

        return total or Decimal('0.00')

    # In estate/models.py - Update the get_unit_type_distribution method in Project class
    def get_unit_type_distribution(self):
        """Get distribution of unit types as a dictionary"""
        from django.db.models import Count
        # Changed 'unit_type' to 'unit_type_ref' which is the correct field name
        return self.units.values('unit_type_ref__name', 'unit_type_ref__code').annotate(
            count=Count('id'),
            available=Count('id', filter=models.Q(status='available')),
            sold=Count('id', filter=models.Q(status='sold'))
        ).order_by('-count')

    def get_unit_status_distribution(self):
        """Get distribution of unit statuses"""
        from django.db.models import Count
        return self.units.values('status').annotate(count=Count('id')).order_by('status')

    def get_price_range(self):
        """Get min, max, and average price of units"""
        from django.db.models import Min, Max, Avg
        result = self.units.aggregate(
            min_price=Min('base_price'),
            max_price=Max('base_price'),
            avg_price=Avg('base_price')
        )
        return result

    def get_sales_timeline(self):
        """Get sales data by month for chart"""
        from django.db.models.functions import TruncMonth
        from django.db.models import Count

        return self.units.filter(
            sale_date__isnull=False
        ).annotate(
            month=TruncMonth('sale_date')
        ).values('month').annotate(
            count=Count('id')
        ).order_by('month')

    def get_unit_floor_distribution(self):
        """Get unit distribution by floor"""
        from django.db.models import Count
        return self.units.values('floor_number').annotate(
            count=Count('id')
        ).order_by('floor_number')

    @property
    def recent_sales(self):
        """Get recent sales (last 30 days)"""
        from django.utils import timezone
        from datetime import timedelta

        thirty_days_ago = timezone.now().date() - timedelta(days=30)
        return self.units.filter(
            status='sold',
            sale_date__gte=thirty_days_ago
        ).order_by('-sale_date')

    @property
    def featured_units(self):
        """Get featured units"""
        return self.units.filter(is_featured=True, status='available')

    @property
    def unit_media_count(self):
        """Count of all media for all units"""
        return UnitMedia.objects.filter(unit__project=self).count()

    def get_total_planned_hours(self):
        """Calculate total planned hours for all tasks in this project"""
        total = self.tasks.aggregate(
            total=models.Sum('planned_man_hours')
        )['total'] or 0
        return total

    def get_project_progress_from_tasks(self):
        """Calculate project progress based on task weights and completions"""
        from decimal import Decimal

        total_progress = Decimal('0')
        tasks = self.tasks.all()

        for task in tasks:
            # Convert to Decimal for consistent calculations
            weight_percentage = task.weight_percentage
            completion_percentage = Decimal(str(task.task_completion_percentage))

            # Each task contributes based on its weight percentage × completion percentage
            task_contribution = (weight_percentage / Decimal('100')) * (
                        completion_percentage / Decimal('100')) * Decimal('100')
            total_progress += task_contribution

        return total_progress

    @property
    def total_task_expenses(self):
        """Calculate total expenses from all tasks"""
        total = Decimal('0')
        for task in self.tasks.all():
            total += task.total_expenses
        return total

    @property
    def project_budget_utilization_percentage(self):
        """Calculate project budget utilization"""
        if self.allocated_budget > 0:
            return (self.total_task_expenses / self.allocated_budget) * Decimal('100')
        return Decimal('0')

    @property
    def is_project_over_budget(self):
        """Check if project is over budget"""
        return self.total_task_expenses > self.allocated_budget

    # Also in the Project model, add:
    def update_progress_from_tasks(self):
        """Update and save project progress from tasks"""
        self.overall_progress = self.get_project_progress_from_tasks()
        self.save(update_fields=['overall_progress', 'updated_at'])
        return self.overall_progress

    @property
    def unit_amenities_list(self):
        """Get unique amenities across all units"""
        return UnitAmenity.objects.filter(
            unit__project=self,
            is_available=True
        ).values('name').distinct()

# In your Project model, update the get_financial_summary method:

    def get_financial_summary(self):
        """Get comprehensive financial summary including budgets and expenses"""
        from django.db.models import Sum, F, Case, When, Value, DecimalField
        
        # Calculate total project value from units (using m² calculations)
        total_project_value = self.units.aggregate(
            total=Sum(
                Case(
                    When(price_per_spft=0, then=F('base_price')),
                    default=F('unit_area_sqft') * F('price_per_spft'),
                    output_field=DecimalField()
                )
            )
        )['total'] or 0
        
        # Calculate sold units value
        total_sales = self.units.filter(
            status='sold'
        ).aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft'))
        )['total'] or 0
        
        # Calculate available units value
        potential_sales = self.units.filter(
            status='available'
        ).aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft'))
        )['total'] or 0
        
        # Calculate total task budgets (planned costs)
        total_task_budget = self.tasks.aggregate(
            total=Sum('allocated_budget')
        )['total'] or 0
        
        # Calculate actual task expenses (from TaskExpense)
        # This sums all expenses across all tasks in the project
        task_expenses = TaskExpense.objects.filter(
            task__project=self
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Calculate subcontractor payments
        subcontractor_payments = SubContractorPayment.objects.filter(
            project=self
        ).aggregate(
            total=Sum('actual_paid_amount')
        )['total'] or 0
        
        # Total actual spent = task expenses + subcontractor payments
        total_spent = task_expenses + subcontractor_payments
        
        # Update the project's spent_budget field
        self.spent_budget = total_spent
        
        # Calculate budget utilization
        if self.allocated_budget > 0:
            budget_utilization = (total_spent / self.allocated_budget) * 100
        else:
            budget_utilization = 0
        
        # Calculate profit margin
        if total_project_value > 0:
            # Total costs = spent budget + remaining committed budgets
            total_costs = total_spent + (total_task_budget - task_expenses) + (self.allocated_budget - total_spent)
            profit_margin = ((total_project_value - total_costs) / total_project_value) * 100
        else:
            profit_margin = 0
        
        return {
            'total_sales': total_sales,
            'potential_sales': potential_sales,
            'total_value': total_project_value,  # Total Project Value
            'budget_spent': total_spent,  # Actual money spent
            'budget_allocated': self.allocated_budget,  # Planned budget
            'budget_remaining': self.allocated_budget - total_spent,
            'task_budget': total_task_budget,  # Sum of all task budgets
            'task_expenses': task_expenses,  # Actual task expenses
            'subcontractor_payments': subcontractor_payments,
            'budget_utilization': budget_utilization,
            'profit_margin': profit_margin,
        }
    
    def get_task_count(self):
        """Get total number of tasks for this project"""
        return self.tasks.count()
    
    def get_completed_percentage(self):
        """Get percentage of completed tasks for this project"""
        total_tasks = self.get_task_count()
        if total_tasks == 0:
            return 0
        completed_tasks = self.tasks.filter(status='completed').count()
        return (completed_tasks / total_tasks) * 100

    @property
    def amenities_list(self):
        """Get amenities as a list from comma-separated string"""
        if self.amenities:
            return [amenity.strip() for amenity in self.amenities.split(',') if amenity.strip()]
        return []


# Unit Status Type Model
class UnitStatusType(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#007bff')
    icon = models.CharField(max_length=30, default='fas fa-info-circle')
    is_active = models.BooleanField(default=True)
    sequence = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sequence', 'name']

    def __str__(self):
        return self.name


# Project Document Model
class ProjectDocument(models.Model):
    DOCUMENT_TYPES = (
        ('plan', 'Architectural Plan'),
        ('permit', 'Permit'),
        ('contract', 'Contract'),
        ('financial', 'Financial Document'),
        ('report', 'Report'),
        ('other', 'Other'),
    )

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='project_documents/')
    uploaded_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.project.code} - {self.title}"


# Project Photo Model
class ProjectPhoto(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='photos')
    title = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='project_photos/')
    taken_at = models.DateField(null=True, blank=True)
    uploaded_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.project.code} - {self.title or 'Photo'}"


# Task List Model
class TaskList(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_template = models.BooleanField(default=False)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


# Task Template Model
class TaskTemplate(models.Model):
    task_list = models.ForeignKey(TaskList, on_delete=models.CASCADE, related_name='templates')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    default_duration_days = models.PositiveIntegerField(default=1)
    default_man_hours = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Default planned man-hours for this template"
    )
    default_budget = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    sequence = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sequence']

    def __str__(self):
        return f"{self.task_list.name} - {self.name}"

class PaymentPlan(models.Model):
    """Payment plan model for different percentages (20%, 30%, 50%, 75%, 100%)"""
    PERCENTAGE_CHOICES = (
        ('10', '10% - Advance Payment'),
        ('15', '15% - Advance Payment'),
        ('20', '20% - Advance Payment'),
        ('25', '25% - Advance Payment'),
        ('30', '30% - Advance Payment'),
        ('35', '35% - Advance Payment'),
        ('40', '40% - Advance Payment'),
        ('45', '45% - Advance Payment'),
        ('50', '50% - Advance Payment'),
        ('50.81', '50.81% - Advance Payment'),
        ('55', '55% - Advance Payment'),
        ('60', '60% - Advance Payment'),
        ('65', '65% - Advance Payment'),
        ('70', '70% - Advance Payment'),
        ('75', '75% - Advance Payment'),
        ('80', '80% - Advance Payment'),
        ('85', '85% - Advance Payment'),
        ('90', '90% - Advance Payment'),
        ('95', '95% - Advance Payment'),
        ('100', '100% - Full Payment'),
    )

    name = models.CharField(max_length=100)
    percentage = models.CharField(max_length=10, choices=PERCENTAGE_CHOICES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['percentage']

    def __str__(self):
        return f"{self.name} ({self.get_percentage_display()})"

    @property
    def percentage_decimal(self):
        """Get percentage as decimal (e.g., 0.20 for 20%)"""
        return Decimal(self.percentage) / Decimal('100')


# models.py - Simplified UnitType

class UnitType(models.Model):
    """Simple unit type model for categorization (Type A, Type B, 1BHK, 2BHK, etc.)"""
    name = models.CharField(max_length=50, unique=True, help_text="e.g., Type A, Type B, 1BHK, 2BHK")
    description = models.TextField(blank=True)
    code = models.CharField(max_length=20, unique=True, help_text="e.g., TYPE-A, 1BHK, 2BHK")
    
    # Room Configuration Defaults
    bedrooms = models.PositiveIntegerField(default=1, verbose_name="Default Bedrooms")
    bathrooms = models.PositiveIntegerField(default=1, verbose_name="Default Bathrooms")
    living_rooms = models.PositiveIntegerField(default=1, verbose_name="Default Living Rooms")
    kitchens = models.PositiveIntegerField(default=1, verbose_name="Default Kitchens")
    stores = models.PositiveIntegerField(default=0, verbose_name="Default Stores/Storage Rooms")
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Unit Type'
        verbose_name_plural = 'Unit Types'

    def __str__(self):
        return f"{self.name} ({self.code})"

    def unit_count(self):
        """Count total units of this type"""
        return ProjectUnit.objects.filter(unit_type_ref=self).count()

    def available_count(self):
        """Count available units of this type"""
        return ProjectUnit.objects.filter(unit_type_ref=self, status='available').count()
    
    def get_room_summary(self):
        """Get a formatted room summary string"""
        parts = []
        if self.bedrooms > 0:
            parts.append(f"{self.bedrooms} Bedroom{'s' if self.bedrooms > 1 else ''}")
        if self.bathrooms > 0:
            parts.append(f"{self.bathrooms} Bathroom{'s' if self.bathrooms > 1 else ''}")
        if self.living_rooms > 0:
            parts.append(f"{self.living_rooms} Living Room{'s' if self.living_rooms > 1 else ''}")
        if self.kitchens > 0:
            parts.append(f"{self.kitchens} Kitchen{'s' if self.kitchens > 1 else ''}")
        if self.stores > 0:
            parts.append(f"{self.stores} Store{'s' if self.stores > 1 else ''}")
        
        return ", ".join(parts) or "No rooms specified"
    
    def get_total_rooms(self):
        """Calculate total number of rooms"""
        return self.bedrooms + self.bathrooms + self.living_rooms + self.kitchens + self.stores


# In models.py - Update PaymentTriggerTask model
class PaymentTriggerTask(models.Model):
    TRIGGER_TYPES = (
        ('advance', 'Advance Payment'),
        ('milestone', 'Milestone Payment'),
        ('final', 'Final Payment'),
        ('stage', 'Stage Payment'),
    )

    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='payment_triggers')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    trigger_type = models.CharField(max_length=20, choices=TRIGGER_TYPES)
    payment_percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        help_text="Percentage of remaining payment to collect when triggered"
    )

    # Link to task template (optional)
    task_template = models.ForeignKey('TaskTemplate', on_delete=models.SET_NULL, null=True, blank=True)

    # NEW: Direct link to specific task(s) that trigger this payment
    linked_task = models.ForeignKey('ProjectTask', on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name='payment_triggers',
                                    help_text="Specific task that triggers this payment")

    # Keep old field for backward compatibility
    associated_task_name = models.CharField(max_length=200, blank=True,
                                            help_text="Name of the task that triggers this payment (legacy)")

    sequence = models.PositiveIntegerField(default=0, help_text="Order of payment triggers")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sequence', 'trigger_type']

    def __str__(self):
        return f"{self.project.code} - {self.name} ({self.get_trigger_type_display()})"

    def check_and_trigger_payments(self, completed_task):
        """
        Check if this payment should be triggered based on task completion
        """
        print(f"\n{'=' * 50}")
        print(f"DEBUG: check_and_trigger_payments START")
        print(f"DEBUG: Trigger: {self.name} (ID: {self.id})")
        print(f"DEBUG: Task: {completed_task.name} (ID: {completed_task.id})")
        print(f"DEBUG: Linked task ID: {self.linked_task_id}")
        print(f"DEBUG: Task template ID: {self.task_template_id}")

        if not self.is_active:
            print(f"DEBUG: Trigger is not active, returning False")
            return False

        # Check if task matches this trigger - USING IDs FOR RELIABLE MATCHING
        task_matches = False
        match_reason = ""

        # Option 1: Direct linked task match (most reliable)
        if self.linked_task and self.linked_task_id == completed_task.id:
            task_matches = True
            match_reason = f"Direct task link match (ID: {completed_task.id})"

        # Option 2: Task template match
        elif self.task_template and completed_task.task_template == self.task_template:
            task_matches = True
            match_reason = f"Task template match: {self.task_template.name}"

        # Option 3: Legacy name matching (for backward compatibility)
        elif self.associated_task_name and self.associated_task_name.lower() in completed_task.name.lower():
            task_matches = True
            match_reason = f"Legacy name match: '{self.associated_task_name}' in '{completed_task.name}'"

        print(f"DEBUG: Task matches: {task_matches} ({match_reason})")
        print(f"DEBUG: Task completed: {completed_task.is_completed}")

        if task_matches and completed_task.is_completed:
            print(f"DEBUG: Conditions met, triggering payments")

            # Trigger payment requests for all units in this project
            from .models import ProjectUnit
            units = self.project.units.filter(
                status__in=['sold', 'reserved'],
                advance_paid=True
            )

            print(f"DEBUG: Found {units.count()} eligible units with status sold/reserved and advance paid")

            if units.count() == 0:
                print(f"DEBUG: No eligible units found. Checking all units...")
                all_units = self.project.units.all()
                for unit in all_units:
                    print(
                        f"DEBUG: Unit {unit.unit_number} - Status: {unit.status}, Advance paid: {unit.advance_paid}, Base price: {unit.base_price}")

                # For testing, allow if no advance paid but status is sold
                units = self.project.units.filter(status='sold')
                print(f"DEBUG: TEMP - Including {units.count()} sold units even if advance not paid")

            payment_requests_created = 0

            for unit in units:
                print(f"\nDEBUG: Processing unit {unit.unit_number} (ID: {unit.id})")
                print(f"DEBUG: Unit base price: {unit.base_price}")
                print(f"DEBUG: Unit advance paid: {unit.advance_paid}")
                print(f"DEBUG: Unit status: {unit.status}")

                # Check if payment already exists for this trigger
                existing_payment = unit.payment_requests.filter(
                    payment_trigger=self,
                    status__in=['pending', 'processing', 'completed']
                ).exists()

                if not existing_payment:
                    print(f"DEBUG: No existing payment found, creating new one")

                    # Calculate the payment amount
                    amount = unit.calculate_trigger_payment_amount(self)
                    print(f"DEBUG: Calculated amount: {amount}")

                    # Set due date (e.g., 30 days from task completion)
                    from datetime import timedelta
                    due_date = completed_task.actual_completion_date + timedelta(days=30)

                    print(f"DEBUG: Creating PaymentRequest with amount: {amount}, due_date: {due_date}")

                    try:
                        # Create payment request
                        payment_request = PaymentRequest.objects.create(
                            unit=unit,
                            payment_trigger=self,
                            amount=amount,
                            due_date=due_date,
                            status='pending'
                        )

                        print(f"✓ Created PaymentRequest ID: {payment_request.id}")
                        print(f"  Reference: {payment_request.reference_number}")
                        print(f"  Amount: ${payment_request.amount}")
                        print(f"  Due: {payment_request.due_date}")

                        payment_requests_created += 1

                        # Send email notification
                        try:
                            email_sent = payment_request.send_payment_notification_email()
                            print(f"  Email sent: {email_sent}")
                        except Exception as e:
                            print(f"  Error sending email: {e}")

                        # Update unit's last completed trigger
                        unit.last_completed_trigger = self
                        unit.save(update_fields=['last_completed_trigger'])
                        print(f"  Updated unit's last completed trigger")
                    except Exception as e:
                        print(f"✗ ERROR creating PaymentRequest: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    print(f"DEBUG: Payment already exists for this trigger, skipping")

            print(f"\nDEBUG: Created {payment_requests_created} payment requests")
            print(f"DEBUG: check_and_trigger_payments END - Returning True")
            print(f"{'=' * 50}\n")
            return True

        print(f"DEBUG: Conditions not met, returning False")
        print(f"DEBUG: check_and_trigger_payments END - Returning False")
        print(f"{'=' * 50}\n")
        return False

    def calculate_payment_amount(self, unit):
        """
        Calculate payment amount for a unit based on this trigger
        """
        return unit.calculate_trigger_payment_amount(self)


class PaymentRequest(models.Model):
    """
    Payment request generated when a payment trigger is activated
    """
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    )

    unit = models.ForeignKey('ProjectUnit', on_delete=models.CASCADE, related_name='payment_requests')
    payment_trigger = models.ForeignKey(PaymentTriggerTask, on_delete=models.CASCADE, related_name='payment_requests')

    # Payment details
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')
    email_sent_to_client = models.BooleanField(default=False)
    email_sent_to_managers = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)

    # Generated reference
    reference_number = models.CharField(max_length=50, unique=True, editable=False)

    # Tracking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['due_date', 'status']

    def save(self, *args, **kwargs):
        if not self.reference_number:
            self.reference_number = f"PAY-{uuid.uuid4().hex[:8].upper()}"

        # If amount is not provided, calculate it
        if not self.amount and self.payment_trigger and self.unit:
            self.amount = self.payment_trigger.calculate_payment_amount(self.unit)

        super().save(*args, **kwargs)

    def get_payment_type(self):
        """Map trigger type to payment type"""
        mapping = {
            'advance': 'advance',
            'milestone': 'stage',
            'stage': 'stage',
            'final': 'final'
        }
        return mapping.get(self.payment_trigger.trigger_type, 'other')

    def __str__(self):
        return f"Payment Request {self.reference_number} - {self.unit} - ${self.amount}"

    def send_payment_notification_email(self):
        """Send email notifications to client and managers"""
        from django.utils import timezone

        try:
            # Get the unit
            unit = self.unit

            # Prepare email context
            context = {
                'payment_request': self,
                'unit': unit,
                'project': unit.project,
                'due_date': self.due_date,
                'amount': self.amount,
                'reference_number': self.reference_number,
                'trigger_name': self.payment_trigger.name,
            }

            # Render email templates
            subject = f"Payment Request: {self.reference_number} - {unit.project.name}"

            # Client email
            if unit.client_email:
                client_message = render_to_string('estate/email/payment_request_client.html', context)
                send_mail(
                    subject=subject,
                    message='',  # Empty plain text message
                    html_message=client_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[unit.client_email],
                    fail_silently=True,
                )
                self.email_sent_to_client = True

            # Manager emails
            manager_emails = []
            if unit.manager_email:
                manager_emails.append(unit.manager_email)
            if unit.sales_manager_email:
                manager_emails.append(unit.sales_manager_email)

            if manager_emails:
                manager_message = render_to_string('estate/email/payment_request_manager.html', context)
                send_mail(
                    subject=f"[MANAGER] {subject}",
                    message='',  # Empty plain text message
                    html_message=manager_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=manager_emails,
                    fail_silently=True,
                )
                self.email_sent_to_managers = True

            if unit.client_email or manager_emails:
                self.email_sent_at = timezone.now()
                self.save(update_fields=['email_sent_to_client', 'email_sent_to_managers', 'email_sent_at'])

            return True

        except Exception as e:
            print(f"Error sending email: {e}")
            return False

    def mark_as_paid(self, payment_date=None):
        """Mark this payment request as completed and create a payment record"""
        self.status = 'completed'
        self.save()

        # Send payment confirmation email
        self.send_payment_confirmation_email()

        # Create actual payment record
        UnitPayment.objects.create(
            unit=self.unit,
            payment_type=self.get_payment_type(),
            amount=self.amount,
            payment_date=payment_date or timezone.now().date(),
            payment_method='bank_transfer',  # Default, can be updated
            reference_number=self.reference_number,
            notes=f"Payment for {self.payment_trigger.name}"
        )

    def send_payment_confirmation_email(self):
        """Send confirmation email when payment is marked as paid"""
        try:
            unit = self.unit
            context = {
                'payment_request': self,
                'unit': unit,
                'project': unit.project,
                'amount': self.amount,
                'reference_number': self.reference_number,
            }

            subject = f"Payment Confirmed: {self.reference_number} - {unit.project.name}"

            # Send to client
            if unit.client_email:
                client_message = render_to_string('estate/email/payment_confirmation_client.html', context)
                send_mail(
                    subject=subject,
                    message='',
                    html_message=client_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[unit.client_email],
                    fail_silently=True,
                )

            # Send to managers
            manager_emails = []
            if unit.manager_email:
                manager_emails.append(unit.manager_email)
            if unit.sales_manager_email:
                manager_emails.append(unit.sales_manager_email)

            if manager_emails:
                manager_message = render_to_string('estate/email/payment_confirmation_manager.html', context)
                send_mail(
                    subject=f"[MANAGER] {subject}",
                    message='',
                    html_message=manager_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=manager_emails,
                    fail_silently=True,
                )

            return True

        except Exception as e:
            print(f"Error sending confirmation email: {e}")
            return False

    def get_payment_type(self):
        """Map trigger type to payment type"""
        mapping = {
            'advance': 'advance',
            'milestone': 'stage',
            'stage': 'stage',
            'final': 'final'
        }
        return mapping.get(self.payment_trigger.trigger_type, 'other')


# Commission Type Model
class CommissionType(models.Model):
    """Model to define commission types"""
    TYPE_CHOICES = (
        ('internal_sales', 'Internal Sales'),
        ('sales_agent', 'Sales Agent'),
    )

    name = models.CharField(max_length=100)
    commission_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='sales_agent')
    percentage = models.DecimalField(max_digits=5, decimal_places=2, help_text="Commission percentage")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['commission_type', 'percentage']
        verbose_name = 'Commission Type'
        verbose_name_plural = 'Commission Types'

    def __str__(self):
        return f"{self.get_commission_type_display()} - {self.percentage}%"



class ProjectUnit(models.Model):
    UNIT_STATUS_CHOICES = (
        ('available', 'Available'),
        ('reserved', 'Reserved'),
        ('sold', 'Sold'),
        ('rented', 'Rented'),
        ('under_construction', 'Under Construction'),
        ('completed', 'Completed'),
    )

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='units')
    unit_number = models.CharField(max_length=20)

    # Link to UnitType
    unit_type_ref = models.ForeignKey(UnitType, on_delete=models.SET_NULL, null=True, blank=True,
                                      related_name='units', verbose_name="Unit Type")

    # Unit Specifications
    floor_number = models.PositiveIntegerField()
    block_number = models.CharField(max_length=10, blank=True)

    # Link to payment plan and pricing
    payment_plan = models.ForeignKey(PaymentPlan, on_delete=models.SET_NULL, null=True, blank=True)


    # Area - can be overridden or use unit_type default
    unit_area_sqft = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)

    sales_agent = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sales_units',
    )

    # Room Details - can override unit_type defaults
    bedrooms = models.PositiveIntegerField(default=1, verbose_name="Number of Bedrooms")
    bathrooms = models.PositiveIntegerField(default=1, verbose_name="Number of Bathrooms")
    living_rooms = models.PositiveIntegerField(default=1, verbose_name="Number of Living Rooms")
    kitchens = models.PositiveIntegerField(default=1, verbose_name="Number of Kitchens")
    stores = models.PositiveIntegerField(default=0, verbose_name="Number of Stores/Storage Rooms")

    # Pricing - calculated from selected price
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    advance_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    remaining_payment = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_per_spft = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # Status
    status = models.CharField(max_length=20, choices=UNIT_STATUS_CHOICES, default='available')
    is_featured = models.BooleanField(default=False)

    # Sales Information
    client_name = models.CharField(max_length=200, blank=True, editable=False)
    client_contact = models.CharField(max_length=20, blank=True, editable=False)
    client_email = models.EmailField(blank=True, null=True, editable=False, verbose_name="Client Email")
    manager_email = models.EmailField(blank=True, null=True, verbose_name="Manager Email")
    sales_manager_email = models.EmailField(blank=True, null=True, verbose_name="Sales Manager Email")
    sale_date = models.DateField(null=True, blank=True)

    # Link to client (User) instead of separate fields
    client = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='purchased_units',
        limit_choices_to={'is_client': True},
        verbose_name="Client"
    )

    # Payment tracking
    advance_paid = models.BooleanField(default=False)
    advance_payment_date = models.DateField(null=True, blank=True)
    # Commission Information
    commission_type = models.ForeignKey(
        CommissionType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='units',
        verbose_name="Commission Type"
    )


    commission_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name="Commission %"
    )

    calculated_commission = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="Calculated Commission"
    )

    # Temporary field for withholding tax (used during form creation)
    withholding_tax_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=3.00,
        verbose_name="Withholding Tax %"
    )

    # Current payment status
    total_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    balance_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Last completed payment trigger
    last_completed_trigger = models.ForeignKey(PaymentTriggerTask, on_delete=models.SET_NULL,
                                               null=True, blank=True, related_name='units_completed')

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['project', 'block_number', 'floor_number', 'unit_number']
        unique_together = ['project', 'unit_number']
        permissions = [
            ('can_manage_units', 'Can manage project units'),
            ('can_view_unit_financials', 'Can view unit financials'),
            ('can_upload_unit_media', 'Can upload unit media'),
            ('can_manage_unit_amenities', 'Can manage unit amenities'),
            ('can_manage_client_access', 'Can manage client unit access'),
            ('can_manage_payments', 'Can manage unit payments'),
            ('can_manage_payment_triggers', 'Can manage payment triggers'),
        ]

    def save(self, *args, **kwargs):
        # Update client info from the linked client
        if self.client and self.client.is_client:
            self.client_name = f"{self.client.first_name} {self.client.last_name}"
            self.client_contact = self.client.contact or ''
            self.client_email = self.client.email

        # Calculate base price if area and price_per_spft are set
        if self.unit_area_sqft and self.price_per_spft:
            self.base_price = self.price_per_spft * self.unit_area_sqft
        else:
            # If price is not calculated, set default
            self.base_price = self.base_price or Decimal('0')

        # Calculate advance and remaining payments based on payment plan
        if self.payment_plan and self.base_price > 0:
            try:
                percentage_str = self.payment_plan.percentage
                percentage = Decimal(percentage_str) / Decimal('100')
                self.advance_payment = self.base_price * percentage
                self.remaining_payment = self.base_price - self.advance_payment
            except (ValueError, TypeError):
                self.advance_payment = Decimal('0')
                self.remaining_payment = self.base_price
        else:
            self.advance_payment = Decimal('0')
            self.remaining_payment = self.base_price

        # Calculate commission when unit is sold
        if self.status == 'sold' and self.commission_type and self.sales_agent:
            if not self.calculated_commission or self.calculated_commission == 0:
                if self.commission_percentage > 0:
                    self.calculated_commission = (self.base_price * self.commission_percentage) / Decimal('100')
                else:
                    # Use commission type default percentage
                    self.commission_percentage = self.commission_type.percentage
                    self.calculated_commission = (self.base_price * self.commission_percentage) / Decimal('100')

        # Reset commission if unit is not sold
        if self.status != 'sold':
            self.calculated_commission = 0

        # Calculate balance
        if hasattr(self, 'total_paid'):
            self.balance_due = self.base_price - self.total_paid
        else:
            self.balance_due = self.base_price
            self.total_paid = Decimal('0')

        if not hasattr(self, 'total_paid') or self.total_paid is None:
            self.total_paid = Decimal('0')

        super().save(*args, **kwargs)

        # Create or update commission record when unit is sold
        # Use sales_agent instead of commission_agent
        if self.status == 'sold' and self.commission_type and self.sales_agent and self.calculated_commission > 0:
            CommissionRecord.objects.update_or_create(
                unit=self,
                defaults={
                    'commission_type': self.commission_type,
                    'agent': self.sales_agent,  # Changed from commission_agent to sales_agent
                    'unit_base_price': self.base_price,
                    'commission_percentage': self.commission_percentage,
                    'calculated_commission': self.calculated_commission,
                    'outstanding_amount': self.calculated_commission,
                    'sale_date': self.sale_date or timezone.now().date(),
                    'created_by': self.created_by,
                }
            )

        # Create advance payment request when unit is sold with payment plan
        if self.status == 'sold' and self.payment_plan and self.advance_payment > 0:
            try:
                # Check if advance payment request already exists for this unit
                existing_advance = ManualPaymentRequest.objects.filter(
                    unit=self,
                    payment_type='advance',
                    status__in=['draft', 'pending', 'sent', 'partially_paid']
                ).first()
                
                if not existing_advance:
                    # Create advance payment request
                    ManualPaymentRequest.objects.create(
                        title=f"Advance Payment for Unit {self.unit_number}",
                        description=f"Advance payment ({self.payment_plan.percentage}%) for unit {self.unit_number} in project {self.project.name}",
                        payment_type='advance',
                        payment_plan=self.payment_plan,
                        is_advance_payment=True,
                        payment_stage_number=1,
                        client=self.client,
                        project=self.project,
                        unit=self,
                        amount=self.advance_payment,
                        percentage=Decimal(self.payment_plan.percentage),
                        original_due_date=self.sale_date or timezone.now().date(),
                        status='paid',  # Mark as paid since unit is sold
                        amount_paid=self.advance_payment,  # Full amount paid
                        outstanding_amount=Decimal('0'),  # No outstanding
                        collected_date=self.sale_date or timezone.now().date(),
                        collected_amount=self.advance_payment,
                        collection_notes=f"Automatic advance payment for sold unit {self.unit_number}",
                        created_by=self.created_by,
                        sent_at=timezone.now(),
                    )
                    print(f"DEBUG: Created advance payment request for unit {self.unit_number}: ETB {self.advance_payment}")
                else:
                    print(f"DEBUG: Advance payment request already exists for unit {self.unit_number}")
                    
            except Exception as e:
                print(f"DEBUG: Error creating advance payment request for unit {self.unit_number}: {e}")

        # Update project statistics
        if self.project:
            self.project.save()

    def __str__(self):
        # Create room summary
        room_summary = []
        if self.bedrooms > 0:
            room_summary.append(f"{self.bedrooms}BR")
        if self.bathrooms > 0:
            room_summary.append(f"{self.bathrooms}BA")
        if self.living_rooms > 0:
            room_summary.append(f"{self.living_rooms}LR")
        if self.kitchens > 0:
            room_summary.append(f"{self.kitchens}KT")
        if self.stores > 0:
            room_summary.append(f"{self.stores}ST")

        rooms = "/".join(room_summary) if room_summary else ""
        return f"{self.project.code} - Unit {self.unit_number} ({rooms})"

    def get_status_color(self):
        colors = {
            'available': 'success',
            'reserved': 'warning',
            'sold': 'danger',
            'rented': 'info',
            'under_construction': 'primary',
            'completed': 'secondary'
        }
        return colors.get(self.status, 'secondary')

    @property
    def price_per_sqft(self):
        """Calculate price per square foot"""
        if self.unit_area_sqft and self.unit_area_sqft > 0:
            return self.base_price / self.unit_area_sqft
        return Decimal('0.00')

    @property
    def price_per_sqm(self):
        """Calculate price per square meter"""
        # FIXED: Removed selected_price reference since it doesn't exist
        return self.price_per_sqft * Decimal('10.7639')

    @property
    def unit_area_sqm(self):
        """Convert square feet to square meters"""
        if self.unit_area_sqft:
            return self.unit_area_sqft * Decimal('0.092903')
        return Decimal('0.00')

    @property
    def total_rooms(self):
        """Calculate total number of rooms"""
        return self.bedrooms + self.bathrooms + self.living_rooms + self.kitchens + self.stores

    @property
    def room_configuration(self):
        """Get room configuration as a dictionary"""
        return {
            'bedrooms': self.bedrooms,
            'bathrooms': self.bathrooms,
            'living_rooms': self.living_rooms,
            'kitchens': self.kitchens,
            'stores': self.stores,
            'total': self.total_rooms
        }

    @property
    def unit_area_sqm(self):
        """Convert square feet to square meters"""
        if self.unit_area_sqft:
            return self.unit_area_sqft * Decimal('0.092903')
        return Decimal('0.00')

    @property
    def room_summary(self):
        """Get a formatted room summary string"""
        parts = []
        if self.bedrooms > 0:
            parts.append(f"{self.bedrooms} Bedroom{'s' if self.bedrooms > 1 else ''}")
        if self.bathrooms > 0:
            parts.append(f"{self.bathrooms} Bathroom{'s' if self.bathrooms > 1 else ''}")
        if self.living_rooms > 0:
            parts.append(f"{self.living_rooms} Living Room{'s' if self.living_rooms > 1 else ''}")
        if self.kitchens > 0:
            parts.append(f"{self.kitchens} Kitchen{'s' if self.kitchens > 1 else ''}")
        if self.stores > 0:
            parts.append(f"{self.stores} Store{'s' if self.stores > 1 else ''}")

        return ", ".join(parts) or "No rooms specified"

    def calculate_trigger_payment_amount(self, trigger):
        """Calculate payment amount for a specific trigger"""
        print(f"DEBUG: calculate_trigger_payment_amount called for trigger {trigger.name}")
        print(f"DEBUG: Unit base price: {self.base_price}, Trigger percentage: {trigger.payment_percentage}")

        if trigger.trigger_type == 'advance':
            amount = self.advance_payment
            print(f"DEBUG: Advance payment amount: {amount}")
        elif trigger.trigger_type == 'final':
            # Final payment gets whatever is remaining
            if self.advance_paid:
                amount = self.base_price - self.advance_payment
            else:
                amount = self.base_price
            print(f"DEBUG: Final payment amount: {amount}")
        else:
            # For milestone/stage payments
            if self.base_price > 0:
                amount = (self.base_price * trigger.payment_percentage) / Decimal('100')
                print(
                    f"DEBUG: Stage payment calculation: ({self.base_price} * {trigger.payment_percentage}) / 100 = {amount}")
            else:
                amount = Decimal('0')
                print(f"DEBUG: Base price is 0, returning 0")

        print(f"DEBUG: Final calculated amount: {amount}")
        return amount

    def get_payment_schedule(self):
        """Get payment schedule based on payment triggers with calculated amounts"""
        if not self.project:
            return []

        schedule = []

        print(f"DEBUG: get_payment_schedule called for unit {self.unit_number}")
        print(f"DEBUG: Unit base price: {self.base_price}")
        print(f"DEBUG: Advance payment: {self.advance_payment}")

        # Add advance payment
        schedule.append({
            'type': 'advance',
            'name': 'Advance Payment',
            'percentage': self.payment_plan.percentage if self.payment_plan else '0%',
            'amount': self.advance_payment,
            'calculated_amount': self.advance_payment,
            'due_date': self.advance_payment_date if self.advance_paid else 'Upon Booking',
            'status': 'paid' if self.advance_paid else 'pending',
            'triggered': self.advance_paid,
            'payment_request': None
        })

        # Add milestone payments from triggers
        triggers = self.project.payment_triggers.filter(
            is_active=True,
            trigger_type__in=['milestone', 'stage', 'final']
        ).order_by('sequence')

        print(f"DEBUG: Found {triggers.count()} payment triggers")

        for trigger in triggers:
            print(f"DEBUG: Processing trigger: {trigger.name} ({trigger.trigger_type}) - {trigger.payment_percentage}%")

            # Calculate amount
            amount = self.calculate_trigger_payment_amount(trigger)

            # Check if payment request exists for this trigger
            payment_request = self.payment_requests.filter(
                payment_trigger=trigger
            ).first()

            schedule.append({
                'type': trigger.trigger_type,
                'name': trigger.name,
                'percentage': f"{trigger.payment_percentage}%",
                'amount': amount,
                'calculated_amount': amount,
                'due_date': payment_request.due_date if payment_request else 'When Task Complete',
                'status': payment_request.status if payment_request else 'pending',
                'triggered': payment_request is not None,
                'payment_request': payment_request,
                'trigger_id': trigger.id
            })

            print(f"DEBUG: Added schedule item: {trigger.name} - ${amount}")

        print(f"DEBUG: Total schedule items: {len(schedule)}")
        return schedule

    def get_payment_progress(self):
        """Get payment progress percentage"""
        if self.base_price > 0:
            return (self.total_paid / self.base_price) * 100
        return 0


# In models.py - Update CommissionRecord model:
class CommissionRecord(models.Model):
    """Model to track commission calculations for each unit sale"""
    STATUS_CHOICES = (
        ('pending', 'Pending Collection'),
        ('partially_collected', 'Partially Collected'),
        ('fully_collected', 'Fully Collected'),
        ('cancelled', 'Cancelled'),
    )

    # Link to the sold unit
    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='commissions')

    # Commission details
    commission_type = models.ForeignKey(CommissionType, on_delete=models.CASCADE, related_name='records')

    # Agent/Employee who gets the commission (links to sales_agent from ProjectUnit)
    agent = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='commissions'
    )

    # Commission calculation
    unit_base_price = models.DecimalField(max_digits=12, decimal_places=2)
    commission_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    withholding_tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=3.00, help_text="Withholding tax percentage (default 3%)")
    calculated_commission = models.DecimalField(max_digits=12, decimal_places=2)
    withholding_tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_commission = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Collection tracking
    collected_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    outstanding_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Dates
    sale_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    last_collection_date = models.DateField(null=True, blank=True)

    # Metadata
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_commissions')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-sale_date', '-created_at']
        verbose_name = 'Commission Record'
        verbose_name_plural = 'Commission Records'
        unique_together = ['unit', 'agent']  # Add this to prevent duplicates
        permissions = [
            ('can_manage_commissions', 'Can manage commission records'),
            ('can_view_commissions', 'Can view commission records'),
            ('can_collect_commissions', 'Can collect commission payments'),
        ]

    def save(self, *args, **kwargs):
        # Calculate commission if not set
        if self.unit_base_price and self.commission_percentage and not self.calculated_commission:
            self.calculated_commission = (self.unit_base_price * self.commission_percentage) / Decimal('100')

        # Calculate withholding tax amount
        if self.calculated_commission and self.withholding_tax_percentage:
            # Ensure withholding_tax_percentage is a Decimal
            if not isinstance(self.withholding_tax_percentage, Decimal):
                self.withholding_tax_percentage = Decimal(str(self.withholding_tax_percentage))
            self.withholding_tax_amount = (self.calculated_commission * self.withholding_tax_percentage) / Decimal('100')
        else:
            self.withholding_tax_amount = Decimal('0')

        # Calculate net commission (after withholding tax)
        self.net_commission = self.calculated_commission - self.withholding_tax_amount

        # Calculate outstanding amount based on net commission
        self.outstanding_amount = self.net_commission - self.collected_amount

        # Update status based on collection of net commission
        if self.collected_amount >= self.net_commission:
            self.status = 'fully_collected'
            self.outstanding_amount = 0
        elif self.collected_amount > 0:
            self.status = 'partially_collected'
        else:
            self.status = 'pending'

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Commission for {self.unit.unit_number} - {self.agent.get_full_name()} - ETB {self.calculated_commission}"

    # In your models.py, update the collect_payment method:

    def collect_payment(self, amount, collection_date=None, notes='', collected_by=None):
        """Record a commission collection payment"""
        from django.utils import timezone

        if amount <= 0:
            return False

        # Ensure amount doesn't exceed outstanding amount
        if amount > self.outstanding_amount:
            amount = self.outstanding_amount

        # Update collected amount
        self.collected_amount += amount
        self.last_collection_date = collection_date or timezone.now().date()

        # Recalculate outstanding amount based on net commission (after tax)
        self.outstanding_amount = self.net_commission - self.collected_amount

        # Update status based on collection of net commission
        if self.collected_amount >= self.net_commission:
            self.status = 'fully_collected'
            self.outstanding_amount = 0
        elif self.collected_amount > 0:
            self.status = 'partially_collected'
        else:
            self.status = 'pending'

        if notes:
            if self.notes:
                self.notes += f"\n"
            self.notes += f"Collection on {self.last_collection_date}: ETB {amount}. {notes}"

        # Save the commission record
        self.save()

        # Create collection log
        CommissionCollectionLog.objects.create(
            commission=self,
            collected_amount=amount,
            collection_date=self.last_collection_date,
            collected_by=collected_by,
            notes=notes
        )

        return True

    @property
    def collection_percentage(self):
        """Get collection percentage"""
        if self.calculated_commission > 0:
            return (self.collected_amount / self.calculated_commission) * 100
        return 0


@receiver(post_save, sender=ProjectUnit)
def create_commission_record_on_unit_save(sender, instance, created, **kwargs):
    """
    Create or update commission record when ProjectUnit is saved as sold
    """
    if instance.status == 'sold' and instance.commission_type and instance.sales_agent:
        # Calculate commission if not already calculated
        if instance.calculated_commission == 0 and instance.commission_percentage > 0 and instance.base_price > 0:
            instance.calculated_commission = (instance.base_price * instance.commission_percentage) / Decimal('100')

        if instance.calculated_commission > 0:
            try:
                CommissionRecord.objects.update_or_create(
                    unit=instance,
                    defaults={
                        'commission_type': instance.commission_type,
                        'agent': instance.sales_agent,
                        'unit_base_price': instance.base_price,
                        'commission_percentage': instance.commission_percentage,
                        'calculated_commission': instance.calculated_commission,
                        'outstanding_amount': instance.calculated_commission,
                        'sale_date': instance.sale_date or timezone.now().date(),
                        'created_by': instance.created_by,
                    }
                )
                print(f"DEBUG: CommissionRecord {'created' if created else 'updated'} for unit {instance.unit_number}")
            except Exception as e:
                print(f"DEBUG: Error in commission record signal: {e}")

# Commission Collection Log Model
class CommissionCollectionLog(models.Model):
    """Log commission collection payments"""
    commission = models.ForeignKey(CommissionRecord, on_delete=models.CASCADE, related_name='collection_logs')
    collected_amount = models.DecimalField(max_digits=12, decimal_places=2)
    collection_date = models.DateField()
    collected_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-collection_date', '-created_at']

    def __str__(self):
        return f"Collection for {self.commission} - ETB {self.collected_amount} on {self.collection_date}"


# Unit Status Update Model
class UnitStatusUpdate(models.Model):
    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='status_updates')
    status_type = models.ForeignKey(UnitStatusType, on_delete=models.SET_NULL, null=True, related_name='updates')
    title = models.CharField(max_length=200)
    description = models.TextField()
    progress_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_completed = models.BooleanField(default=False, verbose_name="Is Completed")
    image = models.ImageField(upload_to='unit_status_updates/', blank=True, null=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.unit} - {self.title}"

    def get_progress_color(self):
        if self.progress_percentage < 30:
            return 'danger'
        elif self.progress_percentage < 70:
            return 'warning'
        else:
            return 'success'


# Unit Media Model
class UnitMedia(models.Model):
    MEDIA_TYPES = (
        ('photo', 'Photo'),
        ('video', 'Video'),
        ('floor_plan', 'Floor Plan'),
        ('document', 'Document'),
        ('other', 'Other'),
    )

    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='media')
    media_type = models.CharField(max_length=20, choices=MEDIA_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    # File fields (only one should be filled based on media_type)
    image = models.ImageField(upload_to='unit_media/photos/', blank=True, null=True)
    video_url = models.URLField(blank=True)
    file = models.FileField(upload_to='unit_media/documents/', blank=True, null=True)
    is_floor_plan = models.BooleanField(default=False, verbose_name="Is Floor Plan")

    # Display options
    is_featured = models.BooleanField(default=False)
    sequence = models.PositiveIntegerField(default=0)

    # Metadata
    uploaded_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sequence', '-uploaded_at']
        verbose_name_plural = 'Unit Media'
        permissions = [
            ('can_upload_unit_media', 'Can upload unit media'),
        ]

    def __str__(self):
        return f"{self.unit} - {self.title}"

    def clean(self):
        """Validate that appropriate field is filled based on media_type"""
        from django.core.exceptions import ValidationError

        if self.media_type == 'photo' and not self.image:
            raise ValidationError({'image': 'Image is required for photo media type.'})
        elif self.media_type == 'video' and not self.video_url:
            raise ValidationError({'video_url': 'Video URL is required for video media type.'})
        elif self.media_type == 'document' and not self.file:
            raise ValidationError({'file': 'File is required for document media type.'})
        elif self.media_type == 'floor_plan' and not self.image:
            raise ValidationError({'image': 'Image is required for floor plan media type.'})


# Unit Amenity Model
class UnitAmenity(models.Model):
    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='amenities')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    icon = models.CharField(max_length=30, default='fas fa-check')

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Unit Amenities'
        unique_together = ['unit', 'name']
        permissions = [
            ('can_manage_unit_amenities', 'Can manage unit amenities'),
        ]

    def __str__(self):
        return f"{self.unit} - {self.name}"


# Client Unit Access Model
class ClientUnitAccess(models.Model):
    ACCESS_TYPES = (
        ('owner', 'Owner'),
        ('tenant', 'Tenant'),
        ('agent', 'Agent'),
        ('viewer', 'Viewer'),
    )

    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='client_access')
    client = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='unit_access')
    access_type = models.CharField(max_length=20, choices=ACCESS_TYPES)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['unit', 'client', 'access_type']
        permissions = [
            ('can_manage_client_access', 'Can manage client unit access'),
        ]

    def __str__(self):
        return f"{self.client} - {self.unit} ({self.access_type})"

class UnitPayment(models.Model):
    """Track actual payments made for units"""
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer'),
        ('check', 'Check'),
        ('credit_card', 'Credit Card'),
        ('mobile_payment', 'Mobile Payment'),
        ('other', 'Other'),
    )

    PAYMENT_TYPES = (
        ('advance', 'Advance Payment'),
        ('stage', 'Stage Payment'),
        ('milestone', 'Milestone Payment'),
        ('final', 'Final Payment'),
        ('other', 'Other'),
    )

    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='payments')
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPES)

    # Link to payment request if applicable
    payment_request = models.ForeignKey(PaymentRequest, on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='actual_payments')

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    receipt_image = models.ImageField(upload_to='payment_receipts/', null=True, blank=True)

    # Metadata
    received_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True,
                                    related_name='received_payments')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-payment_date']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        # Update unit payment totals
        unit = self.unit
        unit.total_paid = unit.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        unit.balance_due = unit.base_price - unit.total_paid

        # Mark advance as paid if advance payment exists
        if self.payment_type == 'advance' and self.amount >= unit.advance_payment:
            unit.advance_paid = True
            unit.advance_payment_date = self.payment_date

        # Update payment request status if linked
        if self.payment_request:
            self.payment_request.mark_as_paid(self.payment_date)

        unit.save()

    def __str__(self):
        return f"Payment for {self.unit} - {self.amount} on {self.payment_date}"

# At the top of models.py, make sure you have:
from django.utils import timezone
from datetime import date, datetime  # These are fine for date/datetime objects
# In your models.py - Update the ProjectTask model

class ProjectTask(models.Model):
    
    HOURS_PER_DAY_CHOICES = (
        (8, '8 Hours (Standard)'),
        (12, '12 Hours (Extended)'),
        (24, '24 Hours (Round-the-clock)'),
    )

    WORKING_DAYS_CHOICES = (
        ('6_day', '6 Days/Week (Excluding Sunday)'),
        ('7_day', '7 Days/Week (Full Week)'),
    )

    hours_per_day = models.PositiveIntegerField(
        choices=HOURS_PER_DAY_CHOICES,
        default=8,
        help_text="Working hours per day"
    )
    
    working_days_schedule = models.CharField(
        max_length=10,
        choices=WORKING_DAYS_CHOICES,
        default='6_day',
        help_text="Weekly working schedule"
    )
        
    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    )

    STATUS_CHOICES = (
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('on_hold', 'On Hold'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='tasks')
    task_template = models.ForeignKey(TaskTemplate, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    # Timing
    start_date = models.DateField()
    expected_completion_date = models.DateField()
    actual_completion_date = models.DateField(null=True, blank=True)
    weight_percentage = models.DecimalField(
        max_digits=5, decimal_places=2,
        default=0,
        help_text="Task weight percentage in the project"
    )

    # NEW: Task weight calculation fields
    planned_man_hours = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Planned man-hours for this task"
    )
    completed_hours = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        help_text="Hours actually completed"
    )

    # Budget
    allocated_budget = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Status
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='not_started')
    is_completed = models.BooleanField(default=False)

    # Assignments
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='assigned_tasks')
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_tasks')

    # Link to payment trigger (optional)
    payment_trigger = models.ForeignKey(PaymentTriggerTask, on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='tasks')

    # Tracking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_date', 'priority']

    def __str__(self):
        return f"{self.project.code} - {self.name}"

    def save(self, *args, **kwargs):
        """Override save to calculate/store weight, hours, and keep status in sync with progress"""
        # Auto-calculate planned man-hours based on working days (excluding Sundays)
        self.planned_man_hours = self._calculate_planned_man_hours()
        
        # Calculate weight percentage
        self.weight_percentage = self._calculate_weight_percentage()

        # Dynamically align status with completion percentage
        completion_pct = Decimal('0')
        if self.planned_man_hours and self.planned_man_hours > 0:
            completion_pct = (self.completed_hours / self.planned_man_hours) * Decimal('100')

        # Only auto-manage for normal flow statuses
        if self.status not in ['on_hold', 'cancelled']:
            if completion_pct >= Decimal('100'):
                self.status = 'completed'
                self.is_completed = True
                # Ensure completed_hours is not less than planned when marked complete
                if self.completed_hours < self.planned_man_hours:
                    self.completed_hours = self.planned_man_hours
            elif completion_pct > 0:
                self.status = 'in_progress'
                self.is_completed = False
            else:
                self.status = 'not_started'
                self.is_completed = False

        super().save(*args, **kwargs)
        
        # After saving, update all task weights in this project to ensure consistency
        # Use update_fields to avoid triggering save() again
        self._update_all_task_weights()

    def _update_all_task_weights(self):
        """Update weight percentages for all tasks in this project"""
        # Get all tasks in this project (excluding the current one to avoid recursion)
        tasks = self.project.tasks.exclude(pk=self.pk)
        total_hours = self.project.get_total_planned_hours()
        
        if total_hours > 0:
            for task in tasks:
                task.weight_percentage = (task.planned_man_hours / total_hours) * 100
                # Use update_fields to avoid triggering save() method again
                super(ProjectTask, task).save(update_fields=['weight_percentage'])


    def _calculate_weight_percentage(self):
        """Calculate task weight percentage based on planned man-hours"""
        # Get total planned hours for the project
        total_project_hours = self.project.get_total_planned_hours()
        
        # If this is a new task (not yet saved), add its hours to the total
        if not self.pk and self.planned_man_hours:
            total_project_hours += self.planned_man_hours
        
        if total_project_hours > 0 and self.planned_man_hours:
            return (self.planned_man_hours / total_project_hours) * 100
        return 0

    def _calculate_planned_man_hours(self):
        """Calculate planned man-hours based on start and end dates with flexible hours and working days"""
        from datetime import timedelta
        from decimal import Decimal
        
        if not self.start_date or not self.expected_completion_date:
            return Decimal('0')
        
        # Convert string dates to date objects if needed
        if isinstance(self.start_date, str):
            try:
                start_date = datetime.strptime(self.start_date, '%Y-%m-%d').date()
            except ValueError:
                return Decimal('0')
        else:
            start_date = self.start_date
            
        if isinstance(self.expected_completion_date, str):
            try:
                end_date = datetime.strptime(self.expected_completion_date, '%Y-%m-%d').date()
            except ValueError:
                return Decimal('0')
        else:
            end_date = self.expected_completion_date
        
        # Ensure end date is after start date
        if end_date < start_date:
            return Decimal('0')
        
        total_hours = Decimal('0')
        current_date = start_date
        
        # Get hours per day (default to 8 if not set)
        hours_per_day = Decimal(str(getattr(self, 'hours_per_day', 8)))
        
        while current_date <= end_date:
            should_count_day = True
            
            # Check if Sunday should be excluded (6-day week schedule)
            if self.working_days_schedule == '6_day' and current_date.weekday() == 6:  # 6 = Sunday
                should_count_day = False
            
            if should_count_day:
                total_hours += hours_per_day
                
            current_date += timedelta(days=1)
        
        return total_hours

    @property
    def total_expenses(self):
        """Calculate total expenses for this task"""
        return self.expenses.aggregate(total=models.Sum('amount'))['total'] or Decimal('0')

    @property
    def remaining_budget(self):
        """Calculate remaining budget"""
        return self.allocated_budget - self.total_expenses

    @property
    def budget_utilization_percentage(self):
        """Calculate budget utilization percentage"""
        if self.allocated_budget > 0:
            return (self.total_expenses / self.allocated_budget) * Decimal('100')
        return Decimal('0')

    @property
    def is_over_budget(self):
        """Check if task is over budget"""
        return self.total_expenses > self.allocated_budget

    @property
    def budget_status(self):
        """Get budget status (good, warning, danger)"""
        if self.is_over_budget:
            return 'danger'
        elif self.budget_utilization_percentage >= Decimal('90'):
            return 'warning'
        else:
            return 'success'

    @property
    def get_budget_status_color(self):
        """Get color for budget status"""
        status_colors = {
            'danger': 'danger',
            'warning': 'warning',
            'success': 'success'
        }
        return status_colors.get(self.budget_status, 'secondary')

    @property
    def get_budget_status_icon(self):
        """Get icon for budget status"""
        status_icons = {
            'danger': 'exclamation-triangle',
            'warning': 'exclamation-circle',
            'success': 'check-circle'
        }
        return status_icons.get(self.budget_status, 'info-circle')

    def get_priority_class(self):
        return {
            'low': 'info',
            'medium': 'warning',
            'high': 'danger',
            'critical': 'danger'
        }.get(self.priority, 'secondary')

    def get_status_class(self):
        return {
            'not_started': 'secondary',
            'in_progress': 'primary',
            'on_hold': 'warning',
            'completed': 'success',
            'cancelled': 'dark'
        }.get(self.status, 'secondary')

    # NEW: Calculate hourly conversion (man-hours × 8)
    @property
    def hourly_conversion(self):
        return self.planned_man_hours * 8

    # NEW: Calculate task weight percentage
    @property
    def task_weight_percentage(self):
        """Get stored task weight percentage"""
        return self.weight_percentage

    # NEW: Calculate task completion percentage
    @property
    def task_completion_percentage(self):
        if self.planned_man_hours > 0:
            return (self.completed_hours / self.planned_man_hours) * 100
        return 0

    # NEW: Calculate contribution to project progress
    @property
    def project_progress_contribution(self):
        return (self.weight_percentage / 100) * (self.task_completion_percentage / 100) * 100

    def mark_as_completed(self, completion_date=None):
        """Mark task as completed and trigger any associated payments"""
        from django.utils import timezone

        print(f"\n{'=' * 50}")
        print(f"DEBUG: mark_as_completed START for task '{self.name}' (ID: {self.id})")

        # Don't process if already completed
        if self.is_completed:
            print(f"DEBUG: Task already completed, skipping")
            print(f"{'=' * 50}\n")
            return

        self.status = 'completed'
        self.is_completed = True
        self.actual_completion_date = completion_date or timezone.now().date()

        # Set completed hours equal to planned hours when completed
        if self.completed_hours < self.planned_man_hours:
            self.completed_hours = self.planned_man_hours

        # First save the task
        self.save(update_fields=[
            'status',
            'is_completed',
            'actual_completion_date',
            'completed_hours',
            'updated_at'
        ])

        print(f"DEBUG: Task saved with completion date: {self.actual_completion_date}")
        print(f"DEBUG: Payment triggers linked to this task: {self.payment_triggers.count()}")

        payment_requests_created = 0

        # METHOD 1: Check direct payment trigger field
        if self.payment_trigger:
            print(f"DEBUG: Checking direct payment_trigger: {self.payment_trigger.name}")
            triggered = self.payment_trigger.check_and_trigger_payments(self)
            if triggered:
                payment_requests_created += 1

        # METHOD 2: Check through linked_task field in PaymentTriggerTask
        triggers_linked_to_this_task = PaymentTriggerTask.objects.filter(linked_task=self)
        print(f"DEBUG: Found {triggers_linked_to_this_task.count()} triggers with linked_task pointing to this task")

        for trigger in triggers_linked_to_this_task:
            print(f"DEBUG: Checking trigger via linked_task: {trigger.name}")
            triggered = trigger.check_and_trigger_payments(self)
            if triggered:
                payment_requests_created += 1

        # METHOD 3: Check all payment triggers in the project (legacy)
        if payment_requests_created == 0:
            print(f"DEBUG: No direct triggers found, checking all project triggers")
            payment_triggers = self.project.payment_triggers.filter(is_active=True)
            print(f"DEBUG: Found {payment_triggers.count()} active payment triggers in project")

            for trigger in payment_triggers:
                print(f"DEBUG: Checking trigger: {trigger.name}")
                triggered = trigger.check_and_trigger_payments(self)
                if triggered:
                    payment_requests_created += 1

        print(f"DEBUG: Total payment requests created: {payment_requests_created}")
        print(f"DEBUG: mark_as_completed END")
        print(f"{'=' * 50}\n")


# Signals to handle task completion and payment triggering
@receiver(post_save, sender=ProjectTask)
def handle_task_completion(sender, instance, **kwargs):
    """
    Handle payment triggering when task is marked as completed
    """
    if instance.is_completed and instance.actual_completion_date:
        # Update project progress using weighted calculation
        project = instance.project
        project.update_progress_from_tasks()  # This will use the weighted calculation

        # Trigger payment requests if this task triggers payments
        # instance.mark_as_completed(instance.actual_completion_date)


# Add this to your models.py, after ProjectTask model
class TaskExpense(models.Model):
    EXPENSE_CATEGORIES = (
        ('labor', 'Labor'),
        ('materials', 'Materials'),
        ('equipment', 'Equipment'),
        ('transport', 'Transport'),
        ('permits', 'Permits & Licenses'),
        ('subcontractor', 'Subcontractor'),
        ('other', 'Other'),
    )

    task = models.ForeignKey(ProjectTask, on_delete=models.CASCADE, related_name='expenses')
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=EXPENSE_CATEGORIES, default='other')
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    date = models.DateField(default=timezone.now)
    receipt_image = models.ImageField(upload_to='expense_receipts/', null=True, blank=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = 'Task Expense'
        verbose_name_plural = 'Task Expenses'

    def __str__(self):
        return f"{self.name} - ${self.amount} - {self.date}"



# Bulk import helper model
class UnitImportTemplate(models.Model):
    """Template for bulk importing units with the new structure"""
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='import_templates')
    name = models.CharField(max_length=100)

    # Template configuration
    unit_type_column = models.CharField(max_length=50, default='Type')
    floor_column = models.CharField(max_length=50, default='Floor')
    unit_number_column = models.CharField(max_length=50, default='Unit Number')
    block_column = models.CharField(max_length=50, default='Block', blank=True)
    area_column = models.CharField(max_length=50, default='Area (sqft)')

    # Price columns
    price_20_column = models.CharField(max_length=50, default='Price 20%', blank=True)
    price_30_column = models.CharField(max_length=50, default='Price 30%', blank=True)
    price_50_column = models.CharField(max_length=50, default='Price 50%', blank=True)
    price_75_column = models.CharField(max_length=50, default='Price 75%', blank=True)
    price_100_column = models.CharField(max_length=50, default='Price 100%', blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.project.code} - {self.name}"



# In models.py - Update PaymentPlan model
class PaymentPlan2(models.Model):
    """Payment plan model for different percentages (20%, 30%, 50%, 75%, 100%)"""
    PERCENTAGE_CHOICES = (
        ('10', '10% - Advance Payment'),
        ('15', '15% - Advance Payment'),
        ('20', '20% - Advance Payment'),
        ('25', '25% - Advance Payment'),
        ('30', '30% - Advance Payment'),
        ('35', '35% - Advance Payment'),
        ('40', '40% - Advance Payment'),
        ('45', '45% - Advance Payment'),
        ('50', '50% - Advance Payment'),
        ('50.81', '50.81% - Advance Payment'),
        ('55', '55% - Advance Payment'),
        ('60', '60% - Advance Payment'),
        ('65', '65% - Advance Payment'),
        ('70', '70% - Advance Payment'),
        ('75', '75% - Advance Payment'),
        ('80', '80% - Advance Payment'),
        ('85', '85% - Advance Payment'),
        ('90', '90% - Advance Payment'),
        ('95', '95% - Advance Payment'),
        ('100', '100% - Full Payment'),
    )

    name = models.CharField(max_length=100)
    percentage = models.CharField(max_length=10, choices=PERCENTAGE_CHOICES)
    description = models.TextField(blank=True)

    # Schedule configuration
    default_total_stages = models.PositiveIntegerField(default=5,
                                                       help_text="Default total payment stages including advance")
    default_advance_stages = models.PositiveIntegerField(default=1,
                                                         help_text="Default number of advance payment stages")
    default_interval_days = models.PositiveIntegerField(default=30,
                                                        help_text="Default days between payment stages")

    # Floor completion linking
    link_to_floors = models.BooleanField(default=True,
                                         help_text="Link remaining payments to floor completion")
    floors_per_stage = models.PositiveIntegerField(default=1,
                                                   help_text="Number of floors per payment stage")

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['percentage']

    def __str__(self):
        return f"{self.name} ({self.get_percentage_display()})"

    @property
    def percentage_decimal(self):
        """Get percentage as decimal (e.g., 0.20 for 20%)"""
        return Decimal(self.percentage) / Decimal('100')

    def get_total_schedule_count(self, project=None):
        """Get total number of payment stages for this plan"""
        if project and self.link_to_floors and project.number_of_floors:
            # Calculate based on number of floors
            advance_stages = self.default_advance_stages
            remaining_floors = project.number_of_floors
            floors_per_stage = self.floors_per_stage if self.floors_per_stage > 0 else 1

            remaining_stages = (remaining_floors + floors_per_stage - 1) // floors_per_stage
            return advance_stages + remaining_stages
        else:
            # Use default configuration
            return self.default_total_stages

    def get_remaining_stages_count(self, project=None):
        """Get number of remaining payment stages (excluding advance)"""
        total_stages = self.get_total_schedule_count(project)
        return total_stages - self.default_advance_stages

    def calculate_payment_schedule(self, unit_price, project=None):
        """Calculate payment schedule amounts"""
        advance_amount = unit_price * self.percentage_decimal
        remaining_amount = unit_price - advance_amount

        remaining_stages = self.get_remaining_stages_count(project)
        if remaining_stages > 0:
            stage_amount = remaining_amount / Decimal(str(remaining_stages))
        else:
            stage_amount = Decimal('0')

        return {
            'advance_amount': advance_amount,
            'remaining_amount': remaining_amount,
            'stage_amount': stage_amount,
            'total_stages': self.get_total_schedule_count(project),
            'advance_percentage': self.percentage_decimal * 100,
        }

# In models.py - Update ManualPaymentRequest model
class ManualPaymentRequest(models.Model):
    """Manual payment request created by staff for clients"""
    PAYMENT_STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('pending', 'Pending'),
        ('sent', 'Sent to Client'),
        ('partially_paid', 'Partially Paid'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    )

    PAYMENT_TYPES = (
        ('advance', 'Advance Payment'),
        ('stage', 'Stage Payment'),
        ('milestone', 'Milestone Payment'),
        ('final', 'Final Payment'),
        ('extra', 'Extra Payment'),
        ('penalty', 'Penalty'),
        ('other', 'Other'),
    )

    # Basic information
    reference_number = models.CharField(max_length=50, unique=True, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPES, default='stage')
    payment_schedule = models.OneToOneField(
        'PaymentSchedule',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='linked_schedule'
    )
    # Link to payment plan
    payment_plan = models.ForeignKey('PaymentPlan', on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='payment_requests',
                                     help_text="Payment plan selected by client")
    is_advance_payment = models.BooleanField(default=False,
                                             help_text="Check if this is the advance payment")
    payment_stage_number = models.PositiveIntegerField(default=1,
                                                       help_text="Stage number in the payment schedule (1 for advance)")

    # Client and unit association
    client = models.ForeignKey('CustomUser', on_delete=models.CASCADE, related_name='manual_payment_requests',
                               limit_choices_to={'is_client': True})
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='manual_payment_requests')
    unit = models.ForeignKey('ProjectUnit', on_delete=models.CASCADE, related_name='manual_payment_requests')

    # Payment details
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0,
                                     help_text="Percentage of unit price")
    original_due_date = models.DateField()
    extended_due_date = models.DateField(null=True, blank=True)

    # Link to payment trigger (if triggered by task completion)
    payment_trigger = models.ForeignKey('PaymentTriggerTask', on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='manual_payment_requests',
                                        help_text="Link to payment trigger task if this is milestone-based")

    # Payment tracking
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='draft')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    outstanding_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Collection information
    collected_date = models.DateField(null=True, blank=True)
    collected_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    collection_difference = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    collection_notes = models.TextField(blank=True)
    receipt_image = models.ImageField(upload_to='manual_payment_receipts/', null=True, blank=True)

    # Email tracking
    email_sent = models.BooleanField(default=False)
    email_sent_date = models.DateTimeField(null=True, blank=True)
    email_error = models.TextField(blank=True, null=True)

    # Created/Updated
    created_by = models.ForeignKey('CustomUser', on_delete=models.SET_NULL, null=True,
                                   related_name='created_manual_payments')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['payment_stage_number', '-original_due_date', '-created_at']
        permissions = [
            ('can_manage_manual_payments', 'Can manage manual payment requests'),
            ('can_view_manual_payments', 'Can view manual payment requests'),
            ('can_send_payment_requests', 'Can send payment requests to clients'),
            ('can_mark_payments_collected', 'Can mark payments as collected'),
        ]

    def save(self, *args, **kwargs):
        import uuid
        from decimal import Decimal
        
        if not self.reference_number:
            self.reference_number = f"MPR-{uuid.uuid4().hex[:8].upper()}"

        # Calculate percentage if amount and unit price are available
        if self.unit and self.unit.base_price > 0 and self.amount > 0:
            self.percentage = (self.amount / self.unit.base_price) * 100

        # Calculate outstanding amount
        self.outstanding_amount = self.amount - self.amount_paid

        # Set is_advance_payment based on payment_stage_number
        if self.payment_stage_number == 1:
            self.is_advance_payment = True
        else:
            self.is_advance_payment = False

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_number} - {self.client.get_full_name()} - ${self.amount}"

    def get_due_date(self):
        """Get effective due date (extended if available)"""
        return self.extended_due_date or self.original_due_date

    def is_overdue(self):
        """Check if payment is overdue"""
        from django.utils import timezone
        return self.get_due_date() < timezone.now().date() and self.status in ['pending', 'sent']

    # Fixed send_to_client method - removed all Telegram references
    def send_to_client(self):
        """Send payment request to client via email only"""
        from django.core.mail import send_mail
        from django.template.loader import render_to_string
        from django.conf import settings
        from django.utils import timezone
        from datetime import datetime

        try:
            # Simple context for email template
            context = {
                'payment_request': self,
                'client': self.client,
                'unit': self.unit,
                'project': self.project,
                'due_date': self.get_due_date(),
                'amount': self.amount,
                'outstanding': self.outstanding_amount,
                'is_advance': self.is_advance_payment,
                'stage_number': self.payment_stage_number,
                'current_year': datetime.now().year,
            }

            # Render the email template
            subject = f"Payment Request: {self.reference_number} - {self.project.name}"
            html_message = render_to_string('estate/email/manual_payment_request.html', context)

            # Send email
            email_sent = send_mail(
                subject=subject,
                message='',  # Empty plain text, using HTML only
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[self.client.email],
                html_message=html_message,
                fail_silently=False,  # Set to False to catch errors
            )

            # Update status
            if email_sent:
                self.status = 'sent'
                self.email_sent = True
                self.email_sent_date = timezone.now()
                self.sent_at = timezone.now()
                self.email_error = None
                self.save()
                print(f"Payment request {self.reference_number}: Email sent successfully to {self.client.email}")
                return True
            else:
                self.email_error = "Email sending failed - no error details"
                self.save()
                print(f"Payment request {self.reference_number}: Email sending failed")
                return False

        except Exception as e:
            # Log the error and update the record
            error_message = str(e)
            print(f"Error sending payment request {self.reference_number}: {error_message}")
            
            # Update the record with error info
            self.email_error = error_message
            self.save()
            return False

    def mark_as_collected(self, collected_amount=None, collected_date=None, notes='', receipt=None, payment_method='bank_transfer'):
        """Mark payment as collected"""
        from django.utils import timezone
        from decimal import Decimal
        from django.db.models import Sum

        collected_amount = collected_amount or self.outstanding_amount
        collected_date = collected_date or timezone.now().date()

        # Update amounts
        self.amount_paid += collected_amount
        self.collected_amount = collected_amount
        self.collected_date = collected_date
        self.collection_difference = collected_amount - self.outstanding_amount
        self.collection_notes = notes

        if receipt:
            self.receipt_image = receipt

        # Update status
        if self.amount_paid >= self.amount:
            self.status = 'paid'
        else:
            self.status = 'partially_paid'

        self.save()

        # Create actual payment record
        UnitPayment = self.unit.payments.model  # Get the UnitPayment model class
        UnitPayment.objects.create(
            unit=self.unit,
            payment_type='advance' if self.is_advance_payment else 'stage',
            amount=collected_amount,
            payment_date=collected_date,
            payment_method=payment_method,
            reference_number=f"MPR-{self.reference_number}",
            notes=f"Payment for manual request: {self.title} - {notes}",
            receipt_image=receipt
        )

        # Update unit payment totals
        unit = self.unit
        unit.total_paid = unit.payments.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        unit.balance_due = unit.base_price - unit.total_paid

        # Mark advance as paid if this is advance payment
        if self.is_advance_payment and self.amount_paid >= self.amount:
            unit.advance_paid = True
            unit.advance_payment_date = collected_date

        unit.save()

        return True

    def get_payment_schedule_info(self):
        """Get information about this payment in the schedule"""
        if self.payment_plan:
            total_schedule = self.payment_plan.get_total_schedule_count()
            return {
                'current_stage': self.payment_stage_number,
                'total_stages': total_schedule,
                'is_advance': self.is_advance_payment,
                'plan_name': self.payment_plan.name,
                'advance_percentage': self.payment_plan.percentage,
            }
        return None


class PaymentSchedule(models.Model):
    """Payment schedule for client-unit purchases"""
    PAYMENT_STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('upcoming', 'Upcoming'),
        ('due', 'Due'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    )

    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='payment_schedules')
    client = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='payment_schedules')

    # Schedule details
    schedule_number = models.PositiveIntegerField(help_text="Sequence number in the schedule")
    description = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='pending')

    # Link to payment request if created
    payment_request = models.ForeignKey(
        'ManualPaymentRequest',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payment_schedules'
    )

    # Percentage of total (for display)
    percentage_of_total = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Tracking
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['schedule_number', 'due_date']
        unique_together = ['unit', 'client', 'schedule_number']

    def __str__(self):
        return f"Payment {self.schedule_number} - {self.client} - ${self.amount}"

    @property
    def can_be_edited(self):
        """Check if schedule can be edited"""
        # Can edit if status is pending, upcoming, or due
        # Cannot edit if status is paid or cancelled
        return self.status in ['pending', 'upcoming', 'due']

    @property
    def days_remaining(self):
        """Calculate days remaining until due date"""
        from django.utils import timezone
        today = timezone.now().date()
        delta = (self.due_date - today).days
        return delta

    def is_overdue(self):
        from django.utils import timezone
        return self.due_date < timezone.now().date() and self.status in ['pending', 'upcoming', 'due']

    def can_create_payment_request(self):
        """Check if a payment request can be created for this schedule"""
        return self.status in ['pending', 'upcoming', 'due'] and not self.payment_request

    def create_payment_request(self, created_by=None):
        """Create a manual payment request for this schedule"""
        if not self.can_create_payment_request():
            return None

        from .models import ManualPaymentRequest

        payment_request = ManualPaymentRequest.objects.create(
            title=f"Schedule Payment {self.schedule_number} - {self.description}",
            description=f"Payment schedule #{self.schedule_number} for {self.unit.unit_number}",
            payment_type='stage',
            client=self.client,
            project=self.unit.project,
            unit=self.unit,
            amount=self.amount,
            original_due_date=self.due_date,
            created_by=created_by,
            status='draft',
            payment_stage_number=self.schedule_number
        )

        self.payment_request = payment_request
        self.status = 'due'
        self.save()

        return payment_request


class PaymentScheduleGenerator:
    """Generate payment schedules based on payment plan"""

    def __init__(self, unit, client, payment_plan):
        self.unit = unit
        self.client = client
        self.payment_plan = payment_plan
        self.unit_price = unit.base_price

    def generate_schedule(self, start_date=None, interval_days=30, num_installments=8):
        """Generate payment schedule based on payment plan"""
        from django.utils import timezone
        from datetime import timedelta
        from decimal import Decimal

        if start_date is None:
            start_date = timezone.now().date()

        # Clear existing schedules for this unit-client combination
        PaymentSchedule.objects.filter(unit=self.unit, client=self.client).delete()

        # Get advance percentage
        try:
            advance_percentage = Decimal(self.payment_plan.percentage) / Decimal('100')
        except:
            advance_percentage = Decimal('0.2')  # Default 20%

        # Calculate amounts
        advance_amount = self.unit_price * advance_percentage
        remaining_amount = self.unit_price - advance_amount

        # Calculate per-installment amount
        installment_amount = remaining_amount / num_installments

        schedules = []

        # Create advance payment schedule (if advance > 0)
        if advance_amount > 0:
            schedule = PaymentSchedule.objects.create(
                unit=self.unit,
                client=self.client,
                schedule_number=1,
                description=f"Advance Payment ({self.payment_plan.get_percentage_display()})",
                amount=advance_amount,
                due_date=start_date,
                percentage_of_total=advance_percentage * 100,
                created_by=self.client
            )
            schedules.append(schedule)

        # Create installment schedules
        for i in range(1, num_installments + 1):
            due_date = start_date + timedelta(days=interval_days * i)

            schedule = PaymentSchedule.objects.create(
                unit=self.unit,
                client=self.client,
                schedule_number=i + (1 if advance_amount > 0 else 0),
                description=f"Installment #{i}",
                amount=installment_amount,
                due_date=due_date,
                percentage_of_total=(installment_amount / self.unit_price) * 100,
                created_by=self.client
            )
            schedules.append(schedule)

        return schedules

    def get_schedule_summary(self):
        """Get summary of generated schedule"""
        schedules = PaymentSchedule.objects.filter(unit=self.unit, client=self.client)

        if not schedules.exists():
            return None

        total_amount = sum(schedule.amount for schedule in schedules)
        paid_amount = sum(schedule.amount for schedule in schedules if schedule.status == 'paid')
        pending_amount = sum(schedule.amount for schedule in schedules if schedule.status != 'paid')

        return {
            'total_schedules': schedules.count(),
            'paid_schedules': schedules.filter(status='paid').count(),
            'pending_schedules': schedules.filter(status__in=['pending', 'upcoming', 'due']).count(),
            'total_amount': total_amount,
            'paid_amount': paid_amount,
            'pending_amount': pending_amount,
            'advance_payment': schedules.filter(schedule_number=1).first(),
        }


# In models.py - Add PaymentActivityLog model
class PaymentActivityLog(models.Model):
    """Log activities related to payment requests"""
    ACTION_CHOICES = (
        ('created', 'Created'),
        ('sent', 'Sent'),
        ('resent', 'Resent'),
        ('collected', 'Collected'),
        ('updated', 'Updated'),
        ('cancelled', 'Cancelled'),
        ('reminder_sent', 'Reminder Sent'),
    )

    payment_request = models.ForeignKey(ManualPaymentRequest, on_delete=models.CASCADE, related_name='activity_logs')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.payment_request.reference_number} - {self.action} by {self.user}"


# Add to your models.py after the existing models

class ClientInterestRequest(models.Model):
    """Model to store client interest requests for units"""

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('contacted', 'Contacted'),
        ('viewing_scheduled', 'Viewing Scheduled'),
        ('follow_up', 'Follow Up Required'),
        ('converted', 'Converted to Sale'),
        ('rejected', 'Rejected'),
        ('spam', 'Spam'),
    )

    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )

    # Basic Information
    reference_number = models.CharField(max_length=50, unique=True, editable=False)
    unit = models.ForeignKey(ProjectUnit, on_delete=models.CASCADE, related_name='interest_requests')
    client = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='interest_requests')

    # Interest Details
    message = models.TextField(help_text="Client's message expressing interest")
    contact_preference = models.CharField(max_length=20, choices=[
        ('email', 'Email'),
        ('phone', 'Phone Call'),
        ('whatsapp', 'WhatsApp'),
        ('in_person', 'In-person Meeting'),
    ], default='email')

    preferred_time = models.CharField(max_length=100, blank=True,
                                      help_text="Preferred contact/viewing time")
    additional_notes = models.TextField(blank=True)

    # Status Tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    is_urgent = models.BooleanField(default=False, help_text="Mark as urgent for immediate attention")

    # Sales Information
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='assigned_interests', limit_choices_to={'is_sales': True})
    follow_up_date = models.DateField(null=True, blank=True)
    converted_to_sale = models.ForeignKey('ProjectUnit', on_delete=models.SET_NULL,
                                          null=True, blank=True, related_name='converted_from_interest')

    # Communication History
    response_notes = models.TextField(blank=True, help_text="Sales team response notes")
    next_action = models.TextField(blank=True, help_text="Next action required")

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Client Interest Request'
        verbose_name_plural = 'Client Interest Requests'
        permissions = [
            ('can_view_interest_requests', 'Can view client interest requests'),
            ('can_manage_interest_requests', 'Can manage client interest requests'),
            ('can_assign_interest_requests', 'Can assign interest requests to sales agents'),
        ]

    def save(self, *args, **kwargs):
        if not self.reference_number:
            import uuid
            self.reference_number = f"INT-{uuid.uuid4().hex[:8].upper()}"

        # Auto-calculate priority based on unit value
        if self.unit.base_price > Decimal('10000000'):  # 10 million ETB
            self.priority = 'high'
        elif self.unit.base_price > Decimal('5000000'):  # 5 million ETB
            self.priority = 'medium'
        else:
            self.priority = 'low'

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_number} - {self.client.get_full_name()} - {self.unit.unit_number}"

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('interest_request_detail', kwargs={'pk': self.pk})

    def mark_as_contacted(self, notes=''):
        """Mark request as contacted"""
        self.status = 'contacted'
        if notes:
            self.response_notes = notes
        self.save()

    def schedule_viewing(self, date, time, notes=''):
        """Schedule a viewing"""
        self.status = 'viewing_scheduled'
        self.next_action = f"Viewing scheduled for {date} at {time}"
        if notes:
            self.response_notes += f"\nViewing scheduled: {date} {time} - {notes}"
        self.save()

    def convert_to_sale(self, sale_unit=None, notes=''):
        """Convert interest to a sale"""
        self.status = 'converted'
        self.converted_to_sale = sale_unit or self.unit
        self.resolved_at = timezone.now()
        if notes:
            self.response_notes += f"\nConverted to sale: {notes}"
        self.save()

    def send_email_notification(self):
        """Send email notification to sales team"""

        try:
            # Get current domain for links
            from django.contrib.sites.models import Site
            current_site = Site.objects.get_current()
            domain = current_site.domain

            # Prepare email context
            context = {
                'interest_request': self,
                'unit': self.unit,
                'client': self.client,
                'project': self.unit.project,
                'domain': domain,
            }

            # Email subject
            subject = f"New Interest Request: {self.reference_number} - {self.unit.project.name}"

            # Render HTML email
            html_message = render_to_string('estate/email/new_interest_request.html', context)
            plain_message = f"""
New Interest Request Received

Reference: {self.reference_number}
Client: {self.client.get_full_name()} ({self.client.email})
Unit: {self.unit.unit_number} - {self.unit.project.name}
Price: ETB {self.unit.base_price:,.2f}
Message: {self.message[:200]}...

Login to the system to view details and respond.
"""

            # Get recipient emails
            recipient_emails = []

            # Add assigned sales agent
            if self.assigned_to and self.assigned_to.email:
                recipient_emails.append(self.assigned_to.email)

            # Add project manager
            if self.unit.project.created_by and self.unit.project.created_by.email:
                if self.unit.project.created_by.email not in recipient_emails:
                    recipient_emails.append(self.unit.project.created_by.email)

            # Add sales manager emails
            if self.unit.sales_manager_email:
                recipient_emails.append(self.unit.sales_manager_email)
            if self.unit.manager_email:
                recipient_emails.append(self.unit.manager_email)

            # Fallback to admin if no recipients
            if not recipient_emails:
                recipient_emails = [admin[0] for admin in settings.ADMINS]

            # Send email
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=recipient_emails,
                html_message=html_message,
                fail_silently=True,
            )

            return True

        except Exception as e:
            print(f"Error sending email: {e}")
            return False


# estate/models.py - Add this to your models
class SubContractorPayment(models.Model):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    )

    SERVICE_TYPE_CHOICES = (
        ('construction', 'Construction'),
        ('electrical', 'Electrical'),
        ('plumbing', 'Plumbing'),
        ('carpentry', 'Carpentry'),
        ('masonry', 'Masonry'),
        ('painting', 'Painting'),
        ('landscaping', 'Landscaping'),
        ('roofing', 'Roofing'),
        ('flooring', 'Flooring'),
        ('tiling', 'Tiling'),
        ('steel_work', 'Steel Work'),
        ('concrete', 'Concrete'),
        ('glass_work', 'Glass Work'),
        ('aluminum_work', 'Aluminum Work'),
        ('sanitary', 'Sanitary'),
        ('ac_work', 'AC Installation'),
        ('elevator', 'Elevator Installation'),
        ('fire_fighting', 'Fire Fighting System'),
        ('security', 'Security System'),
        ('other', 'Other'),
    )

    # Basic Information
    sub_contractor_name = models.CharField(max_length=200)
    service_type = models.CharField(max_length=50, choices=SERVICE_TYPE_CHOICES)
    phone = models.CharField(max_length=20, blank=True, null=True)

    # Project Details
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='subcontractor_payments')
    project_unit = models.ForeignKey(
        ProjectUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='subcontractor_payments'
    )

    # Work Description
    work_description = models.TextField(blank=True, null=True)

    # Financial Information
    contract_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    actual_paid_amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Timeline
    start_date = models.DateField()
    end_date = models.DateField()

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    # Payment Information
    payment_date = models.DateField(null=True, blank=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    payment_reference = models.CharField(max_length=100, blank=True, null=True)

    # Additional Information
    notes = models.TextField(blank=True, null=True)
    attachment = models.FileField(upload_to='subcontractor_payments/', blank=True, null=True)

    # Metadata
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True,
                                   related_name='created_subcontractor_payments')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Sub-Contractor Payment'
        verbose_name_plural = 'Sub-Contractor Payments'
        permissions = [
            ('can_manage_subcontractor_payments', 'Can manage sub-contractor payments'),
            ('can_view_subcontractor_payments', 'Can view sub-contractor payments'),
            ('can_approve_subcontractor_payments', 'Can approve sub-contractor payments'),
            ('can_export_subcontractor_payments', 'Can export sub-contractor payments'),
        ]

    def __str__(self):
        return f"{self.sub_contractor_name} - {self.project.name} - ${self.contract_amount}"

    @property
    def balance_due(self):
        return self.contract_amount - self.actual_paid_amount

    @property
    def progress_percentage(self):
        if self.contract_amount > 0:
            return (self.actual_paid_amount / self.contract_amount) * 100
        return 0

    @property
    def is_overdue(self):
        if self.status == 'active' and self.end_date < timezone.now().date():
            return True
        return False

    @property
    def duration_days(self):
        if self.start_date and self.end_date:
            delta = self.end_date - self.start_date
            return delta.days + 1
        return 0

    @property
    def remaining_days(self):
        if self.status == 'active' and self.end_date:
            today = timezone.now().date()
            if today < self.end_date:
                delta = self.end_date - today
                return delta.days
            else:
                return 0
        return 0

    def get_status_color(self):
        colors = {
            'active': 'warning',
            'completed': 'success',
            'cancelled': 'danger'
        }
        return colors.get(self.status, 'secondary')

    def get_progress_color(self):
        if self.progress_percentage < 30:
            return 'danger'
        elif self.progress_percentage < 70:
            return 'warning'
        else:
            return 'success'

    def save(self, *args, **kwargs):
        # Update project spent budget when payment is made
        if self.pk:
            try:
                old_instance = SubContractorPayment.objects.get(pk=self.pk)
                if old_instance.actual_paid_amount != self.actual_paid_amount:
                    # Calculate the difference
                    difference = self.actual_paid_amount - old_instance.actual_paid_amount
                    self.project.spent_budget += difference
                    self.project.save()
            except SubContractorPayment.DoesNotExist:
                pass
        else:
            # For new instances
            if self.actual_paid_amount > 0:
                self.project.spent_budget += self.actual_paid_amount
                self.project.save()

        super().save(*args, **kwargs)


# Add after existing models in models.py

class SalesTeam(models.Model):
    """Sales Team Model"""

    # Allow user-defined team names instead of fixed choices
    name = models.CharField(max_length=100, unique=True)
    code = models.CharField(max_length=20, unique=True, editable=False)
    description = models.TextField(blank=True)

    # Team leader - must be a sales employee
    team_leader = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leading_teams',
        limit_choices_to={'is_sales': True, 'is_active_employee': True}
    )

    # Team members
    members = models.ManyToManyField(
        CustomUser,
        related_name='sales_teams',
        blank=True,
        limit_choices_to={'is_sales': True, 'is_active_employee': True}
    )

    # Team performance metrics
    target_sales_units = models.PositiveIntegerField(default=0, help_text="Target number of units to sell")
    achieved_sales_units = models.PositiveIntegerField(default=0, help_text="Number of units actually sold")
    success_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Status
    is_active = models.BooleanField(default=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Sales Team'
        verbose_name_plural = 'Sales Teams'
        permissions = [
            ('can_manage_sales_teams', 'Can manage sales teams'),
            ('can_assign_sales_teams', 'Can assign sales teams to projects'),
            ('can_view_team_performance', 'Can view team performance'),
            ('can_assign_team_members', 'Can assign members to sales teams'),
        ]

    def save(self, *args, **kwargs):
        if not self.code:
            last_team = SalesTeam.objects.order_by('-id').first()
            if last_team:
                last_num = int(last_team.code.split('_')[1]) if last_team.code else 0
                self.code = f"TEAM_{str(last_num + 1).zfill(3)}"
            else:
                self.code = "TEAM_001"

        # Calculate success rate
        if self.target_sales_units > 0:
            self.success_rate = (self.achieved_sales_units / self.target_sales_units) * 100

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def total_members(self):
        """Get total number of team members including leader"""
        total = self.members.count()
        if self.team_leader:
            total += 1
        return total

    @property
    def active_projects_count(self):
        """Count active projects assigned to this team"""
        return self.team_projects.filter(is_active=True).count()

    @property
    def total_units_sold(self):
        """Total units sold by team members"""
        from django.db.models import Count
        return ProjectUnit.objects.filter(
            sales_agent__in=self.get_all_members(),
            status='sold'
        ).count()

    @property
    def total_sales_value(self):
        """Total sales value by team members using m² calculations"""
        from django.db.models import Sum, F
        result = ProjectUnit.objects.filter(
            sales_agent__in=self.get_all_members(),
            status='sold'
        ).aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))
        return result['total'] or 0

    def get_all_members(self):
        """Get all team members including leader"""
        members = list(self.members.all())
        if self.team_leader and self.team_leader not in members:
            members.append(self.team_leader)
        return members

    def get_performance_status(self):
        """Get performance status"""
        if self.success_rate >= 100:
            return 'excellent'
        elif self.success_rate >= 80:
            return 'good'
        elif self.success_rate >= 60:
            return 'average'
        else:
            return 'poor'

    def get_performance_color(self):
        """Get color based on performance"""
        colors = {
            'excellent': 'success',
            'good': 'info',
            'average': 'warning',
            'poor': 'danger'
        }
        return colors.get(self.get_performance_status(), 'secondary')


class TeamProjectAssignment(models.Model):
    """Assign projects to sales teams"""
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('on_hold', 'On Hold'),
        ('cancelled', 'Cancelled'),
    )

    sales_team = models.ForeignKey(
        SalesTeam,
        on_delete=models.CASCADE,
        related_name='team_projects'
    )

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='team_assignments'
    )

    assigned_date = models.DateField()
    expected_completion_date = models.DateField(null=True, blank=True)
    actual_completion_date = models.DateField(null=True, blank=True)

    # Assignment details
    assigned_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_projects_to_teams'
    )

    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    priority = models.CharField(max_length=20, choices=ProjectTask.PRIORITY_CHOICES, default='medium')

    # Performance tracking
    target_units = models.PositiveIntegerField(default=0)
    units_sold = models.PositiveIntegerField(default=0)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-assigned_date']
        unique_together = ['sales_team', 'project']
        verbose_name = 'Team Project Assignment'
        verbose_name_plural = 'Team Project Assignments'
        permissions = [
            ('can_assign_team_projects', 'Can assign projects to sales teams'),
            ('can_view_team_assignments', 'Can view team project assignments'),
        ]

    def __str__(self):
        return f"{self.sales_team} - {self.project}"

    @property
    def progress_percentage(self):
        """Calculate progress percentage"""
        if self.target_units > 0:
            return (self.units_sold / self.target_units) * 100
        return 0

    @property
    def days_remaining(self):
        """Calculate days remaining"""
        if self.expected_completion_date:
            from django.utils import timezone
            today = timezone.now().date()
            delta = (self.expected_completion_date - today).days
            return max(0, delta)
        return None

    @property
    def is_overdue(self):
        """Check if assignment is overdue"""
        if self.expected_completion_date and self.status == 'active':
            from django.utils import timezone
            today = timezone.now().date()
            return today > self.expected_completion_date
        return False

    def get_progress_color(self):
        """Get progress color"""
        if self.progress_percentage >= 100:
            return 'success'
        elif self.progress_percentage >= 80:
            return 'info'
        elif self.progress_percentage >= 60:
            return 'warning'
        else:
            return 'danger'


class TeamPerformanceLog(models.Model):
    """Log team performance metrics"""
    ACTION_CHOICES = (
        ('unit_sold', 'Unit Sold'),
        ('target_updated', 'Target Updated'),
        ('member_added', 'Member Added'),
        ('member_removed', 'Member Removed'),
        ('project_assigned', 'Project Assigned'),
        ('project_completed', 'Project Completed'),
        ('performance_review', 'Performance Review'),
    )

    sales_team = models.ForeignKey(SalesTeam, on_delete=models.CASCADE, related_name='performance_logs')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)

    # Related objects
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True)
    unit = models.ForeignKey(ProjectUnit, on_delete=models.SET_NULL, null=True, blank=True)
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)

    # Details
    description = models.TextField()
    old_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    new_value = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    # Metadata
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True,
                                   related_name='created_performance_logs')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Team Performance Log'
        verbose_name_plural = 'Team Performance Logs'

    def __str__(self):
        return f"{self.sales_team} - {self.get_action_display()} - {self.created_at.date()}"


# Add after existing models in models.py

# In models.py - Update the SalesLead model's assigned_to field

class SalesLead(models.Model):
    """Sales Lead Model"""
    SOURCE_CHOICES = (
        ('website', 'Website Inquiry'),
        ('walk_in', 'Walk-in'),
        ('referral', 'Referral'),
        ('social_media', 'Social Media'),
        ('event', 'Event/Exhibition'),
        ('cold_call', 'Cold Call'),
        ('email_campaign', 'Email Campaign'),
        ('previous_client', 'Previous Client'),
        ('other', 'Other'),
    )

    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent'),
    )

    STATUS_CHOICES = (
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('qualified', 'Qualified'),
        ('proposal_sent', 'Proposal Sent'),
        ('negotiation', 'Negotiation'),
        ('won', 'Reserved'),  # Backend value remains 'won' but displays as 'Reserved'
        ('lost', 'Lost'),
        ('on_hold', 'On Hold'),
        ('unqualified', 'Unqualified'),
    )

    # Lead Information
    lead_number = models.CharField(max_length=50, unique=True, editable=False)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    alternate_phone = models.CharField(max_length=20, blank=True, null=True)

    # Company Information
    company_name = models.CharField(max_length=200, blank=True, null=True)
    job_title = models.CharField(max_length=100, blank=True, null=True)

    # Lead Details
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='website')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='new')
    priority = models.CharField(max_length=50, choices=PRIORITY_CHOICES, default='medium')

    # Requirements
    interested_in = models.ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leads',
        help_text="Project the lead is interested in"
    )

    interested_unit_type = models.ForeignKey(
        UnitType,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leads',
        help_text="Type of unit the lead is interested in"
    )

    budget_range_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    budget_range_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    requirements = models.TextField(blank=True, help_text="Specific requirements or notes")

    # ===== FIXED: Assignment fields =====
    # Remove the limit_choices_to restriction that's causing the issue
    assigned_to = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_leads',
        # REMOVE THIS LINE: limit_choices_to={'is_sales': True, 'is_active_employee': True},
        help_text="Sales agent assigned to follow up"
    )

    assigned_team = models.ForeignKey(
        SalesTeam,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='leads',
        help_text="Sales team responsible for the lead"
    )
    # ===== END OF FIX =====

    # Dates
    created_date = models.DateTimeField(auto_now_add=True)
    assigned_date = models.DateTimeField(null=True, blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    lead_due_date = models.DateField(null=True, blank=True, help_text="Due date for lead follow-up")
    converted_date = models.DateTimeField(null=True, blank=True)

    # Conversion Tracking
    converted_to_client = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='converted_leads',
        limit_choices_to={'is_client': True}
    )

    converted_unit = models.ForeignKey(
        ProjectUnit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='converted_leads'
    )

    conversion_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Metadata
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, related_name='created_leads')
    last_updated = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_date']
        verbose_name = 'Sales Lead'
        verbose_name_plural = 'Sales Leads'
        permissions = [
            ('can_manage_sales_leads', 'Can manage sales leads'),
            ('can_assign_sales_leads', 'Can assign sales leads'),
            ('can_view_all_leads', 'Can view all leads'),
            ('can_convert_lead', 'Can convert lead to client'),
            ('can_export_leads', 'Can export leads data'),
            ('can_view_sales_performance', 'Can view sales performance reports'),
        ]

    def save(self, *args, **kwargs):
        if not self.lead_number:
            import uuid
            self.lead_number = f"LEAD-{uuid.uuid4().hex[:8].upper()}"

        # Update conversion value if converted unit exists
        if self.converted_unit:
            self.conversion_value = self.converted_unit.base_price

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.lead_number} - {self.first_name} {self.last_name}"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age_in_days(self):
        """Calculate lead age in days"""
        from django.utils import timezone
        from datetime import datetime

        try:
            created_date = self.created_date
            # If it's a datetime, we can use it directly
            if isinstance(created_date, datetime):
                delta = timezone.now() - created_date
            else:
                # If it's a date, convert to datetime at midnight
                delta = timezone.now() - timezone.make_aware(
                    datetime.combine(created_date, datetime.min.time())
                )
            return delta.days
        except Exception as e:
            print(f"Error calculating age in days: {e}")
            return 0

    @property
    def is_overdue_for_followup(self):
        """Check if lead is overdue for follow-up"""
        if self.follow_up_date:
            from django.utils import timezone
            from datetime import date, datetime

            try:
                today = timezone.now().date()

                # Ensure follow_up_date is a date object
                follow_date = self.follow_up_date
                if isinstance(follow_date, datetime):
                    follow_date = follow_date.date()

                return today > follow_date and self.status not in ['won', 'lost', 'unqualified']
            except Exception as e:
                print(f"Error checking if overdue: {e}")
                return False
        return False

    @property
    def days_since_last_followup(self):
        """Days since last follow-up - returns integer or None"""
        last_followup = self.followups.order_by('-followup_date').first()
        if last_followup:
            from django.utils import timezone
            from datetime import datetime, date

            try:
                # Get the followup date
                followup_date = last_followup.followup_date

                # If it's a datetime, convert to date
                if isinstance(followup_date, datetime):
                    followup_date = followup_date.date()

                # Get today's date
                today = timezone.now().date()

                # Calculate difference
                delta = today - followup_date
                return delta.days
            except Exception as e:
                # Log the error for debugging
                print(f"Error calculating days since last followup: {e}")
                return None
        return None

    @property
    def next_action_required(self):
        """Get next action required based on status"""
        status_actions = {
            'new': 'Initial Contact',
            'contacted': 'Schedule Meeting',
            'qualified': 'Send Proposal',
            'proposal_sent': 'Follow Up on Proposal',
            'negotiation': 'Close Negotiation',
            'won': 'Complete Paperwork',
            'lost': 'Analyze Reason',
            'on_hold': 'Re-engage',
            'unqualified': 'Archive',
        }
        return status_actions.get(self.status, 'Follow Up')

    def convert_to_client(self, user, unit=None):
        """Convert lead to client"""
        # Create or get existing client
        client, created = CustomUser.objects.get_or_create(
            email=self.email,
            defaults={
                'first_name': self.first_name,
                'last_name': self.last_name,
                'contact': self.phone,
                'is_client': True,
                'client_status': 'active',
                'client_category': 'individual',
            }
        )

        # Update lead
        self.converted_to_client = client
        self.converted_unit = unit
        self.status = 'won'
        self.converted_date = timezone.now()

        if unit:
            self.conversion_value = unit.base_price

        self.save()

        # Create client interest request if unit is specified
        if unit:
            ClientInterestRequest.objects.create(
                unit=unit,
                client=client,
                message=f"Converted from lead {self.lead_number}",
                contact_preference='email',
                status='converted',
                converted_to_sale=unit
            )

        return client, created


class LeadFollowUp(models.Model):
    """Lead Follow-up Model"""
    OUTCOME_CHOICES = (
        ('contacted', 'Contacted'),
        ('meeting_scheduled', 'Meeting Scheduled'),
        ('proposal_sent', 'Proposal Sent'),
        ('negotiation_started', 'Negotiation Started'),
        ('positive_response', 'Positive Response'),
        ('negative_response', 'Negative Response'),
        ('no_response', 'No Response'),
        ('requested_info', 'Requested More Info'),
        ('rescheduled', 'Rescheduled'),
        ('other', 'Other'),
    )

    NEXT_ACTION_CHOICES = (
        ('call', 'Make a Call'),
        ('meeting', 'Schedule Meeting'),
        ('proposal', 'Send Proposal'),
        ('site_visit', 'Arrange Site Visit'),
        ('documentation', 'Request Documents'),
        ('negotiation', 'Continue Negotiation'),
        ('close', 'Close Deal'),
        ('follow_up', 'Follow Up'),
    )

    lead = models.ForeignKey(SalesLead, on_delete=models.CASCADE, related_name='followups')

    # Follow-up Details
    followup_date = models.DateTimeField(default=timezone.now)
    method = models.CharField(max_length=50, choices=[
        ('phone', 'Phone Call'),
        ('email', 'Email'),
        ('in_person', 'In-person Meeting'),
        ('whatsapp', 'WhatsApp'),
        ('video_call', 'Video Call'),
        ('sms', 'SMS'),
    ], default='phone')

    outcome = models.CharField(max_length=50, choices=OUTCOME_CHOICES, default='contacted', null=True, blank=True)

    # Notes
    notes = models.TextField()
    next_followup_date = models.DateField(null=True, blank=True)
    next_action = models.CharField(
        max_length=50,
        choices=NEXT_ACTION_CHOICES,
        default='follow_up',
        blank=True,
        null=True
    )

    # Performed by
    performed_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        related_name='lead_followups'
    )

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-followup_date']
        verbose_name = 'Lead Follow-up'
        verbose_name_plural = 'Lead Follow-ups'

    def __str__(self):
        return f"Follow-up for {self.lead.lead_number} on {self.followup_date.date()}"

    def save(self, *args, **kwargs):
        # Update lead's follow-up date
        if self.next_followup_date:
            self.lead.follow_up_date = self.next_followup_date
            self.lead.save(update_fields=['follow_up_date'])

        # Update lead status based on outcome
        if self.outcome == 'positive_response':
            self.lead.status = 'qualified'
        elif self.outcome == 'negative_response':
            self.lead.status = 'lost'
        elif self.outcome == 'proposal_sent':
            self.lead.status = 'proposal_sent'
        elif self.outcome == 'negotiation_started':
            self.lead.status = 'negotiation'

        if self.lead.status in ['qualified', 'proposal_sent', 'negotiation']:
            self.lead.save(update_fields=['status'])

        super().save(*args, **kwargs)

        # Create notification for today's follow-ups
        if self.next_followup_date:
            from django.utils import timezone
            today = timezone.now().date()

            if self.next_followup_date == today:
                # Create notification for the user who created the follow-up
                Notification.objects.create(
                    user=self.performed_by,
                    title=f"Today: Follow-up with {self.lead.full_name}",
                    message=f"You have a follow-up scheduled today with {self.lead.full_name}. Next action: {self.get_next_action_display()}",
                    lead=self.lead
                )


class LeadSource(models.Model):
    """Lead Source Tracking Model"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    cost_per_lead = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    conversion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Lead Source'
        verbose_name_plural = 'Lead Sources'

    def __str__(self):
        return self.name

    @property
    def total_leads(self):
        return SalesLead.objects.filter(source=self.name).count()

    @property
    def converted_leads(self):
        return SalesLead.objects.filter(source=self.name, status='won').count()

    @property
    def conversion_rate_calculated(self):
        if self.total_leads > 0:
            return (self.converted_leads / self.total_leads) * 100
        return 0


class LeadActivityLog(models.Model):
    """Log lead activities"""
    ACTION_CHOICES = (
        ('created', 'Created'),
        ('assigned', 'Assigned'),
        ('status_changed', 'Status Changed'),
        ('followup_added', 'Follow-up Added'),
        ('converted', 'Converted to Client'),
        ('reassigned', 'Reassigned'),
        ('priority_changed', 'Priority Changed'),
        ('note_added', 'Note Added'),
        ('file_uploaded', 'File Uploaded'),
    )

    lead = models.ForeignKey(SalesLead, on_delete=models.CASCADE, related_name='activity_logs')
    action = models.CharField(max_length=50, choices=ACTION_CHOICES)
    description = models.TextField()

    # Related objects
    user = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    old_value = models.CharField(max_length=200, blank=True)
    new_value = models.CharField(max_length=200, blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Lead Activity Log'
        verbose_name_plural = 'Lead Activity Logs'

    def __str__(self):
        return f"{self.lead.lead_number} - {self.get_action_display()}"


class LeadDocument(models.Model):
    """Documents attached to leads"""
    DOCUMENT_TYPES = (
        ('id_proof', 'ID Proof'),
        ('income_proof', 'Income Proof'),
        ('proposal', 'Proposal'),
        ('contract', 'Contract'),
        ('correspondence', 'Correspondence'),
        ('other', 'Other'),
    )

    lead = models.ForeignKey(SalesLead, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPES, default='other')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='lead_documents/')

    # Metadata
    uploaded_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']
        verbose_name = 'Lead Document'
        verbose_name_plural = 'Lead Documents'

    def __str__(self):
        return f"{self.lead.lead_number} - {self.title}"


# In your models.py, add this simplified Notification model
class Notification(models.Model):
    """Simple notification model for follow-ups and other alerts"""
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    lead = models.ForeignKey(SalesLead, on_delete=models.SET_NULL, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.user.get_full_name()}"


# Add these signals to your models.py (at the end of the file)

@receiver(post_save, sender=TaskExpense)
def update_project_spent_from_task_expense(sender, instance, **kwargs):
    """Update project spent_budget when task expenses are added/updated"""
    task = instance.task
    project = task.project
    
    # Recalculate total spent from all sources
    task_expenses = TaskExpense.objects.filter(task__project=project).aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    subcontractor_payments = SubContractorPayment.objects.filter(
        project=project
    ).aggregate(
        total=Sum('actual_paid_amount')
    )['total'] or 0
    
    project.spent_budget = task_expenses + subcontractor_payments
    project.save(update_fields=['spent_budget', 'updated_at'])


@receiver(post_save, sender=SubContractorPayment)
def update_project_spent_from_subcontractor(sender, instance, **kwargs):
    """Update project spent_budget when subcontractor payments are added/updated"""
    project = instance.project
    
    # Recalculate total spent from all sources
    task_expenses = TaskExpense.objects.filter(task__project=project).aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    subcontractor_payments = SubContractorPayment.objects.filter(
        project=project
    ).aggregate(
        total=Sum('actual_paid_amount')
    )['total'] or 0
    
    project.spent_budget = task_expenses + subcontractor_payments
    project.save(update_fields=['spent_budget', 'updated_at'])