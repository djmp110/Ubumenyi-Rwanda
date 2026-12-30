from django import forms

from .models import Comment, ForumReply, ForumTopic, Message, Report


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        labels = {"body": "Your message"}
        widgets = {"body": forms.Textarea(attrs={
            "rows": 3, "placeholder": "For example: Muraho! Did you finish the greetings chapter?"})}


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ["reason", "details"]
        labels = {"reason": "What is wrong?", "details": "Anything else we should know? (optional)"}
        widgets = {"details": forms.Textarea(attrs={
            "rows": 3, "placeholder": "For example: This comment is advertising."})}


class TopicForm(forms.ModelForm):
    class Meta:
        model = ForumTopic
        fields = ["title", "pillar", "body"]
        labels = {"title": "Your question or subject", "pillar": "Pillar (optional)",
                  "body": "Explain"}
        widgets = {"body": forms.Textarea(attrs={"rows": 6})}


class ReplyForm(forms.ModelForm):
    class Meta:
        model = ForumReply
        fields = ["body"]
        labels = {"body": "Your reply"}
        widgets = {"body": forms.Textarea(attrs={
            "rows": 4, "placeholder": "For example: Where I live, we do it this way."})}
