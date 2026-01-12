# estate/templatetags/unit_tags.py
from django import template
from django.utils.html import format_html
import re
from decimal import Decimal

register = template.Library()


@register.filter
def payment_request_status_badge(status):
    """Return Bootstrap badge class for payment request status"""
    badge_classes = {
        'draft': 'secondary',
        'pending': 'warning',
        'sent': 'info',
        'partially_paid': 'warning',
        'paid': 'success',
        'overdue': 'danger',
        'cancelled': 'secondary',
    }
    return badge_classes.get(status, 'secondary')


@register.filter
def youtube_id(url):
    """Extract YouTube video ID from URL"""
    if not url:
        return ''
    # Different patterns for YouTube URLs
    patterns = [
        r'(?:youtube\.com\/watch\?v=)([^&\?\/]+)',
        r'(?:youtube\.com\/embed\/)([^&\?\/]+)',
        r'(?:youtube\.com\/v\/)([^&\?\/]+)',
        r'(?:youtu\.be\/)([^&\?\/]+)',
        r'(?:youtube\.com\/.*[?&]v=)([^&\?\/]+)'
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return ''


@register.filter
def vimeo_id(url):
    """Extract Vimeo video ID from URL"""
    if not url:
        return ''
    patterns = [
        r'vimeo\.com\/(\d+)',
        r'vimeo\.com\/video\/(\d+)',
        r'vimeo\.com\/channels\/[^\/]+\/(\d+)',
        r'vimeo\.com\/groups\/[^\/]+\/videos\/(\d+)'
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return ''


@register.filter
def format_file_size(bytes_value):
    """Format bytes to human readable file size"""
    if not bytes_value:
        return "0 Bytes"

    try:
        bytes_value = int(bytes_value)
    except (ValueError, TypeError):
        return "0 Bytes"

    for unit in ['Bytes', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f} {unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f} PB"


@register.filter
def file_icon(filename):
    """Get FontAwesome icon for file type"""
    if not filename:
        return 'fas fa-file'

    filename = filename.lower()

    # Image files
    if any(filename.endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg']):
        return 'fas fa-file-image'

    # PDF files
    elif filename.endswith('.pdf'):
        return 'fas fa-file-pdf'

    # Word documents
    elif any(filename.endswith(ext) for ext in ['.doc', '.docx', '.odt']):
        return 'fas fa-file-word'

    # Excel files
    elif any(filename.endswith(ext) for ext in ['.xls', '.xlsx', '.csv', '.ods']):
        return 'fas fa-file-excel'

    # PowerPoint files
    elif any(filename.endswith(ext) for ext in ['.ppt', '.pptx', '.odp']):
        return 'fas fa-file-powerpoint'

    # Archive files
    elif any(filename.endswith(ext) for ext in ['.zip', '.rar', '.7z', '.tar', '.gz']):
        return 'fas fa-file-archive'

    # Video files
    elif any(filename.endswith(ext) for ext in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv']):
        return 'fas fa-file-video'

    # Audio files
    elif any(filename.endswith(ext) for ext in ['.mp3', '.wav', '.ogg', '.m4a']):
        return 'fas fa-file-audio'

    # Code files
    elif any(filename.endswith(ext) for ext in ['.py', '.js', '.html', '.css', '.php', '.java', '.cpp']):
        return 'fas fa-file-code'

    # Default file icon
    else:
        return 'fas fa-file'


@register.filter
def truncate_filename(filename, length=20):
    """Truncate filename with ellipsis"""
    if not filename:
        return ''

    if len(filename) <= length:
        return filename

    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
    if ext:
        truncated_name = name[:length - 4] + '...'
        return f"{truncated_name}.{ext}"
    else:
        return filename[:length - 3] + '...'


@register.filter
def get_media_type_icon(media_type):
    """Get icon for media type"""
    icons = {
        'photo': 'fas fa-camera',
        'video': 'fas fa-video',
        'document': 'fas fa-file-alt',
        'floor_plan': 'fas fa-layer-group',
        'other': 'fas fa-file'
    }
    return icons.get(media_type, 'fas fa-file')


@register.filter
def media_preview_url(media_item):
    """Get preview URL for media item"""
    if media_item.media_type == 'photo' and media_item.image:
        return media_item.image.url
    elif media_item.media_type == 'video' and 'youtube' in media_item.video_url:
        video_id = youtube_id(media_item.video_url)
        return f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"
    elif media_item.media_type == 'document' and media_item.file:
        # For documents, return a generic icon
        return None
    return None


@register.simple_tag
def get_payment_request_summary(manual_payment_requests):
    """Get summary of payment requests"""
    if not manual_payment_requests:
        return {
            'total': 0,
            'pending': 0,
            'sent': 0,
            'paid': 0,
            'overdue': 0,
            'total_amount': Decimal('0'),
            'outstanding_amount': Decimal('0'),
        }

    total = manual_payment_requests.count()
    pending = manual_payment_requests.filter(status='pending').count()
    sent = manual_payment_requests.filter(status='sent').count()
    paid = manual_payment_requests.filter(status='paid').count()
    overdue = manual_payment_requests.filter(status='overdue').count()

    total_amount = sum(req.amount for req in manual_payment_requests)
    outstanding_amount = sum(req.outstanding_amount for req in manual_payment_requests)

    return {
        'total': total,
        'pending': pending,
        'sent': sent,
        'paid': paid,
        'overdue': overdue,
        'total_amount': total_amount,
        'outstanding_amount': outstanding_amount,
    }


@register.filter
def payment_type_badge(payment_type):
    """Return badge class for payment type"""
    badge_classes = {
        'advance': 'info',
        'stage': 'primary',
        'milestone': 'warning',
        'final': 'success',
        'extra': 'secondary',
        'penalty': 'danger',
        'other': 'dark',
    }
    return badge_classes.get(payment_type, 'secondary')


@register.filter
def is_overdue_payment(due_date):
    """Check if payment is overdue"""
    from django.utils import timezone
    if not due_date:
        return False
    return due_date < timezone.now().date()


@register.filter
def days_until_due(due_date):
    """Calculate days until due date"""
    from django.utils import timezone
    if not due_date:
        return 0
    today = timezone.now().date()
    delta = (due_date - today).days
    return delta if delta > 0 else 0


@register.filter
def format_payment_date(due_date):
    """Format payment due date with relative time"""
    from django.utils import timezone
    from datetime import timedelta

    if not due_date:
        return "Not set"

    today = timezone.now().date()

    if due_date == today:
        return "Today"
    elif due_date == today + timedelta(days=1):
        return "Tomorrow"
    elif due_date < today:
        days_overdue = (today - due_date).days
        return f"{days_overdue} day{'s' if days_overdue != 1 else ''} overdue"
    else:
        days_until = (due_date - today).days
        return f"In {days_until} day{'s' if days_until != 1 else ''}"


@register.simple_tag
def calculate_remaining_payments(unit, manual_payment_requests):
    """Calculate remaining payments for unit"""
    total_paid = unit.total_paid or Decimal('0')
    total_due = unit.base_price or Decimal('0')
    remaining = total_due - total_paid

    # Calculate from pending payment requests
    pending_requests = manual_payment_requests.filter(status__in=['draft', 'pending', 'sent'])
    pending_amount = sum(req.outstanding_amount for req in pending_requests)

    return {
        'remaining_total': remaining,
        'pending_requests': pending_requests.count(),
        'pending_amount': pending_amount,
        'available_credit': remaining - pending_amount,
    }


@register.filter
def get_file_extension(filename):
    """Get file extension from filename"""
    if not filename:
        return ''
    return filename.split('.')[-1].upper() if '.' in filename else ''


@register.filter
def is_image_file(filename):
    """Check if file is an image"""
    if not filename:
        return False
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.tiff']
    return any(filename.lower().endswith(ext) for ext in image_extensions)


@register.filter
def is_document_file(filename):
    """Check if file is a document"""
    if not filename:
        return False
    doc_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt', '.xls', '.xlsx', '.ppt', '.pptx']
    return any(filename.lower().endswith(ext) for ext in doc_extensions)


@register.filter
def is_video_file(filename):
    """Check if file is a video"""
    if not filename:
        return False
    video_extensions = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv', '.webm']
    return any(filename.lower().endswith(ext) for ext in video_extensions)


@register.simple_tag
def get_media_statistics(media_queryset):
    """Get statistics for media items"""
    if not media_queryset:
        return {
            'total': 0,
            'photos': 0,
            'videos': 0,
            'documents': 0,
            'floor_plans': 0,
            'featured': 0,
        }

    total = media_queryset.count()
    photos = media_queryset.filter(media_type='photo').count()
    videos = media_queryset.filter(media_type='video').count()
    documents = media_queryset.filter(media_type='document').count()
    floor_plans = media_queryset.filter(is_floor_plan=True).count()
    featured = media_queryset.filter(is_featured=True).count()

    return {
        'total': total,
        'photos': photos,
        'videos': videos,
        'documents': documents,
        'floor_plans': floor_plans,
        'featured': featured,
    }


@register.filter
def safe_attr(obj, attr_name, default=''):
    """Safely get attribute from object"""
    try:
        return getattr(obj, attr_name, default)
    except:
        return default


@register.filter
def format_decimal(value, places=2):
    """Format decimal value with specified decimal places"""
    try:
        return f"{Decimal(str(value)):.{places}f}"
    except:
        return f"0.{'0' * places}"


@register.filter
def multiply_decimal(value, multiplier):
    """Multiply decimal values"""
    try:
        return Decimal(str(value)) * Decimal(str(multiplier))
    except:
        return Decimal('0')


@register.filter
def calculate_price_per_sqft(base_price, area_sqft):
    """Calculate price per square foot"""
    try:
        if area_sqft and area_sqft > 0:
            return Decimal(str(base_price)) / Decimal(str(area_sqft))
        return Decimal('0')
    except:
        return Decimal('0')