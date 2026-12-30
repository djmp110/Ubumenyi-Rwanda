"""Send email through Brevo's web address.

Render's free plan closes the usual email ports, but lets ordinary web requests out.
"""
import json
from email.utils import parseaddr
from urllib.request import Request, urlopen

from django.core.mail.backends.base import BaseEmailBackend

ADDRESS = "https://api.brevo.com/v3/smtp/email"


class EmailBackend(BaseEmailBackend):
    def __init__(self, api_key="", **kwargs):
        super().__init__(**kwargs)
        self.api_key = api_key

    def send_messages(self, messages):
        for message in messages:
            name, address = parseaddr(message.from_email)
            body = json.dumps({
                "sender": {"name": name or "Ubumenyi", "email": address},
                "to": [{"email": parseaddr(to)[1]} for to in message.to],
                "subject": message.subject,
                "textContent": message.body,
            }).encode()
            request = Request(ADDRESS, data=body, method="POST", headers={
                "api-key": self.api_key,
                "content-type": "application/json",
                "accept": "application/json",
            })
            # A refusal raises an error, which the caller writes to the log.
            with urlopen(request, timeout=10):
                pass
        return len(messages)
