import time
import socket
import network
import dht
import machine
from umqtt.simple import MQTTClient

# ---------- Settings ----------
SSID = "@na.mah"
PASSWORD = "12345678"

BROKER = "iot.research.hamk.fi"
STUDENT_ID = "2506056"
TOPIC_TEMP = ("HAMK/Fo/DHT22/" + STUDENT_ID + "/temperature").encode()
TOPIC_HUM = ("HAMK/Fo/DHT22/" + STUDENT_ID + "/humidity").encode()

DHT_PIN = 21
LED_TIME = 0.5

sensor = dht.DHT22(machine.Pin(DHT_PIN))
led = machine.Pin("LED", machine.Pin.OUT)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(SSID, PASSWORD)
        print("Connecting to a network...")
        while not wlan.isconnected():
            time.sleep(1)
    ip = wlan.ifconfig()[0]
    print("IP address:", ip)
    return ip


def send_readings():
    try:
        sensor.measure()
        temp = sensor.temperature()
        hum = sensor.humidity()

        led.on()

        client_id = b"picow_http_" + str(time.ticks_ms()).encode()
        client = MQTTClient(client_id, BROKER, keepalive=60)
        client.connect()
        client.publish(TOPIC_TEMP, str(temp).encode())
        client.publish(TOPIC_HUM, str(hum).encode())
        client.disconnect()

        time.sleep(LED_TIME)
        led.off()

        print("Button pressed -> MQTT SENT: temperature {} C, humidity {} %".format(temp, hum))
        return "MQTT message sent. Temperature: {} C, Humidity: {} %".format(temp, hum)

    except Exception as e:
        led.off()
        print("Error:", e)
        return "Error: {}".format(e)


def make_page(message):
    html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FoCar DHT22</title>
</head>
<body style="font-family: Arial; text-align: center; margin-top: 40px;">
<h1>FoCar DHT22</h1>
<form action="/send" method="get">
<button type="submit" style="font-size: 28px; padding: 20px 40px;">Send readings to MQTT</button>
</form>
<p style="font-size: 20px;">{}</p>
</body>
</html>""".format(message)
    return html


ip = connect_wifi()

addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
server = socket.socket()
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(addr)
server.listen(1)
print("Open this address in a browser: http://" + ip)

while True:
    conn, client_addr = server.accept()
    try:
        request = conn.recv(1024).decode()
        first_line = request.split("\r\n")[0]
        print("Request:", first_line)

        message = ""
        if "GET /send" in first_line:
            message = send_readings()

        conn.send("HTTP/1.0 200 OK\r\nContent-Type: text/html\r\n\r\n")
        conn.send(make_page(message))
    except Exception as e:
        print("Request error:", e)
    finally:
        conn.close()