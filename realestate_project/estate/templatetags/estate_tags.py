from decimal import Decimal, InvalidOperation

from django import template
from django.contrib.auth.models import Group
from django.db.models import Sum
from .. import models
from ..models import Project, ProjectTask, ProjectUnit, CustomUser
from django import template
from django.utils import timezone
from datetime import date, datetime, timedelta
from decimal import Decimal
register = template.Library()


@register.filter(name='has_group')
def has_group(user, group_name):
    """
    Check if user belongs to a specific group
    Usage: {% if request.user|has_group:"Manager" %}
    """
    if user.is_authenticated:
        return user.groups.filter(name=group_name).exists()
    return False


@register.filter
def get_item(dictionary, key):
    """
    Get item from dictionary
    Usage: {{ my_dict|get_item:key }}
    """
    return dictionary.get(key)


@register.simple_tag
def get_project_count(status=None):
    """
    Get count of projects with optional status filter
    Usage: {% get_project_count "active" as active_count %}
    """
    queryset = Project.objects.filter(is_active=True)
    if status:
        queryset = queryset.filter(status=status)
    return queryset.count()


@register.simple_tag
def get_user_tasks_count(user, status_filter='all'):
    """
    Get count of tasks assigned to a user with optional status filter
    Usage: {% get_user_tasks_count request.user as my_tasks %}
           {% get_user_tasks_count request.user 'in_progress' as in_progress_tasks %}
    """
    if not user or not user.is_authenticated:
        return 0

    queryset = ProjectTask.objects.filter(assigned_to=user)

    if status_filter == 'in_progress':
        queryset = queryset.filter(status__in=['not_started', 'in_progress'])
    elif status_filter == 'completed':
        queryset = queryset.filter(status='completed')
    elif status_filter == 'overdue':
        from django.utils import timezone
        today = timezone.now().date()
        queryset = queryset.filter(
            status__in=['not_started', 'in_progress'],
            expected_completion_date__lt=today
        )

    return queryset.count()


@register.simple_tag(takes_context=True)
def get_user_tasks(context, status_filter='all'):
    """
    Get tasks for the current user with optional status filter
    Usage: {% get_user_tasks 'in_progress' as my_tasks %}
    """
    request = context.get('request')
    if not request or not request.user.is_authenticated:
        return 0

    queryset = ProjectTask.objects.filter(assigned_to=request.user)

    if status_filter == 'in_progress':
        queryset = queryset.filter(status__in=['not_started', 'in_progress'])
    elif status_filter == 'completed':
        queryset = queryset.filter(status='completed')
    elif status_filter == 'overdue':
        from django.utils import timezone
        today = timezone.now().date()
        queryset = queryset.filter(
            status__in=['not_started', 'in_progress'],
            expected_completion_date__lt=today
        )

    return queryset.count()

@register.filter
def safe_days_late(actual_date, expected_date):
    """Safe version of days_late with error handling"""
    try:
        if not actual_date or not expected_date:
            return 0

        # Handle both date and datetime objects
        if hasattr(actual_date, 'date'):
            actual_date = actual_date.date()
        if hasattr(expected_date, 'date'):
            expected_date = expected_date.date()

        # Ensure they are date objects
        if not isinstance(actual_date, date) or not isinstance(expected_date, date):
            return 0

        if actual_date <= expected_date:
            return 0
        return (actual_date - expected_date).days
    except (TypeError, AttributeError):
        return 0


@register.filter
def safe_days_overdue(value):
    """Safe version of days_overdue with error handling"""
    try:
        if not value:
            return 0

        # Handle both date and datetime objects
        if hasattr(value, 'date'):
            value = value.date()

        # Ensure it's a date object
        if not isinstance(value, date):
            return 0

        today = timezone.now().date()
        if value >= today:
            return 0
        return (today - value).days
    except (TypeError, AttributeError):
        return 0

@register.filter
def progress_color(progress):
    """
    Return CSS class based on progress percentage
    Usage: class="progress-bar bg-{{ progress|progress_color }}"
    """
    if progress < 30:
        return 'danger'
    elif progress < 70:
        return 'warning'
    else:
        return 'success'


