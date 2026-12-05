# =============================================================
# main.py — ESP32s3 Shuttlebus "Shania" — Lake Side Mania
# =============================================================
# Sprint 2: Navigatie naar routepunt en objectdetectie
#
# Functionaliteit:
#   - Lijnvolging met 5 LDR-sensoren
#   - Kruispuntdetectie (3+ sensoren op zwart)
#   - Navigatie via MQTT-instructies (vooruit/links/rechts)
#   - Objectdetectie met HC-SR04 ultrasone sensor
#   - Status en percentage terugkoppeling via MQTT
#
# MQTT Topics:
#   Subscribe: student/robot1/nav         (instructies van HMI)
#   Publish:   student/robot1/status      (wachtende/rijdende/fout)
#   Publish:   student/robot1/percentage  (0-100)
# =============================================================

from machine import Pin, PWM, ADC, time_pulse_us
import time
import network
from umqtt.simple import MQTTClient

# =============================================================
# CONFIGURATIE — Pas aan naar jullie setup
# =============================================================

# WiFi instellingen staan in wifi_secrets.py (staat niet in git).
# Kopieer wifi_secrets.example.py naar wifi_secrets.py en vul het wachtwoord in.
from wifi_secrets import WIFI_SSID, WIFI_PASSWORD

# MQTT instellingen
MQTT_BROKER = "mqtt.hbo-ict.net"
MQTT_PORT = 1883
ROBOT_ID = "robot1"

# MQTT Topics
TOPIC_NAV = f"student/{ROBOT_ID}/nav"
TOPIC_STATUS = f"student/{ROBOT_ID}/status"
TOPIC_PERCENTAGE = f"student/{ROBOT_ID}/percentage"

# Sensor drempelwaarde (LDR: lager = zwart/lijn)
THRESHOLD = 30000

# Snelheden
BASE_SPEED = 0.15       # Normale rijsnelheid
TURN_SPEED = 0.15       # Snelheid tijdens bocht
SLOW_SPEED = 0.13       # Snelheid bij nadering kruispunt

# Object detectie
OBJECT_AFSTAND_CM = 15  # Minimale afstand voor detectie (cm)

# Kruispunt timing
KRUISPUNT_DOORRIJD_TIJD = 0.35  # Seconden doorrijden voorbij kruispunt
BOCHT_TIMEOUT = 3.0              # Max seconden voor een bocht

# Reconnectie
HERVERBIND_INTERVAL_MS = 5000    # Elke 5 seconden opnieuw proberen
MAX_HERVERBIND_POGINGEN = 3      # Max pogingen per keer


# =============================================================
# HARDWARE SETUP
# =============================================================

# --- Motoren ---
motor1_pwm = PWM(Pin(17), freq=30)
motor1_in1 = Pin(13, Pin.OUT)

motor2_pwm = PWM(Pin(11), freq=30)
motor2_in1 = Pin(12, Pin.OUT)

# --- LDR sensoren (links naar rechts) ---
ldr1 = ADC(Pin(2), atten=ADC.ATTN_11DB)   # Meest links
ldr2 = ADC(Pin(1), atten=ADC.ATTN_11DB)   # Links-midden
ldr3 = ADC(Pin(7), atten=ADC.ATTN_11DB)   # Center
ldr4 = ADC(Pin(6), atten=ADC.ATTN_11DB)   # Rechts-midden
ldr5 = ADC(Pin(5), atten=ADC.ATTN_11DB)   # Meest rechts

# --- Ultrasone sensor HC-SR04 ---
sonar_vcc = Pin(8, Pin.OUT)
sonar_vcc.value(1) 
trigger_pin = Pin(18, Pin.OUT)
echo_pin = Pin(19, Pin.IN)

seven_segment_display = [
    Pin(0, Pin.OUT),  # A
    Pin(4, Pin.OUT),  # B
    Pin(10, Pin.OUT),  # C
    Pin(21, Pin.OUT),  # D
    Pin(3, Pin.OUT),  # E
    Pin(46, Pin.OUT),  # F
    Pin(14, Pin.OUT)   # G
]

