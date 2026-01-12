from django import template
from django.db.models import Sum, Count
from decimal import Decimal

register = template.Library()


@register.simple_tag
def calculate_unit_financials(unit):
    """Calculate comprehensive financial data for unit"""
    try:
        # Get manual payment requests
        manual_requests = unit.manual_payment_requests.all()

        # Calculate totals from manual payments
        total_manual_requested = manual_requests.aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        total_manual_paid = manual_requests.aggregate(
            total=Sum('amount_paid')
        )['total'] or Decimal('0.00')

        total_manual_outstanding = manual_requests.aggregate(
            total=Sum('outstanding_amount')
        )['total'] or Decimal('0.00')

        # Get payment schedule totals
        payment_schedules = unit.payment_schedules.all()
        total_scheduled = payment_schedules.aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        total_scheduled_paid = payment_schedules.filter(
            status='paid'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        # Get payment requests from PaymentRequest model
        payment_requests = unit.payment_requests.all()
        total_payment_requests = payment_requests.aggregate(
            total=Sum('amount')
        )['total'] or Decimal('0.00')

        total_payment_requests_paid = payment_requests.filter(
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        # Calculate overall payment progress
        total_all_payments = unit.total_paid if hasattr(unit, 'total_paid') else Decimal('0.00')

        # Add manual payments to total paid
        total_all_paid = total_all_payments + total_manual_paid
        balance_due = unit.base_price - total_all_paid if unit.base_price else Decimal('0.00')

        # Calculate percentage progress
        if unit.base_price and unit.base_price > 0:
            payment_progress = (total_all_paid / unit.base_price) * 100
        else:
            payment_progress = 0

        return {
            'total_manual_requested': total_manual_requested,
            'total_manual_paid': total_manual_paid,
            'total_manual_outstanding': total_manual_outstanding,
            'total_scheduled': total_scheduled,
            'total_scheduled_paid': total_scheduled_paid,
            'total_payment_requests': total_payment_requests,
            'total_payment_requests_paid': total_payment_requests_paid,
            'total_all_paid': total_all_paid,
            'balance_due': balance_due,
            'payment_progress': payment_progress,
            'manual_requests_count': manual_requests.count(),
            'payment_schedules_count': payment_schedules.count(),
            'payment_requests_count': payment_requests.count(),
        }
    except Exception as e:
        # Return default values in case of error
        return {
            'total_manual_requested': Decimal('0.00'),
            'total_manual_paid': Decimal('0.00'),
            'total_manual_outstanding': Decimal('0.00'),
            'total_scheduled': Decimal('0.00'),
            'total_scheduled_paid': Decimal('0.00'),
            'total_payment_requests': Decimal('0.00'),
            'total_payment_requests_paid': Decimal('0.00'),
            'total_all_paid': Decimal('0.00'),
            'balance_due': unit.base_price if unit.base_price else Decimal('0.00'),
            'payment_progress': 0,
            'manual_requests_count': 0,
            'payment_schedules_count': 0,
            'payment_requests_count': 0,
        }


@register.simple_tag
def get_manual_payment_requests(unit):
    """Get manual payment requests for unit"""
    try:
        return unit.manual_payment_requests.all().order_by('payment_stage_number', '-created_at')
    except:
        return []


@register.simple_tag
def get_payment_schedules(unit):
    """Get payment schedules for unit"""
    try:
        return unit.payment_schedules.all().order_by('schedule_number')
    except:
        return []


@register.filter
def get_payment_status_class(status):
    """Get CSS class for payment status"""
    status_classes = {
        'draft': 'badge bg-secondary',
        'pending': 'badge bg-warning',
        'sent': 'badge bg-info',
        'partially_paid': 'badge bg-primary',
        'paid': 'badge bg-success',
        'overdue': 'badge bg-danger',
        'cancelled': 'badge bg-dark',
    }
    return status_classes.get(status, 'badge bg-secondary')


@register.filter
def get_payment_type_badge(payment_type):
    """Get badge class for payment type"""
    type_classes = {
        'advance': 'badge bg-primary',
        'stage': 'badge bg-info',
        'milestone': 'badge bg-warning',
        'final': 'badge bg-success',
        'extra': 'badge bg-secondary',
        'penalty': 'badge bg-danger',
        'other': 'badge bg-dark',
    }
    return type_classes.get(payment_type, 'badge bg-secondary')
@register.filter
def embed_video_url(url):
    """Convert YouTube URL to embed URL"""
    import re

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
def subtract(value, arg):
    """Subtract the arg from the value"""
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return value


@register.filter
def add(value, arg):
    """Add the arg to the value"""
    try:
        return float(value) + float(arg)
    except (ValueError, TypeError):
        try:
            return Decimal(value) + Decimal(arg)
        except:
            return value


@register.filter
def divide(value, arg):
    """Divide the value by the arg"""
    try:
        return float(value) / float(arg)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0

@register.filter
def multiply(value, arg):
    """Multiply the value by the arg"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0