#!/usr/bin/env pybricks-micropython
from pybricks.hubs import EV3Brick
from pybricks.ev3devices import Motor
from pybricks.parameters import Port, Stop, Direction, Button
from pybricks.tools import wait, StopWatch

# The Mindsensors library must be saved in the SAME project folder as this
# file and named  mindsensors.py
from mindsensors import MMX, LINELEADER, LSA

# This program requires LEGO EV3 MicroPython v2.0 or higher.
'''This code was made by Claude AI to run mecanum wheels and a line bar sensor with two multiplexers'''

# ---------------------------------------------------------------------------
# HARDWARE LAYOUT  (change this section to match your robot)
# ---------------------------------------------------------------------------
#   Sensor Port 1 -> Motor Multiplexer #1 (LEFT side):
#                        motor 1 = Front Left,  motor 2 = Rear Left
#   Sensor Port 2 -> Motor Multiplexer #2 (RIGHT side):
#                        motor 1 = Front Right, motor 2 = Rear Right
#   Sensor Port 3 -> 8-sensor line follower bar
#   Motor Port A  -> Arm motor (raises / lowers the claw)
#   Motor Port B  -> Claw motor (opens / closes)
#
# Both multiplexers can keep the default I2C address because each one is on
# its own sensor port.

left_mmx = MMX(Port.S1)
right_mmx = MMX(Port.S2)

# Which Mindsensors bar do you have?
#   "LineLeader" -> LineLeader (has a built-in steering output)
#   "LSA"        -> Light Sensor Array
# Either way this program does its own steering math from the 8 readings,
# so the rest of the code is identical.
LINE_SENSOR_TYPE = "LineLeader"

if LINE_SENSOR_TYPE == "LineLeader":
    line_sensor = LINELEADER(Port.S3)
else:
    line_sensor = LSA(Port.S3)

# Direction is CLOCKWISE or COUNTERCLOCKWISE. Flip it if the arm or claw
# moves the wrong way.
arm_motor = Motor(Port.A, Direction.CLOCKWISE)
claw_motor = Motor(Port.B, Direction.CLOCKWISE)

# name: (multiplexer, motor number on that multiplexer, direction)
# Right-side motors usually face the opposite way from left-side motors, so
# they start at -1. If a wheel spins the wrong way in the test, flip its sign.
M1 = MMX.MMX_Motor_1
M2 = MMX.MMX_Motor_2
MOTORS = {
    "front_left":  (left_mmx,  M1,  1),
    "rear_left":   (left_mmx,  M2,  1),
    "front_right": (right_mmx, M1, -1),
    "rear_right":  (right_mmx, M2, -1),
}

# ---------------------------------------------------------------------------
# TUNING VALUES
# ---------------------------------------------------------------------------
DRIVE_SPEED = 50          # 0-100 default driving speed

ARM_SPEED = 200           # degrees per second
ARM_TRAVEL_DEG = 360      # degrees the arm moves between down and up

CLAW_SPEED = 300          # degrees per second
CLAW_DUTY_LIMIT = 40      # % power while pushing against a stop or an object.
                          # Lower = gentler grip.

# Line follower settings
DARK_LINE_ON_LIGHT = True # True = black line on white floor
LINE_BAR_REVERSED = False # True if sensor 1 on the bar is on the robot's RIGHT
NOISE_FLOOR = 20          # darkness readings (0-100) below this are ignored
MIN_LINE_TOTAL = 40       # total darkness needed to say "I see the line"

ev3 = EV3Brick()


# ---------------------------------------------------------------------------
# LOW-LEVEL HELPERS
# ---------------------------------------------------------------------------
def _clamp(speed):
    return max(-100, min(100, int(speed)))


def _to_byte(speed):
    # The multiplexer expects a signed speed sent as one byte, so negative
    # numbers must be converted (-50 becomes 206, and so on).
    return _clamp(speed) & 0xFF


def _spin(name, speed):
    """Start a wheel spinning at a speed (-100..100) and return immediately."""
    mmx, motor, direction = MOTORS[name]
    mmx.setSpeed(motor, _to_byte(speed * direction))


