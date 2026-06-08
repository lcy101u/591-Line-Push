from unittest.mock import patch, MagicMock

from src import line_push


def _msgs():
    return [{"type": "flex", "altText": "a", "contents": {"type": "carousel", "contents": []}}]


def test_push_posts_messages_array(monkeypatch):
    monkeypatch.setenv("LINE_CHANNEL_ACCESS_TOKEN", "tok")
    monkeypatch.setenv("LINE_USER_ID", "U123")
    with patch("src.line_push.requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=200, text="{}")
        line_push.push(_msgs())
    args, kwargs = mock_post.call_args
    assert args[0] == "https://api.line.me/v2/bot/message/push"
    assert kwargs["headers"]["Authorization"] == "Bearer tok"
    assert kwargs["json"]["to"] == "U123"
    assert kwargs["json"]["messages"] == _msgs()


def test_push_raises_on_error_status(monkeypatch):
    monkeypatch.setenv("LINE_CHANNEL_ACCESS_TOKEN", "tok")
    monkeypatch.setenv("LINE_USER_ID", "U123")
    with patch("src.line_push.requests.post") as mock_post:
        mock_post.return_value = MagicMock(status_code=400, text="bad")
        try:
            line_push.push(_msgs())
            assert False, "should have raised"
        except RuntimeError as e:
            assert "400" in str(e)


def test_push_raises_when_secrets_missing(monkeypatch):
    monkeypatch.delenv("LINE_CHANNEL_ACCESS_TOKEN", raising=False)
    monkeypatch.delenv("LINE_USER_ID", raising=False)
    try:
        line_push.push(_msgs())
        assert False, "should have raised"
    except RuntimeError as e:
        assert "LINE_CHANNEL_ACCESS_TOKEN" in str(e)
