# Create this directory structure first:
# apps/movies/templatetags/__init__.py
# apps/movies/templatetags/custom_filters.py

from django import template

register = template.Library()

@register.filter
def mul(value, arg):
    """Multiply the value by the argument"""
    try:
        return int(value) * int(arg)
    except (ValueError, TypeError):
        return value

@register.filter
def add(value, arg):
    """Add the argument to the value"""
    try:
        return int(value) + int(arg)
    except (ValueError, TypeError):
        return value

@register.filter
def get_item(dictionary, key):
    """Get item from dictionary"""
    return dictionary.get(key, '')

@register.filter
def divide(value, arg):
    """Divide value by argument"""
    try:
        return int(value) / int(arg)
    except (ValueError, TypeError, ZeroDivisionError):
        return value
    

from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)