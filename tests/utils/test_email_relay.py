import json
from unittest.mock import patch

from CTFd.utils.email import sendmail
from tests.helpers import create_ctfd, destroy_ctfd


def test_sendmail_with_relay():
    """Does the relay provider send one JSON message and report failures"""
    app = create_ctfd()
    with app.app_context():
        app.config["MAIL_PROVIDER"] = "relay"
        app.config["MAIL_SERVER"] = "relay.example"
        app.config["MAIL_PORT"] = "4010"
        app.config["MAIL_PASSWORD"] = "key"
        with patch("socket.create_connection") as connect:
            assert sendmail("user@user.com", "hello", "Subject") == (True, "Email sent")
            connect.assert_called_once_with(("relay.example", 4010), timeout=5)
            sent = connect.return_value.__enter__.return_value.sendall.call_args[0][0]
            assert json.loads(sent) == {
                "Subject": "Subject",
                "To": "user@user.com",
                "Content": "hello",
                "Auth": "key",
            }
        with patch("socket.create_connection", side_effect=TimeoutError("timed out")):
            result, message = sendmail("user@user.com", "hello", "Subject")
            assert result is False
            assert "key" not in message
    destroy_ctfd(app)
