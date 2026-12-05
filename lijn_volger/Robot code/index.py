from machine import Pin, PWM, ADC
from umqtt.simple import MQTTClient
import network
import time
import json

# ---------------- WIFI ----------------
# Staat in wifi_secrets.py (niet in git). Kopieer wifi_secrets.example.py
# naar wifi_secrets.py en vul het wachtwoord in.
from wifi_secrets import WIFI_SSID as wifi_ssid, WIFI_PASSWORD as wifi_password

# ---------------- MQTT ----------------
mqtt_broker_address = "mqtt.hbo-ict.net"
mqtt_broker_port    = 1883
mqtt_topic_base     = "student/SDAD25B5"
mqtt_topic_command  = f"{mqtt_topic_base}/robot/commando"
mqtt_topic_status   = f"{mqtt_topic_base}/robot/status"
mqtt_topic_location = f"{mqtt_topic_base}/robot/locatie"
mqtt_client_id      = "esp32_robot"

# ---------------- MOTORS ----------------
motor_right     = PWM(Pin(17), freq=30)
direction_right = Pin(13, Pin.OUT)
motor_left      = PWM(Pin(11), freq=30)
direction_left  = Pin(12, Pin.OUT)

motor_left.duty_u16(0)
motor_right.duty_u16(0)

# ---------------- SENSORS ----------------
sensor_far_left  = ADC(Pin(1), atten=ADC.ATTN_11DB)
sensor_left      = ADC(Pin(7), atten=ADC.ATTN_11DB)
sensor_middle    = ADC(Pin(6), atten=ADC.ATTN_11DB)
sensor_right     = ADC(Pin(5), atten=ADC.ATTN_11DB)
sensor_far_right = ADC(Pin(4), atten=ADC.ATTN_11DB)

# ---------------- SETTINGS ----------------
line_threshold = 30000
base_speed     = 0.10
max_pwm        = 65535
max_spin_time  = 2000

# ---------------- PID ----------------
pid_kp         = 0.05
pid_ki         = 0.0
pid_kd         = 0.14
pid_integral   = 0.0
pid_last_error = 0.0
sensor_weights = [-2.0, -1.0, 0.0, 1.0, 2.0]

# ---------------- WAYPOINT TABLE ----------------
locations = {
    "1": ["straight", "left",  "right", "left"],
    "2": ["right",    "left",  "straight"],
    "3": ["left",     "right", "right"]
}

# ---------------- STATE ----------------
robot_state              = "stop"
target_destination       = None
route_queue              = []
original_route           = []
current_step             = 0
last_intersection_time   = 0
was_at_intersection      = False
completing_straight      = False
spin_start_time          = 0
mqtt_client              = None
new_command              = None
last_status_time         = 0
pending_intersection_command = None


# ================================================================
# WIFI
# ================================================================
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(wifi_ssid, wifi_password)
    print("[WiFi] Verbinding maken", end="")
    for _ in range(20):
        if wlan.isconnected():
            print(f"\n[WiFi] Verbonden! IP: {wlan.ifconfig()[0]}")
            return True
        print(".", end="")
        time.sleep(0.5)
    print("\n[WiFi] Verbinding mislukt!")
    return False

def is_wifi_connected():
    return network.WLAN(network.STA_IF).isconnected()


# ================================================================
# MQTT
# ================================================================
def on_message(topic, payload):
    global new_command
    decoded_topic   = topic.decode()
    decoded_payload = payload.decode()
    print(f"[MQTT] {decoded_topic}: {decoded_payload}")
    if decoded_topic == mqtt_topic_command:
        new_command = decoded_payload


