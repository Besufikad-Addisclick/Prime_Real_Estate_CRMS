# estate/forms.py - UPDATED with Bootstrap styling
from datetime import timedelta
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.contrib.auth import get_user_model
from django.core.validators import FileExtensionValidator
from django.db.models import Q
from django.utils import timezone

from .models import CustomUser, Project, ProjectTask, TaskList, TaskTemplate, ProjectDocument, Country, City, Area, \
    ProjectPhoto, UnitMedia, UnitAmenity, ClientUnitAccess, UnitStatusUpdate, ProjectUnit, Position, PaymentTriggerTask, \
    UnitImportTemplate, PaymentPlan, UnitType, UnitPayment, PaymentRequest, ManualPaymentRequest, \
    PaymentScheduleGenerator, PaymentPlan2, PaymentSchedule, ClientInterestRequest, SubContractorPayment, \
    TeamProjectAssignment, SalesTeam, SalesLead, LeadFollowUp, LeadDocument, TaskExpense, CommissionType, \
    CommissionRecord
from django.utils import timezone

User = get_user_model()


# In forms.py - Update the CustomUserCreationForm
class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = (
            # Basic Information
            'username', 'email', 'first_name', 'last_name', 'grand_father_name',
            'gender', 'profile_picture',

            # Client Fields
            'is_client', 'company_name', 'company_registration_number', 'company_tax_number',
            'company_website', 'contact', 'secondary_phone', 'whatsapp_number',
            'address_line1', 'address_line2', 'city', 'state', 'postal_code', 'country',
            'date_of_birth', 'nationality', 'occupation', 'employer',
            'id_type', 'id_number', 'id_expiry_date', 'id_document',
            'client_contract', 'other_documents', 'client_category',
            'client_status', 'client_notes', 'preferred_contact_method',
            'referred_by', 'referral_code',

            # Staff Fields
            'position', 'salary', 'working_hours_per_day', 'working_days_per_week',
            'start_date', 'contract_type', 'contract_notes', 'is_sales', 'location',
            'emergency_contact', 'emergency_details', 'cv', 'is_active_employee'
        )
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'id_expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'client_notes': forms.Textarea(attrs={'rows': 3}),
            'emergency_details': forms.Textarea(attrs={'rows': 3}),
            'contract_notes': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            # Common field attributes
            if field_name not in ['is_client', 'is_sales', 'is_active_employee']:
                field.widget.attrs['class'] = 'form-control'

            # Special handling for specific field types
            if field_name in ['gender', 'id_type', 'client_category', 'client_status',
                              'preferred_contact_method', 'position', 'contract_type']:
                field.widget.attrs['class'] = 'form-select'

            elif field_name in ['is_client', 'is_sales', 'is_active_employee']:
                field.widget.attrs['class'] = 'form-check-input'

            elif field_name in ['client_notes', 'emergency_details', 'contract_notes']:
                field.widget.attrs.update({
                    'class': 'form-control',
                    'rows': 3
                })

            elif field_name in ['date_of_birth', 'id_expiry_date', 'start_date']:
                field.widget.attrs['type'] = 'date'

            elif field_name == 'referred_by':
                # Only show clients as referrers
                field.queryset = CustomUser.objects.filter(is_client=True, is_active=True)
                field.widget.attrs['class'] = 'form-select'

            # Add placeholders
            if field_name == 'company_name':
                field.widget.attrs['placeholder'] = 'Enter company name'
            elif field_name == 'contact':
                field.widget.attrs['placeholder'] = 'Primary phone number'
            elif field_name == 'secondary_phone':
                field.widget.attrs['placeholder'] = 'Secondary phone number'
            elif field_name == 'whatsapp_number':
                field.widget.attrs['placeholder'] = 'WhatsApp number'
            elif field_name == 'address_line1':
                field.widget.attrs['placeholder'] = 'Street address'
            elif field_name == 'address_line2':
                field.widget.attrs['placeholder'] = 'Apartment, suite, etc.'
            elif field_name == 'occupation':
                field.widget.attrs['placeholder'] = 'e.g., Engineer, Doctor, Business Owner'
            elif field_name == 'employer':
                field.widget.attrs['placeholder'] = 'Current employer or business'
            elif field_name == 'id_number':
                field.widget.attrs['placeholder'] = 'ID/Passport number'

        # Custom help text
        self.fields['is_client'].help_text = 'Check if this user is a client'
        self.fields['referral_code'].help_text = 'Auto-generated if left blank'
        self.fields['email'].required = True
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True

        # Add JavaScript toggle for client/staff fields
        self.fields['is_client'].widget.attrs['onchange'] = 'toggleUserFields()'

    def clean(self):
        cleaned_data = super().clean()
        is_client = cleaned_data.get('is_client')

        # If user is client, require email and name
        if is_client:
            if not cleaned_data.get('email'):
                self.add_error('email', 'Email is required for clients')
            if not cleaned_data.get('first_name'):
                self.add_error('first_name', 'First name is required for clients')
            if not cleaned_data.get('last_name'):
                self.add_error('last_name', 'Last name is required for clients')

        return cleaned_data


# Update CustomUserChangeForm similarly
class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields = '__all__'  # Or specify the same fields as above

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Similar styling as CustomUserCreationForm
        for field_name, field in self.fields.items():
            if field_name not in ['is_client', 'is_sales', 'is_active_employee', 'is_active', 'is_staff',
                                  'is_superuser']:
                field.widget.attrs['class'] = 'form-control'

            if field_name in ['gender', 'id_type', 'client_category', 'client_status',
                              'preferred_contact_method', 'position', 'contract_type']:
                field.widget.attrs['class'] = 'form-select'

            elif field_name in ['is_client', 'is_sales', 'is_active_employee', 'is_active', 'is_staff', 'is_superuser']:
                field.widget.attrs['class'] = 'form-check-input'

        # Add JavaScript toggle
        self.fields['is_client'].widget.attrs['onchange'] = 'toggleUserFields()'

# Project Forms
class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            'name', 'project_type', 'status', 'description',
            'country', 'city', 'area', 'sub_city', 'address',
            'latitude', 'longitude', 'total_blocks', 'number_of_floors',
            'number_of_units', 'price_per_sqft', 'total_budget',
            'sales_start_date', 'sales_end_date', 'developer_name',
            'developer_contact', 'main_image', 'video_url',
            'start_date', 'expected_completion_date', 'actual_completion_date',
            'amenities', 'construction_phase', 'total_phases',
            'is_active'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'address': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'sales_start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'sales_end_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'expected_completion_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'actual_completion_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'amenities': forms.Textarea(
                attrs={'rows': 2, 'class': 'form-control', 'placeholder': 'e.g., Swimming Pool, Gym, Parking'}),
            'is_active': forms.CheckboxInput(
                attrs={'class': 'form-check-input', 'style': 'width: 3em; height: 1.5em;'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make ALL fields optional
        for field_name, field in self.fields.items():
            field.required = False  # Remove required from all fields

            # Add CSS classes to all fields
            if field_name not in ['description', 'address', 'amenities']:
                field.widget.attrs['class'] = 'form-control'

            if field_name in ['latitude', 'longitude', 'price_per_sqft', 'total_budget']:
                field.widget.attrs['step'] = '0.000001'  # More precise for coordinates

            # Add placeholder for better UX
            if hasattr(field, 'widget'):
                if field_name == 'name':
                    field.widget.attrs['placeholder'] = 'Enter project name'
                elif field_name == 'developer_name':
                    field.widget.attrs['placeholder'] = 'Enter developer name'
                elif field_name == 'developer_contact':
                    field.widget.attrs['placeholder'] = 'Enter developer contact'
                elif field_name == 'address':
                    field.widget.attrs['placeholder'] = 'Enter project address'
                elif field_name == 'sub_city':
                    field.widget.attrs['placeholder'] = 'Enter sub-city'
                elif field_name == 'construction_phase':
                    field.widget.attrs['placeholder'] = 'e.g., Phase 1'
                elif field_name == 'latitude':
                    field.widget.attrs['placeholder'] = 'e.g., 12.345678'
                elif field_name == 'longitude':
                    field.widget.attrs['placeholder'] = 'e.g., 98.765432'



# Filter Forms
class ProjectFilterForm(forms.Form):
    status = forms.ChoiceField(
        choices=[('', 'All Status')] + list(Project.STATUS_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    project_type = forms.ChoiceField(
        choices=[('', 'All Types')] + list(Project.PROJECT_TYPE_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name or code...'
        })
    )
    start_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'mm/dd/yyyy'
        })
    )
    start_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'mm/dd/yyyy'
        })
    )



class ProjectDocumentForm(forms.ModelForm):
    class Meta:
        model = ProjectDocument
        fields = ['document_type', 'title', 'description', 'file']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
            if field_name == 'description':
                field.widget.attrs['rows'] = 3
            elif field_name == 'document_type':
                field.widget.attrs['class'] = 'form-select'


class ProjectPhotoForm(forms.ModelForm):
    class Meta:
        model = ProjectPhoto
        fields = ['title', 'description', 'image', 'taken_at']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs['class'] = 'form-control'
            if field_name == 'description':
                field.widget.attrs['rows'] = 3
            elif field_name == 'taken_at':
                field.widget.attrs['type'] = 'date'


