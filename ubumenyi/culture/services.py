"""Small pieces of logic used by more than one page."""
from .models import Proverb


def greeting_for(hour):
    """The Kinyarwanda greeting that fits this hour of the day (0-23)."""
    if hour < 12:
        return {
            "word": "Mwaramutse",
            "meaning": "Good morning",
            "note": "Said until midday. To one friend, say Waramutse.",
        }
    return {
        "word": "Mwiriwe",
        "meaning": "Good afternoon or good evening",
        "note": "Said from midday onwards. To one friend, say Wiriwe.",
    }


def proverb_of_the_day(day):
    """The same proverb all day, the next one tomorrow."""
    total = Proverb.objects.count()
    if not total:
        return None
    return Proverb.objects.all()[day.toordinal() % total]
