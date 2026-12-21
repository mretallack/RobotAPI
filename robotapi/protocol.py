"""Protocol encoding/decoding for robot communication."""

import json
from typing import Dict, Any, Optional

# Command numbers
CMD_MOVEMENT = 3
CMD_OBSTACLE = 21
CMD_CAMERA = 106
CMD_STOP = 100

# Movement directions (command N=3).
# The firmware's own left/right are mirrored relative to the wheels on this
# robot: its "left" drives the left wheel forward and the right wheel back,
# which turns the car right.  These constants name the turn we want, so the
# left code drives the left wheel backward and the right wheel forward.
DIR_LEFT = 2
DIR_RIGHT = 1
DIR_FORWARD = 3
DIR_BACKWARD = 4

# Direct motor control (command N=1).  Used for forward/backward because the
# N=3 forward and backward paths run the firmware's gyro straight-line trim
# loop, which veers this robot off line.  N=1 drives the motor driver directly.
CMD_MOTOR = 1
MOTOR_BOTH = 0
MOTOR_LEFT = 1
MOTOR_RIGHT = 2
MOTOR_FORWARD = 1
MOTOR_BACKWARD = 2

# Camera directions
CAM_TILT_DOWN = 1
CAM_TILT_UP = 2
CAM_PAN_RIGHT = 3
CAM_PAN_LEFT = 4
CAM_CENTER = 5


def build_movement_cmd(direction: int, speed: int) -> Dict[str, Any]:
    """Build movement command.
    
    Args:
        direction: Movement direction (DIR_LEFT, DIR_RIGHT, DIR_FORWARD, DIR_BACKWARD)
        speed: Speed value (0-100)
        
    Returns:
        Command dictionary
    """
    return {"H": 22, "N": CMD_MOVEMENT, "D1": direction, "D2": speed}


def build_motor_cmd(
    speed: int, direction: int = MOTOR_FORWARD, motor: int = MOTOR_BOTH
) -> Dict[str, Any]:
    """Build a direct motor control command (N=1).

    Bypasses the firmware's direction control (N=3), whose forward and backward
    paths run a gyro straight-line trim loop that veers this robot.

    Args:
        speed: Speed value (0-100)
        direction: MOTOR_FORWARD or MOTOR_BACKWARD
        motor: MOTOR_BOTH, MOTOR_LEFT or MOTOR_RIGHT

    Returns:
        Command dictionary
    """
    return {"H": 22, "N": CMD_MOTOR, "D1": motor, "D2": speed, "D3": direction}


def build_obstacle_cmd() -> Dict[str, Any]:
    """Build obstacle detection command.
    
    Returns:
        Command dictionary
    """
    return {"H": 22, "N": CMD_OBSTACLE, "D1": 1}


def build_camera_cmd(direction: int) -> Dict[str, Any]:
    """Build camera control command.
    
    Args:
        direction: Camera direction (CAM_TILT_DOWN, CAM_TILT_UP, CAM_PAN_RIGHT, 
                   CAM_PAN_LEFT, CAM_CENTER)
        
    Returns:
        Command dictionary
    """
    return {"H": 22, "N": CMD_CAMERA, "D1": direction}


def build_stop_cmd() -> Dict[str, Any]:
    """Build stop command.
    
    Returns:
        Command dictionary
    """
    return {"N": CMD_STOP}


def encode_command(cmd: Dict[str, Any]) -> bytes:
    """Encode command dictionary to JSON bytes.
    
    Args:
        cmd: Command dictionary
        
    Returns:
        JSON-encoded bytes
    """
    return json.dumps(cmd).encode("utf-8")


def parse_response(data: str) -> Optional[Dict[str, Any]]:
    """Parse JSON response from robot.
    
    Args:
        data: Response string
        
    Returns:
        Parsed dictionary or None if not valid JSON
    """
    data = data.strip()
    
    # Handle heartbeat
    if data == "{Heartbeat}":
        return {"type": "heartbeat"}
    
    # Handle obstacle detection responses
    if "true" in data.lower():
        return {"type": "obstacle", "detected": True}
    if "false" in data.lower():
        return {"type": "obstacle", "detected": False}
    
    # Try to parse as JSON
    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return None
