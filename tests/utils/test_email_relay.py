import json
import socket
import threading
from unittest.mock import patch

from CTFd.models import Users
from CTFd.utils import set_config
from CTFd.utils.email import sendmail
from tests.helpers import create_ctfd, destroy_ctfd, login_as_user, register_user


class Relay:
    """A stand-in for the mail relay: keeps what it gets and answers with `reply`"""

    def __init__(self, reply=b"OK\n"):
        self.reply, self.mails = reply, []
        self.server = socket.create_server(("127.0.0.1", 0))
        self.port = str(self.server.getsockname()[1])
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                connection, _ = self.server.accept()
            except OSError:
                return
            with connection:
                data = b"".join(iter(lambda: connection.recv(100), b""))
                self.mails.append(json.loads(data))
                connection.sendall(self.reply)


def create_relay_ctfd(relay):
    app = create_ctfd()
    app.config["MAIL_PROVIDER"] = "relay"
    app.config["MAIL_SERVER"] = "127.0.0.1"
    app.config["MAIL_PORT"] = relay.port
    app.config["MAIL_PASSWORD"] = "key"
    return app


def test_sendmail_with_relay():
    """Does the relay provider send one JSON message and report what the relay answered"""
    relay = Relay()
    app = create_relay_ctfd(relay)
    with app.app_context():
        text = "hello ₹ " * 1000
        assert sendmail("user@user.com", text, "Subject") == (True, "Email sent")
        assert relay.mails == [
            {"Subject": "Subject", "To": "user@user.com", "Content": text, "Auth": "key"}
        ]
        for reply in (b"Invalid Authentication", b"ERROR: message not accepted", b""):
            relay.reply = reply
            result, message = sendmail("user@user.com", "hello", "Subject")
            assert result is False
            assert reply.decode() in message
        with patch("socket.create_connection", side_effect=TimeoutError("timed out")):
            result, message = sendmail("user@user.com", "hello", "Subject")
            assert result is False
            assert "key" not in message
    destroy_ctfd(app)


def test_invite_signup_and_email_change_send_confirmation():
    """Do invite link signups and email changes send a confirmation email"""
    relay = Relay()
    app = create_relay_ctfd(relay)
    with app.app_context():
        set_config("verify_emails", True)
        with app.test_client() as client:
            client.get("/register")
            with client.session_transaction() as sess:
                data = {
                    "name": "user",
                    "email": "user@user.com",
                    "password": "password",
                    "nonce": sess.get("nonce"),
                }
            r = client.post("/register?next=/teams/invite", data=data)
            assert r.status_code == 302
            assert r.location.endswith("/teams/invite")
        assert [m["To"] for m in relay.mails] == ["user@user.com"]
        assert "/confirm/" in relay.mails[0]["Content"]

        client = login_as_user(app)
        Users.query.filter_by(name="user").update({"verified": True})
        app.db.session.commit()
        for n in range(7):
            r = client.patch(
                "/api/v1/users/me",
                json={"email": f"new{n}@user.com", "confirm": "password"},
            )
            assert r.status_code == 200
        assert [m["To"] for m in relay.mails[1:]] == [
            f"new{n}@user.com" for n in range(5)
        ]
        assert Users.query.filter_by(name="user").first().verified is False

        relay.reply = b"ERROR: message not accepted"
        with client.session_transaction() as sess:
            data = {"nonce": sess.get("nonce")}
        r = client.post("/confirm", data=data)
        assert "send the email" in r.get_data(as_text=True)
    destroy_ctfd(app)


def test_signup_redirects_are_unchanged():
    """Does signing up without confirmation still go where it did before"""
    app = create_ctfd()
    with app.app_context():
        with app.test_client() as client:
            for n, (query, target) in enumerate(
                [("", "/challenges"), ("?next=/users", "/users"), ("?next=//evil.com", "/challenges")]
            ):
                client.get("/logout")
                client.get("/register")
                with client.session_transaction() as sess:
                    data = {"name": f"u{n}", "email": f"u{n}@user.com", "password": "password", "nonce": sess.get("nonce")}
                r = client.post("/register" + query, data=data)
                assert r.location.endswith(target)
        register_user(app, name="last", email="last@user.com")
    destroy_ctfd(app)