def process_command(raw: str):
    global robot_state, base_speed, pid_kp, pid_ki, pid_kd
    global pid_integral, pid_last_error
    global target_destination, route_queue, original_route
    global current_step, last_intersection_time, completing_straight
    global pending_intersection_command, was_at_intersection

    try:
        data   = json.loads(raw)
        action = data.get("action", "").lower()
    except Exception:
        action = raw.strip().lower()
        data   = {}

    if action in ("forward", "left", "right"):
        if robot_state == "waiting":
            pending_intersection_command = action
            print(f"[NAV] Kruispunt commando ontvangen: {action}")
        else:
            print(f"[NAV] '{action}' genegeerd – robot wacht niet bij kruispunt")
        return

    if action == "stop":
        robot_state = "stop"
        stop()
        completing_straight = False
        pending_intersection_command = None
        print("[ROBOT] Gestopt")
        publish_status()

    elif action == "follow":
        _reset_pid()
        target_destination = None
        route_queue        = []
        completing_straight = False
        pending_intersection_command = None
        robot_state        = "follow"
        print("[ROBOT] Vrij rijden gestart")
        publish_status()

    elif action == "speed":
        base_speed = float(data.get("speed", base_speed))
        print(f"[SPEED] Snelheid aangepast naar {base_speed:.2f}")
        publish_status()

    elif action == "pid":
        pid_kp         = float(data.get("kp", pid_kp))
        pid_ki         = float(data.get("ki", pid_ki))
        pid_kd         = float(data.get("kd", pid_kd))
        pid_integral   = 0.0
        pid_last_error = 0.0
        print(f"[PID] Kp={pid_kp}  Ki={pid_ki}  Kd={pid_kd}")
        publish_status()

    elif action in locations:
        target_destination     = action
        route_queue            = list(locations[action])
        original_route         = list(route_queue)
        current_step           = 0
        last_intersection_time = 0
        was_at_intersection    = False
        completing_straight    = False
        pending_intersection_command = None
        _reset_pid()
        robot_state = "follow"
        print(f"[NAV] Bestemming: {target_destination}  route: {route_queue}")
        publish_status()

    else:
        print(f"[ROBOT] Onbekend commando: '{action}'")


def publish_status():
    if mqtt_client is None:
        return
    payload = json.dumps({
        "status": robot_state,
        "bestemming": target_destination,
        "stappen_over": len(route_queue),
        "huidige_stap": current_step,
        "snelheid": round(base_speed, 2),
        "pid": {"kp": pid_kp, "ki": pid_ki, "kd": pid_kd},
        "timestamp": time.ticks_ms()
    })
    try:
        mqtt_client.publish(mqtt_topic_status, payload, retain=True)
        print(f"[MQTT] Status gepubliceerd: {payload}")
    except Exception as e:
        print(f"[MQTT] Publish fout: {e}")


def publish_location():
    if mqtt_client is None:
        return
    payload = json.dumps({
        "bestemming": target_destination,
        "stap":       current_step,
        "resterend":  route_queue
    })
    try:
        mqtt_client.publish(mqtt_topic_location, payload, retain=True)
        print(f"[MQTT] Locatie gepubliceerd: {payload}")
    except Exception as e:
        print(f"[MQTT] Locatie publish fout: {e}")


def connect_mqtt():
    global mqtt_client
    try:
        client = MQTTClient(mqtt_client_id, mqtt_broker_address, mqtt_broker_port)
        client.set_callback(on_message)
        client.connect()
        client.subscribe(mqtt_topic_command)
        print(f"[MQTT] Verbonden, geabonneerd op {mqtt_topic_command}")
        mqtt_client = client
        publish_status()   # broadcast initial state immediately after connecting
    except Exception as e:
        print(f"[MQTT] Verbinding mislukt: {e}")
        mqtt_client = None


# ================================================================
# MOVEMENT
# ================================================================
def stop():
    motor_left.duty_u16(0)
    motor_right.duty_u16(0)

def _reset_pid():
    global pid_integral, pid_last_error
    pid_integral   = 0.0
    pid_last_error = 0.0

def _drive_forward(duration_ms):
    """Drive straight forward for a fixed time (ms). Used to clear intersections."""
    direction_left.value(1)
    direction_right.value(0)
    motor_left.duty_u16(int(max_pwm * base_speed))
    motor_right.duty_u16(int(max_pwm * base_speed))
    time.sleep_ms(duration_ms)

def compute_error(readings):
    active = [sensor_weights[i] for i, r in enumerate(readings) if r]
    if not active:
        return None
    return sum(active) / len(active)