@register.filter
def budget_status(spent, allocated):
    """
    Return budget status based on spent vs allocated
    Usage: {{ task.consumed_budget|budget_status:task.allocated_budget }}
    """
    if allocated == 0:
        return 'good'

    percentage = (spent / allocated) * 100
    if percentage > 100:
        return 'overrun'
    elif percentage > 90:
        return 'warning'
    else:
        return 'good'


@register.filter
def format_currency(value):
    """Format decimal as currency"""
    if value is None:
        return "$0.00"
    try:
        return f"${float(value):,.2f}"
    except (ValueError, TypeError):
        return "$0.00"


@register.filter
def days_remaining(value):
    """Calculate days remaining until a date"""
    if not value:
        return 0
    today = timezone.now().date()
    if isinstance(value, datetime):
        value = value.date()
    remaining = (value - today).days
    return max(0, remaining)


@register.filter
def truncate_chars(value, max_length):
    """
    Truncate string to specified length
    Usage: {{ project.description|truncate_chars:100 }}
    """
    if len(value) <= max_length:
        return value
    return value[:max_length] + '...'


@register.simple_tag
def get_notification_count(user):
    """
    Get count of notifications for user
    Usage: {% get_notification_count request.user as notification_count %}
    """
    if not user.is_authenticated:
        return 0

    # This is a placeholder - implement your notification logic here
    try:
        # Count overdue tasks
        from django.utils import timezone
        overdue_count = ProjectTask.objects.filter(
            assigned_to=user,
            expected_completion_date__lt=timezone.now().date(),
            status__in=['not_started', 'in_progress']
        ).count()

        # Add budget alerts
        budget_alerts = Project.objects.filter(
            is_active=True,
            spent_budget__gt=models.F('allocated_budget')
        ).count()

        return overdue_count + budget_alerts
    except:
        return 0


@register.simple_tag(takes_context=True)
def is_active_page(context, url_name):
    """
    Check if current page matches given URL name for active navigation
    Usage: {% is_active_page request "dashboard" as is_active %}
    """
    request = context.get('request')
    if request:
        current_url_name = request.resolver_match.url_name
        return current_url_name == url_name
    return False


@register.filter
def humanize_time(value):
    """
    Humanize datetime
    Usage: {{ task.created_at|humanize_time }}
    """
    from django.contrib.humanize.templatetags.humanize import naturaltime
    return naturaltime(value)


# Add this to your estate_tags.py file
# Add these to your estate_tags.py file

@register.filter(name='format_phone')
def format_phone(phone_number):
    """
    Format phone number for display
    Usage: {{ user.contact|format_phone }}
    """
    if not phone_number:
        return ''

    # Remove all non-digit characters
    digits = ''.join(filter(str.isdigit, str(phone_number)))

    if len(digits) == 10:
        # Format as (123) 456-7890
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 12 and digits.startswith('251'):
        # Format Ethiopian number: +251 91 234 5678
        return f"+251 {digits[3:5]} {digits[5:8]} {digits[8:]}"
    elif len(digits) == 9:
        # Format as 091 234 5678 (Ethiopian mobile)
        return f"{digits[:3]} {digits[3:6]} {digits[6:]}"
    else:
        # Return as is if doesn't match expected formats
        return phone_number


@register.filter(name='format_date')
def format_date(value, format_string="M d, Y"):
    """
    Format date using Django's date filter with custom defaults
    Usage: {{ project.start_date|format_date }}
           {{ project.start_date|format_date:"F j, Y" }}
    """
    if not value:
        return ''

    from django.template.defaultfilters import date
    return date(value, format_string)


# estate_tags.py - Update relative_date filter

