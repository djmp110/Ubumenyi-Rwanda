"""The four paths, for the menu and the foot of every page."""
from learn.models import Pillar


def context(request):
    # A query set does nothing until a page asks for it.
    return {"paths": Pillar.objects.all()}