SSD_CIJFERS = {
    0: [1, 1, 1, 1, 1, 1, 0],
    1: [0, 1, 1, 0, 0, 0, 0],
    2: [1, 1, 0, 1, 1, 0, 1],
    3: [1, 1, 1, 1, 0, 0, 1],
    4: [0, 1, 1, 0, 0, 1, 1],
    5: [1, 0, 1, 1, 0, 1, 1],
    6: [1, 0, 1, 1, 1, 1, 1],
    7: [1, 1, 1, 0, 0, 0, 0],
    8: [1, 1, 1, 1, 1, 1, 1],
    9: [1, 1, 1, 1, 0, 1, 1],
}


ssd_common = Pin(9, Pin.OUT)

current_location = 0


def ssd_show_digit(digit: int) -> None:
    """Zet het zeven-segment display op het gegeven cijfer.

    Verwacht een cijfer 0-9 dat aanwezig is in `SSD_CIJFERS`.
    """
    if digit not in SSD_CIJFERS:
        return

    pattern = SSD_CIJFERS[digit]
    # Activeer common en zet segmenten volgens patroon
    try:
        ssd_common.value(0)
    except Exception:
        # Sommige boards gebruiken inverse logic; best effort
        pass

    for pin, val in zip(seven_segment_display, pattern):
        pin.value(val)


def ssd_clear() -> None:
    """Schakelt alle segmenten uit en deactiveert common."""
    for pin in seven_segment_display:
        try:
            pin.value(0)
        except Exception:
            pass
    try:
        ssd_common.value(1)
    except Exception:
        pass


def ssd_show_for(digit: int, seconds: float) -> None:
    """Toont een cijfer voor een aantal seconden en schakelt daarna uit."""
    ssd_show_digit(digit)
    time.sleep(seconds)
    ssd_clear()



# =============================================================
# MOTOR FUNCTIES
# =============================================================

def drive_forward(speed):
    """Rij vooruit met opgegeven snelheid (0.0 - 1.0)."""
    motor1_pwm.duty_u16(int(65535 * speed))
    motor2_pwm.duty_u16(int(65535 * speed))
    motor1_in1.value(0)
    motor2_in1.value(1)


def drive_left(speed):
    """Draai naar links: linkermotor (motor2) achteruit, rechtermotor (motor1) vooruit."""
    motor1_pwm.duty_u16(int(65535 * speed))
    motor2_pwm.duty_u16(int(65535 * speed))
    motor1_in1.value(0)   # Rechtermotor vooruit
    motor2_in1.value(0)   # Linkermotor achteruit


def drive_right(speed):
    """Draai naar rechts: rechtermotor (motor1) achteruit, linkermotor (motor2) vooruit."""
    motor1_pwm.duty_u16(int(65535 * speed))
    motor2_pwm.duty_u16(int(65535 * speed))
    motor1_in1.value(1)   # Rechtermotor achteruit
    motor2_in1.value(1)   # Linkermotor vooruit


def stop():
    """Stop beide motoren."""
    motor1_pwm.duty_u16(0)
    motor2_pwm.duty_u16(0)


def correctie_links():
    """Kleine correctie naar links: rechtermotor (motor1) snel, linkermotor (motor2) langzaam."""
    motor1_pwm.duty_u16(int(65535 * TURN_SPEED))
    motor2_pwm.duty_u16(int(65535 * TURN_SPEED * 0.5))
    motor1_in1.value(0)
    motor2_in1.value(1)


def correctie_rechts():
    """Kleine correctie naar rechts: linkermotor (motor2) snel, rechtermotor (motor1) langzaam."""
    motor1_pwm.duty_u16(int(65535 * TURN_SPEED * 0.5))
    motor2_pwm.duty_u16(int(65535 * TURN_SPEED))
    motor1_in1.value(0)
    motor2_in1.value(1)


# =============================================================
# SENSOR FUNCTIES
# =============================================================
def tel_actieve_sensoren(sensoren):
    """Telt hoeveel sensoren de zwarte lijn detecteren."""
    return sum(sensoren)