# In forms.py - Updated ProjectUnitForm
class ProjectUnitForm(forms.ModelForm):
    commission_type = forms.ModelChoiceField(
        queryset=CommissionType.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label="Commission Type"
    )

    commission_percentage = forms.DecimalField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01',
            'placeholder': 'Commission percentage'
        }),
        label="Commission %"
    )

    def clean_commission_percentage(self):
        """
        Make commission_percentage truly optional by coercing empty/None
        to Decimal('0.00') so it never violates the NOT NULL DB constraint.
        """
        value = self.cleaned_data.get('commission_percentage')
        if value in (None, ''):
            return Decimal('0.00')
        return value

    class Meta:
        model = ProjectUnit
        fields = [
            'unit_number', 'unit_type_ref', 'floor_number', 'block_number',
            'payment_plan', 'unit_area_sqft', 'price_per_spft', 'status',
            'bedrooms', 'bathrooms', 'living_rooms', 'kitchens', 'stores',
            'client',
            'manager_email', 'sales_manager_email',
            'sale_date', 'is_featured', 'sales_agent',  # Keep sales_agent
            'commission_type', 'commission_percentage'
        ]
        widgets = {
            'unit_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., A-101'
            }),
            'unit_type_ref': forms.Select(attrs={'class': 'form-select'}),
            'floor_number': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'block_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Block A'
            }),
            'payment_plan': forms.Select(attrs={'class': 'form-select'}),
            'unit_area_sqft': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Area in square feet'
            }),
            'price_per_spft': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Price per square foot'
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'bedrooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'bathrooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'living_rooms': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'kitchens': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'stores': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'manager_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'manager@example.com'
            }),
            'sales_manager_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'sales.manager@example.com'
            }),
            'sale_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sales_agent': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)

        # Set empty labels
        self.fields['unit_type_ref'].empty_label = "Select Unit Type"
        self.fields['payment_plan'].empty_label = "Select Payment Plan"
        self.fields['client'].empty_label = "Select a client"
        self.fields['commission_type'].empty_label = "Select Commission Type"
        self.fields['sales_agent'].empty_label = "Select Sales Agent"

        # Filter unit types
        self.fields['unit_type_ref'].queryset = UnitType.objects.filter(
            is_active=True
        ).order_by('name')

        # Filter payment plans
        self.fields['payment_plan'].queryset = PaymentPlan.objects.filter(
            is_active=True
        ).order_by('percentage')

        # Filter clients
        self.fields['client'].queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).order_by('first_name', 'last_name')

        # Filter commission types
        self.fields['commission_type'].queryset = CommissionType.objects.filter(
            is_active=True
        ).order_by('commission_type', 'percentage')

        # Set initial sales_agent queryset (will be updated dynamically via JS)
        self.fields['sales_agent'].queryset = CustomUser.objects.filter(
            is_sales=True,  # Default to internal sales
            is_active=True,
            is_active_employee=True
        ).order_by('first_name', 'last_name')

        # If editing and commission_type is set, update sales_agent queryset
        if self.instance and self.instance.pk and self.instance.commission_type:
            self.update_sales_agent_queryset(self.instance.commission_type)

        # Add help text and labels
        self.fields['client'].label = "Client"
        self.fields['client'].help_text = "Select client who purchased this unit"
        self.fields['price_per_spft'].help_text = 'Price per square foot. Base price = Area × Price per sqft'
        self.fields['unit_area_sqft'].help_text = 'Unit area in square feet. Required for price calculation.'
        self.fields['status'].help_text = 'Current status of the unit'
        self.fields['is_featured'].label = 'Mark as Featured Unit'
        self.fields['commission_type'].help_text = 'Select commission type (required for sold units)'
        self.fields['sales_agent'].help_text = 'Select sales agent based on commission type'
        self.fields[
            'commission_percentage'].help_text = 'Commission percentage (will use default from commission type if not specified)'

        # Make fields required
        self.fields['unit_number'].required = True
        self.fields['floor_number'].required = True
        self.fields['unit_area_sqft'].required = True
        self.fields['price_per_spft'].required = True

        # Email fields help text
        self.fields['manager_email'].help_text = 'Email for general manager notifications (optional)'
        self.fields['sales_manager_email'].help_text = 'Email for sales manager notifications (optional)'

    def update_sales_agent_queryset(self, commission_type):
        """Update sales_agent queryset based on commission type"""
        if commission_type.commission_type == 'internal_sales':
            self.fields['sales_agent'].queryset = CustomUser.objects.filter(
                is_sales=True,
                is_active=True,
                is_active_employee=True
            ).order_by('first_name', 'last_name')
        else:  # sales_agent
            self.fields['sales_agent'].queryset = CustomUser.objects.filter(
                is_salesagent=True,
                is_active=True
            ).order_by('first_name', 'last_name')

    def clean(self):
        cleaned_data = super().clean()
        status = cleaned_data.get('status')
        client = cleaned_data.get('client')
        commission_type = cleaned_data.get('commission_type')
        sales_agent = cleaned_data.get('sales_agent')
        commission_percentage = cleaned_data.get('commission_percentage')

        # Validate client for sold/reserved units
        if status in ['sold', 'reserved'] and not client:
            self.add_error('client', 'Client selection is required for sold/reserved units')

        # Validate commission for sold units
        if status == 'sold':
            if not commission_type:
                self.add_error('commission_type', 'Commission type is required for sold units')
            if not sales_agent:
                self.add_error('sales_agent', 'Sales agent is required for sold units')

            # Validate sales agent based on commission type
            if commission_type and sales_agent:
                if commission_type.commission_type == 'internal_sales' and not sales_agent.is_sales:
                    self.add_error('sales_agent', 'Selected agent must be an internal sales staff')
                elif commission_type.commission_type == 'sales_agent' and not sales_agent.is_salesagent:
                    self.add_error('sales_agent', 'Selected agent must be an external sales agent')

            # Set default commission percentage if not specified
            if commission_type and not commission_percentage:
                cleaned_data['commission_percentage'] = commission_type.percentage

        # Validate manager emails
        manager_email = cleaned_data.get('manager_email')
        if manager_email and not forms.EmailField().clean(manager_email):
            self.add_error('manager_email', 'Please enter a valid email address')

        sales_manager_email = cleaned_data.get('sales_manager_email')
        if sales_manager_email and not forms.EmailField().clean(sales_manager_email):
            self.add_error('sales_manager_email', 'Please enter a valid email address')

        return cleaned_data

    def save(self, commit=True):
        """Override save to ensure commission data is saved properly"""
        instance = super().save(commit=False)

        # Calculate base price if not already calculated
        if instance.unit_area_sqft and instance.price_per_spft:
            instance.base_price = instance.unit_area_sqft * instance.price_per_spft

        # Calculate commission if sold
        if instance.status == 'sold' and instance.commission_type and instance.sales_agent:
            if instance.commission_percentage == 0 and instance.commission_type:
                instance.commission_percentage = instance.commission_type.percentage

            # Calculate commission from base price
            if instance.base_price > 0 and instance.commission_percentage > 0:
                instance.calculated_commission = (instance.base_price * instance.commission_percentage) / 100

        if commit:
            instance.save()
            self.save_m2m()

            # IMPORTANT: After saving, trigger commission record creation
            # This ensures all fields are saved before creating commission record
            if instance.status == 'sold' and instance.commission_type and instance.sales_agent and instance.calculated_commission > 0:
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
                    print(f"DEBUG: CommissionRecord created for unit {instance.unit_number}")
                except Exception as e:
                    print(f"DEBUG: Error creating CommissionRecord: {e}")

        return instance


class UnitMediaForm(forms.ModelForm):
    class Meta:
        model = UnitMedia
        fields = ['media_type', 'title', 'description', 'image', 'video_url', 'file', 'is_floor_plan', 'is_featured',
                  'sequence']
        widgets = {
            'media_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'video_url': forms.URLInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'is_floor_plan': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sequence': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }


