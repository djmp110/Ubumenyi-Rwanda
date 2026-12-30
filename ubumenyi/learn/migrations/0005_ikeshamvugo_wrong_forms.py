"""Fill in the wrong form beside words that were loaded without one.

Only blank fields are filled, and only once, so changes made in the admin portal stay.
"""
from django.db import migrations

TOPICS = ["amajwi", "ibyana-n-amatsinda", "intaho"]

WRONG = {
    'Inka irabira': 'Inka iravuga',
    'Intama iratama': 'Intama iravuga',
    'Ihene irahebeba': 'Ihene iravuga',
    'Imbwa iramoka': 'Imbwa iravuga',
    'Intare iratontoma': 'Intare iravuga',
    'Impyisi irahuma': 'Impyisi iravuga',
    'Isake irabika': 'Isake iravuga',
    'Inkokokazi irateteza': 'Inkokokazi iravuga',
    'Inuma iraguguza': 'Inuma iravuga',
    'Inyoni zirajwigira': 'Inyoni ziravuga',
    'Umusambi urahiga': 'Umusambi uravuga',
    'Igikeri kiragonga': 'Igikeri kiravuga',
    'inyana': "abana b'inka",
    'ibibwana': "abana b'imbwa",
    'imishwi': "abana b'inkoko",
    "ibyana by'intare": "abana b'intare",
    "ishyo ry'inka": "umukumbi w'inka",
    "umukumbi w'intama": "ishyo ry'intama",
    "irumbo ry'inzuki": "umukumbi w'inzuki",
    'Umwami ataha mu ngoro': 'Umwami ataha mu nzu',
    'Inyoni zitaha mu cyari': 'Inyoni zitaha mu nzu',
    'Inka zirara mu kiraro': 'Inka zirara mu nzu',
    'Inyana zirara mu ruhongore': 'Inyana zirara mu nzu',
    'Imbeba itaha mu muheno': 'Imbeba itaha mu nzu',
    'Impyisi itaha mu isenga': 'Impyisi itaha mu nzu',
    'Inzoka itaha mu mwobo': 'Inzoka itaha mu nzu',
    'Inkoko zitaha mu kibuti': 'Inkoko zitaha mu nzu',
    'Inzuki ziba mu mutiba': 'Inzuki ziba mu nzu',
}


def add_wrong_forms(apps, schema_editor):
    Phrase = apps.get_model("learn", "Phrase")
    words = Phrase.objects.filter(lesson__course__subject="ikeshamvugo",
                                  lesson__slug__in=TOPICS)
    for say, wrong in WRONG.items():
        words.filter(kinyarwanda=say, instead_of="").update(instead_of=wrong)


class Migration(migrations.Migration):
    dependencies = [("learn", "0004_phrase_instead_of_alter_course_subject")]
    operations = [migrations.RunPython(add_wrong_forms, migrations.RunPython.noop)]