def lees_ldr_sensoren():
    """
    Leest alle 5 LDR-sensoren en geeft een lijst van booleans terug.
    True = sensor ziet witte ondergrond, False = sensor ziet zwarte lijn.
    """
    waarden = [
        ldr1.read_u16(),
        ldr2.read_u16(),
        ldr3.read_u16(),
        ldr4.read_u16(),
        ldr5.read_u16()
    ]
    return [w > THRESHOLD for w in waarden]



def is_kruispunt(sensoren):
    """
    Kruispunt: center is op de lijn (False) EN uiterste sensor ook op lijn (False).
    Center moet False zijn — als center True is zijn we van de lijn af, geen kruispunt.
    """
    links, links_mid, center, rechts_mid, rechts = sensoren
    return not center and (not links or not rechts)


def meet_afstand():
    """
    Meet de afstand met de HC-SR04 ultrasone sensor.
    Returns: afstand in cm, of -1 bij een fout.
    """
    # Stuur trigger puls (sensor blijft altijd aan via sonar_vcc)
    trigger_pin.value(0)
    time.sleep_us(2)
    trigger_pin.value(1)
    time.sleep_us(10)
    trigger_pin.value(0)

    # Meet de echo puls (timeout: 30ms = ~5 meter max)
    try:
        duur = time_pulse_us(echo_pin, 1, 30000)
        if duur < 0:
            return -1
        afstand = (duur * 0.0343) / 2  # cm
        return afstand
    except OSError:
        return -1


def object_gedetecteerd():
    """Controleert of er een object binnen de minimale afstand is."""
    afstand = meet_afstand()
    if afstand < 0:
        return False  # Meetfout, neem aan dat er niks is
    return afstand < OBJECT_AFSTAND_CM


# =============================================================
# WIFI & MQTT
# =============================================================

wlan = None
mqtt_client = None

# Navigatie state (wordt gevuld door MQTT bericht)
instructie_lijst = []
instructie_index = 0
is_rijdend = False
wacht_op_eindlocatie = False  # True na laatste instructie: rijdt door tot alle sensoren wit zijn


def verbind_wifi():
    """Maakt verbinding met het WiFi-netwerk."""
    global wlan
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if wlan.isconnected():
        print("[WIFI] Al verbonden")
        print(f"[WIFI] IP: {wlan.ifconfig()[0]}")
        return True

    print(f"[WIFI] Verbinden met '{WIFI_SSID}'...")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)

    # Wacht max 15 seconden op verbinding
    for i in range(30):
        if wlan.isconnected():
            print(f"[WIFI] Verbonden! IP: {wlan.ifconfig()[0]}")
            return True
        time.sleep(0.5)

    print("[WIFI] Verbinding mislukt!")
    return False


def mqtt_callback(topic, msg):
    """
    Wordt aangeroepen wanneer een MQTT-bericht binnenkomt.
    Verwerkt navigatie-instructies van de HMI.
    """
    global instructie_lijst, instructie_index, is_rijdend, wacht_op_eindlocatie

    topic_str = topic.decode("utf-8")
    payload = msg.decode("utf-8").strip()
    print(f"[MQTT] Ontvangen op {topic_str}: {payload}")

    if topic_str == TOPIC_NAV:
        # Parse de instructies: "vooruit, vooruit, links" → ["vooruit", "vooruit", "links"]
        instructie_lijst = [i.strip() for i in payload.split(",")]
        instructie_index = 0
        is_rijdend = True
        wacht_op_eindlocatie = False
        print(f"[NAV] Route ontvangen: {instructie_lijst}")

        # Publiceer status: rijdende
        publiceer_status("rijdende")
        publiceer_percentage(0)


def verbind_mqtt():
    """Maakt verbinding met de MQTT broker en subscribet op het nav-topic."""
    global mqtt_client

    try:
        client_id = f"lsm_{ROBOT_ID}"
        mqtt_client = MQTTClient(client_id, MQTT_BROKER, port=MQTT_PORT)
        mqtt_client.set_callback(mqtt_callback)
        mqtt_client.connect()
        mqtt_client.subscribe(TOPIC_NAV)
        print(f"[MQTT] Verbonden met {MQTT_BROKER}")
        print(f"[MQTT] Geabonneerd op {TOPIC_NAV}")

        # Publiceer initiële status
        publiceer_status("wachtende")
        return True
    except Exception as e:
        print(f"[MQTT] Fout bij verbinden: {e}")
        return False


