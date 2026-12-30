from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from culture.models import CulturalStory
from security.testing import as_member
from .models import (
    Bookmark, Comment, Follow, ForumReply, ForumTopic, Like, Message, Notification, Report,
)


def make_user(name, **extra):
    return User.objects.create_user(username=name, password="a-long-test-pass-9", **extra)


class Base(TestCase):
    def setUp(self):
        self.author = make_user("author")
        self.reader = make_user("reader")
        self.story = CulturalStory.objects.create(
            user=self.author, title="Umuganura", content="The harvest celebration in our village.")

    def url(self, name, *args):
        return reverse(name, args=args)


class LikeAndSaveTests(Base):
    def test_like_then_like_again_removes_it(self):
        self.client.force_login(self.reader)
        self.client.post(self.url("story_like", self.story.pk))
        self.assertEqual(Like.objects.count(), 1)
        self.client.post(self.url("story_like", self.story.pk))
        self.assertEqual(Like.objects.count(), 0)

    def test_like_requires_login_and_post(self):
        response = self.client.post(self.url("story_like", self.story.pk))
        self.assertIn(reverse("login"), response["Location"])
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(self.url("story_like", self.story.pk)).status_code, 405)

    def test_repeated_liking_sends_one_notification(self):
        self.client.force_login(self.reader)
        for _ in range(3):
            self.client.post(self.url("story_like", self.story.pk))
        self.assertEqual(Notification.objects.filter(recipient=self.author).count(), 1)

    def test_liking_your_own_story_notifies_nobody(self):
        self.client.force_login(self.author)
        self.client.post(self.url("story_like", self.story.pk))
        self.assertEqual(Notification.objects.count(), 0)

    def test_hidden_story_cannot_be_liked_by_others(self):
        self.story.is_hidden = True
        self.story.save()
        self.client.force_login(self.reader)
        self.assertEqual(self.client.post(self.url("story_like", self.story.pk)).status_code, 404)

    def test_redirect_to_another_website_is_refused(self):
        self.client.force_login(self.reader)
        response = self.client.post(self.url("story_like", self.story.pk),
                                    {"next": "https://evil.example.com/"})
        self.assertEqual(response["Location"], self.url("story_detail", self.story.pk))

    def test_saved_page_lists_only_my_saved_stories(self):
        other = CulturalStory.objects.create(
            user=self.author, title="Not saved", content="Another story that is long enough.")
        Bookmark.objects.create(user=self.author, story=other)
        self.client.force_login(self.reader)
        self.client.post(self.url("story_bookmark", self.story.pk))
        response = self.client.get(self.url("saved_stories"))
        self.assertEqual([s.title for s in response.context["stories"]], ["Umuganura"])


class CommentTests(Base):
    def post_comment(self, body, parent=None):
        data = {"body": body}
        if parent:
            data["parent"] = parent.pk
        return self.client.post(self.url("comment_create", self.story.pk), data)

    def test_comment_is_shown_and_author_is_notified(self):
        self.client.force_login(self.reader)
        self.post_comment("Murakoze for sharing this.")
        response = self.client.get(self.url("story_detail", self.story.pk))
        self.assertContains(response, "Murakoze for sharing this.")
        self.assertEqual(Notification.objects.get().recipient, self.author)

    def test_empty_comment_is_not_saved(self):
        self.client.force_login(self.reader)
        self.post_comment("   ")
        self.assertEqual(Comment.objects.count(), 0)

    def test_reply_to_a_reply_stays_one_level_deep(self):
        top = Comment.objects.create(story=self.story, user=self.reader, body="Top")
        reply = Comment.objects.create(story=self.story, user=self.author, body="Reply", parent=top)
        self.client.force_login(self.reader)
        self.post_comment("Reply again", parent=reply)
        self.assertEqual(Comment.objects.get(body="Reply again").parent, top)

    def test_parent_from_another_story_is_ignored(self):
        other = CulturalStory.objects.create(
            user=self.author, title="Other", content="Another story that is long enough.")
        foreign = Comment.objects.create(story=other, user=self.reader, body="Elsewhere")
        self.client.force_login(self.reader)
        self.post_comment("Hello", parent=foreign)
        self.assertIsNone(Comment.objects.get(body="Hello").parent)

    def test_who_can_delete_a_comment(self):
        comment = Comment.objects.create(story=self.story, user=self.reader, body="Mine")
        self.client.force_login(make_user("outsider"))
        self.client.post(self.url("comment_delete", comment.pk))
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())
        self.client.force_login(self.author)  # the story's author may tidy up
        self.client.post(self.url("comment_delete", comment.pk))
        self.assertFalse(Comment.objects.filter(pk=comment.pk).exists())