@register.filter(name='relative_date')
def relative_date(value):
    """
    Show relative time (e.g., "2 days ago", "in 3 weeks")
    Usage: {{ user.start_date|relative_date }}
    """
    if not value:
        return ''

    from datetime import datetime, date
    from django.utils import timezone

    # Get today's date
    today = timezone.now().date() if hasattr(timezone, 'now') else date.today()

    # Convert value to date if it's a datetime
    if isinstance(value, datetime):
        value_date = value.date()
    elif isinstance(value, date):
        value_date = value
    else:
        # Try to parse if it's a string
        try:
            value_date = datetime.strptime(str(value), '%Y-%m-%d').date()
        except:
            return str(value)

    delta = value_date - today
    days = delta.days

    if days == 0:
        return "Today"
    elif days == 1:
        return "Tomorrow"
    elif days == -1:
        return "Yesterday"
    elif days > 0:
        if days < 7:
            return f"In {days} day{'s' if days > 1 else ''}"
        elif days < 30:
            weeks = days // 7
            return f"In {weeks} week{'s' if weeks > 1 else ''}"
        else:
            months = days // 30
            if months < 12:
                return f"In {months} month{'s' if months > 1 else ''}"
            else:
                years = days // 365
                return f"In {years} year{'s' if years > 1 else ''}"
    else:
        days = abs(days)
        if days < 7:
            return f"{days} day{'s' if days > 1 else ''} ago"
        elif days < 30:
            weeks = days // 7
            return f"{weeks} week{'s' if weeks > 1 else ''} ago"
        else:
            months = days // 30
            if months < 12:
                return f"{months} month{'s' if months > 1 else ''} ago"
            else:
                years = days // 365
                return f"{years} year{'s' if years > 1 else ''} ago"


@register.filter(name='short_date')
def short_date(value):
    """
    Short date format (e.g., "Jan 15", "Dec 3, 2024")
    Usage: {{ user.start_date|short_date }}
    """
    if not value:
        return ''

    from datetime import date
    today = date.today()

    if isinstance(value, date):
        if value.year == today.year:
            return value.strftime("%b %d")  # Jan 15
        else:
            return value.strftime("%b %d, %Y")  # Jan 15, 2024
    return str(value)


@register.filter(name='date_range')
def date_range(start_date, end_date):
    """
    Format date range (e.g., "Jan 15 - Feb 20, 2024")
    Usage: {{ project.start_date|date_range:project.end_date }}
    """
    if not start_date:
        return ''

    from datetime import date

    if isinstance(start_date, date):
        start_str = start_date.strftime("%b %d")

        if not end_date:
            return start_str

        if isinstance(end_date, date):
            if start_date.year == end_date.year:
                if start_date.month == end_date.month:
                    return f"{start_date.strftime('%b %d')}-{end_date.day}, {start_date.year}"
                else:
                    return f"{start_date.strftime('%b %d')} - {end_date.strftime('%b %d')}, {start_date.year}"
            else:
                return f"{start_date.strftime('%b %d, %Y')} - {end_date.strftime('%b %d, %Y')}"

    return f"{start_date} - {end_date}"


@register.filter(name='is_past_due')
def is_past_due(value):
    """
    Check if a date is past due
    Usage: {% if task.due_date|is_past_due %}class="text-danger"{% endif %}
    """
    if not value:
        return False

    from datetime import date
    today = date.today()

    if isinstance(value, date):
        return value < today
    return False


@register.filter(name='age')
def age(value):
    """
    Calculate age in years from birth date
    Usage: {{ user.birth_date|age }}
    """
    if not value:
        return ''

    from datetime import date
    today = date.today()

    if isinstance(value, date):
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        return age
    return ''


@register.filter(name='duration_days')
def duration_days(start_date, end_date):
    """
    Calculate duration in days between two dates
    Usage: {{ project.start_date|duration_days:project.end_date }}
    """
    if not start_date or not end_date:
        return ''

    from datetime import date

    if isinstance(start_date, date) and isinstance(end_date, date):
        delta = end_date - start_date
        days = delta.days
        return f"{days} day{'s' if days != 1 else ''}"

    return ''


@register.filter(name='weekday')
def weekday(value):
    """
    Get weekday name from date
    Usage: {{ meeting.date|weekday }}
    """
    if not value:
        return ''

    from datetime import date

    if isinstance(value, date):
        weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return weekdays[value.weekday()]

    return ''


@register.filter(name='quarter')
def quarter(value):
    """
    Get quarter of the year from date
    Usage: {{ report.date|quarter }} -> Q1 2024
    """
    if not value:
        return ''

    from datetime import date

    if isinstance(value, date):
        q = (value.month - 1) // 3 + 1
        return f"Q{q} {value.year}"

    return ''