def publiceer_status(status):
    """Publiceert de huidige status naar de HMI (DP17 R2)."""
    global mqtt_client
    if mqtt_client:
        try:
            mqtt_client.publish(TOPIC_STATUS, status)
            print(f"[MQTT] Status → {status}")
        except Exception as e:
            print(f"[MQTT] Fout bij publiceren status: {e}")
            mqtt_client = None


def publiceer_percentage(percentage):
    """Publiceert het ritpercentage naar de HMI (DP17 R3)."""
    global mqtt_client
    if mqtt_client:
        try:
            mqtt_client.publish(TOPIC_PERCENTAGE, str(int(percentage)))
            print(f"[MQTT] Percentage → {percentage}%")
        except Exception as e:
            print(f"[MQTT] Fout bij publiceren percentage: {e}")
            mqtt_client = None


def check_mqtt():
    """Controleert op nieuwe MQTT-berichten (non-blocking)."""
    global mqtt_client
    if mqtt_client:
        try:
            mqtt_client.check_msg()
        except Exception as e:
            print(f"[MQTT] Fout bij check: {e}")
            # Verbinding is waarschijnlijk verloren
            mqtt_client = None


def wifi_is_verbonden():
    """Checkt of WiFi nog verbonden is."""
    return wlan is not None and wlan.isconnected()


def herverbind():
    """
    Probeert WiFi en MQTT opnieuw te verbinden.
    Wordt periodiek aangeroepen vanuit de hoofdloop.
    """
    global mqtt_client

    # Stap 1: Check WiFi
    if not wifi_is_verbonden():
        print("[HERVERBIND] WiFi verloren, opnieuw verbinden...")
        for poging in range(MAX_HERVERBIND_POGINGEN):
            print(f"[HERVERBIND] WiFi poging {poging + 1}/{MAX_HERVERBIND_POGINGEN}")
            if verbind_wifi():
                break
            time.sleep(1)

    if not wifi_is_verbonden():
        print("[HERVERBIND] WiFi mislukt, probeer later opnieuw")
        return False

    # Stap 2: Check MQTT
    if mqtt_client is None:
        print("[HERVERBIND] MQTT verloren, opnieuw verbinden...")
        for poging in range(MAX_HERVERBIND_POGINGEN):
            print(f"[HERVERBIND] MQTT poging {poging + 1}/{MAX_HERVERBIND_POGINGEN}")
            if verbind_mqtt():
                print("[HERVERBIND] MQTT succesvol herverbonden!")
                return True
            time.sleep(1)

        print("[HERVERBIND] MQTT mislukt, probeer later opnieuw")
        return False

    return True


# =============================================================
# NAVIGATIE LOGICA
# =============================================================

def volg_lijn(sensoren):
    """
    Lijnvolging: False = sensor op de zwarte lijn, True = sensor ziet wit.
    Center sensor is normaal altijd False (op de lijn).

    Normaal rijden (center = False):
      alleen center False             → rechtdoor
      center + rechts_mid False       → flauwe bocht rechts
      center + links_mid False        → flauwe bocht links

    Herstel (center = True, van lijn afgedreven):
      lijn links gevonden             → sterk links draaien
      lijn rechts gevonden            → sterk rechts draaien
      lijn volledig kwijt             → stop (eindlocatie of off-track)
    """
    links, links_mid, center, rechts_mid, rechts = sensoren

    if not center and not rechts_mid:
        # Center + rechts_mid op lijn → flauwe bocht rechts
        correctie_rechts()
    elif not center and not links_mid:
        # Center + links_mid op lijn → flauwe bocht links
        correctie_links()
    elif not center:
        # Alleen center op lijn → rechtdoor
        drive_forward(BASE_SPEED)

    # --- Herstel: center True, alleen middelste sensoren gebruiken ---
    elif not links_mid:
        # Lijn links gevonden → links draaien
        drive_left(TURN_SPEED)
    elif not rechts_mid:
        # Lijn rechts gevonden → rechts draaien
        drive_right(TURN_SPEED)
    else:
        # Lijn volledig kwijt of eindlocatie → stop
        stop()