class FollowTests(Base):
    def test_follow_toggle_and_notification(self):
        self.client.force_login(self.reader)
        self.client.post(self.url("follow_toggle", self.author.pk))
        self.assertTrue(Follow.objects.filter(follower=self.reader, following=self.author).exists())
        self.assertEqual(Notification.objects.get().verb, "follow")
        self.client.post(self.url("follow_toggle", self.author.pk))
        self.assertEqual(Follow.objects.count(), 0)

    def test_cannot_follow_yourself(self):
        self.client.force_login(self.reader)
        self.client.post(self.url("follow_toggle", self.reader.pk))
        self.assertEqual(Follow.objects.count(), 0)

    def test_opening_notifications_marks_mine_as_read(self):
        Notification.objects.create(recipient=self.reader, actor=self.author, verb="follow")
        other = Notification.objects.create(recipient=self.author, actor=self.reader, verb="follow")
        self.client.force_login(self.reader)
        response = self.client.get(self.url("notification_list"))
        self.assertEqual(len(response.context["notifications"]), 1)
        self.assertFalse(Notification.objects.filter(recipient=self.reader, is_read=False).exists())
        other.refresh_from_db()
        self.assertFalse(other.is_read)


class MessageTests(Base):
    def test_send_and_read_a_message(self):
        self.client.force_login(self.reader)
        self.client.post(self.url("conversation", self.author.pk), {"body": "Muraho!"})
        message = Message.objects.get()
        self.assertEqual((message.sender, message.recipient), (self.reader, self.author))
        self.client.force_login(self.author)
        response = self.client.get(self.url("conversation", self.reader.pk))
        self.assertContains(response, "Muraho!")
        message.refresh_from_db()
        self.assertIsNotNone(message.read_at)

    def test_third_person_cannot_read_it(self):
        Message.objects.create(sender=self.reader, recipient=self.author, body="Private words")
        self.client.force_login(make_user("outsider"))
        self.assertNotContains(self.client.get(self.url("conversation", self.author.pk)), "Private words")
        self.assertNotContains(self.client.get(self.url("inbox")), "Private words")

    def test_cannot_message_yourself(self):
        self.client.force_login(self.reader)
        self.client.post(self.url("conversation", self.reader.pk), {"body": "me"})
        self.assertEqual(Message.objects.count(), 0)


class ReportTests(Base):
    def test_one_report_per_person_per_story(self):
        self.client.force_login(self.reader)
        for _ in range(2):
            self.client.post(self.url("report_story", self.story.pk), {"reason": "spam"})
        self.assertEqual(Report.objects.count(), 1)

    def test_admin_action_hides_reported_content(self):
        from .admin import hide_reported_content
        comment = Comment.objects.create(story=self.story, user=self.reader, body="Bad words")
        Report.objects.create(reporter=self.author, comment=comment, reason="abuse")
        Report.objects.create(reporter=self.reader, story=self.story, reason="spam")
        hide_reported_content(None, None, Report.objects.all())
        self.story.refresh_from_db()
        comment.refresh_from_db()
        self.assertTrue(self.story.is_hidden)
        self.assertTrue(comment.is_hidden)
        self.assertFalse(Report.objects.filter(resolved=False).exists())


