"""Unit tests for camera module."""

import pytest
from unittest.mock import Mock, patch

from robotapi.camera import CameraClient, DEFAULT_CAMERA_PORT, WAKE_SETTINGS
from robotapi.exceptions import RobotConnectionError

JPEG = b"\xff\xd8\xff\xe0fakejpegdata"


def _response(payload=JPEG):
    """A mock urlopen response whose read() returns payload."""
    resp = Mock()
    resp.read.return_value = payload
    resp.__enter__ = Mock(return_value=resp)
    resp.__exit__ = Mock(return_value=False)
    return resp


def _urls(mock_urlopen):
    """URLs passed to a mocked urlopen, in order."""
    return [call.args[0] for call in mock_urlopen.call_args_list]


class TestCameraClientInit:
    """Test camera client initialization."""

    def test_defaults(self):
        cam = CameraClient("10.0.0.57")
        assert cam.host == "10.0.0.57"
        assert cam.port == DEFAULT_CAMERA_PORT == 80

    def test_custom_port(self):
        cam = CameraClient("10.0.0.57", port=81)
        assert cam.port == 81


class TestCameraSettings:
    """Test sensor setting control."""

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_set_setting_builds_control_url(self, mock_urlopen):
        mock_urlopen.return_value = _response(b"")

        CameraClient("10.0.0.57").set_setting("brightness", 2)

        assert _urls(mock_urlopen) == ["http://10.0.0.57:80/control?var=brightness&val=2"]

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_apply_settings_sends_every_wake_setting(self, mock_urlopen):
        mock_urlopen.return_value = _response(b"")

        CameraClient("10.0.0.57").apply_settings()

        urls = _urls(mock_urlopen)
        assert len(urls) == len(WAKE_SETTINGS)
        for name, value in WAKE_SETTINGS.items():
            assert "http://10.0.0.57:80/control?var=%s&val=%d" % (name, value) in urls

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_unreachable_camera_raises(self, mock_urlopen):
        import urllib.error

        mock_urlopen.side_effect = urllib.error.URLError("no route to host")

        with pytest.raises(RobotConnectionError):
            CameraClient("10.0.0.57").set_setting("brightness", 0)


class TestCapture:
    """Test frame capture."""

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_capture_applies_settings_before_reading_frames(self, mock_urlopen):
        mock_urlopen.return_value = _response()

        CameraClient("10.0.0.57").capture(warmup=0, settle=0)

        urls = _urls(mock_urlopen)
        assert urls[-1] == "http://10.0.0.57:80/capture"
        assert len(urls) == len(WAKE_SETTINGS) + 1

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_capture_discards_warmup_frames_and_returns_last(self, mock_urlopen):
        frames = [b"\xff\xd8dark%d" % i for i in range(4)]
        read_frames = []

        def fake_urlopen(url, timeout=None):
            if url.endswith("/capture"):
                frame = frames.pop(0)
                read_frames.append(frame)
                return _response(frame)
            return _response(b"")

        mock_urlopen.side_effect = fake_urlopen

        got = CameraClient("10.0.0.57").capture(warmup=3, settle=0)

        assert len(read_frames) == 4
        assert got == read_frames[-1]

    @patch("robotapi.camera.urllib.request.urlopen")
    def test_save_writes_jpeg(self, mock_urlopen, tmp_path):
        mock_urlopen.return_value = _response()

        path = str(tmp_path / "frame.jpg")
        assert CameraClient("10.0.0.57").save(path, warmup=0) == path
        with open(path, "rb") as handle:
            assert handle.read() == JPEG