@register.filter
def time_until(value):
    """Get human-readable time until a date"""
    if not value:
        return "N/A"

    today = timezone.now().date()
    if isinstance(value, datetime):
        value = value.date()

    days = (value - today).days

    if days == 0:
        return "Today"
    elif days == 1:
        return "Tomorrow"
    elif days > 0:
        return f"In {days} days"
    else:
        return f"{-days} days ago"

    return ''
@register.filter(name='multiply')
def multiply(value, arg):
    try:
        return Decimal(str(value)) * Decimal(str(arg))
    except (ValueError, TypeError, InvalidOperation):
        try:
            return float(value) * float(arg)
        except (ValueError, TypeError):
            return 0


@register.filter(name='divide')
def divide(value, arg):
    try:
        arg = Decimal(str(arg))
        if arg == 0:
            return 0
        return Decimal(str(value)) / arg
    except (ValueError, TypeError, InvalidOperation):
        return 0


@register.filter(name='add')
def add(value, arg):
    try:
        return Decimal(str(value)) + Decimal(str(arg))
    except (ValueError, TypeError, InvalidOperation):
        try:
            return float(value) + float(arg)
        except (ValueError, TypeError):
            return value


@register.filter(name='subtract')
def subtract(value, arg):
    """
    Subtract the argument from the value
    Usage: {{ total|subtract:discount }}
           {{ budget|subtract:expenses }}
           {{ unit.base_price|subtract:calculated_price }}
    """
    try:
        return Decimal(str(value)) - Decimal(str(arg))
    except (ValueError, TypeError, InvalidOperation):
        try:
            return float(value) - float(arg)
        except (ValueError, TypeError):
            return value


@register.filter(name='percentage')
def percentage(value, arg):
    try:
        if Decimal(str(arg)) == 0:
            return 0
        return (Decimal(str(value)) / Decimal(str(arg))) * 100
    except (ValueError, TypeError, InvalidOperation):
        return 0


@register.filter(name='format_salary')
def format_salary(value, currency='ETB'):
    try:
        amount = Decimal(str(value))
        return f"{currency} {amount:,.2f}"
    except (ValueError, TypeError, InvalidOperation):
        return f"{currency} 0.00"


# Your other filters remain the same...
@register.filter(name='calculate_annual_salary')
def calculate_annual_salary(value):
    try:
        monthly = Decimal(str(value))
        annual = monthly * 12
        return f"ETB {annual:,.2f}"
    except (ValueError, TypeError, InvalidOperation):
        return "ETB 0.00"


@register.filter(name='calculate_monthly_salary')
def calculate_monthly_salary(value):
    try:
        annual = Decimal(str(value))
        monthly = annual / 12
        return f"ETB {monthly:,.2f}"
    except (ValueError, TypeError, InvalidOperation):
        return "ETB 0.00"


@register.filter(name='calculate_weekly_hours')
def calculate_weekly_hours(user):
    try:
        if hasattr(user, 'working_hours_per_day') and hasattr(user, 'working_days_per_week'):
            weekly_hours = user.working_hours_per_day * user.working_days_per_week
            return f"{weekly_hours} hours/week"
    except (AttributeError, TypeError):
        pass
    return "Not specified"


@register.filter(name='calculate_monthly_hours')
def calculate_monthly_hours(user):
    try:
        if hasattr(user, 'working_hours_per_day') and hasattr(user, 'working_days_per_week'):
            weekly_hours = user.working_hours_per_day * user.working_days_per_week
            monthly_hours = weekly_hours * Decimal('4.33')
            return f"{monthly_hours:.1f} hours/month"
    except (AttributeError, TypeError):
        pass
    return "Not specified"


@register.filter(name='status_color')
def status_color(status):
    colors = {
        'available': '#28a745',
        'sold': '#dc3545',
        'reserved': '#ffc107',
        'rented': '#17a2b8',
        'under_construction': '#6c757d',
        'completed': '#007bff',
    }
    return colors.get(status, '#6c757d')


@register.filter(name='first_photo')
def first_photo(unit):
    try:
        return unit.media.filter(media_type='photo').first()
    except:
        return None