class ForumTests(Base):
    def topic(self, **extra):
        return ForumTopic.objects.create(
            author=self.author, title="Which drum is it?", body="I heard it at a wedding.", **extra)

    def reply(self, topic, text="It is an ingoma."):
        return self.client.post(self.url("forum_reply", topic.pk), {"body": text})

    def test_starting_a_discussion_needs_an_account(self):
        response = self.client.post(self.url("forum_new"), {"title": "Hello all", "body": "A question"})
        self.assertIn(reverse("login"), response["Location"])
        self.client.force_login(self.reader)
        self.client.post(self.url("forum_new"), {"title": "Hello all", "body": "A question for you"})
        self.assertEqual(ForumTopic.objects.get().author, self.reader)

    def test_a_reply_is_shown_and_the_writer_is_told(self):
        topic = self.topic()
        self.client.force_login(self.reader)
        self.reply(topic)
        self.assertContains(self.client.get(topic.get_absolute_url()), "It is an ingoma.")
        self.assertTrue(Notification.objects.filter(recipient=self.author, verb="answer").exists())

    def test_a_locked_discussion_takes_no_replies(self):
        topic = self.topic(is_locked=True)
        self.client.force_login(self.reader)
        self.reply(topic)
        self.assertFalse(ForumReply.objects.exists())

    def test_a_hidden_discussion_cannot_be_opened(self):
        as_member(self.client)
        topic = self.topic(is_hidden=True)
        self.assertEqual(self.client.get(topic.get_absolute_url()).status_code, 404)

    def test_others_cannot_delete_my_discussion(self):
        topic = self.topic()
        self.client.force_login(self.reader)
        self.client.post(self.url("forum_delete", topic.pk))
        self.assertTrue(ForumTopic.objects.exists())


class BlockTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.author)
        self.client.post(self.url("block_toggle", self.reader.pk))
        self.client.force_login(self.reader)

    def test_a_blocked_member_cannot_message_follow_comment_or_reply(self):
        topic = ForumTopic.objects.create(author=self.author, title="Topic", body="Body text")
        self.client.post(self.url("conversation", self.author.pk), {"body": "hello"})
        self.client.post(self.url("follow_toggle", self.author.pk))
        self.client.post(self.url("comment_create", self.story.pk), {"body": "hello"})
        self.client.post(self.url("forum_reply", topic.pk), {"body": "hello"})
        for model in (Message, Follow, Comment, ForumReply):
            self.assertFalse(model.objects.exists(), model.__name__)

    def test_blocking_can_be_undone(self):
        self.client.force_login(self.author)
        self.client.post(self.url("block_toggle", self.reader.pk))
        self.client.force_login(self.reader)
        self.client.post(self.url("conversation", self.author.pk), {"body": "hello"})
        self.assertEqual(Message.objects.count(), 1)


class MessageReportTests(Base):
    def setUp(self):
        super().setUp()
        self.message = Message.objects.create(
            sender=self.author, recipient=self.reader, body="Something rude")

    def test_only_the_person_who_received_it_can_report_it(self):
        self.client.force_login(make_user("stranger"))
        response = self.client.post(self.url("report_message", self.message.pk), {"reason": "abuse"})
        self.assertEqual(response.status_code, 404)
        self.client.force_login(self.reader)
        self.client.post(self.url("report_message", self.message.pk), {"reason": "abuse"})
        self.assertEqual(Report.objects.get().message, self.message)

    def test_a_hidden_message_is_no_longer_shown(self):
        Message.objects.update(is_hidden=True)
        self.client.force_login(self.reader)
        page = self.client.get(self.url("conversation", self.author.pk))
        self.assertNotContains(page, "Something rude")


class FloodTests(Base):
    def test_nobody_can_flood_the_comments(self):
        self.client.force_login(self.reader)
        codes = [self.client.post(self.url("comment_create", self.story.pk), {"body": f"n{n}"}).status_code
                 for n in range(12)]
        self.assertEqual(Comment.objects.count(), 10)
        self.assertEqual(codes[-1], 429)

    def test_nobody_can_flood_the_messages(self):
        self.client.force_login(self.reader)
        for number in range(25):
            self.client.post(self.url("conversation", self.author.pk), {"body": f"n{number}"})
        self.assertEqual(Message.objects.count(), 20)
