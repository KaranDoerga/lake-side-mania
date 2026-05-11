# =============================================================
# config.py — Configuratie voor de LSM Operator Interface
# =============================================================

# MQTT Broker instellingen
# Pas het IP-adres aan naar de broker op het hbo-ict-iot netwerk
MQTT_BROKER_HOST = "mqtt.hbo-ict.net"  # Verander naar IP van broker op school
MQTT_BROKER_PORT = 1883
MQTT_KEEPALIVE = 60

# MQTT Topics (patroon: lsm/{robot_id}/{onderwerp})
# {robot_id} wordt dynamisch ingevuld op basis van geselecteerde robot
MQTT_TOPIC_NAV = "student/{robot_id}/nav"             # HMI → Robot: rij-instructies
MQTT_TOPIC_STATUS = "student/{robot_id}/status"        # Robot → HMI: wachtende/rijdende/fout
MQTT_TOPIC_PERCENTAGE = "student/{robot_id}/percentage" # Robot → HMI: 0-100

# Database instellingen
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"          # Pas aan naar jullie gebruiker
DB_PASSWORD = "password"           # Pas aan naar jullie wachtwoord
DB_NAME = "lsm_trein_sw"

# Beschikbare robots (DP18 R5)
ROBOTS = ["robot1", "robot2"]

# Standaard robot bij opstarten
DEFAULT_ROBOT = "robot1"
