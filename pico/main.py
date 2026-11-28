import machine
import time
import dht
import network
import framebuf
import neopixel

# urequests (older MicroPython) or requests (newer MicroPython)
try:
    import urequests as requests
except ImportError:
    import requests

# ==========================================
# 1. SETTINGS
# ==========================================
# ---- Pins (Joy-iT RB-P-XPLR board) ----
DHT_PIN = 15         # DHT22 data (external sensor)
LED_MODE = "neopixel"  # try "pin" if the LEDs are plain on/off LEDs
LED_PIN = 1          # onboard LEDs (switch LEDS = ON)
LED_COUNT = 4
LED_BRIGHTNESS = 40  # 0-255, lower = less glare
BUZZER_PIN = 27      # onboard buzzer (switch BUZZER = ON)
RELAY_PIN = 28       # onboard relay  (switch RELAY  = ON)
BUTTON_PIN = 11      # onboard button (switch BUTTONS = ON)
RELAY_ON = 1         # set to 0 if your relay switches on with LOW

# Onboard TFT (switch TFT = ON)
TFT_SCK, TFT_MOSI = 18, 19
TFT_CS, TFT_DC, TFT_RST, TFT_BL = 17, 3, 6, 2
TFT_MADCTL = 0xC8    # 0xC0 = swap red/blue colors, 0x08 = other orientation
TFT_COL_OFFSET = 0   # try 2 if the left edge looks shifted
TFT_ROW_OFFSET = 0   # try 1 if the top edge looks shifted

# ---- Fan thresholds (hysteresis prevents relay chattering) ----
FAN_ON_TEMP = 26.0   # fan ON above this temperature (deg C)
FAN_OFF_TEMP = 25.0  # fan OFF below this temperature (deg C)

# ---- Timer ----
WORK_MINUTES = 45
REST_MINUTES = 15
STEP = 1             # seconds per real second. Real use: 1 | Quick demo: 10

# ---- Sensor ----
DHT_INTERVAL_MS = 3000   # DHT22 needs at least 2 s between reads

# ---- Wi-Fi and backend (private values live in config.py, NOT in GitHub) ----
# Copy config_example.py to config.py on the Pico and fill in your own values.
import config
WIFI_SSID = config.WIFI_SSID
WIFI_PASSWORD = config.WIFI_PASSWORD
BACKEND_URL = config.BACKEND_URL           # e.g. http://192.168.0.XX:3000/api/readings
BACKEND_API_KEY = config.BACKEND_API_KEY   # same text as API_KEY in the server .env
# Optional ThingSpeak (leave empty to disable):
THINGSPEAK_API_KEY = getattr(config, "THINGSPEAK_API_KEY", "")
THINGSPEAK_URL = "http://api.thingspeak.com/update"
UPLOAD_INTERVAL_MS = 20000   # ThingSpeak free accounts: 1 update per 15 s


# ==========================================
# 2. ONBOARD TFT DISPLAY (ST7735R, 128x160, SPI0)
# ==========================================
def rgb(r, g, b):
    """RGB565 with swapped bytes (the TFT expects big-endian)."""
    c = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)
    return ((c & 0xFF) << 8) | (c >> 8)


BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)
GREEN = rgb(0, 220, 0)
RED = rgb(255, 40, 40)
YELLOW = rgb(255, 200, 0)
CYAN = rgb(0, 200, 255)


