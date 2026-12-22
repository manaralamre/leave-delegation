from django import template

from ..translations import translate

register = template.Library()


@register.simple_tag(takes_context=True)
def t(context, key, **values):
    """{% t "approve" %} prints the label in the current language."""
    text = translate(str(key), context["lang"])
    return text.format(**values) if values else text


@register.simple_tag(takes_context=True)
def person(context, employee):
    return employee.name_ar if context["lang"] == "ar" else employee.name_en