class UnitMediaSimpleForm(forms.ModelForm):
    """Simple form for uploading media one by one"""

    class Meta:
        model = UnitMedia
        fields = ['media_type', 'title', 'description', 'image', 'video_url', 'file', 'is_floor_plan', 'is_featured',
                  'sequence']
        widgets = {
            'media_type': forms.Select(attrs={'class': 'form-select', 'onchange': 'toggleFields()'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'video_url': forms.URLInput(attrs={'class': 'form-control'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'is_floor_plan': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'sequence': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        media_type = cleaned_data.get('media_type')

        # Validate based on media type
        if media_type == 'photo':
            if not cleaned_data.get('image'):
                self.add_error('image', 'Image is required for photo media type.')
        elif media_type == 'video':
            if not cleaned_data.get('video_url'):
                self.add_error('video_url', 'Video URL is required for video media type.')
        elif media_type == 'document' or media_type == 'other':
            if not cleaned_data.get('file'):
                self.add_error('file', 'File is required for document media type.')
        elif media_type == 'floor_plan':
            if not cleaned_data.get('image'):
                self.add_error('image', 'Image is required for floor plan media type.')

        return cleaned_data

# In forms.py - UnitPaymentForm should look like this
# In forms.py - Update UnitPaymentForm
class UnitPaymentForm(forms.ModelForm):
    class Meta:
        model = UnitPayment
        fields = ['payment_type', 'amount', 'payment_date', 'payment_method',
                  'reference_number', 'notes', 'receipt_image']
        widgets = {
            'payment_type': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'id': 'id_amount'
            }),
            'payment_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'id': 'id_payment_date'
            }),
            'payment_method': forms.Select(attrs={'class': 'form-select'}),
            'reference_number': forms.TextInput(attrs={'class': 'form-control', 'id': 'id_reference_number'}),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Payment details or reference',
                'id': 'id_notes'
            }),
            'receipt_image': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.unit = kwargs.pop('unit', None)
        self.payment_request = kwargs.pop('payment_request', None)
        super().__init__(*args, **kwargs)

        # Add help text
        self.fields['amount'].help_text = 'Amount in ETB'
        self.fields['payment_date'].help_text = 'Date payment was received'
        self.fields['reference_number'].help_text = 'Bank reference or transaction ID'

        # Set initial values based on payment request
        if self.payment_request:
            self.fields['amount'].initial = self.payment_request.amount
            self.fields['payment_type'].initial = self.payment_request.get_payment_type()
            self.fields['payment_date'].initial = timezone.now().date()

            # Auto-generate reference number if not provided
            if not self.initial.get('reference_number'):
                self.fields['reference_number'].initial = f"RECEIPT-{self.payment_request.reference_number}"

            # Auto-generate notes if not provided
            if not self.initial.get('notes'):
                self.fields['notes'].initial = (
                    f"Payment for {self.payment_request.payment_trigger.name} - "
                    f"{self.payment_request.reference_number}"
                )

        # Make amount required
        self.fields['amount'].required = True
        self.fields['payment_date'].required = True
        self.fields['payment_method'].required = True


# In forms.py - Update PaymentTriggerTaskForm
class PaymentTriggerTaskForm(forms.ModelForm):
    class Meta:
        model = PaymentTriggerTask
        fields = ['name', 'description', 'trigger_type', 'payment_percentage',
                  'task_template', 'linked_task', 'associated_task_name',
                  'sequence', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'trigger_type': forms.Select(attrs={'class': 'form-select'}),
            'payment_percentage': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'max': '100'
            }),
            'task_template': forms.Select(attrs={'class': 'form-select'}),
            'linked_task': forms.Select(attrs={'class': 'form-select'}),
            'associated_task_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Legacy: Name of task that triggers this payment'
            }),
            'sequence': forms.NumberInput(attrs={'class': 'form-control', 'min': '0'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)

        if project:
            # Filter tasks for this project
            self.fields['linked_task'].queryset = ProjectTask.objects.filter(
                project=project
            ).order_by('name')
            self.fields['linked_task'].empty_label = "Select a specific task"

            # Filter task templates
            self.fields['task_template'].queryset = TaskTemplate.objects.filter(
                task_list__is_template=True
            ).order_by('name')

            # Update help text
            self.fields[
                'linked_task'].help_text = "Select the specific task that will trigger this payment (recommended)"
            self.fields[
                'associated_task_name'].help_text = "Legacy field: Task name that triggers this payment (use only if not using specific task selection)"


class TaskTemplateForm(forms.ModelForm):
    class Meta:
        model = TaskTemplate
        fields = ['task_list', 'name', 'description', 'default_duration_days', 'default_budget', 'sequence']
        widgets = {
            'task_list': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'default_duration_days': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1',
                'step': '1'
            }),
            'default_budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'sequence': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only show task lists that are marked as templates
        self.fields['task_list'].queryset = TaskList.objects.filter(is_template=True)

class UnitImportForm(forms.Form):
    template = forms.ModelChoiceField(
        queryset=UnitImportTemplate.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True
    )
    csv_file = forms.FileField(
        widget=forms.FileInput(attrs={'class': 'form-control'}),
        required=True
    )

    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)

        if project:
            self.fields['template'].queryset = UnitImportTemplate.objects.filter(
                project=project, is_active=True
            )


class ProjectTaskForm(forms.ModelForm):
    class Meta:
        model = ProjectTask
        fields = [
            'project', 'name', 'description', 'start_date',
            'expected_completion_date', 'completed_hours',
            'allocated_budget', 'priority', 'status', 'assigned_to'
        ]
        widgets = {
            'project': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'expected_completion_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'completed_hours': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'allocated_budget': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'assigned_to': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Filter assigned_to to show only active staff (exclude clients)
        # is_client=False ensures only staff members appear in dropdown
        staff_queryset = CustomUser.objects.filter(
            is_active=True, 
            is_client=False
        ).order_by('first_name', 'last_name')
        
        # Apply the filtered queryset to the assigned_to field
        if 'assigned_to' in self.fields:
            self.fields['assigned_to'].queryset = staff_queryset
            self.fields['assigned_to'].help_text = 'Select staff member (clients are excluded)'
            # Override the label_from_instance to show proper names
            self.fields['assigned_to'].label_from_instance = lambda obj: f"{obj.get_full_name()}" if obj else "Select Staff Member"
            
            # If no staff available, set empty label
            if staff_queryset.count() == 0:
                self.fields['assigned_to'].empty_label = "No active staff members available"
            else:
                self.fields['assigned_to'].empty_label = "Select Staff Member"

        # Add help text for completed_hours
        if 'completed_hours' in self.fields:
            self.fields['completed_hours'].help_text = 'Hours actually completed (for progress calculation)'

# Add this to forms.py
class UnitTypeForm(forms.ModelForm):
    class Meta:
        model = UnitType
        fields = ['name', 'code', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Type A, Type B, 1BHK, 2BHK'
            }),
            'code': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., TYPE-A, 1BHK, 2BHK'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description of this unit type'
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


# Add this to forms.py
class PaymentPlanForm(forms.ModelForm):
    class Meta:
        model = PaymentPlan
        fields = ['name', 'percentage', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'percentage': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

# In estate/forms.py - Add these forms

class TaskListForm(forms.ModelForm):
    class Meta:
        model = TaskList
        fields = ['name', 'description', 'is_template']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Construction Phase 1, Foundation Work'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description of this task list'
            }),
            'is_template': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['is_template'].label = "Mark as Template (for reusable task lists)"
        self.fields['is_template'].help_text = "If checked, this task list can be used as a template for multiple projects"