def drive_pid(error):
    global pid_integral, pid_last_error
    if abs(error) >= 1.5:
        pid_integral   = 0.0
        pid_last_error = error
        if error > 0:
            left_duty, right_duty = base_speed, 0.0
        else:
            left_duty, right_duty = 0.0, base_speed
    else:
        pid_integral  += error
        pid_integral   = max(-5.0, min(5.0, pid_integral))
        derivative     = error - pid_last_error
        pid_last_error = error
        correction     = pid_kp * error + pid_ki * pid_integral + pid_kd * derivative
        left_duty  = max(0.0, min(1.0, base_speed + correction))
        right_duty = max(0.0, min(1.0, base_speed - correction))

    # Forward: left=1, right=0
    direction_left.value(1)
    direction_right.value(0)
    motor_left.duty_u16(int(max_pwm * left_duty))
    motor_right.duty_u16(int(max_pwm * right_duty))

def is_intersection(readings):
    """
    Detect a true intersection/corner.
    Readings: [far_left, left, middle, right, far_right]
    
    A true intersection has:
    - Middle sensor sees the line (readings[2] == True)
    - AND at least one lateral path (left pair OR right pair also sees line)
    
    A straight segment has only middle active (or barely active edges).
    """
    fl, l, m, r, fr = readings
    
    # Must have centre line
    if not m:
        return False
    
    # Check for lateral branches
    has_left_branch = l  # left can see branch
    has_right_branch = r  # right can see branch
    
    # True intersection: centre + at least one side branch
    return has_left_branch or has_right_branch

def available_paths(readings):
    """
    Determine which directions are available at an intersection.
    Readings: [far_left, left, middle, right, far_right]
    """
    fl, l, m, r, fr = readings
    
    return {
        "left": l,           # left branch is left sensor
        "straight": m,       # straight is middle sensor
        "right": r,          # right branch is right sensor
    }

def _apply_turn(direction):
    """
    Spin in place.
    Forward convention: direction_left=1 (forward), direction_right=0 (forward).
    Reversing a motor means flipping its direction pin.
      Turn LEFT:  left motor backward (0), right motor forward (0) → pivot left
      Turn RIGHT: left motor forward  (1), right motor backward (1) → pivot right
    """
    if direction == "left":
        direction_left.value(0)   # left backward
        direction_right.value(0)  # right forward
    else:
        direction_left.value(1)   # left forward
        direction_right.value(1)  # right backward
    motor_left.duty_u16(int(max_pwm * base_speed))
    motor_right.duty_u16(int(max_pwm * base_speed))

def turn_at_intersection(direction):
    """
    Execute a turn at an intersection, then drive forward until the robot
    is clearly on the new straight path before returning to PID control.
    """
    global current_step, was_at_intersection, last_intersection_time

    if direction == "forward":
        direction = "straight"

    print(f"[NAV] Afslag: {direction}  (stap {current_step + 1})")

    # Nudge forward so the robot's centre is over the junction cross-point
    _drive_forward(150)

    if direction == "straight":
        # Just drive forward through the intersection to clear it
        _drive_forward(300)
        current_step += 1
        publish_location()
        # Mark intersection as handled; cooldown prevents re-triggering
        was_at_intersection  = True
        last_intersection_time = time.ticks_ms()
        return

    # ---- Phase 1: rotate until centre sensor LEAVES the current line ----
    # (centre reads >= threshold means it's on white = off the line)
    timeout = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), timeout) < 1500:
        _apply_turn(direction)
        if sensor_middle.read_u16() >= line_threshold:   # lost the line → keep turning
            pass
        else:
            break   # centre is now on the new line
        time.sleep(0.01)

    # ---- Phase 2: keep rotating until centre sensor FINDS the new line ----
    # (centre reads < threshold means it's on the dark line)
    timeout = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), timeout) < 2000:
        _apply_turn(direction)
        if sensor_middle.read_u16() < line_threshold:   # found the new line
            break
        time.sleep(0.01)

    # ---- Drive forward to fully exit the junction area ----
    # This ensures the robot is on a clean straight segment before PID resumes,
    # and prevents the intersection detector from immediately re-triggering.
    _drive_forward(250)

    current_step += 1
    publish_location()

    # Reset intersection tracking so PID can run cleanly on the new path
    was_at_intersection    = False
    last_intersection_time = time.ticks_ms()

def start_spin():
    """Lost-line recovery: spin in place (right) to search for the line."""
    direction_left.value(1)
    direction_right.value(1)
    motor_left.duty_u16(int(max_pwm * base_speed))
    motor_right.duty_u16(int(max_pwm * base_speed))


