# Copy this file to "config.py" on the Pico (Thonny: File > Save as > Raspberry Pi Pico)
# and fill in your own values. Never upload config.py to GitHub (it is in .gitignore).

WIFI_SSID = "YOUR_WIFI_NAME"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

# Address of the computer that runs server.js (same Wi-Fi). Find it with "ipconfig" (IPv4 address).
BACKEND_URL = "http://192.168.0.XX:3000/api/readings"
BACKEND_API_KEY = "same-text-as-API_KEY-in-the-server-.env-file"

# Optional: ThingSpeak write key (leave empty to disable)
THINGSPEAK_API_KEY = ""
