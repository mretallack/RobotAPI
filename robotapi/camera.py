"""Camera access for the robot's ESP32 camera.

The camera is a separate ESP32 web server listening on port 80 (the
ESP32_CameraServer_AP sketch shipped in RobotFirmware).  It serves the current
frame as a JPEG at ``/capture`` and accepts sensor settings at
``/control?var=<name>&val=<n>``.

The catch is the auto-exposure: on this camera it can boot -- and can get
stuck -- returning almost black frames (a mean pixel value around 20 out of
255 in a well lit room) even though ``/status`` reports the normal defaults.
Re-applying the settings over ``/control`` restarts the exposure loop, which
then converges over the next frame or two.  So a capture here re-applies the
settings and throws the warm-up frames away, rather than trusting the first
JPEG the camera hands back.
"""

import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

from robotapi.exceptions import RobotConnectionError

DEFAULT_CAMERA_PORT = 80

# How long to leave between the settings change and the first frame, and
# between warm-up frames, so the exposure loop has time to move.
SETTLE_SECONDS = 0.4

# Sensor settings re-applied before a capture.  gainceiling 6 is the 128x
# hardware gain ceiling, which is what lets the camera lift a dim room;
# ae_level 0 and brightness 0 are the sensor's normal (unbiased) values.
WAKE_SETTINGS: Dict[str, int] = {
    "brightness": 0,
    "ae_level": 0,
    "gainceiling": 6,
    "aec": 1,
    "agc": 1,
}


class CameraClient:
    """Talks to the robot's ESP32 camera web server over HTTP."""

    def __init__(self, host: str, port: int = DEFAULT_CAMERA_PORT, timeout: float = 5.0):
        """Initialize camera client.

        Args:
            host: Robot IP address
            port: Camera web server port (default 80)
            timeout: HTTP timeout in seconds
        """
        self.host = host
        self.port = port
        self.timeout = timeout

    def _url(self, path: str, params: Optional[Dict[str, Any]] = None) -> str:
        url = "http://%s:%d%s" % (self.host, self.port, path)
        if params:
            url += "?" + urllib.parse.urlencode(params)
        return url

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> bytes:
        try:
            with urllib.request.urlopen(self._url(path, params), timeout=self.timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, OSError) as exc:
            raise RobotConnectionError(
                "Camera request to %s failed: %s" % (self.host, exc)
            ) from exc

    def set_setting(self, name: str, value: int) -> None:
        """Set one camera sensor setting.

        Args:
            name: ESP32 sensor setting (brightness, ae_level, gainceiling, aec, agc, ...)
            value: New value for that setting

        Raises:
            RobotConnectionError: If the camera cannot be reached
        """
        self._get("/control", {"var": name, "val": value})

    def apply_settings(self, settings: Optional[Dict[str, int]] = None) -> None:
        """Re-apply the sensor settings used to wake the exposure loop.

        Args:
            settings: Settings to apply (defaults to WAKE_SETTINGS)
        """
        for name, value in (settings or WAKE_SETTINGS).items():
            self.set_setting(name, value)

    def wake(self) -> None:
        """Re-apply settings and take one throwaway frame."""
        self.apply_settings()
        time.sleep(SETTLE_SECONDS)
        self._get("/capture")

    def capture(self, warmup: int = 3, settle: float = SETTLE_SECONDS) -> bytes:
        """Capture a JPEG frame with the exposure settled.

        The camera's settings are re-applied first and ``warmup`` frames are
        read and discarded, because the first frames after waking are the dark
        ones.  The last frame read is returned.

        Args:
            warmup: Number of frames to discard before keeping one (default 3)
            settle: Seconds to wait after re-applying settings (default 0.4)

        Returns:
            JPEG image data

        Raises:
            RobotConnectionError: If the camera cannot be reached
        """
        self.apply_settings()
        time.sleep(settle)

        frame = self._get("/capture")
        for _ in range(warmup):
            time.sleep(settle)
            frame = self._get("/capture")
        return frame

    def save(self, path: str, warmup: int = 3) -> str:
        """Capture a frame and write it to a file.

        Args:
            path: File to write the JPEG to
            warmup: Number of frames to discard before keeping one

        Returns:
            The path written to

        Raises:
            RobotConnectionError: If the camera cannot be reached
        """
        with open(path, "wb") as handle:
            handle.write(self.capture(warmup=warmup))
        return path

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