# ---------------------------------------------------------------------------
# DRIVING FUNCTIONS
# ---------------------------------------------------------------------------
def stop_drive():
    """Brake all four wheels."""
    left_mmx.brake(MMX.MMX_Motor_Both)
    right_mmx.brake(MMX.MMX_Motor_Both)


def mecanum_drive(forward_speed, strafe_speed, turn_speed):
    """
    The one function every mecanum move is built from.
      forward_speed: + forward,      - backward
      strafe_speed:  + slide right,  - slide left
      turn_speed:    + turn right,   - turn left
    Moves can be mixed, e.g. mecanum_drive(40, 20, 0) drives diagonally.
    Starts the wheels and returns immediately.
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

    _spin("front_left", fl)
    _spin("front_right", fr)
    _spin("rear_left", rl)
    _spin("rear_right", rr)


def _drive(forward_speed, strafe_speed, turn_speed, duration_ms):
    mecanum_drive(forward_speed, strafe_speed, turn_speed)
    if duration_ms is not None:
        wait(duration_ms)
        stop_drive()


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
# ARM AND CLAW FUNCTIONS
# ---------------------------------------------------------------------------
def arm_up(degrees=ARM_TRAVEL_DEG, speed=ARM_SPEED):
    arm_motor.run_angle(speed, degrees, then=Stop.HOLD, wait=True)


def arm_down(degrees=ARM_TRAVEL_DEG, speed=ARM_SPEED):
    arm_motor.run_angle(speed, -degrees, then=Stop.HOLD, wait=True)


def claw_open():
    # Runs until the claw hits its fully-open stop, then lets go.
    claw_motor.run_until_stalled(CLAW_SPEED, then=Stop.COAST,
                                 duty_limit=CLAW_DUTY_LIMIT)


def claw_close():
    # Runs until the claw closes on an object (or itself), then holds the grip.
    claw_motor.run_until_stalled(-CLAW_SPEED, then=Stop.HOLD,
                                 duty_limit=CLAW_DUTY_LIMIT)


# ---------------------------------------------------------------------------
# LINE SENSOR
# ---------------------------------------------------------------------------
def _wait_for_center_button():
    while Button.CENTER not in ev3.buttons.pressed():
        wait(20)
    while Button.CENTER in ev3.buttons.pressed():
        wait(20)


def calibrate_line_sensor():
    """
    Teach the bar what white and black look like. Run this whenever the floor
    or lighting changes. The bar stores the result, so you don't need to run
    it every time you start the program.
    """
    line_sensor.Wakeup()          # make sure the bar's LEDs are on

    ev3.screen.clear()
    ev3.screen.print("Bar over WHITE")
    ev3.screen.print("Press CENTER")
    _wait_for_center_button()
    line_sensor.White_Cal()
    wait(500)

    ev3.screen.clear()
    ev3.screen.print("Bar over BLACK")
    ev3.screen.print("Press CENTER")
    _wait_for_center_button()
    line_sensor.Black_Cal()
    wait(500)

    ev3.screen.clear()
    ev3.screen.print("Calibrated!")
    ev3.speaker.beep()


def read_line_values():
    """The 8 calibrated sensor readings as a list, left to right."""
    values = list(line_sensor.ReadRaw_Calibrated())
    if LINE_BAR_REVERSED:
        values.reverse()
    return values


# How far left or right each of the 8 sensors is from the center of the bar.
SENSOR_POSITIONS = [-7, -5, -3, -1, 1, 3, 5, 7]


def read_line_position():
    """
    Where is the line under the bar?
      -7 = far left, 0 = centered, +7 = far right.
    Returns None if the bar can't see the line at all.
    """
    total = 0
    weighted = 0
    for value, position in zip(read_line_values(), SENSOR_POSITIONS):
        darkness = (100 - value) if DARK_LINE_ON_LIGHT else value
        if darkness < NOISE_FLOOR:
            darkness = 0
        total += darkness
        weighted += darkness * position

    if total < MIN_LINE_TOTAL:
        return None
    return weighted / total


def show_line_values(seconds=20):
    """
    Debug helper: prints the 8 readings and the line position over and over.
    Slide the bar over the line by hand and watch the numbers to check the
    calibration, LINE_BAR_REVERSED and DARK_LINE_ON_LIGHT settings.
    """
    watch = StopWatch()
    while watch.time() < seconds * 1000:
        print(read_line_values(), read_line_position())
        wait(200)


# ---------------------------------------------------------------------------
# LINE FOLLOWING WITH MECANUM WHEELS
# ---------------------------------------------------------------------------
# With mecanum wheels there are two ways to get the bar back over the line:
#   "turn"   - steer like a normal car (rotate the robot toward the line)
#   "strafe" - slide sideways toward the line while still pointing forward
#   "both"   - strafe plus a little turning. Usually the best on curves.
#
# Each mode is (strafe weight, turn weight).
FOLLOW_MODES = {
    "turn":   (0.0, 1.0),
    "strafe": (1.0, 0.0),
    "both":   (1.0, 0.5),
}


def line_follow(speed=40, mode="both", kp=4.0, kd=2.0,
                duration_ms=None, lost_timeout_ms=500):
    """
    Follow a line using the 8-sensor bar. Stops when:
      - duration_ms has passed (if you gave one),
      - the line has been lost for lost_timeout_ms, or
      - you press the CENTER button on the brick.

    speed: forward speed 0-100. Start slow (30) and speed up once it works.
    kp:    how hard to correct for the line being off-center.
           Too low = drifts off the line. Too high = wobbles.
    kd:    damping. Raise it if the robot wobbles side to side.
    mode:  "turn", "strafe" or "both" (see above).
    """
    strafe_weight, turn_weight = FOLLOW_MODES[mode]

    watch = StopWatch()
    last_position = 0
    lost_since = None

    while True:
        if Button.CENTER in ev3.buttons.pressed():
            break
        if duration_ms is not None and watch.time() > duration_ms:
            break

        position = read_line_position()

        if position is None:
            # Line lost: keep correcting toward the side it was last seen on.
            if lost_since is None:
                lost_since = watch.time()
            if watch.time() - lost_since > lost_timeout_ms:
                break
            position = 7 if last_position >= 0 else -7
        else:
            lost_since = None

        # PD control: kp reacts to how far off we are, kd reacts to how
        # fast the error is changing.
        correction = kp * position + kd * (position - last_position)
        last_position = position

        # Positive position = line is to the right = slide / turn right.
        mecanum_drive(speed,
                      correction * strafe_weight,
                      correction * turn_weight)
        wait(10)

    stop_drive()


# ---------------------------------------------------------------------------
# SAFETY
# ---------------------------------------------------------------------------
def shutdown():
    """Let every motor go limp (also releases the arm's hold)."""
    left_mmx.float(MMX.MMX_Motor_Both)
    right_mmx.float(MMX.MMX_Motor_Both)
    arm_motor.stop()
    claw_motor.stop()


# ---------------------------------------------------------------------------
# YOUR PROGRAM
# ---------------------------------------------------------------------------
CALIBRATE_ON_START = False   # set True the first time, or when the floor changes
RUN_DRIVE_TESTS = True
RUN_ARM_TESTS = True
RUN_LINE_FOLLOW = False      # set True once the line values look right


def main():
    ev3.speaker.beep()

    # Check that both multiplexers answer. A blank line means that one isn't
    # connected properly.
    print("Left MMX: ", left_mmx.GetFirmwareVersion())
    print("Right MMX:", right_mmx.GetFirmwareVersion())

    if CALIBRATE_ON_START:
        calibrate_line_sensor()

    if RUN_DRIVE_TESTS:
        # Test with the robot up on blocks first.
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

    if RUN_ARM_TESTS:
        claw_open()
        arm_down()
        claw_close()
        arm_up()

    if RUN_LINE_FOLLOW:
        # Put the robot with the bar over the line, then press the brick's
        # CENTER button when you want it to stop.
        line_follow(speed=30, mode="both")

    ev3.speaker.beep()


try:
    main()
finally:
    # Runs even if the program crashes, so the robot never runs away.
    stop_drive()
    shutdown()
