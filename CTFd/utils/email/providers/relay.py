import json
import socket

from CTFd.utils import get_app_config
from CTFd.utils.email.providers import EmailProvider


class RelayEmailProvider(EmailProvider):
    """Hands emails to the InfoSecIITR mail relay, which takes one JSON message per connection.

    Enabled with MAIL_PROVIDER=relay. MAIL_SERVER and MAIL_PORT say where the relay is,
    MAIL_PASSWORD is its auth key. The relay sends no reply, so success means "handed over".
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
        except (OSError, TypeError, ValueError) as e:
            return False, f"Mail relay error: {e}"
        return True, "Email sent"
