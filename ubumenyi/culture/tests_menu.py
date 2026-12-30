"""The top menu: a few tabs, with the other pages grouped inside them."""
from html.parser import HTMLParser

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from community.models import Notification
from security.testing import as_member, login_verified


class Menu(HTMLParser):
    """The tabs of the main menu: the name of each one and the addresses inside it."""

    def __init__(self, html):
        super().__init__()
        self.tabs, self.inside, self.depth, self.naming = [], False, 0, False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "nav" and attrs.get("id") == "menu":
            self.inside = True
        if not self.inside:
            return
        if tag == "ul":
            self.depth += 1
        if tag == "li" and self.depth == 1:
            self.tabs.append({"name": "", "links": []})
            self.naming = True
        if tag == "a" and self.depth:  # the search icon stands beside the tabs
            self.tabs[-1]["links"].append(attrs["href"])
        if tag == "form" and attrs.get("method") == "post":
            self.tabs[-1]["links"].append(attrs["action"])

    def handle_endtag(self, tag):
        if not self.inside:
            return
        if tag in ("summary", "a"):
            self.naming = False
        if tag == "ul":
            self.depth -= 1
        if tag == "nav":
            self.inside = False

    def handle_data(self, data):
        if self.inside and self.naming and data.strip():
            self.tabs[-1]["name"] = f'{self.tabs[-1]["name"]} {data.strip()}'.strip()


class MenuTests(TestCase):
    def tabs(self):
        return Menu(self.client.get(reverse("home")).content.decode()).tabs

    def addresses(self, *names):
        return [reverse(name) for name in names]

    def test_a_member_has_the_menu_of_the_design(self):
        as_member(self.client)
        tabs = self.tabs()
        self.assertEqual([tab["name"] for tab in tabs],
                         ["Home", "Learn", "Culture", "Live", "Forum", "About", "reader"])
        home, learn, culture, live, forum, about, mine = tabs
        # Ikeshamvugo is a section of the learn page, not a place in the menu.
        self.assertEqual(learn["links"], self.addresses("learn_home", "dictionary"))
        self.assertEqual(culture["links"], self.addresses(
            "library", "story_list", "country_list", "event_list", "proverb_list"))
        self.assertEqual(live["links"], self.addresses("live_session_list"))
        self.assertEqual(forum["links"], self.addresses("forum_list"))
        self.assertEqual(about["links"], self.addresses("about"))
        self.assertEqual(mine["links"], self.addresses(
            "dashboard", "notification_list", "inbox", "account", "logout"))

    def test_members_have_search_beside_the_tabs(self):
        as_member(self.client)
        menu = self.client.get(reverse("home")).content.decode().split('id="menu"')[1]
        self.assertIn(f'class="head-search" href="{reverse("search")}"', menu.split("</nav>")[0])

    def test_learn_opens_the_four_paths(self):
        call_command("seed_content", verbosity=0)
        as_member(self.client)
        learn = self.tabs()[1]
        self.assertEqual(learn["links"][:4], [
            reverse("pillar_detail", args=[slug]) for slug in
            ["language", "history", "arts-and-music", "heritage-and-environment"]])

    def test_staff_reach_the_admin_portal_from_their_own_tab(self):
        staff = User.objects.create_user("mutesi", is_staff=True)
        staff.groups.add(Group.objects.get_or_create(name="Teacher")[0])
        login_verified(self.client, staff)
        self.assertEqual(self.tabs()[-1]["links"][0], reverse("manage_home"))

    def test_news_waiting_is_counted_on_the_tab_that_hides_it(self):
        user = as_member(self.client)
        friend = User.objects.create_user("keza")
        for verb in ("follow", "like", "comment"):
            Notification.objects.create(recipient=user, actor=friend, verb=verb)
        self.assertEqual(self.tabs()[-1]["name"], "reader 3")

    def test_a_visitor_sees_the_same_menu_with_sign_in_and_join(self):
        links = [link for tab in self.tabs() for link in tab["links"]]
        # Pages for members still ask the visitor to sign in (see tests_login_required).
        self.assertEqual(links, self.addresses(
            "home", "learn_home", "dictionary", "live_session_list",
            "forum_list", "about", "login", "signup"))


class SideMenuTests(TestCase):
    """The portals have their own side menu, kept short too."""

    def side(self, address):
        html = self.client.get(address).content.decode()
        return html.split('<nav class="side"')[1].split("</nav>")[0]

    def test_my_portal_does_not_repeat_the_top_menu(self):
        as_member(self.client)
        side = self.side(reverse("dashboard"))
        for name in ["live_session_list", "forum_list", "inbox", "account"]:
            with self.subTest(link=name):
                self.assertNotIn(f'href="{reverse(name)}"', side)
        self.assertEqual(side.count("<a "), 7)

    def test_the_owner_sees_the_admin_links_in_groups(self):
        owner = User.objects.create_superuser("boss", "boss@example.com", "a-long-test-pass-9")
        login_verified(self.client, owner)
        side = self.side(reverse("manage_chapters"))
        self.assertEqual(side.count("<summary"), 3)
        for name in ["manage_chapters", "manage_sounds", "manage_media", "manage_users",
                     "manage_reports", "manage_activity"]:
            with self.subTest(link=name):
                self.assertIn(f'href="{reverse(name)}"', side)
        # A group stays closed until it is pressed, so it takes no room. The one
        # you are working in is marked.
        self.assertNotIn("<details open", side)
        self.assertEqual(side.count('<details class="drop"'), 3)
        self.assertEqual(side.count('class="here"'), 1)
        here = side.split('class="here"')[1].split("</details>")[0]
        self.assertIn(reverse("manage_sounds"), here)

    def test_a_group_with_nothing_in_it_is_not_shown(self):
        teacher = User.objects.create_user("mutesi", is_staff=True)
        call_command("setup_roles", verbosity=0)
        teacher.groups.add(Group.objects.get(name="Teacher"))
        login_verified(self.client, teacher)
        side = self.side(reverse("manage_home"))
        self.assertEqual(side.count("<summary"), 2)  # no "People and records" for a teacher
        self.assertNotIn(reverse("manage_users"), side)