class TaskListFilterForm(forms.Form):
    is_template = forms.ChoiceField(
        choices=[
            ('', 'All Lists'),
            ('yes', 'Templates Only'),
            ('no', 'Non-Templates Only')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search task lists...'
        })
    )
    created_by = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class ManualPaymentRequestForm(forms.ModelForm):
    """Form for creating/editing manual payment requests"""

    class Meta:
        model = ManualPaymentRequest
        fields = [
            'title', 'description', 'payment_type', 'client', 'project', 'unit',
            'amount', 'percentage', 'original_due_date', 'extended_due_date',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 2nd Stage Payment'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Description of the payment request...'
            }),
            'payment_type': forms.Select(attrs={'class': 'form-select'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'project': forms.Select(attrs={'class': 'form-select'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'percentage': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'original_due_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'extended_due_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
        }

    def __init__(self, *args, **kwargs):
        # Get the request object if passed
        self.request = kwargs.pop('request', None)
        user = kwargs.pop('user', None)

        super().__init__(*args, **kwargs)

        # Filter clients only
        self.fields['client'].queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).order_by('first_name', 'last_name')

        # Filter active projects
        self.fields['project'].queryset = Project.objects.filter(
            is_active=True
        ).order_by('name')

        # Unit queryset will be filtered via AJAX based on selected project
        self.fields['unit'].queryset = ProjectUnit.objects.none()

        # Set default due date to 30 days from now
        if not self.instance.pk:
            self.fields['original_due_date'].initial = (timezone.now() + timezone.timedelta(days=30)).date()

        # Add help text
        self.fields['amount'].help_text = 'Total amount to be paid'
        self.fields['percentage'].help_text = 'Percentage will be calculated automatically if amount is set'
        self.fields['extended_due_date'].help_text = 'Optional extended due date'
        self.fields['client'].empty_label = "Select a client"
        self.fields['project'].empty_label = "Select a project"
        self.fields['unit'].empty_label = "Select a unit"

        # Pre-fill data based on query parameters or existing instance
        self.prefill_data()

        # If editing, set the unit queryset based on selected project
        if self.instance.pk and self.instance.project:
            self.fields['unit'].queryset = ProjectUnit.objects.filter(
                project=self.instance.project
            ).order_by('unit_number')

    def prefill_data(self):
        """Prefill form data based on query parameters"""
        if not self.request:
            return

        # Get client from query parameter
        client_id = self.request.GET.get('client')
        if client_id and not self.instance.pk:  # Only prefill for new requests
            try:
                client = CustomUser.objects.get(id=client_id, is_client=True)
                self.fields['client'].initial = client
                self.initial['client'] = client

                # Try to get client's most recent unit
                recent_unit = ProjectUnit.objects.filter(
                    Q(client_email=client.email) |
                    Q(client_name__icontains=client.first_name)
                ).order_by('-created_at').first()

                if recent_unit:
                    self.fields['project'].initial = recent_unit.project
                    self.initial['project'] = recent_unit.project

                    self.fields['unit'].initial = recent_unit
                    self.initial['unit'] = recent_unit

                    # Set unit queryset for the selected project
                    self.fields['unit'].queryset = ProjectUnit.objects.filter(
                        project=recent_unit.project
                    ).order_by('unit_number')

                    # Set amount based on unit price percentage (10% as default)
                    if recent_unit.base_price > 0:
                        default_amount = recent_unit.base_price * Decimal('0.1')
                        self.fields['amount'].initial = default_amount
                        self.initial['amount'] = default_amount

                        # Calculate percentage
                        percentage = (default_amount / recent_unit.base_price) * 100
                        self.fields['percentage'].initial = percentage.quantize(Decimal('0.01'))
                        self.initial['percentage'] = percentage.quantize(Decimal('0.01'))

                        # Set title based on client and unit
                        self.fields[
                            'title'].initial = f"Payment Request for {client.first_name} - Unit {recent_unit.unit_number}"
                        self.initial[
                            'title'] = f"Payment Request for {client.first_name} - Unit {recent_unit.unit_number}"

                        # Set description
                        self.fields[
                            'description'].initial = f"Payment request for {client.get_full_name()} regarding Unit {recent_unit.unit_number} at {recent_unit.project.name}."
                        self.initial[
                            'description'] = f"Payment request for {client.get_full_name()} regarding Unit {recent_unit.unit_number} at {recent_unit.project.name}."

            except (CustomUser.DoesNotExist, ValueError):
                pass

        # Get project from query parameter
        project_id = self.request.GET.get('project')
        if project_id and not self.instance.pk:
            try:
                project = Project.objects.get(id=project_id, is_active=True)
                self.fields['project'].initial = project
                self.initial['project'] = project

                # Update unit queryset
                self.fields['unit'].queryset = ProjectUnit.objects.filter(
                    project=project
                ).order_by('unit_number')

            except Project.DoesNotExist:
                pass

        # Get unit from query parameter
        unit_id = self.request.GET.get('unit')
        if unit_id and not self.instance.pk:
            try:
                unit = ProjectUnit.objects.get(id=unit_id)
                self.fields['unit'].initial = unit
                self.initial['unit'] = unit

                # Set project based on unit
                if unit.project:
                    self.fields['project'].initial = unit.project
                    self.initial['project'] = unit.project

                    # Update unit queryset
                    self.fields['unit'].queryset = ProjectUnit.objects.filter(
                        project=unit.project
                    ).order_by('unit_number')

                    # Try to find the client for this unit
                    if unit.client_email:
                        try:
                            client = CustomUser.objects.get(
                                email=unit.client_email,
                                is_client=True
                            )
                            self.fields['client'].initial = client
                            self.initial['client'] = client
                        except CustomUser.DoesNotExist:
                            # If client doesn't exist as a user, check by name
                            if unit.client_name:
                                clients = CustomUser.objects.filter(
                                    is_client=True,
                                    first_name__icontains=unit.client_name.split()[0] if unit.client_name else ''
                                )
                                if clients.exists():
                                    self.fields['client'].initial = clients.first()
                                    self.initial['client'] = clients.first()

            except ProjectUnit.DoesNotExist:
                pass

    def clean(self):
        cleaned_data = super().clean()

        # Validate that unit belongs to selected project
        project = cleaned_data.get('project')
        unit = cleaned_data.get('unit')

        if project and unit and unit.project != project:
            raise forms.ValidationError({
                'unit': 'Selected unit does not belong to the selected project'
            })

        # Validate that client is indeed a client
        client = cleaned_data.get('client')
        if client and not client.is_client:
            raise forms.ValidationError({
                'client': 'Selected user is not registered as a client'
            })

        # Validate due dates
        original_due_date = cleaned_data.get('original_due_date')
        extended_due_date = cleaned_data.get('extended_due_date')

        if original_due_date and original_due_date < timezone.now().date():
            raise forms.ValidationError({
                'original_due_date': 'Due date cannot be in the past'
            })

        if extended_due_date and original_due_date:
            if extended_due_date < original_due_date:
                raise forms.ValidationError({
                    'extended_due_date': 'Extended due date cannot be earlier than original due date'
                })

        # Validate amount
        amount = cleaned_data.get('amount')
        if amount and amount <= 0:
            raise forms.ValidationError({
                'amount': 'Amount must be greater than 0'
            })

        # Calculate percentage if amount and unit are provided
        if amount and unit and unit.base_price > 0:
            percentage = (amount / unit.base_price) * 100
            cleaned_data['percentage'] = percentage.quantize(Decimal('0.01'))

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Calculate percentage if not already set
        if instance.amount > 0 and instance.unit and instance.unit.base_price > 0:
            instance.percentage = (instance.amount / instance.unit.base_price) * 100

        if commit:
            instance.save()

        return instance


class ManualPaymentCollectionForm(forms.Form):
    """Form for collecting payment"""

    collected_amount = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'step': '0.01'
        })
    )

    collected_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        initial=timezone.now().date
    )

    collection_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Notes about the collection...'
        })
    )

    receipt_image = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control'
        })
    )

    payment_method = forms.ChoiceField(
        choices=UnitPayment.PAYMENT_METHODS,
        initial='bank_transfer',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def __init__(self, *args, **kwargs):
        self.payment_request = kwargs.pop('payment_request', None)
        super().__init__(*args, **kwargs)

        if self.payment_request:
            # Set max amount to outstanding amount
            self.fields['collected_amount'].widget.attrs['max'] = float(self.payment_request.outstanding_amount)
            self.fields['collected_amount'].initial = self.payment_request.outstanding_amount

            # Add help text
            self.fields[
                'collected_amount'].help_text = f'Maximum amount: ${self.payment_request.outstanding_amount:,.2f}'

    def clean_collected_amount(self):
        collected_amount = self.cleaned_data.get('collected_amount')

        if self.payment_request and collected_amount > self.payment_request.outstanding_amount:
            raise forms.ValidationError(
                f'Collected amount cannot exceed outstanding amount (${self.payment_request.outstanding_amount:,.2f})'
            )

        if collected_amount <= 0:
            raise forms.ValidationError('Collected amount must be greater than 0')

        return collected_amount


class ManualPaymentFilterForm(forms.Form):
    """Filter form for manual payment requests"""

    STATUS_CHOICES = [
                         ('', 'All Status'),
                     ] + list(ManualPaymentRequest.PAYMENT_STATUS_CHOICES)

    PAYMENT_TYPE_CHOICES = [
                               ('', 'All Types'),
                           ] + list(ManualPaymentRequest.PAYMENT_TYPES)

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by reference, client, unit...'
        })
    )

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    payment_type = forms.ChoiceField(
        choices=PAYMENT_TYPE_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    project = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    client = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_client=True, is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'From date'
        })
    )

    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'To date'
        })
    )

    is_overdue = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Show Overdue Only'
    )


# In forms.py - Add a ClientFilterForm
class ClientFilterForm(forms.Form):
    """Filter form for client list"""

    CLIENT_CATEGORY_CHOICES = [
        ('', 'All Categories'),
        ('individual', 'Individual'),
        ('corporate', 'Corporate'),
        ('vip', 'VIP'),
        ('regular', 'Regular'),
    ]

    CLIENT_STATUS_CHOICES = [
        ('', 'All Status'),
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
        ('blacklisted', 'Blacklisted'),
    ]

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name, email, company...'
        })
    )

    client_category = forms.ChoiceField(
        choices=CLIENT_CATEGORY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    client_status = forms.ChoiceField(
        choices=CLIENT_STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    has_contract = forms.ChoiceField(
        choices=[('', 'All'), ('yes', 'Has Contract'), ('no', 'No Contract')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    created_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'From date'
        })
    )

    created_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'placeholder': 'To date'
        })
    )

# In forms.py - Replace the PaymentScheduleForm class
class PaymentScheduleForm(forms.ModelForm):
    """Form for generating payment schedules - FIXED VERSION"""

    class Meta:
        model = PaymentSchedule
        fields = [
            'unit', 'client', 'schedule_number', 'description',
            'amount', 'due_date', 'status'
        ]
        widgets = {
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'schedule_number': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '1'
            }),
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Advance Payment, Installment #1'
            }),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'due_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Filter clients
        self.fields['client'].queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).order_by('first_name', 'last_name')

        # Initially show all sold/reserved units
        self.fields['unit'].queryset = ProjectUnit.objects.filter(
            status__in=['sold', 'reserved']
        ).order_by('unit_number')

        # If a client is selected, show their units
        client_id = self.data.get('client') if self.data else None
        if client_id:
            self.fields['unit'].queryset = ProjectUnit.objects.filter(
                client_id=client_id,
                status__in=['sold', 'reserved']
            ).order_by('unit_number')
        elif self.instance and self.instance.pk and self.instance.client:
            # For existing instances
            self.fields['unit'].queryset = ProjectUnit.objects.filter(
                client=self.instance.client,
                status__in=['sold', 'reserved']
            ).order_by('unit_number')

        # Set help text
        self.fields['schedule_number'].help_text = 'Sequence number in the payment schedule'
        self.fields['amount'].help_text = 'Payment amount'
        self.fields['due_date'].help_text = 'When payment is due'


