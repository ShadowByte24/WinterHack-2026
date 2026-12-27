import json
import socket

from CTFd.utils import get_app_config
from CTFd.utils.email.providers import EmailProvider


class RelayEmailProvider(EmailProvider):
    """Hands emails to the InfoSecIITR mail relay, which takes one JSON message per connection.

    Enabled with MAIL_PROVIDER=relay. MAIL_SERVER and MAIL_PORT say where the relay is,
    MAIL_PASSWORD is its auth key. The relay answers whether the mail was accepted.
    """

    @staticmethod
    def sendmail(addr, text, subject):
        message = {
            "Subject": subject,
            "To": addr,
            "Content": text,
            "Auth": get_app_config("MAIL_PASSWORD"),
        }
        try:
            address = (get_app_config("MAIL_SERVER"), int(get_app_config("MAIL_PORT")))
            with socket.create_connection(address, timeout=5) as connection:
                connection.sendall(json.dumps(message).encode())
                connection.shutdown(socket.SHUT_WR)
                connection.settimeout(15)
                with connection.makefile("rb") as stream:
                    reply = stream.read(1024).decode(errors="replace").strip()
        except (OSError, TypeError, ValueError) as e:
            return False, f"Mail relay error: {e}"
        if not reply or "error" in reply.lower() or "invalid" in reply.lower():
            return False, f"Mail relay refused the email: {reply or 'no reply'}"
        return True, "Email sent"
