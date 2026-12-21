"""Unit tests for controller module."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from robotapi.controller import RobotController, HeartbeatMonitor
from robotapi.exceptions import RobotConnectionError


class TestRobotControllerInit:
    """Test controller initialization."""

    def test_init(self):
        """Test controller initialization."""
        robot = RobotController("10.0.0.57", 100)
        assert robot.ip == "10.0.0.57"
        assert robot.port == 100
        assert not robot.is_connected()


class TestRobotControllerConnection:
    """Test connection management."""

    @patch("robotapi.controller.Connection")
    def test_connect(self, mock_conn_class):
        """Test connecting to robot."""
        mock_conn = Mock()
        mock_conn_class.return_value = mock_conn
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        mock_conn.connect.assert_called_once()

    @patch("robotapi.controller.Connection")
    def test_disconnect(self, mock_conn_class):
        """Test disconnecting from robot."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn_class.return_value = mock_conn
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        robot.disconnect()
        
        mock_conn.disconnect.assert_called_once()


class TestRobotControllerMovement:
    """Test movement commands."""

    @patch("robotapi.controller.Connection")
    def test_forward_no_obstacle(self, mock_conn_class):
        """Test forward movement without obstacle."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn.receive.return_value = None
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        result = robot.forward(0.2, 50)
        
        assert result is True
        assert mock_conn.send.called

    @patch("robotapi.controller.Connection")
    def test_backward(self, mock_conn_class):
        """Test backward movement."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn.receive.return_value = None
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        result = robot.backward(0.2, 50)
        
        assert result is True
        assert mock_conn.send.called

    @patch("robotapi.controller.Connection")
    def test_rotate_left(self, mock_conn_class):
        """Test left rotation."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn.receive.return_value = None
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        result = robot.rotate_left(0.2, 50)
        
        assert result is True
        assert mock_conn.send.called

    @patch("robotapi.controller.Connection")
    def test_rotate_right(self, mock_conn_class):
        """Test right rotation."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn.receive.return_value = None
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        result = robot.rotate_right(0.2, 50)
        
        assert result is True
        assert mock_conn.send.called

    def test_movement_not_connected(self):
        """Test movement when not connected."""
        robot = RobotController("10.0.0.57")
        
        with pytest.raises(RobotConnectionError):
            robot.forward(1.0)


class TestRobotControllerCamera:
    """Test camera control."""

    @patch("robotapi.controller.Connection")
    def test_camera_pan_left(self, mock_conn_class):
        """Test camera pan left."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        robot.camera_pan_left(2)
        
        assert mock_conn.send.call_count >= 2

    @patch("robotapi.controller.Connection")
    def test_camera_pan_right(self, mock_conn_class):
        """Test camera pan right."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        robot.camera_pan_right(2)
        
        assert mock_conn.send.call_count >= 2

    @patch("robotapi.controller.Connection")
    def test_camera_center(self, mock_conn_class):
        """Test camera center."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        
        robot = RobotController("10.0.0.57")
        robot._connection = mock_conn
        robot.connect()
        
        robot.camera_center()
        
        assert mock_conn.send.called


class TestRobotControllerSensors:
    """Test sensor methods."""

    def test_detect_obstacle(self):
        """Test obstacle detection."""
        robot = RobotController("10.0.0.57")
        robot._obstacle_detected = True
        
        result = robot.detect_obstacle()
        
        assert result is True
        assert robot._obstacle_detected is False

    def test_is_moving(self):
        """Test movement status."""
        robot = RobotController("10.0.0.57")
        
        assert robot.is_moving() is False
        
        robot._moving = True
        assert robot.is_moving() is True


class TestRobotControllerContextManager:
    """Test context manager support."""

    @patch("robotapi.controller.Connection")
    def test_context_manager(self, mock_conn_class):
        """Test using controller as context manager."""
        mock_conn = Mock()
        mock_conn.is_connected.return_value = True
        mock_conn_class.return_value = mock_conn
        
        with RobotController("10.0.0.57") as robot:
            robot._connection = mock_conn
            assert robot is not None
        
        mock_conn.disconnect.assert_called()


class TestRobotControllerCamera:
    """Test camera access through the controller."""

    def test_camera_port_defaults_to_80(self):
        """Test the camera web server port default."""
        robot = RobotController("10.0.0.57")

        assert robot.camera_port == 80

    @patch("robotapi.controller.CameraClient")
    def test_get_image_uses_camera_port_and_returns_jpeg(self, mock_cam_class):
        """Test get_image reaches the camera without the control connection."""
        mock_cam = Mock()
        mock_cam.capture.return_value = b"\xff\xd8jpeg"
        mock_cam_class.return_value = mock_cam

        robot = RobotController("10.0.0.57", camera_port=81)
        image = robot.get_image(warmup=5)

        mock_cam_class.assert_called_once_with("10.0.0.57", 81)
        mock_cam.capture.assert_called_once_with(warmup=5)
        assert image == b"\xff\xd8jpeg"

    @patch("robotapi.controller.CameraClient")
    def test_save_image_writes_to_path(self, mock_cam_class):
        """Test save_image passes the path through to the camera client."""
        mock_cam = Mock()
        mock_cam.save.return_value = "/tmp/frame.jpg"
        mock_cam_class.return_value = mock_cam

        robot = RobotController("10.0.0.57")

        assert robot.save_image("/tmp/frame.jpg", warmup=2) == "/tmp/frame.jpg"
        mock_cam.save.assert_called_once_with("/tmp/frame.jpg", warmup=2)

    @patch("robotapi.controller.CameraClient")
    def test_set_camera_setting_passes_through(self, mock_cam_class):
        """Test set_camera_setting passes name and value through."""
        mock_cam = Mock()
        mock_cam_class.return_value = mock_cam

        RobotController("10.0.0.57").set_camera_setting("ae_level", 2)

        mock_cam.set_setting.assert_called_once_with("ae_level", 2)