# In forms.py - Add a GeneratePaymentScheduleForm
class GeneratePaymentScheduleForm(forms.Form):
    """Form for generating payment schedules from unit purchase"""

    client = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_client=True, is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
        label="Client"
    )

    unit = forms.ModelChoiceField(
        queryset=ProjectUnit.objects.none(),  # Will be filtered by AJAX
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
        label="Unit"
    )

    payment_plan = forms.ModelChoiceField(
        queryset=PaymentPlan.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=True,
        label="Payment Plan"
    )

    start_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        }),
        required=True,
        label="Start Date",
        initial=timezone.now().date
    )

    interval_days = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '7',
            'max': '90'
        }),
        initial=30,
        label="Days Between Payments",
        help_text="Number of days between installment payments"
    )

    number_of_installments = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': '1',
            'max': '24'
        }),
        initial=8,
        label="Number of Installments",
        help_text="Number of installment payments after advance"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Set empty labels
        self.fields['client'].empty_label = "Select a client"
        self.fields['unit'].empty_label = "Select a unit"
        self.fields['payment_plan'].empty_label = "Select payment plan"

        # Update unit queryset if client is selected
        if 'client' in self.data:
            try:
                client_id = int(self.data.get('client'))
                self.fields['unit'].queryset = ProjectUnit.objects.filter(
                    status__in=['sold', 'reserved']
                ).order_by('unit_number')
            except (ValueError, TypeError):
                pass

    def clean(self):
        cleaned_data = super().clean()

        client = cleaned_data.get('client')
        unit = cleaned_data.get('unit')

        # Check if schedule already exists
        if client and unit:
            existing = PaymentSchedule.objects.filter(client=client, unit=unit)
            if existing.exists():
                raise forms.ValidationError(
                    f'A payment schedule already exists for {client.get_full_name()} '
                    f'and unit {unit.unit_number}. Please delete it first or select a different unit.'
                )

        return cleaned_data

class BulkPaymentScheduleForm(forms.Form):
    """Form for bulk generating payment schedules for multiple units"""

    payment_plan = forms.ModelChoiceField(
        queryset=PaymentPlan2.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Select payment plan for all units"
    )

    project = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Select project"
    )

    units = forms.ModelMultipleChoiceField(
        queryset=ProjectUnit.objects.none(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '10'}),
        help_text="Select units (hold Ctrl/Cmd to select multiple)"
    )

    client = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_client=True, is_active=True),
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text="Select client for all units"
    )

    use_floor_completion = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        help_text="Link payments to floor completion milestones"
    )

    generate_advance_only = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        help_text="Generate only advance payment now, remaining later"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Update units queryset when project is selected
        if 'project' in self.data:
            try:
                project_id = int(self.data['project'])
                self.fields['units'].queryset = ProjectUnit.objects.filter(
                    project_id=project_id,
                    status__in=['sold', 'reserved']
                ).order_by('unit_number')
            except (ValueError, TypeError):
                pass


class ClientRegistrationForm(UserCreationForm):
    """Form for client self-registration"""

    # Add confirm password field
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text="Enter the same password as above, for verification."
    )

    # Terms agreement
    agree_terms = forms.BooleanField(
        required=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="I agree to the terms and conditions"
    )

    class Meta:
        model = CustomUser
        fields = [
            # Account Information
            'username', 'email', 'password1', 'password2',

            # Personal Information
            'first_name', 'last_name', 'grand_father_name', 'gender',

            # Contact Information
            'contact', 'secondary_phone', 'whatsapp_number',

            # Address
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country',

            # Client Details
            'date_of_birth', 'nationality', 'occupation', 'employer',

            # Identification
            'id_type', 'id_number', 'id_expiry_date',

            # Preferences
            'preferred_contact_method',

            # Referral
            'referred_by', 'referral_code',

            # Terms
            'agree_terms'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'id_expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your@email.com'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'grand_father_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Grand Father Name'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'contact': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+251 91 234 5678'}),
            'secondary_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'address_line1': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Street Address'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apt, Suite, etc.'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State/Province'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Postal Code'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Country'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nationality'}),
            'occupation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your Occupation'}),
            'employer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employer/Business'}),
            'id_type': forms.Select(attrs={'class': 'form-select'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ID/Passport Number'}),
            'preferred_contact_method': forms.Select(attrs={'class': 'form-select'}),
            'referred_by': forms.Select(attrs={'class': 'form-select'}),
            'referral_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Set all fields as not required by default
        for field in self.fields:
            if field not in ['username', 'email', 'password1', 'password2',
                             'first_name', 'last_name', 'agree_terms']:
                self.fields[field].required = False

        # Custom labels and help text
        self.fields['username'].label = "Username *"
        self.fields['email'].label = "Email Address *"
        self.fields['first_name'].label = "First Name *"
        self.fields['last_name'].label = "Last Name *"
        self.fields['password1'].label = "Password *"

        # Filter referred_by to only show active clients
        self.fields['referred_by'].queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).order_by('first_name', 'last_name')
        self.fields['referred_by'].empty_label = "Select if referred by someone"

        # Add placeholders and help text
        self.fields['username'].help_text = "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
        self.fields['email'].help_text = "Required. We'll send important updates to this email."
        self.fields['password1'].help_text = "Your password must contain at least 8 characters."
        self.fields['referral_code'].help_text = "Leave blank to generate automatically"

        # Remove the confirm password field from UserCreationForm
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        username = cleaned_data.get('username')

        # Check if email already exists
        if email and CustomUser.objects.filter(email=email).exists():
            self.add_error('email', 'This email is already registered.')

        # Check if username already exists
        if username and CustomUser.objects.filter(username=username).exists():
            self.add_error('username', 'This username is already taken.')

        # Check password match
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error('password2', "Passwords don't match")

        return cleaned_data

    def save(self, commit=True):
        # Call the parent save method to get the user instance
        user = super().save(commit=False)

        # Set client-specific fields
        user.is_client = True
        user.is_active = True  # Auto-activate clients
        user.client_status = 'active'
        user.client_category = 'individual'  # Default to individual

        # If no username provided, use email as username
        if not user.username and user.email:
            user.username = user.email

        # Generate referral code if not provided
        if not user.referral_code:
            import uuid
            user.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        if commit:
            user.save()

        return user


class ClientUpdateForm(forms.ModelForm):
    """Form for clients to update their information"""

    class Meta:
        model = CustomUser
        fields = [
            # Personal Information
            'first_name', 'last_name', 'grand_father_name', 'gender',
            'profile_picture',

            # Contact Information
            'contact', 'secondary_phone', 'whatsapp_number', 'email',

            # Address
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country',

            # Client Details
            'date_of_birth', 'nationality', 'occupation', 'employer',

            # Identification
            'id_type', 'id_number', 'id_expiry_date', 'id_document',

            # Preferences
            'preferred_contact_method',

            # Company Information (for corporate clients)
            'company_name', 'company_registration_number',
            'company_tax_number', 'company_website',
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'id_expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'profile_picture': forms.FileInput(attrs={'class': 'form-control'}),
            'id_document': forms.FileInput(attrs={'class': 'form-control'}),
            'client_contract': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Make email required
        self.fields['email'].required = True

        # Add Bootstrap classes to all fields
        for field_name, field in self.fields.items():
            if field_name not in ['is_client', 'is_active']:
                if hasattr(field.widget, 'attrs'):
                    if field_name in ['gender', 'id_type', 'preferred_contact_method']:
                        field.widget.attrs['class'] = 'form-select'
                    elif field_name in ['date_of_birth', 'id_expiry_date']:
                        field.widget.attrs['class'] = 'form-control'
                        field.widget.attrs['type'] = 'date'
                    else:
                        field.widget.attrs['class'] = 'form-control'

        # Set help text for fields
        self.fields['email'].help_text = "Your email address for communication"
        self.fields['profile_picture'].help_text = "Upload a profile picture (optional)"
        self.fields['id_document'].help_text = "Upload ID document (optional)"

        # Make all fields optional except email
        for field_name in self.fields:
            if field_name != 'email':
                self.fields[field_name].required = False


# In forms.py - Add this form
class PaymentScheduleEditForm(forms.ModelForm):
    """Form for editing payment schedules"""

    class Meta:
        model = PaymentSchedule
        fields = ['description', 'amount', 'due_date', 'status']
        widgets = {
            'description': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., 2nd Installment'
            }),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01'
            }),
            'due_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Only allow certain status changes
        if self.instance and self.instance.payment_request:
            # If payment request exists, restrict status changes
            self.fields['status'].choices = [
                ('pending', 'Pending'),
                ('due', 'Due'),
                ('paid', 'Paid'),
                ('overdue', 'Overdue'),
                ('cancelled', 'Cancelled'),
            ]

    def clean(self):
        cleaned_data = super().clean()

        # Validate that amount is positive
        amount = cleaned_data.get('amount')
        if amount and amount <= 0:
            raise forms.ValidationError({
                'amount': 'Amount must be greater than 0'
            })

        # Validate due date
        due_date = cleaned_data.get('due_date')
        if due_date and due_date < timezone.now().date():
            raise forms.ValidationError({
                'due_date': 'Due date cannot be in the past'
            })

        return cleaned_data