class TFTDisplay:
    """Shows mode label, big mm:ss countdown, temperature, humidity and fan state."""
    W = 128
    H = 160

    def __init__(self):
        self.spi = machine.SPI(0, baudrate=20000000, polarity=0, phase=0,
                               sck=machine.Pin(TFT_SCK), mosi=machine.Pin(TFT_MOSI))
        self.cs = machine.Pin(TFT_CS, machine.Pin.OUT, value=1)
        self.dc = machine.Pin(TFT_DC, machine.Pin.OUT, value=0)
        self.rst = machine.Pin(TFT_RST, machine.Pin.OUT, value=1)
        self.bl = machine.Pin(TFT_BL, machine.Pin.OUT, value=0)

        self.buf = bytearray(self.W * self.H * 2)
        self.fb = framebuf.FrameBuffer(self.buf, self.W, self.H, framebuf.RGB565)

        self.label = ""
        self.label_color = WHITE
        self.temp = "T: --.-C"
        self.hum = "H: --%"
        self.fan = "FAN: OFF"

        self._init_panel()
        self.fb.fill(BLACK)
        self._flush()
        self.bl.value(1)  # backlight on

    # ----- low level -----
    def _cmd(self, c, data=None):
        self.cs(0)
        self.dc(0)
        self.spi.write(bytes([c]))
        if data:
            self.dc(1)
            self.spi.write(bytes(data))
        self.cs(1)

    def _init_panel(self):
        self.rst(1)
        time.sleep_ms(10)
        self.rst(0)
        time.sleep_ms(20)
        self.rst(1)
        time.sleep_ms(150)
        self._cmd(0x01)                       # software reset
        time.sleep_ms(150)
        self._cmd(0x11)                       # sleep out
        time.sleep_ms(150)
        self._cmd(0xB1, [0x01, 0x2C, 0x2D])   # frame rate control
        self._cmd(0xB2, [0x01, 0x2C, 0x2D])
        self._cmd(0xB3, [0x01, 0x2C, 0x2D, 0x01, 0x2C, 0x2D])
        self._cmd(0xB4, [0x07])               # inversion control
        self._cmd(0xC0, [0xA2, 0x02, 0x84])   # power control
        self._cmd(0xC1, [0xC5])
        self._cmd(0xC2, [0x0A, 0x00])
        self._cmd(0xC3, [0x8A, 0x2A])
        self._cmd(0xC4, [0x8A, 0xEE])
        self._cmd(0xC5, [0x0E])               # VCOM
        self._cmd(0x20)                       # inversion off
        self._cmd(0x36, [TFT_MADCTL])         # orientation / color order
        self._cmd(0x3A, [0x05])               # 16-bit color
        self._cmd(0xE0, [0x02, 0x1C, 0x07, 0x12, 0x37, 0x32, 0x29, 0x2D,
                         0x29, 0x25, 0x2B, 0x39, 0x00, 0x01, 0x03, 0x10])
        self._cmd(0xE1, [0x03, 0x1D, 0x07, 0x06, 0x2E, 0x2C, 0x29, 0x2D,
                         0x2E, 0x2E, 0x37, 0x3F, 0x00, 0x00, 0x02, 0x10])
        self._cmd(0x13)                       # normal display mode
        time.sleep_ms(10)
        self._cmd(0x29)                       # display on
        time.sleep_ms(100)

    def _flush(self):
        x0 = TFT_COL_OFFSET
        x1 = TFT_COL_OFFSET + self.W - 1
        y0 = TFT_ROW_OFFSET
        y1 = TFT_ROW_OFFSET + self.H - 1
        self._cmd(0x2A, [0, x0, 0, x1])
        self._cmd(0x2B, [0, y0, 0, y1])
        self.cs(0)
        self.dc(0)
        self.spi.write(b'\x2C')
        self.dc(1)
        self.spi.write(self.buf)
        self.cs(1)

    # ----- drawing -----
    def _text(self, s, x, y, scale, color):
        if scale == 1:
            self.fb.text(s, x, y, color)
            return
        w = 8 * len(s)
        tmp = bytearray(w)
        small = framebuf.FrameBuffer(tmp, w, 8, framebuf.MONO_VLSB)
        small.fill(0)
        small.text(s, 0, 0, 1)
        for cx in range(w):
            column = tmp[cx]
            if column:
                for cy in range(8):
                    if (column >> cy) & 1:
                        self.fb.fill_rect(x + cx * scale, y + cy * scale, scale, scale, color)

    def numbers(self, num1, num2, colon=True):
        text = "{:02d}{}{:02d}".format(num1, ":" if colon else " ", num2)
        self.fb.fill(BLACK)
        self._text(self.label, 8, 8, 2, self.label_color)
        self._text(text, 4, 48, 3, WHITE)
        self._text(self.temp, 8, 100, 2, YELLOW)
        self._text(self.hum, 8, 120, 2, CYAN)
        self._text(self.fan, 8, 140, 2, GREEN if self.fan.endswith("OFF") else RED)
        self._flush()


