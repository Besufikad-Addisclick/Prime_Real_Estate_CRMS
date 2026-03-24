# estate/templatetags/math_filters.py
from decimal import Decimal

from django import template

register = template.Library()

@register.filter
def abs(value):
    """Return absolute value"""
    try:
        return abs(float(value))
    except (ValueError, TypeError):
        return value

@register.filter
def absolute(value):
    """Return absolute value"""
    try:
        return abs(float(value))
    except (ValueError, TypeError):
        return value

@register.filter
def multiply(value, arg):
    """Multiply the value by the argument"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def divide(value, arg):
    """Divide the value by the argument"""
    try:
        return float(value) / float(arg)
    except (ValueError, ZeroDivisionError, TypeError):
        return 0


@register.filter
def add(value, arg):
    """Add two values, handling Decimal and float types"""
    try:
        if isinstance(value, (int, float, Decimal)) and isinstance(arg, (int, float, Decimal)):
            return Decimal(str(value)) + Decimal(str(arg))
        return value
    except:
        return value

@register.filter
def to_decimal(value):
    """Convert value to Decimal"""
    try:
        return Decimal(str(value))
    except:
        return Decimal('0')


@register.filter
def percentage(value, arg):
    """Calculate percentage, handling Decimal and float types"""
    try:
        if isinstance(value, (int, float, Decimal)) and isinstance(arg, (int, float, Decimal)):
            arg_decimal = Decimal(str(arg))
            if arg_decimal != Decimal('0'):
                return (Decimal(str(value)) / arg_decimal) * Decimal('100')
        return Decimal('0')
    except:
        return Decimal('0')

@register.filter
def format_currency(value):
    """Format value as currency"""
    try:
        return f"${Decimal(str(value)):,.2f}"
    except:
        return "$0.00"


@register.simple_tag
def calculate_performance_score(construction_progress, sales_progress, available_units):
    """Calculate performance score"""
    try:
        construction = Decimal(str(construction_progress))
        sales = Decimal(str(sales_progress))
        available = int(available_units) if available_units else 0

        # Weighted calculation
        construction_weight = Decimal('0.4')
        sales_weight = Decimal('0.4')
        availability_weight = Decimal('0.2')

        construction_score = construction * construction_weight
        sales_score = sales * sales_weight
        availability_score = Decimal('100') if available > 0 else Decimal('0')
        availability_score = availability_score * availability_weight

        total_score = construction_score + sales_score + availability_score
        return total_score.quantize(Decimal('1'))
    except:
        return Decimal('0')


@register.filter(name='format_currency_etb')
def format_currency_etb(value):
    """Format value as ETB currency with commas"""
    try:
        if value is None:
            return "ETB 0"

        # Convert to Decimal for proper formatting
        from decimal import Decimal
        decimal_value = Decimal(str(value))

        # Format with commas and 2 decimal places
        formatted = f"ETB {decimal_value:,.2f}"

        # Remove .00 if whole number
        if formatted.endswith('.00'):
            formatted = formatted[:-3]

        return formatted
    except:
        return "ETB 0"



# Update your add_commas filter to work better with Decimal:
@register.filter(name='add_commas')
def add_commas(value):
    """Add commas to numbers with proper decimal handling"""
    try:
        if value is None:
            return ""

        # Convert to string
        value_str = str(value)

        # Handle Decimal objects
        if hasattr(value, 'quantize'):
            value_str = format(value, 'f')

        # Remove trailing zeros after decimal
        if '.' in value_str:
            value_str = value_str.rstrip('0').rstrip('.')

        # Split integer and decimal parts
        if '.' in value_str:
            integer_part, decimal_part = value_str.split('.')
        else:
            integer_part, decimal_part = value_str, None

        # Add commas to integer part
        parts = []
        for i in range(len(integer_part), 0, -3):
            parts.append(integer_part[max(0, i - 3):i])

        # Join parts
        result = ','.join(reversed(parts))

        # Add decimal part if exists
        if decimal_part:
            result += '.' + decimal_part

        return result
    except:
        return str(value) if value is not None else ""


@register.filter(name='filter_status')
def filter_status(units, status):
    """Filter units by status"""
    try:
        return [unit for unit in units if unit.status == status]
    except:
        return []


@register.filter
def running_total(value, arg):
    """Calculate running total"""
    try:
        return value + arg
    except (TypeError, ValueError):
        return value


@register.filter
def sum_payments(payments):
    """Sum all payment amounts"""
    total = Decimal('0')
    for payment in payments:
        if hasattr(payment, 'amount'):
            total += payment.amount
    return total

@register.filter
def calculate_percentage(value, total):
    """Calculate percentage"""
    if total > 0:
        return (value / total) * 100
    return Decimal('0')


@register.filter
def split(value, delimiter):
    """Split a string by delimiter and return list"""
    if value:
        return value.split(delimiter)
    return []

@register.filter
def get_username_from_email(email):
    """Extract username from email (part before @)"""
    if email and '@' in email:
        return email.split('@')[0]
    return email or ''

@register.filter
def first_part(value, delimiter='@'):
    """Get first part of string before delimiter"""
    if value and delimiter in value:
        return value.split(delimiter)[0]
    return value or ''

@register.filter
def youtube_video_id(url):
    """Extract YouTube video ID from URL"""
    if not url:
        return ''
    
    import re
    
    # Handle different YouTube URL formats
    patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com/watch\?.*v=([a-zA-Z0-9_-]{11})',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    
    return ''

@register.simple_tag
def get_youtube_video_id(url):
    """Get YouTube video ID - simple tag version"""
    return youtube_video_id(url)