# ================================================================
# BOOT
# ================================================================
connect_wifi()
if is_wifi_connected():
    connect_mqtt()
else:
    print("[MQTT] Overgeslagen: geen WiFi")

last_status_time = time.ticks_ms()


# ================================================================
# MAIN LOOP
# ================================================================
while True:

    # ---- WiFi / MQTT watchdog ----
    if is_wifi_connected():
        if mqtt_client is None:
            connect_mqtt()
        if mqtt_client:
            try:
                mqtt_client.check_msg()
            except Exception:
                print("[MQTT] Verbinding verloren, herverbinden...")
                mqtt_client = None
                robot_state = "stop"
                stop()
    else:
        mqtt_client = None
        robot_state = "stop"
        stop()

    # ---- apply queued command ----
    if new_command is not None:
        process_command(new_command)
        new_command = None

    # ---- periodic status publish every 2 s ----
    if mqtt_client and time.ticks_diff(time.ticks_ms(), last_status_time) >= 2000:
        publish_status()
        last_status_time = time.ticks_ms()   # reset timer after every publish

    # ---- read sensors ----
    readings = [
        sensor_far_left.read_u16()  < line_threshold,
        sensor_left.read_u16()      < line_threshold,
        sensor_middle.read_u16()    < line_threshold,
        sensor_right.read_u16()     < line_threshold,
        sensor_far_right.read_u16() < line_threshold,
    ]
    print(f"[SENSORS] FL:{int(readings[0])} L:{int(readings[1])} M:{int(readings[2])} R:{int(readings[3])} FR:{int(readings[4])}")

    # ================================================================
    # STATE MACHINE
    # ================================================================
    if robot_state == "follow":
        at_intersection = is_intersection(readings)
        paths = available_paths(readings)

        # Intersection detection with debouncing
        if at_intersection and time.ticks_diff(time.ticks_ms(), last_intersection_time) >= 500:
            # We're at a true intersection
            print(f"[NAV] Intersection detected. Available paths: {paths}")

            if route_queue:
                next_turn = route_queue[0]
                
                if next_turn == "straight":
                    # Continue straight through
                    if paths.get("straight", False):
                        print(f"[NAV] Going straight")
                        route_queue.pop(0)
                        # Execute the straight-through turn
                        turn_at_intersection("straight")
                        publish_status()
                    else:
                        print(f"[NAV] ERROR: straight requested but not available!")
                
                elif paths.get(next_turn, False):
                    # Requested turn is available → execute it
                    print(f"[NAV] Turning {next_turn}")
                    route_queue.pop(0)
                    turn_at_intersection(next_turn)
                    publish_status()
                else:
                    # Requested turn not available
                    available = [d for d in ["left", "straight", "right"] if paths.get(d, False)]
                    print(f"[NAV] Requested '{next_turn}' not available. Available: {available}")
                    # Stop and wait to avoid wrong turns
                    stop()
        
        # ---- Normal line-following (PID control) when NOT at intersection ----
        elif not at_intersection:
            error = compute_error(readings)
            if error is not None:
                # Line is visible → drive with PID
                drive_pid(error)
            else:
                # Line lost → spin to recover
                print("[ROBOT] Lijn kwijt, spinnen...")
                robot_state = "spin"
                spin_start_time = time.ticks_ms()
                start_spin()
                publish_status()

    elif robot_state == "waiting":
        # Stopped at intersection, waiting for manual turn command
        stop()

        if pending_intersection_command is not None:
            cmd = pending_intersection_command
            pending_intersection_command = None
            turn_at_intersection(cmd)
            _reset_pid()
            robot_state = "follow"
            publish_status()

    elif robot_state == "spin":
        # Searching for the line after it was lost
        error = compute_error(readings)
        elapsed = time.ticks_diff(time.ticks_ms(), spin_start_time)
        if error is not None:
            # Found the line → resume following
            robot_state = "follow"
            _reset_pid()
            drive_pid(error)
            publish_status()
        elif elapsed > max_spin_time:
            # Spin timeout → give up, stop
            robot_state = "stop"
            stop()
            publish_status()

    elif robot_state == "arrived":
        stop()

    elif robot_state == "stop":
        stop()

    time.sleep(0.02)