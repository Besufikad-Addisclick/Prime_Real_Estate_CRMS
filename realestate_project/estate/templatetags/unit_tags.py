from django import template
from estate.models import Project

register = template.Library()

@register.simple_tag
def get_sold_units_count(project):
    """Get count of sold units for a project"""
    return project.units.filter(status='sold').count()

@register.simple_tag
def get_available_units_count(project):
    """Get count of available units for a project"""
    return project.units.filter(status='available').count()

@register.simple_tag
def get_reserved_units_count(project):
    """Get count of reserved units for a project"""
    return project.units.filter(status='reserved').count()

@register.simple_tag
def get_total_units_value(project):
    """Get total value of all units in a project"""
    from django.db.models import Sum
    total = project.units.aggregate(total=Sum('base_price'))['total']
    return total or 0

@register.filter
def has_featured_units(project):
    """Check if project has any featured units"""
    return project.units.filter(is_featured=True).exists()