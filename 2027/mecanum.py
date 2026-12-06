#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor
from pybricks.parameters import Port, Stop, Direction
from pybricks.tools import wait

# This program requires LEGO EV3 MicroPython v2.0 or higher.
# No Mindsensors library is needed. This version uses only the brick's own
# four motor ports.

# ---------------------------------------------------------------------------
# HARDWARE LAYOUT  (change this section to match your robot)
# ---------------------------------------------------------------------------
#   Motor Port A -> Front Left wheel
#   Motor Port B -> Front Right wheel
#   Motor Port C -> Rear Left wheel
#   Motor Port D -> Rear Right wheel
#
# The motors on the right side face the opposite way from the left side, so
# they normally need COUNTERCLOCKWISE. If a wheel spins the wrong way in the
# test, flip its direction here.
front_left = Motor(Port.A, Direction.CLOCKWISE)
front_right = Motor(Port.B, Direction.COUNTERCLOCKWISE)
rear_left = Motor(Port.C, Direction.CLOCKWISE)
rear_right = Motor(Port.D, Direction.COUNTERCLOCKWISE)

# ---------------------------------------------------------------------------
# TUNING VALUES
# ---------------------------------------------------------------------------
DRIVE_SPEED = 50        # 0-100 default speed (percent)
MAX_SPEED_DPS = 800     # motor speed in degrees/second that counts as 100%

ev3 = EV3Brick()


# ---------------------------------------------------------------------------
# DRIVING FUNCTIONS
# ---------------------------------------------------------------------------
def stop_drive():
    """Brake all four wheels."""
    front_left.stop()
    front_right.stop()
    rear_left.stop()
    rear_right.stop()


def mecanum_drive(forward_speed, strafe_speed, turn_speed):
    """
    The one function every mecanum move is built from.
      forward_speed: + forward,      - backward
      strafe_speed:  + slide right,  - slide left
      turn_speed:    + turn right,   - turn left
    Speeds are -100 to 100. Moves can be mixed, e.g. mecanum_drive(40, 20, 0)
    drives diagonally. Starts the wheels and returns immediately.
    """
    fl = forward_speed + strafe_speed + turn_speed
    fr = forward_speed - strafe_speed - turn_speed
    rl = forward_speed - strafe_speed + turn_speed
    rr = forward_speed + strafe_speed - turn_speed

    # If any wheel is asked to go faster than 100, scale all four down
    # together so the robot still goes in the intended direction.
    biggest = max(abs(fl), abs(fr), abs(rl), abs(rr))
    if biggest > 100:
        scale = 100.0 / biggest
        fl, fr, rl, rr = fl * scale, fr * scale, rl * scale, rr * scale

    front_left.run(fl * MAX_SPEED_DPS / 100)
    front_right.run(fr * MAX_SPEED_DPS / 100)
    rear_left.run(rl * MAX_SPEED_DPS / 100)
    rear_right.run(rr * MAX_SPEED_DPS / 100)


def _drive(forward_speed, strafe_speed, turn_speed, duration_ms):
    mecanum_drive(forward_speed, strafe_speed, turn_speed)
    if duration_ms is not None:
        wait(duration_ms)
        stop_drive()


# Mecanum wheel cheat sheet (+ = wheel rolls the robot forward):
#
#                 FL   FR   RL   RR
#   forward        +    +    +    +
#   backward       -    -    -    -
#   turn left      -    +    -    +
#   turn right     +    -    +    -
#   strafe left    -    +    +    -
#   strafe right   +    -    -    +
#
# Pass duration_ms to move for a set time, or leave it as None to keep moving
# until you call stop_drive().

def forward(speed=DRIVE_SPEED, duration_ms=None):
    _drive(speed, 0, 0, duration_ms)


def backward(speed=DRIVE_SPEED, duration_ms=None):
    _drive(-speed, 0, 0, duration_ms)


def turn_left(speed=DRIVE_SPEED, duration_ms=None):
    _drive(0, 0, -speed, duration_ms)


def turn_right(speed=DRIVE_SPEED, duration_ms=None):
    _drive(0, 0, speed, duration_ms)


def strafe_left(speed=DRIVE_SPEED, duration_ms=None):
    _drive(0, -speed, 0, duration_ms)


def strafe_right(speed=DRIVE_SPEED, duration_ms=None):
    _drive(0, speed, 0, duration_ms)


# ---------------------------------------------------------------------------
# YOUR PROGRAM
# ---------------------------------------------------------------------------
def main():
    ev3.speaker.beep()

    # Test with the robot up on blocks first, then on the floor.
    forward(duration_ms=1000)
    wait(500)
    backward(duration_ms=1000)
    wait(500)
    turn_left(duration_ms=800)
    wait(500)
    turn_right(duration_ms=800)
    wait(500)
    strafe_left(duration_ms=1000)
    wait(500)
    strafe_right(duration_ms=1000)
    wait(500)

    ev3.speaker.beep()


try:
    main()
finally:
    # Runs even if the program crashes, so the robot never runs away.
    stop_drive()