@register.filter(name='has_photos')
def has_photos(unit):
    try:
        return unit.media.filter(media_type='photo').exists()
    except:
        return False


# Add these new filters for unit dashboard
@register.filter(name='floor_color')
def floor_color(index):
    """
    Return color for floor chart based on index
    """
    colors = [
        '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
        '#9966FF', '#FF9F40', '#8AC926', '#1982C4',
        '#6A0572', '#AB83A1'
    ]
    return colors[index % len(colors)]


@register.filter(name='format_price')
def format_price(value):
    """
    Format price with commas and 2 decimal places
    """
    try:
        return f"${Decimal(str(value)):,.2f}"
    except (ValueError, TypeError, InvalidOperation):
        return "$0.00"


@register.filter(name='format_area')
def format_area(value):
    """
    Format area with commas
    """
    try:
        return f"{Decimal(str(value)):,.0f}"
    except (ValueError, TypeError, InvalidOperation):
        return "0"


@register.filter(name='get_media_count')
def get_media_count(unit, media_type=None):
    """
    Get media count for unit
    """
    try:
        if media_type:
            return unit.media.filter(media_type=media_type).count()
        return unit.media.count()
    except:
        return 0

# Add these filters at the top after your other filters
@register.filter(name='minus')
def minus(value, arg):
    """
    Subtract the argument from the value
    Usage: {{ total|minus:discount }}
    """
    try:
        return Decimal(str(value)) - Decimal(str(arg))
    except (ValueError, TypeError, InvalidOperation):
        try:
            return float(value) - float(arg)
        except (ValueError, TypeError):
            return value

@register.filter(name='absolute')
def absolute(value):
    """
    Get absolute value
    Usage: {{ difference|absolute }}
    """
    try:
        val = Decimal(str(value))
        return abs(val)
    except (ValueError, TypeError, InvalidOperation):
        try:
            return abs(float(value))
        except (ValueError, TypeError):
            return value


@register.filter
def intcomma(value):
    """Add commas to numbers"""
    try:
        return f"{int(value):,}"
    except (ValueError, TypeError):
        return "0"


# Add these new filters for unit calculations
@register.filter(name='calculate_unit_value')
def calculate_unit_value(unit):
    """
    Calculate unit value: price_per_spft * unit_area_sqft
    Usage: {{ unit|calculate_unit_value }}
    """
    try:
        if unit.unit_area_sqft and unit.price_per_spft:
            return unit.unit_area_sqft * unit.price_per_spft
        return Decimal('0.00')
    except:
        return Decimal('0.00')


@register.filter(name='unit_progress')
def unit_progress(unit):
    """
    Calculate unit payment progress including advance payments from ManualPaymentRequest
    Usage: {{ unit|unit_progress }}
    """
    try:
        if unit.base_price > 0:
            # Get total paid from ManualPaymentRequest records
            from ..models import ManualPaymentRequest
            total_collected = ManualPaymentRequest.objects.filter(
                unit=unit,
                status__in=['paid', 'partially_paid']
            ).aggregate(
                total=Sum('collected_amount')
            )['total'] or Decimal('0.00')
            
            # Use ManualPaymentRequest amounts if they exist, otherwise fall back to unit.total_paid
            # This prevents double counting when both systems track the same payments
            if total_collected > 0:
                total_amount = total_collected
            else:
                total_amount = unit.total_paid or Decimal('0.00')
            
            # Cap at 100% to avoid showing >100% progress
            progress = float((total_amount / unit.base_price) * 100)
            return min(progress, 100.0)  # Cap at 100%
        return 0
    except:
        return 0


@register.filter(name='payment_status_badge')
def payment_status_badge(status):
    """
    Return badge class for payment status
    Usage: {{ payment.status|payment_status_badge }}
    """
    badges = {
        'pending': 'warning',
        'processing': 'info',
        'completed': 'success',
        'overdue': 'danger',
        'cancelled': 'secondary'
    }
    return badges.get(status, 'secondary')


@register.filter(name='task_requires_payment')
def task_requires_payment(task):
    """
    Check if task requires payment trigger
    Usage: {% if task|task_requires_payment %}
    """
    return task.payment_trigger is not None


