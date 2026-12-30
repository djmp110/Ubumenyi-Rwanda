"""Small helpers for the look of the pages."""
from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()

PATH_ICONS = {
    "language": "🗣️", "history": "📜", "arts-and-music": "🥁",
    "heritage-and-environment": "🌿",
}


@register.simple_tag
def icon(name):
    """One of the drawings in static/img/icons.svg, in the colour of the text."""
    return format_html(
        '<svg class="icon" aria-hidden="true" focusable="false"><use href="{}#{}"></use></svg>',
        static("img/icons.svg"), name)


@register.filter
def path_icon(pillar):
    return PATH_ICONS.get(pillar.slug, "📚")


@register.filter
def lesson_type(lesson):
    if lesson.video:
        return "Video lesson"
    if lesson.audio:
        return "Audio lesson"
    return "Book" if lesson.book else "Written lesson"


@register.simple_tag
def hero_picture():
    """Your own photo, static/img/hero.jpg, or the drawing until there is one."""
    name = "img/hero.jpg" if finders.find("img/hero.jpg") else "img/hero-drawing.jpg"
    return static(name)