class InterestActionForm(forms.ModelForm):
    """Form for updating interest request status"""

    class Meta:
        model = ClientInterestRequest
        fields = ['status', 'priority', 'is_urgent', 'response_notes', 'next_action', 'follow_up_date']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'is_urgent': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'response_notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter your response notes...'
            }),
            'next_action': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Next action required...'
            }),
            'follow_up_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),
        }


class InterestFilterForm(forms.Form):
    """Filter form for interest requests"""
    STATUS_CHOICES = [('all', 'All Status')] + list(ClientInterestRequest.STATUS_CHOICES)
    PRIORITY_CHOICES = [('all', 'All Priority')] + list(ClientInterestRequest.PRIORITY_CHOICES)

    status = forms.ChoiceField(
        choices=STATUS_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    priority = forms.ChoiceField(
        choices=PRIORITY_CHOICES,
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    assigned_to = forms.ChoiceField(
        choices=[('all', 'All Agents'), ('me', 'Assigned to Me'), ('unassigned', 'Unassigned')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    project = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )

    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )


class SubContractorPaymentFilterForm(forms.Form):
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name, description...'
        })
    )

    project = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    project_unit = forms.ModelChoiceField(
        queryset=ProjectUnit.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    service_type = forms.ChoiceField(
        choices=[('', 'All')] + list(SubContractorPayment.SERVICE_TYPE_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    status = forms.ChoiceField(
        choices=[('', 'All')] + list(SubContractorPayment.STATUS_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    start_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    start_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    end_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    end_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter units based on selected project
        if 'project' in self.data and self.data['project']:
            try:
                project_id = int(self.data['project'])
                self.fields['project_unit'].queryset = ProjectUnit.objects.filter(project_id=project_id)
            except (ValueError, TypeError):
                pass


class SubContractorPaymentForm(forms.ModelForm):
    class Meta:
        model = SubContractorPayment
        fields = [
            'sub_contractor_name',
            'service_type',
            'phone',
            'project',
            'project_unit',
            'work_description',
            'contract_amount',
            'actual_paid_amount',
            'start_date',
            'end_date',
            'status',
            'payment_date',
            'payment_method',
            'payment_reference',
            'notes',
            'attachment'
        ]
        widgets = {
            'sub_contractor_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter sub-contractor name'
            }),
            'service_type': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number'
            }),
            'project': forms.Select(attrs={'class': 'form-select'}),
            'project_unit': forms.Select(attrs={'class': 'form-select'}),
            'work_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe the work to be done'
            }),
            'contract_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'actual_paid_amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0'
            }),
            'start_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'end_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'payment_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'payment_method': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Bank Transfer, Cash'
            }),
            'payment_reference': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Payment reference number'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Additional notes'
            }),
            'attachment': forms.FileInput(attrs={'class': 'form-control'})
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # Set today's date as default for dates if not already set
        if not self.instance.pk:
            self.initial['start_date'] = timezone.now().date()
            self.initial['end_date'] = timezone.now().date() + timedelta(days=30)

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date and end_date < start_date:
            raise forms.ValidationError("End date cannot be before start date.")

        contract_amount = cleaned_data.get('contract_amount')
        actual_paid_amount = cleaned_data.get('actual_paid_amount')

        if contract_amount and actual_paid_amount and actual_paid_amount > contract_amount:
            raise forms.ValidationError("Paid amount cannot exceed contract amount.")

        return cleaned_data


class SalesTeamForm(forms.ModelForm):
    class Meta:
        model = SalesTeam
        fields = [
            'name',
            'description',
            'team_leader',
            'members',
            'target_sales_units',
            'achieved_sales_units',
            'is_active'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter team name (e.g. Team A, Corporate Sales)'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter team description'
            }),
            'team_leader': forms.Select(attrs={
                'class': 'form-select',
                'id': 'teamLeaderSelect'
            }),
            'members': forms.SelectMultiple(attrs={
                'class': 'form-select',
                'id': 'teamMembersSelect',
                'size': 6
            }),
            'target_sales_units': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '1',
                'min': '0'
            }),
            'achieved_sales_units': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '1',
                'min': '0'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Filter users to only sales employees
        sales_employees = CustomUser.objects.filter(
            is_sales=True,
            is_active_employee=True
        ).order_by('first_name', 'last_name')

        self.fields['team_leader'].queryset = sales_employees
        self.fields['members'].queryset = sales_employees

        # Set today's date for performance metrics
        if not self.instance.pk:
            self.initial['achieved_sales_units'] = 0
            self.initial['target_sales_units'] = 100  # Default 100 units

    def clean(self):
        cleaned_data = super().clean()
        team_leader = cleaned_data.get('team_leader')
        members = cleaned_data.get('members', [])

        # Check if team leader is in members
        if team_leader and team_leader in members:
            self.add_error('members', 'Team leader cannot be in members list. Remove team leader from members.')

        # Check target vs achieved
        target_sales_units = cleaned_data.get('target_sales_units', 0)
        achieved_sales_units = cleaned_data.get('achieved_sales_units', 0)

        if achieved_sales_units > target_sales_units:
            self.add_error('achieved_sales_units', 'Achieved sales cannot exceed target sales')

        return cleaned_data


class TeamProjectAssignmentForm(forms.ModelForm):
    class Meta:
        model = TeamProjectAssignment
        fields = [
            'sales_team',
            'project',
            'assigned_date',
            'expected_completion_date',
            'notes',
            'status',
            'priority',
            'target_units',
            'units_sold',
            'is_active'
        ]
        widgets = {
            'sales_team': forms.Select(attrs={
                'class': 'form-select',
                'id': 'salesTeamSelect'
            }),
            'project': forms.Select(attrs={
                'class': 'form-select',
                'id': 'projectSelect'
            }),
            'assigned_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'expected_completion_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'assigned_by': forms.Select(attrs={
                'class': 'form-select',
                'id': 'assignedBySelect'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter assignment notes'
            }),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'target_units': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'units_sold': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '0'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # Filter active sales teams
        self.fields['sales_team'].queryset = SalesTeam.objects.filter(is_active=True)

        # Filter active projects
        self.fields['project'].queryset = Project.objects.filter(
            is_active=True,
            status__in=['active', 'planning']
        ).order_by('name')

        # Set default values
        if not self.instance.pk:
            today = timezone.now().date()
            self.initial['assigned_date'] = today
            self.initial['expected_completion_date'] = today + timedelta(days=90)  # 90 days default
            self.initial['is_active'] = True
            self.initial['status'] = 'active'
            self.initial['priority'] = 'medium'

            # Set project-specific defaults
            project_id = self.request.GET.get('project_id') if self.request else None
            if project_id:
                try:
                    project = Project.objects.get(id=project_id)
                    self.initial['project'] = project
                    self.initial['target_units'] = project.number_of_units or 0
                except Project.DoesNotExist:
                    pass

    def clean(self):
        cleaned_data = super().clean()

        # Date validation
        assigned_date = cleaned_data.get('assigned_date')
        expected_date = cleaned_data.get('expected_completion_date')

        if assigned_date and expected_date and expected_date < assigned_date:
            self.add_error('expected_completion_date',
                           'Expected completion date cannot be before assigned date')

        # Unit validation
        target_units = cleaned_data.get('target_units', 0)
        units_sold = cleaned_data.get('units_sold', 0)

        if units_sold > target_units:
            self.add_error('units_sold',
                           'Units sold cannot exceed target units')

        # Value validation
        target_value = cleaned_data.get('target_value', 0)
        achieved_value = cleaned_data.get('achieved_value', 0)

        if achieved_value > target_value:
            self.add_error('achieved_value',
                           'Achieved value cannot exceed target value')

        return cleaned_data


class SalesTeamFilterForm(forms.Form):
    """Filter form for sales teams"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by team name, code, leader...'
        })
    )

    team_name = forms.ModelChoiceField(
        queryset=SalesTeam.objects.all().order_by('name'),
        required=False,
        empty_label='All Teams',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    is_active = forms.ChoiceField(
        choices=[('', 'All'), ('true', 'Active Only'), ('false', 'Inactive Only')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    min_members = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Min members',
            'min': '0'
        })
    )

    max_members = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Max members',
            'min': '0'
        })
    )


class TeamAssignmentFilterForm(forms.Form):
    """Filter form for team project assignments"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by project, team, notes...'
        })
    )

    sales_team = forms.ModelChoiceField(
        queryset=SalesTeam.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    project = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    status = forms.ChoiceField(
        choices=[('', 'All')] + list(TeamProjectAssignment.STATUS_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    priority = forms.ChoiceField(
        choices=[('', 'All')] + list(ProjectTask.PRIORITY_CHOICES),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    assigned_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    assigned_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )


class SalesLeadForm(forms.ModelForm):
    class Meta:
        model = SalesLead
        fields = [
            'first_name',
            'last_name',
            'email',
            'phone',
            'alternate_phone',
            'company_name',
            'job_title',
            'source',
            'status',
            'priority',
            'interested_in',
            'interested_unit_type',
            'requirements',
            'assigned_to',
            'assigned_team',
            'follow_up_date',
            'lead_due_date',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number'
            }),
            'alternate_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter alternate phone (optional)'
            }),
            'company_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter company name (optional)'
            }),
            'job_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter job title (optional)'
            }),
            'source': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'interested_in': forms.Select(attrs={
                'class': 'form-select',
                'id': 'interestedProject'
            }),
            'interested_unit_type': forms.Select(attrs={
                'class': 'form-select',
                'id': 'interestedUnitType'
            }),
            'requirements': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter specific requirements or notes'
            }),
            'assigned_to': forms.Select(attrs={
                'class': 'form-select',
                'id': 'assignedToSelect'
            }),
            'assigned_team': forms.Select(attrs={
                'class': 'form-select',
                'id': 'assignedTeamSelect'
            }),
            'follow_up_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'lead_due_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
                'placeholder': 'Select due date'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

        # Filter active projects
        self.fields['interested_in'].queryset = Project.objects.filter(
            is_active=True,
            status__in=['active', 'planning']
        ).order_by('name')

        # Filter unit types
        self.fields['interested_unit_type'].queryset = UnitType.objects.filter(
            is_active=True
        ).order_by('name')

        # Filter sales agents
        self.fields['assigned_to'].queryset = CustomUser.objects.filter(
            is_sales=True,
            is_active_employee=True
        ).order_by('first_name', 'last_name')

        # Filter sales teams
        self.fields['assigned_team'].queryset = SalesTeam.objects.filter(
            is_active=True
        ).order_by('name')

        # Set default follow-up date (tomorrow)
        if not self.instance.pk:
            tomorrow = timezone.now().date() + timedelta(days=1)
            self.initial['follow_up_date'] = tomorrow
            self.initial['created_by'] = self.request.user if self.request else None

    def clean(self):
        cleaned_data = super().clean()

        # Budget validation
        budget_min = cleaned_data.get('budget_range_min')
        budget_max = cleaned_data.get('budget_range_max')

        if budget_min and budget_max and budget_max < budget_min:
            self.add_error('budget_range_max',
                           'Maximum budget cannot be less than minimum budget')

        # Email validation - check if already a client
        email = cleaned_data.get('email')
        if email:
            existing_client = CustomUser.objects.filter(
                email=email,
                is_client=True
            ).exists()

            if existing_client and not self.instance.pk:
                self.add_error('email',
                               'This email already belongs to an existing client. Please use client portal.')

        return cleaned_data


