"""Comments and likes on library items and chapters."""
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from community.models import ItemComment, ItemLike, Report
from culture.models import MediaItem
from learn.models import Course, Lesson, Pillar
from security import privacy
from security.testing import as_member, login_verified


class Base(TestCase):
    def setUp(self):
        call_command("setup_roles", verbosity=0)
        self.item = MediaItem.objects.create(
            kind="picture", title="Agaseke", credit="me", status="published",
            file=SimpleUploadedFile("a.png", b"x"))
        pillar = Pillar.objects.create(title="Arts", slug="arts")
        course = Course.objects.create(title="Music", slug="music", subject="culture",
                                       pillar=pillar)
        self.lesson = Lesson.objects.create(course=course, title="Drums", slug="drums",
                                            status="published")

    def targets(self):
        return [("library", self.item), ("chapter", self.lesson)]

    def like(self, kind, thing):
        return self.client.post(reverse("item_like", args=[kind, thing.pk]))

    def say(self, kind, thing, body="Murakoze, I learnt a lot."):
        return self.client.post(reverse("item_comment", args=[kind, thing.pk]), {"body": body})


class LikeAndCommentTests(Base):
    def test_a_like_can_be_given_and_taken_back(self):
        as_member(self.client)
        for kind, thing in self.targets():
            with self.subTest(kind=kind):
                self.assertRedirects(self.like(kind, thing),
                                     thing.get_absolute_url() + "#comments",
                                     fetch_redirect_response=False)
                self.assertContains(self.client.get(thing.get_absolute_url()), "Liked (1)")
                self.like(kind, thing)
                self.assertContains(self.client.get(thing.get_absolute_url()), "Like (0)")

    def test_a_comment_is_shown_on_the_page(self):
        as_member(self.client)
        for kind, thing in self.targets():
            with self.subTest(kind=kind):
                self.say(kind, thing, f"About the {kind}")
                page = self.client.get(thing.get_absolute_url())
                self.assertContains(page, f"About the {kind}")
                self.assertContains(page, "Comments (1)")

    def test_an_empty_comment_is_not_saved(self):
        as_member(self.client)
        self.say("library", self.item, "   ")
        self.assertFalse(ItemComment.objects.exists())

    def test_what_is_not_published_cannot_be_liked_or_commented(self):
        MediaItem.objects.update(status="draft")
        Lesson.objects.update(status="draft")
        as_member(self.client)
        for kind, thing in self.targets():
            with self.subTest(kind=kind):
                self.assertEqual(self.like(kind, thing).status_code, 404)
                self.assertEqual(self.say(kind, thing).status_code, 404)
        self.assertEqual((ItemLike.objects.count(), ItemComment.objects.count()), (0, 0))

    def test_only_the_writer_or_an_admin_removes_a_comment(self):
        as_member(self.client, "writer")
        self.say("library", self.item)
        comment = ItemComment.objects.get()
        address = reverse("item_comment_delete", args=[comment.pk])
        as_member(self.client, "someone")
        self.client.post(address)
        self.assertTrue(ItemComment.objects.exists())
        as_member(self.client, "writer")
        self.client.post(address)
        self.assertFalse(ItemComment.objects.exists())

    def test_an_admin_can_hide_a_reported_comment(self):
        as_member(self.client, "writer")
        self.say("chapter", self.lesson, "Something rude")
        comment = ItemComment.objects.get()
        as_member(self.client, "reader")
        self.client.post(reverse("report_item_comment", args=[comment.pk]), {"reason": "abuse"})
        report = Report.objects.get()
        self.assertEqual(report.item_comment, comment)

        admin = User.objects.create_user("anne", is_staff=True)
        admin.groups.add(Group.objects.get(name="Content admin"))
        login_verified(self.client, admin)
        self.assertContains(self.client.get(reverse("manage_reports")), "Something rude")
        self.client.post(reverse("manage_report_action", args=[report.pk, "hide"]))
        as_member(self.client, "reader")
        self.assertNotContains(self.client.get(self.lesson.get_absolute_url()), "Something rude")

    def test_a_copy_of_my_data_holds_my_comments_and_likes(self):
        user = as_member(self.client)
        self.say("library", self.item, "My own words")
        self.like("chapter", self.lesson)
        data = privacy.export(user)
        self.assertEqual([c["body"] for c in data["item_comments"]], ["My own words"])
        self.assertEqual(len(data["item_likes"]), 1)
