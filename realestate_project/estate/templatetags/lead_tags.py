# estate/templatetags/lead_tags.py

from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter
def lead_status_color(status):
    """Return Bootstrap color class for lead status"""
    colors = {
        'new': 'info',
        'contacted': 'primary',
        'qualified': 'success',
        'proposal_sent': 'warning',
        'negotiation': 'warning',
        'won': 'success',
        'lost': 'danger',
        'on_hold': 'secondary',
        'unqualified': 'dark',
    }
    return colors.get(status, 'secondary')

@register.filter
def lead_priority_color(priority):
    """Return Bootstrap color class for lead priority"""
    colors = {
        'low': 'info',
        'medium': 'warning',
        'high': 'danger',
        'urgent': 'danger',
    }
    return colors.get(priority, 'secondary')

@register.filter
def lead_source_icon(source):
    """Return icon class for lead source"""
    icons = {
        'website': 'globe',
        'walk_in': 'walking',
        'referral': 'user-friends',
        'social_media': 'share-alt',
        'event': 'calendar',
        'cold_call': 'phone',
        'email_campaign': 'envelope',
        'previous_client': 'user-check',
        'other': 'question-circle',
    }
    return icons.get(source, 'question-circle')

@register.filter
def lead_status_hex(status):
    """Return hex color for lead status"""
    colors = {
        'new': '#17a2b8',
        'contacted': '#007bff',
        'qualified': '#28a745',
        'proposal_sent': '#ffc107',
        'negotiation': '#fd7e14',
        'won': '#20c997',
        'lost': '#dc3545',
        'on_hold': '#6c757d',
        'unqualified': '#343a40',
    }
    return colors.get(status, '#6c757d')

@register.filter
def followup_outcome_color(outcome):
    """Return color for follow-up outcome"""
    colors = {
        'contacted': 'info',
        'meeting_scheduled': 'primary',
        'proposal_sent': 'warning',
        'negotiation_started': 'warning',
        'positive_response': 'success',
        'negative_response': 'danger',
        'no_response': 'secondary',
        'requested_info': 'info',
        'rescheduled': 'warning',
        'other': 'secondary',
    }
    return colors.get(outcome, 'secondary')

@register.filter
def activity_log_color(action):
    """Return color for activity log"""
    colors = {
        'created': 'success',
        'assigned': 'primary',
        'status_changed': 'warning',
        'followup_added': 'info',
        'converted': 'success',
        'reassigned': 'primary',
        'priority_changed': 'warning',
        'note_added': 'secondary',
        'file_uploaded': 'info',
    }
    return colors.get(action, 'secondary')

@register.filter
def document_type_icon(doc_type):
    """Return icon for document type"""
    icons = {
        'id_proof': 'id-card',
        'income_proof': 'file-invoice-dollar',
        'proposal': 'file-contract',
        'contract': 'file-signature',
        'correspondence': 'envelope',
        'other': 'file',
    }
    return icons.get(doc_type, 'file')

@register.filter
def document_type_color(doc_type):
    """Return color for document type"""
    colors = {
        'id_proof': 'primary',
        'income_proof': 'success',
        'proposal': 'warning',
        'contract': 'danger',
        'correspondence': 'info',
        'other': 'secondary',
    }
    return colors.get(doc_type, 'secondary')

@register.filter
def divide(value, arg):
    """Divide the value by the argument"""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError):
        return 0

@register.filter
def multiply(value, arg):
    """Multiply the value by the argument"""
    try:
        return float(value) * float(arg)
    except ValueError:
        return 0

@property
def age_in_days(self):
    """Calculate lead age in days"""
    from django.utils import timezone
    delta = timezone.now() - self.created_date  # Both are datetime objects
    return delta.days