def voer_kruispunt_actie_uit(instructie):
    """
    Voert een actie uit bij een kruispunt op basis van de instructie.
    
    Args:
        instructie: "vooruit", "links", of "rechts"
    """
    print(f"[NAV] Kruispunt actie: {instructie}")

    if instructie == "vooruit":
        # Rij door het kruispunt heen
        drive_forward(BASE_SPEED)
        time.sleep(KRUISPUNT_DOORRIJD_TIJD)

    elif instructie == "links":
        # Rij een stukje vooruit om midden op kruispunt te komen
        drive_forward(BASE_SPEED)
        time.sleep(KRUISPUNT_DOORRIJD_TIJD)

        start_tijd = time.ticks_ms()

        # Fase 1: draai totdat center de originele lijn verlaat (True = wit)
        drive_left(TURN_SPEED)
        while True:
            sensoren = lees_ldr_sensoren()
            if sensoren[2]:  # Center ziet wit → van originele lijn af
                break
            if time.ticks_diff(time.ticks_ms(), start_tijd) > BOCHT_TIMEOUT * 1000:
                print("[NAV] Bocht timeout fase 1!")
                break
            time.sleep(0.02)

        # Fase 2: draai totdat center de nieuwe lijn vindt (False = zwart)
        while True:
            sensoren = lees_ldr_sensoren()
            if not sensoren[2]:  # Center ziet zwart → nieuwe lijn gevonden
                break
            if time.ticks_diff(time.ticks_ms(), start_tijd) > BOCHT_TIMEOUT * 1000:
                print("[NAV] Bocht timeout fase 2!")
                break
            drive_left(TURN_SPEED)
            time.sleep(0.02)

    elif instructie == "rechts":
        # Rij een stukje vooruit om midden op kruispunt te komen
        drive_forward(BASE_SPEED)
        time.sleep(KRUISPUNT_DOORRIJD_TIJD)
        stop()
        time.sleep(0.05)  # Kort pauzeren zodat voorwaartse vaart stopt

        start_tijd = time.ticks_ms()

        # Fase 1: draai totdat center de originele lijn verlaat (True = wit)
        # Wacht minimaal 100ms: voorkomt dat fase 1 meteen afbreekt als center
        # al toevallig wit is aan het kruispunt (waardoor robot rechtdoor gaat)
        drive_right(TURN_SPEED)
        time.sleep(0.1)
        while True:
            sensoren = lees_ldr_sensoren()
            if sensoren[2]:  # Center ziet wit → van originele lijn af
                break
            if time.ticks_diff(time.ticks_ms(), start_tijd) > BOCHT_TIMEOUT * 1000:
                print("[NAV] Bocht timeout fase 1!")
                break
            time.sleep(0.02)

        # Fase 2: draai totdat rechts_mid de nieuwe lijn vindt (False = zwart)
        # Gebruik rechts_mid (index 3) i.p.v. center (index 2): bij een rechtse
        # bocht raakt rechts_mid de nieuwe lijn eerder dan center, waardoor de
        # draai op tijd stopt en niet doorschiet naar 180°
        while True:
            sensoren = lees_ldr_sensoren()
            if not sensoren[3]:  # rechts_mid ziet zwart → nieuwe lijn gevonden
                break
            if time.ticks_diff(time.ticks_ms(), start_tijd) > BOCHT_TIMEOUT * 1000:
                print("[NAV] Bocht timeout fase 2!")
                break
            drive_right(TURN_SPEED)
            time.sleep(0.02)

    else:
        print(f"[NAV] Onbekende instructie: {instructie}")


