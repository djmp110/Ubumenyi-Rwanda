"""Who may act on other people's content."""


def is_moderator(user):
    """Content admins and the site owner. Being staff is not enough: teachers are staff."""
    return user.is_authenticated and user.has_perm("community.change_report")