class NullDisplay:
    """Fallback if the TFT cannot start: the program keeps running without a screen."""
    label = ""
    label_color = 0
    temp = ""
    hum = ""
    fan = ""

    def numbers(self, num1, num2, colon=True):
        pass


# ==========================================
# 3. HARDWARE INIT
# ==========================================
dht_sensor = dht.DHT22(machine.Pin(DHT_PIN))
relay = machine.Pin(RELAY_PIN, machine.Pin.OUT)
relay.value(1 - RELAY_ON)  # fan off at start
if LED_MODE == "neopixel":
    _strip = neopixel.NeoPixel(machine.Pin(LED_PIN), LED_COUNT)
else:
    _pin = machine.Pin(LED_PIN, machine.Pin.OUT)


class _StateLed:
    """Acts like a Pin: .value(1) shows the colour on the onboard LEDs."""
    def __init__(self, color):
        self.color = color

    def value(self, v):
        if not v:
            return  # the other colour's value(1) call replaces this one
        if LED_MODE == "neopixel":
            for i in range(LED_COUNT):
                _strip[i] = self.color
            _strip.write()
        else:
            _pin.value(1 if self.color[1] else 0)  # green = on, red = off


led_green = _StateLed((0, LED_BRIGHTNESS, 0))
led_red = _StateLed((LED_BRIGHTNESS, 0, 0))
button = machine.Pin(BUTTON_PIN, machine.Pin.IN, machine.Pin.PULL_UP)
wlan = network.WLAN(network.STA_IF)

try:
    display = TFTDisplay()
except Exception as e:
    print("[Display] TFT init failed, running without screen:", e)
    display = NullDisplay()

# Timestamps (start "expired" so the first read/send happens immediately)
_last_dht_read = time.ticks_add(time.ticks_ms(), -DHT_INTERVAL_MS)
_last_upload = time.ticks_add(time.ticks_ms(), -UPLOAD_INTERVAL_MS)


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================
def fan_is_on():
    return relay.value() == RELAY_ON


def connect_wifi(timeout_s=15):
    """Connect to Wi-Fi. Returns True on success."""
    wlan.active(True)
    if wlan.isconnected():
        return True
    print("[Wi-Fi] Connecting to", WIFI_SSID, "...")
    wlan.connect(WIFI_SSID, WIFI_PASSWORD)
    for _ in range(timeout_s * 2):
        if wlan.isconnected():
            print("[Wi-Fi] Connected, IP:", wlan.ifconfig()[0])
            return True
        time.sleep(0.5)
    print("[Wi-Fi] Connection failed (running offline)")
    return False


def upload(temp, hum, fan):
    """Send one reading to the backend (and ThingSpeak if enabled). Rate-limited."""
    global _last_upload

    if time.ticks_diff(time.ticks_ms(), _last_upload) < UPLOAD_INTERVAL_MS:
        return
    _last_upload = time.ticks_ms()

    if not wlan.isconnected() and not connect_wifi(5):
        return

    # 1) Team backend (Express + SQLite + WebSocket): POST /api/readings
    try:
        response = requests.post(
            BACKEND_URL,
            json={"temperature": temp, "humidity": hum, "fan_on": 1 if fan else 0},
            headers={"x-api-key": BACKEND_API_KEY})
        print("[Backend] Status:", response.status_code)
        response.close()
    except Exception as e:
        print("[Backend] Upload failed:", e)

    # 2) ThingSpeak (optional)
    if THINGSPEAK_API_KEY:
        url = "{}?api_key={}&field1={:.1f}&field2={:.1f}&field3={}".format(
            THINGSPEAK_URL, THINGSPEAK_API_KEY, temp, hum, 1 if fan else 0)
        try:
            response = requests.get(url)
            print("[ThingSpeak] Entry:", response.text)
            response.close()
        except Exception as e:
            print("[ThingSpeak] Upload failed:", e)