@register.simple_tag
def get_unit_stats(project=None):
    """
    Get unit statistics
    Usage: {% get_unit_stats project as stats %}
    """
    if project:
        units = project.units.all()
    else:
        units = ProjectUnit.objects.all()

    from django.db.models import Sum, F
    
    return {
        'total': units.count(),
        'available': units.filter(status='available').count(),
        'sold': units.filter(status='sold').count(),
        'reserved': units.filter(status='reserved').count(),
        'total_value': units.aggregate(total=Sum(F('unit_area_sqft') * F('price_per_spft')))['total'] or 0,
        'sold_value': units.filter(status='sold').aggregate(
            total=Sum(F('unit_area_sqft') * F('price_per_spft'))
        )['total'] or 0,  # This is potential value, not collected amount
    }


@register.filter(name='format_percentage')
def format_percentage(value):
    """
    Format as percentage
    Usage: {{ unit.sales_conversion|format_percentage }}
    """
    try:
        return f"{Decimal(str(value)):.1f}%"
    except:
        return "0%"


@register.filter
def days_overdue(value):
    """Calculate how many days overdue a date is (single argument version)"""
    if not value:
        return 0
    today = timezone.now().date()
    if isinstance(value, datetime):
        value = value.date()
    overdue = (today - value).days
    return max(0, overdue)


@register.filter
def days_late(actual_date, expected_date):
    """Calculate how many days late the actual completion is compared to expected"""
    if not actual_date or not expected_date:
        return 0
    if isinstance(actual_date, datetime):
        actual_date = actual_date.date()
    if isinstance(expected_date, datetime):
        expected_date = expected_date.date()

    if actual_date <= expected_date:
        return 0
    return (actual_date - expected_date).days

@register.simple_tag
def get_payment_summary(unit):
    """
    Get payment summary for unit
    Usage: {% get_payment_summary unit as summary %}
    """
    return {
        'total_paid': unit.total_paid or 0,
        'balance_due': unit.balance_due or 0,
        'advance_paid': unit.advance_paid,
        'payment_progress': unit.get_payment_progress(),
        'payment_schedule': unit.get_payment_schedule(),
    }


@register.filter
def recent_clients_with_schedules(user, limit=5):
    """Get recent clients with payment schedules"""
    # Get clients who have payment schedules created in the last 30 days
    thirty_days_ago = timezone.now() - timedelta(days=30)

    clients = CustomUser.objects.filter(
        is_client=True,
        is_active=True,
        payment_schedules__created_at__gte=thirty_days_ago
    ).distinct().order_by('-date_joined')[:limit]

    return clients


@register.filter(name='to_decimal')
def to_decimal(value):
    """
    Convert value to Decimal safely
    Usage: {{ value|to_decimal }}
    """
    try:
        return Decimal(str(value))
    except (ValueError, TypeError, InvalidOperation):
        return Decimal('0')


@register.filter
def embed_video_url(url):
    """Convert YouTube URL to embed URL"""
    if not url:
        return ''

    # Handle YouTube URLs
    youtube_regex = (
        r'(https?://)?(www\.)?'
        r'(youtube|youtu|youtube-nocookie)\.(com|be)/'
        r'(watch\?v=|embed/|v/|.+\?v=)?([^&=%\?]{11})'
    )

    match = re.match(youtube_regex, url)
    if match:
        video_id = match.group(6)
        return f'https://www.youtube.com/embed/{video_id}'

    # Handle Vimeo URLs
    vimeo_regex = r'(https?://)?(www\.)?vimeo\.com/(\d+)'
    match = re.match(vimeo_regex, url)
    if match:
        video_id = match.group(3)
        return f'https://player.vimeo.com/video/{video_id}'

    return url


@register.filter
def first_photo(unit):
    """Get first photo from unit media"""
    first = unit.media.filter(media_type='photo').first()
    return first if first else None


@register.filter
def success_rate_color(rate):
    """Return color class for success rate"""
    if rate >= 80:
        return 'success'
    elif rate >= 60:
        return 'info'
    elif rate >= 40:
        return 'warning'
    else:
        return 'danger'