def draai_180():
    """
    Rijdt eerst even vooruit zodat de robot goed op de lijn staat,
    draait dan 180° totdat center de lijn achter de robot vindt.
    """
    global laatste_kruispunt_tijd
    global current_location

    print("[NAV] Kort vooruitrijden voor 180°...")
    drive_forward(BASE_SPEED)
    time.sleep(0.4)
    stop()
    time.sleep(0.2)

    print("[NAV] 180° draaien...")
    start_tijd = time.ticks_ms()
    drive_left(TURN_SPEED)
    while True:
        sensoren = lees_ldr_sensoren()
        if not sensoren[2]:  # Center op lijn → ~180° gedraaid
            break
        if time.ticks_diff(time.ticks_ms(), start_tijd) > 4000:
            print("[NAV] 180° timeout!")
            break
        time.sleep(0.02)
    stop()

    current_location += 1
    if current_location > 9:
        current_location = 0
    
    ssd_show_for(current_location, 1.5)

    # Reset cooldown zodat het kruispunt waar de robot nu op staat
    # direct wordt opgepakt zodra de volgende route binnenkomt
    laatste_kruispunt_tijd = 0
    print("[NAV] 180° klaar, klaar voor volgende rit")


def verwerk_kruispunt():
    """
    Verwerkt een gedetecteerd kruispunt.
    Pakt de volgende instructie uit de lijst en voert deze uit.
    Werkt het percentage bij.
    """
    global instructie_index, wacht_op_eindlocatie

    if instructie_index < len(instructie_lijst):
        # Pak de volgende instructie
        instructie = instructie_lijst[instructie_index]
        print(f"[NAV] Kruispunt {instructie_index + 1}/{len(instructie_lijst)}: {instructie}")

        # Voer de actie uit
        voer_kruispunt_actie_uit(instructie)

        # Update index en percentage
        instructie_index += 1
        percentage = int((instructie_index / len(instructie_lijst)) * 100)
        publiceer_percentage(percentage)

        # Controleer of dit de laatste instructie was
        if instructie_index >= len(instructie_lijst):
            print("[NAV] Laatste instructie uitgevoerd, rijdt door naar eindlocatie...")
            wacht_op_eindlocatie = True  # Hoofdlus rijdt door tot alle sensoren wit zijn


def verwerk_object():
    """
    Verwerkt een gedetecteerd object op de route.
    Stopt de robot en wacht totdat het pad 5 seconden aaneengesloten vrij is.
    """
    print("[OBJ] Object gedetecteerd! Stoppen...")
    stop()
    publiceer_status("fout")

    # Wacht totdat pad 5 seconden aaneengesloten vrij is
    vrij_sinds = None
    # We'll show a live countdown 5 → 0 on the seven-segment display while
    # the path stays continuously free. If the object reappears the timer
    # (and display) is reset.
    last_shown = None
    while True:
        if object_gedetecteerd():
            # Object nog aanwezig: reset de timer and clear display
            if vrij_sinds is not None:
                print("[OBJ] Object terug, timer gereset")
            vrij_sinds = None
            last_shown = None
            try:
                ssd_clear()
            except Exception:
                pass
        else:
            # Pad vrij: start or continue the timer
            if vrij_sinds is None:
                vrij_sinds = time.ticks_ms()
                print("[OBJ] Pad vrij, aftellen 5 seconden...")
                last_shown = None
            else:
                elapsed = time.ticks_diff(time.ticks_ms(), vrij_sinds)
                # If fully elapsed, ensure '0' is shown and finish
                if elapsed >= 5000:
                    try:
                        ssd_show_digit(0)
                    except Exception:
                        pass
                    break  # 5 seconden aaneengesloten vrij

                # Compute remaining seconds (5 → 0)
                remaining = 5 - int(elapsed / 1000)
                if remaining < 0:
                    remaining = 0

                # Update display only when the digit changes
                if last_shown != remaining:
                    try:
                        ssd_show_digit(remaining)
                    except Exception as e:
                        print(f"[SSD] Fout bij countdown: {e}")
                    last_shown = remaining

        # Small sleep to keep loop responsive to object reappearance
        time.sleep(0.1)

    # Clear display after countdown complete
    try:
        ssd_clear()
    except Exception:
        pass

    print("[OBJ] Pad 5 seconden vrij, vervolg route")
    if is_rijdend:
        publiceer_status("rijdende")