def check_climate():
    """Read temperature/humidity (rate-limited), control the fan and upload data."""
    global _last_dht_read

    if time.ticks_diff(time.ticks_ms(), _last_dht_read) < DHT_INTERVAL_MS:
        return
    _last_dht_read = time.ticks_ms()

    try:
        dht_sensor.measure()
        temp = dht_sensor.temperature()
        hum = dht_sensor.humidity()
        print("[Climate] Temp: {:.1f}C | Humidity: {:.1f}%".format(temp, hum))
        display.temp = "T:{:.1f}C".format(temp)
        display.hum = "H:{:.0f}%".format(hum)

        # Hysteresis: only change relay state outside the dead band
        if temp > FAN_ON_TEMP and not fan_is_on():
            relay.value(RELAY_ON)
            print("[Relay] Fan ON (Overheating)")
        elif temp < FAN_OFF_TEMP and fan_is_on():
            relay.value(1 - RELAY_ON)
            print("[Relay] Fan OFF (Optimal)")
        display.fan = "FAN:ON" if fan_is_on() else "FAN:OFF"

        upload(temp, hum, fan_is_on())
    except Exception as e:
        print("[Error] Failed to read DHT22 sensor:", e)


def trigger_alert(duration=0.3):
    """Beep the buzzer (PWM tone) for session transitions."""
    pwm = machine.PWM(machine.Pin(BUZZER_PIN))
    pwm.freq(2000)
    pwm.duty_u16(32768)  # 50% duty cycle
    time.sleep(duration)
    pwm.duty_u16(0)
    pwm.deinit()
    machine.Pin(BUZZER_PIN, machine.Pin.OUT).value(0)


def wait_or_button(ms=1000):
    """Wait `ms` milliseconds while polling the button.
    Returns True if the button was pressed (debounced), otherwise False."""
    end = time.ticks_add(time.ticks_ms(), ms)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        if button.value() == 0:
            time.sleep_ms(30)  # Debounce
            if button.value() == 0:
                while button.value() == 0:  # Wait for release
                    time.sleep_ms(10)
                return True
        time.sleep_ms(10)
    return False


def run_timer(minutes_count, is_work_session):
    """Run a countdown session and set the state LEDs.
    Returns True if completed, False if reset by the button."""
    if is_work_session:
        print("\n=== Work Session Started (Focus Mode) ===")
        led_green.value(1)
        led_red.value(0)
        display.label = "WORK"
        display.label_color = GREEN
    else:
        print("\n=== Rest Session Started (Break Mode) ===")
        led_green.value(0)
        led_red.value(1)
        display.label = "REST"
        display.label_color = RED

    display.numbers(minutes_count, 0)
    check_climate()

    for m in range(minutes_count - 1, -1, -1):
        for s in range(60 - STEP, -1, -STEP):
            display.numbers(m, s)
            check_climate()

            if wait_or_button(1000):
                print("[System] Button pressed! Resetting cycle...")
                trigger_alert(0.1)
                return False

    trigger_alert(0.5)
    return True


# ==========================================
# 5. MAIN EXECUTION LOOP
# ==========================================
print("==================================================")
print("  Smart Workstation Ergonomics System Ready  ")
print("==================================================")

connect_wifi()

while True:
    # 1. Focus mode
    if not run_timer(WORK_MINUTES, True):
        continue  # Button pressed: restart from a fresh work session

    # 2. Break mode (a button press also restarts the cycle)
    run_timer(REST_MINUTES, False)
