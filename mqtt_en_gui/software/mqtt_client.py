# =============================================================
# mqtt_client.py — MQTT communicatielaag
# =============================================================
# Verzorgt de communicatie tussen de HMI (PC) en de robot
# via de MQTT broker. Zie mqtt_topicstructuur.md voor details.
#
# Topics:
#   lsm/{robot_id}/nav         → HMI publiceert instructies
#   lsm/{robot_id}/status      → Robot publiceert status
#   lsm/{robot_id}/percentage  → Robot publiceert voortgang
# =============================================================

import paho.mqtt.client as mqtt
from PyQt6.QtCore import QObject, pyqtSignal
import software.config as config


class MQTTClient(QObject):
    """
    MQTT client die communiceert met de broker.
    
    Gebruikt Qt signals zodat de GUI veilig bijgewerkt kan worden
    vanuit de MQTT callback thread.
    """

    # Signals om de GUI bij te werken (thread-safe)
    status_ontvangen = pyqtSignal(str)       # "wachtende", "rijdende", "fout"
    percentage_ontvangen = pyqtSignal(int)    # 0-100
    verbinding_status = pyqtSignal(bool)      # True = verbonden, False = niet

    def __init__(self):
        super().__init__()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message
        self.is_verbonden = False
        self.huidige_robot = config.DEFAULT_ROBOT

    def verbind(self):
        """Maakt verbinding met de MQTT broker."""
        try:
            print(f"[MQTT] Verbinden met {config.MQTT_BROKER_HOST}:{config.MQTT_BROKER_PORT}...")
            self.client.connect(
                config.MQTT_BROKER_HOST,
                config.MQTT_BROKER_PORT,
                config.MQTT_KEEPALIVE
            )
            self.client.loop_start()  # Start achtergrond-thread voor berichten
        except Exception as e:
            print(f"[MQTT] Fout bij verbinden: {e}")
            self.verbinding_status.emit(False)

    def verbreek(self):
        """Verbreekt de verbinding met de MQTT broker."""
        self.client.loop_stop()
        self.client.disconnect()
        print("[MQTT] Verbinding verbroken")

    def wissel_robot(self, robot_id):
        """
        Wisselt naar een andere robot (DP18 R5).
        Unsubscribet van de oude robot-topics en subscribet op de nieuwe.
        """
        if self.is_verbonden:
            # Unsubscribe van oude robot
            self._unsubscribe_robot(self.huidige_robot)

        self.huidige_robot = robot_id

        if self.is_verbonden:
            # Subscribe op nieuwe robot
            self._subscribe_robot(self.huidige_robot)

        print(f"[MQTT] Gewisseld naar {robot_id}")

    def publiceer_navigatie(self, instructies):
        """
        Publiceert rij-instructies naar de robot (DP17 R1).
        
        Args:
            instructies: string zoals "vooruit, vooruit, vooruit, links"
        """
        topic = config.MQTT_TOPIC_NAV.format(robot_id=self.huidige_robot)
        self.client.publish(topic, instructies)
        print(f"[MQTT] Gepubliceerd op {topic}: {instructies}")

    # ---- Private callback methoden ----

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        """Wordt aangeroepen wanneer verbinding met broker is gemaakt."""
        if reason_code == 0:
            print("[MQTT] Verbonden met broker!")
            self.is_verbonden = True
            self.verbinding_status.emit(True)
            self._subscribe_robot(self.huidige_robot)
        else:
            print(f"[MQTT] Verbinding mislukt, code: {reason_code}")
            self.is_verbonden = False
            self.verbinding_status.emit(False)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        """Wordt aangeroepen wanneer verbinding is verbroken."""
        print(f"[MQTT] Verbinding verbroken (code: {reason_code})")
        self.is_verbonden = False
        self.verbinding_status.emit(False)

    def _on_message(self, client, userdata, msg):
        """
        Wordt aangeroepen wanneer een bericht binnenkomt.
        Stuurt het bericht door naar de GUI via Qt signals.
        """
        topic = msg.topic
        payload = msg.payload.decode("utf-8").strip()
        print(f"[MQTT] Ontvangen op {topic}: {payload}")

        # Bepaal het type bericht op basis van het topic
        status_topic = config.MQTT_TOPIC_STATUS.format(robot_id=self.huidige_robot)
        percentage_topic = config.MQTT_TOPIC_PERCENTAGE.format(robot_id=self.huidige_robot)

        if topic == status_topic:
            # DP17 R2: Status ontvangen
            if payload in ("wachtende", "rijdende", "fout"):
                self.status_ontvangen.emit(payload)
            else:
                print(f"[MQTT] Onbekende status: {payload}")

        elif topic == percentage_topic:
            # DP17 R3: Percentage ontvangen
            try:
                waarde = int(payload)
                if 0 <= waarde <= 100:
                    self.percentage_ontvangen.emit(waarde)
                else:
                    print(f"[MQTT] Percentage buiten bereik: {waarde}")
            except ValueError:
                print(f"[MQTT] Ongeldig percentage: {payload}")

    def _subscribe_robot(self, robot_id):
        """Subscribet op status en percentage topics van een robot."""
        status_topic = config.MQTT_TOPIC_STATUS.format(robot_id=robot_id)
        percentage_topic = config.MQTT_TOPIC_PERCENTAGE.format(robot_id=robot_id)

        self.client.subscribe(status_topic)
        self.client.subscribe(percentage_topic)
        print(f"[MQTT] Geabonneerd op {status_topic} en {percentage_topic}")

    def _unsubscribe_robot(self, robot_id):
        """Unsubscribet van status en percentage topics van een robot."""
        status_topic = config.MQTT_TOPIC_STATUS.format(robot_id=robot_id)
        percentage_topic = config.MQTT_TOPIC_PERCENTAGE.format(robot_id=robot_id)

        self.client.unsubscribe(status_topic)
        self.client.unsubscribe(percentage_topic)
        print(f"[MQTT] Uitgeschreven van {status_topic} en {percentage_topic}")