class LeadFollowUpForm(forms.ModelForm):
    class Meta:
        model = LeadFollowUp
        fields = [
            'followup_date',
            'method',
            'outcome',
            'notes',
            'next_followup_date',
            'next_action',
        ]
        widgets = {
            'followup_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
            'method': forms.Select(attrs={'class': 'form-select'}),
            'outcome': forms.Select(attrs={'class': 'form-select', 'required': False}),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Enter detailed notes about the follow-up'
            }),
            'next_followup_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),
            'next_action': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        # Pop custom kwargs BEFORE calling super()
        self.request = kwargs.pop('request', None)
        self.lead = kwargs.pop('lead', None)
        
        # Now call super() with remaining kwargs
        super().__init__(*args, **kwargs)
        
        self.fields['outcome'].required = False
        
        # Set initial next_followup_date to today
        if not self.instance.pk and 'next_followup_date' not in self.initial:
            from django.utils import timezone
            self.initial['next_followup_date'] = timezone.now().date()
        
        # Set default values
        if not self.instance.pk:
            from django.utils import timezone
            now = timezone.now()
            self.initial['followup_date'] = now
            # Suggest next follow-up date (7 days from now)
            from datetime import timedelta
            next_date = now.date() + timedelta(days=7)
            self.initial['next_followup_date'] = next_date

            # Set next action based on lead status
            if self.lead:
                self.initial['next_action'] = self.lead.next_action_required

        # Make next fields optional
        self.fields['next_followup_date'].required = False
        self.fields['next_action'].required = False


class LeadDocumentForm(forms.ModelForm):
    class Meta:
        model = LeadDocument
        fields = ['document_type', 'title', 'description', 'file']
        widgets = {
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter document title'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Enter document description'
            }),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }


class SalesLeadFilterForm(forms.Form):
    """Filter form for sales leads"""
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name, email, phone, company...'
        })
    )

    status = forms.MultipleChoiceField(
        choices=SalesLead.STATUS_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select',
            'size': '5'
        })
    )

    priority = forms.MultipleChoiceField(
        choices=SalesLead.PRIORITY_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select',
            'size': '4'
        })
    )

    source = forms.MultipleChoiceField(
        choices=SalesLead.SOURCE_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select',
            'size': '5'
        })
    )

    assigned_to = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_sales=True, is_active_employee=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    assigned_team = forms.ModelChoiceField(
        queryset=SalesTeam.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    interested_in = forms.ModelChoiceField(
        queryset=Project.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    created_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    created_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    follow_up_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    follow_up_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    show_overdue = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    show_active_only = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    lead_due_date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    lead_due_date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )


class LeadConvertForm(forms.Form):
    """Form for converting lead to client"""
    unit = forms.ModelChoiceField(
        queryset=ProjectUnit.objects.filter(status='available'),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Enter conversion notes'
        })
    )

    def __init__(self, *args, **kwargs):
        self.lead = kwargs.pop('lead', None)
        super().__init__(*args, **kwargs)

        if self.lead and self.lead.interested_in:
            self.fields['unit'].queryset = ProjectUnit.objects.filter(
                project=self.lead.interested_in,
                status='available'
            )


