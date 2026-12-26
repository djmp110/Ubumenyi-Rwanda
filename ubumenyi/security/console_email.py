"""Without a mail server, emails appear in the terminal as plain text.

Django's own printout breaks long lines, which spoils the links people need to copy.
"""
from django.core.mail.backends.console import EmailBackend as ConsoleBackend


class EmailBackend(ConsoleBackend):
    def write_message(self, message):
        self.stream.write(
            f"To: {', '.join(message.to)}\nSubject: {message.subject}\n\n{message.body}\n"
            + "-" * 79 + "\n")
