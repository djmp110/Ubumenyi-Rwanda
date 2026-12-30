from django import template

from ..examples import EXAMPLES

register = template.Library()


@register.inclusion_tag("portal/_example.html")
def see_example(*keys):
    """A closed box beside an add form: {% see_example "proverb" %}."""
    return {"examples": [EXAMPLES[key] for key in keys]}