class LeadBulkAssignForm(forms.Form):
    """Form for bulk assigning leads"""
    assigned_to = forms.ModelChoiceField(
        queryset=CustomUser.objects.filter(is_sales=True, is_active_employee=True),
        required=True,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    assigned_team = forms.ModelChoiceField(
        queryset=SalesTeam.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    update_followup_date = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )

    follow_up_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tomorrow = timezone.now().date() + timedelta(days=1)
        self.initial['follow_up_date'] = tomorrow


class TaskExpenseForm(forms.ModelForm):
    class Meta:
        model = TaskExpense
        fields = ['name', 'description', 'category', 'amount', 'date', 'receipt_image']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Expense name'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'step': '0.01'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].widget.attrs.update({'min': '0', 'step': '0.01'})


class UserProfileUpdateForm(forms.ModelForm):
    """Form for users to update their own profile (limited fields)"""

    class Meta:
        model = CustomUser
        fields = [
            'profile_picture',
            'first_name',
            'last_name',
            'grand_father_name',
            'gender',
            'contact',
            'secondary_phone',
            'whatsapp_number',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'postal_code',
            'country',
            'emergency_contact',
            'emergency_details',
            'cv',
        ]
        widgets = {
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'emergency_details': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Set field attributes
        self.fields['profile_picture'].widget.attrs.update({
            'class': 'form-control',
            'accept': 'image/*'
        })

        self.fields['cv'].widget.attrs.update({
            'class': 'form-control',
            'accept': '.pdf,.doc,.docx'
        })

        self.fields['cv'].validators.append(
            FileExtensionValidator(['pdf', 'doc', 'docx'], 'Only PDF, DOC, and DOCX files are allowed.')
        )

        # Make some fields required
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['contact'].required = True

    def clean(self):
        cleaned_data = super().clean()

        # Ensure users can't change sensitive fields
        if self.instance and self.user:
            # Prevent changing email/username if not admin
            if not self.user.has_perm('auth.change_user'):
                # These fields should not be editable by regular users
                prohibited_fields = [
                    'email', 'username', 'is_active', 'is_staff', 'is_superuser',
                    'is_client', 'is_sales', 'is_salesagent', 'is_active_employee',
                    'position', 'salary', 'contract_type', 'contract_notes',
                    'start_date', 'working_hours_per_day', 'working_days_per_week',
                ]

                for field in prohibited_fields:
                    if hasattr(self.instance, field):
                        original_value = getattr(self.instance, field)
                        # If form has this field (shouldn't happen), reset it
                        if field in self.fields:
                            cleaned_data[field] = original_value

        return cleaned_data


class AdminUserUpdateForm(forms.ModelForm):
    """Form for administrators to update any user (all fields)"""

    class Meta:
        model = CustomUser
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Group fields by category for better organization
        self.fieldsets = [
            {
                'name': 'Basic Information',
                'fields': [
                    'username', 'email', 'first_name', 'last_name', 'grand_father_name',
                    'gender', 'profile_picture'
                ]
            },
            {
                'name': 'Employment Information',
                'fields': [
                    'position', 'salary', 'is_sales', 'is_salesagent',
                    'is_active_employee', 'start_date', 'contract_type',
                    'contract_notes'
                ]
            },
            {
                'name': 'Contact Information',
                'fields': [
                    'contact', 'secondary_phone', 'whatsapp_number',
                    'location'
                ]
            },
            {
                'name': 'Address Information',
                'fields': [
                    'address_line1', 'address_line2', 'city',
                    'state', 'postal_code', 'country'
                ]
            },
            {
                'name': 'Emergency Contact',
                'fields': ['emergency_contact', 'emergency_details']
            },
            {
                'name': 'Documents',
                'fields': ['cv']
            },
            {
                'name': 'Account Settings',
                'fields': [
                    'is_active', 'is_staff', 'is_superuser',
                    'groups', 'user_permissions'
                ]
            }
        ]


class AddNewClientForm(UserCreationForm):
    # Add confirm password field
    password2 = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text="Enter the same password as above, for verification."
    )

    # Terms agreement (optional for admin registration)
    agree_terms = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        label="Client agrees to terms and conditions"
    )

    # Add client-specific fields not in the Meta
    client_category = forms.ChoiceField(
        choices=[('individual', 'Individual'), ('corporate', 'Corporate'),
                 ('vip', 'VIP'), ('regular', 'Regular')],
        initial='individual',
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )

    client_status = forms.ChoiceField(
        choices=[('active', 'Active'), ('inactive', 'Inactive'),
                 ('suspended', 'Suspended'), ('blacklisted', 'Blacklisted')],
        initial='active',
        widget=forms.Select(attrs={'class': 'form-select'}),
        required=False
    )

    client_notes = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        required=False
    )

    class Meta:
        model = CustomUser
        fields = [
            # Account Information
            'username', 'email', 'password1', 'password2',

            # Personal Information
            'first_name', 'last_name', 'grand_father_name', 'gender',

            # Contact Information
            'contact', 'secondary_phone', 'whatsapp_number',

            # Address
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country',

            # Client Details
            'date_of_birth', 'nationality', 'occupation', 'employer',

            # Identification
            'id_type', 'id_number', 'id_expiry_date',

            # Preferences
            'preferred_contact_method',

            # Referral
            'referred_by', 'referral_code',

            # Client-specific fields
            'client_category', 'client_status', 'client_notes',

            # Company Information (for corporate clients)
            'company_name', 'company_registration_number', 'company_tax_number', 'company_website',

            # Terms
            'agree_terms'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'id_expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'your@email.com'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'grand_father_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Grand Father Name'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'contact': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+251 91 234 5678'}),
            'secondary_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'address_line1': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Street Address'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Apt, Suite, etc.'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State/Province'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Postal Code'}),
            'country': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Country'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nationality'}),
            'occupation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your Occupation'}),
            'employer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Employer/Business'}),
            'id_type': forms.Select(attrs={'class': 'form-select'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'ID/Passport Number'}),
            'preferred_contact_method': forms.Select(attrs={'class': 'form-select'}),
            'referred_by': forms.Select(attrs={'class': 'form-select'}),
            'referral_code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Optional'}),
            'company_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Company Name'}),
            'company_registration_number': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Registration Number'}),
            'company_tax_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tax Number'}),
            'company_website': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://example.com'}),
            'client_notes': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Additional notes about the client...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Set all fields as not required by default except essential ones
        required_fields = ['username', 'email', 'password1', 'password2', 'first_name', 'last_name']
        for field in self.fields:
            if field not in required_fields:
                self.fields[field].required = False

        # Custom labels and help text
        self.fields['username'].label = "Username *"
        self.fields['email'].label = "Email Address *"
        self.fields['first_name'].label = "First Name *"
        self.fields['last_name'].label = "Last Name *"
        self.fields['password1'].label = "Password *"
        self.fields['password2'].label = "Confirm Password *"

        # Client-specific field labels
        self.fields['client_category'].label = "Client Category"
        self.fields['client_status'].label = "Client Status"
        self.fields['client_notes'].label = "Client Notes"

        # Filter referred_by to only show active clients
        self.fields['referred_by'].queryset = CustomUser.objects.filter(
            is_client=True,
            is_active=True
        ).order_by('first_name', 'last_name')
        self.fields['referred_by'].empty_label = "Select if referred by existing client"

        # Add placeholders and help text
        self.fields['username'].help_text = "Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only."
        self.fields['email'].help_text = "Required. Important notifications will be sent to this email."
        self.fields['password1'].help_text = "Password must contain at least 8 characters."
        self.fields['referral_code'].help_text = "Leave blank to generate automatically"
        self.fields['agree_terms'].help_text = "Check if client agrees to terms and conditions"

        # Remove the confirm password field from UserCreationForm
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email')
        username = cleaned_data.get('username')

        # Check if email already exists
        if email and CustomUser.objects.filter(email=email).exists():
            self.add_error('email', 'This email is already registered.')

        # Check if username already exists
        if username and CustomUser.objects.filter(username=username).exists():
            self.add_error('username', 'This username is already taken.')

        # Check password match
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            self.add_error('password2', "Passwords don't match")

        return cleaned_data

    def save(self, commit=True):
        # Call the parent save method to get the user instance
        user = super().save(commit=False)

        # Set client-specific fields
        user.is_client = True
        user.is_active = True  # Auto-activate clients

        # Get client-specific fields from form data
        user.client_status = self.cleaned_data.get('client_status', 'active')
        user.client_category = self.cleaned_data.get('client_category', 'individual')
        user.client_notes = self.cleaned_data.get('client_notes', '')

        # If no username provided, use email as username
        if not user.username and user.email:
            user.username = user.email

        # Generate referral code if not provided
        if not user.referral_code:
            import uuid
            user.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        if commit:
            user.save()

        return user


class UpdateClientForm(forms.ModelForm):
    """Form for updating existing client information"""

    class Meta:
        model = CustomUser
        fields = [
            # Account Information
            'username', 'email',

            # Personal Information
            'first_name', 'last_name', 'grand_father_name', 'gender',
            'profile_picture',

            # Contact Information
            'contact', 'secondary_phone', 'whatsapp_number',

            # Address
            'address_line1', 'address_line2', 'city', 'state',
            'postal_code', 'country',

            # Client Details
            'date_of_birth', 'nationality', 'occupation', 'employer',

            # Identification
            'id_type', 'id_number', 'id_expiry_date',
            'id_document',

            # Preferences
            'preferred_contact_method',

            # Referral
            'referred_by', 'referral_code',

            # Client Management
            'client_category', 'client_status', 'client_notes',

            # Company Information
            'company_name', 'company_registration_number',
            'company_tax_number', 'company_website',

            # Documents
            'client_contract', 'other_documents',

            # Account Status
            'is_active'
        ]
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'id_expiry_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'grand_father_name': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'contact': forms.TextInput(attrs={'class': 'form-control'}),
            'secondary_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line1': forms.TextInput(attrs={'class': 'form-control'}),
            'address_line2': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-control'}),
            'country': forms.TextInput(attrs={'class': 'form-control'}),
            'nationality': forms.TextInput(attrs={'class': 'form-control'}),
            'occupation': forms.TextInput(attrs={'class': 'form-control'}),
            'employer': forms.TextInput(attrs={'class': 'form-control'}),
            'id_type': forms.Select(attrs={'class': 'form-select'}),
            'id_number': forms.TextInput(attrs={'class': 'form-control'}),
            'preferred_contact_method': forms.Select(attrs={'class': 'form-select'}),
            'referred_by': forms.Select(attrs={'class': 'form-select'}),
            'referral_code': forms.TextInput(attrs={'class': 'form-control'}),
            'company_name': forms.TextInput(attrs={'class': 'form-control'}),
            'company_registration_number': forms.TextInput(attrs={'class': 'form-control'}),
            'company_tax_number': forms.TextInput(attrs={'class': 'form-control'}),
            'company_website': forms.URLInput(attrs={'class': 'form-control'}),
            'client_category': forms.Select(attrs={'class': 'form-select'}),
            'client_status': forms.Select(attrs={'class': 'form-select'}),
            'client_notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'id_document': forms.FileInput(attrs={'class': 'form-control'}),
            'client_contract': forms.FileInput(attrs={'class': 'form-control'}),
            'other_documents': forms.FileInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Make all fields optional for partial updates
        for field in self.fields:
            self.fields[field].required = False

        # Set custom labels
        self.fields['is_active'].label = "Account Active"

        # Filter referred_by to only show active clients (excluding current client)
        if self.instance.pk:
            self.fields['referred_by'].queryset = CustomUser.objects.filter(
                is_client=True,
                is_active=True
            ).exclude(pk=self.instance.pk).order_by('first_name', 'last_name')
        else:
            self.fields['referred_by'].queryset = CustomUser.objects.filter(
                is_client=True,
                is_active=True
            ).order_by('first_name', 'last_name')

        self.fields['referred_by'].empty_label = "Select if referred by existing client"

        # Add help text for optional fields
        self.fields['profile_picture'].help_text = "Optional. JPG, PNG or GIF. Max 5MB."
        self.fields['id_document'].help_text = "Upload ID document (optional)"
        self.fields['client_contract'].help_text = "Upload client contract (optional)"
        self.fields['other_documents'].help_text = "Upload other documents (optional)"
        self.fields['referral_code'].help_text = "Auto-generated if left blank"

        # Add form-control class to all fields
        for field_name, field in self.fields.items():
            if field_name not in ['is_active']:
                if 'class' not in field.widget.attrs:
                    field.widget.attrs['class'] = 'form-control'
                elif 'form-control' not in field.widget.attrs['class']:
                    field.widget.attrs['class'] += ' form-control'

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check if email already exists (excluding current user)
            qs = CustomUser.objects.filter(email=email)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('This email is already registered.')
        return email

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            # Check if username already exists (excluding current user)
            qs = CustomUser.objects.filter(username=username)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('This username is already taken.')
        return username

    def save(self, commit=True):
        client = super().save(commit=False)

        # Ensure client flag is set
        client.is_client = True

        # Generate referral code if not set
        if not client.referral_code:
            import uuid
            client.referral_code = f"CLIENT-{uuid.uuid4().hex[:8].upper()}"

        if commit:
            client.save()
            self.save_m2m()

        return client