# =============================================================
# DEBOUNCE VOOR KRUISPUNT
# =============================================================

# Voorkomt dat hetzelfde kruispunt meerdere keren wordt geteld
laatste_kruispunt_tijd = 0
KRUISPUNT_COOLDOWN_MS = 500  # Minimaal 500ms tussen kruispunten


def kruispunt_is_nieuw():
    """Controleert of er genoeg tijd is verstreken sinds het vorige kruispunt."""
    global laatste_kruispunt_tijd
    nu = time.ticks_ms()
    if time.ticks_diff(nu, laatste_kruispunt_tijd) > KRUISPUNT_COOLDOWN_MS:
        laatste_kruispunt_tijd = nu
        return True
    return False


# =============================================================
# HOOFDPROGRAMMA
# =============================================================

def main():
    """Hoofdloop van de robot."""
    global is_rijdend, wacht_op_eindlocatie

    print("=" * 50)
    print("  Lake Side Mania — Shuttlebus Shania")
    print("  Sprint 2: Navigatie & Objectdetectie")
    print("=" * 50)

    # Zorg dat motoren stil staan bij opstarten
    stop()

    # Stap 1: Verbind met WiFi
    if not verbind_wifi():
        print("[FOUT] Kan niet verbinden met WiFi")
        print("[FOUT] Robot draait zonder MQTT (alleen lijnvolging)")

    # Stap 2: Verbind met MQTT
    mqtt_ok = verbind_mqtt()
    if not mqtt_ok:
        print("[FOUT] Kan niet verbinden met MQTT broker")

    print("[START] Robot is klaar en wacht op instructies...")
    print(f"[START] Luistert op topic: {TOPIC_NAV}")

    # Korte draai als "ready" signaal
    drive_left(TURN_SPEED)
    time.sleep(0.25)
    stop()

    # Stap 3: Hoofdloop
    mqtt_check_teller = 0
    object_check_teller = 0
    laatste_herverbind_tijd = 0

    while True:
        # Check MQTT berichten (elke ~10 loops om CPU te sparen)
        mqtt_check_teller += 1
        if mqtt_check_teller >= 10:
            check_mqtt()
            mqtt_check_teller = 0

        # Herverbind als WiFi of MQTT verloren is
        if not wifi_is_verbonden() or mqtt_client is None:
            nu = time.ticks_ms()
            if time.ticks_diff(nu, laatste_herverbind_tijd) > HERVERBIND_INTERVAL_MS:
                laatste_herverbind_tijd = nu
                herverbind()

        if is_rijdend:
            # --- RIJMODUS ---

            # Controleer op objecten (elke ~25 loops, niet elke loop)
            # time_pulse_us blokkeert 30ms bij geen echo — te traag voor elke loop
            object_check_teller += 1
            if object_check_teller >= 25:
                object_check_teller = 0
                if object_gedetecteerd():
                    verwerk_object()
                    continue

            # Lees sensoren
            sensoren = lees_ldr_sensoren()

            if wacht_op_eindlocatie:
                # Laatste instructie gedaan: rijdt door tot alle sensoren wit zijn
                if all(sensoren):
                    print("[NAV] Eindlocatie bereikt!")
                    stop()
                    draai_180()
                    is_rijdend = False
                    wacht_op_eindlocatie = False
                    publiceer_status("wachtende")
                    publiceer_percentage(100)
                else:
                    volg_lijn(sensoren)

            # Controleer op kruispunt
            elif is_kruispunt(sensoren) and kruispunt_is_nieuw():
                stop()
                time.sleep(0.1)  # Kort stoppen voor stabiliteit
                verwerk_kruispunt()
            else:
                # Gewoon lijn volgen
                volg_lijn(sensoren)

        else:
            # --- WACHTMODUS ---
            # Robot staat stil en wacht op instructies via MQTT
            stop()

        time.sleep(0.02)  # 50Hz loop

# Start het programma
main()
