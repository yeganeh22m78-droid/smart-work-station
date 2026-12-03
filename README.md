# Smart Workstation Ergonomics System

A Raspberry Pi Pico W (MicroPython) on a Joy-iT RB-P-XPLR board that helps you work healthier:

- **Work / rest timer:** 45 minutes work (green LEDs), 15 minutes rest (red LEDs), buzzer on change, button resets the timer.
- **Climate monitoring:** DHT22 measures temperature and humidity.
- **Automatic fan:** a relay switches a 12 V fan ON above 26 °C and OFF below 25 °C (hysteresis, so the relay does not chatter).
- **Onboard TFT** shows the mode, the countdown, temperature, humidity and fan state.
- **Backend + live dashboard:** every reading is sent to an Express server, saved in SQLite and pushed live to the browser with a WebSocket.

- ![Desk Log dashboard](docs/dashboard.png)

```
Pico W --POST /api/readings--> server.js --save--> database.db
                                   |
Browser <--WebSocket (live)--------+
Browser --GET /api/readings--> server.js  (old readings when the page opens)
```

## Hardware (Joy-iT RB-P-XPLR)

| Part | Pin / note |
|---|---|
| DHT22 (external) | GP15 (data), 3V3, GND |
| Onboard RGB LEDs (4x) | GP1, switch LEDS = ON |
| Onboard buzzer | GP27, switch BUZZER = ON |
| Onboard relay | GP28, switch RELAY = ON |
| Onboard button | GP11, switch BUTTONS = ON |
| Onboard TFT (ST7735R) | SCK GP18, MOSI GP19, CS GP17, DC GP3, RST GP6, BL GP2, switch TFT = ON |
| Fan 12 V | adapter + to COM, fan + to NO, fan - to adapter - |

The board needs **two USB cables**: Micro-USB on the Pico (programming) and USB-C on the board (power for LEDs, relay and buzzer).

## Run the server

1. Install Node.js 22.13 or newer (SQLite is built into Node, nothing else to compile).
2. In this folder: `npm install`
3. Copy `.env.example` to `.env` and set `API_KEY` to your own long random text.
4. `npm start` and open http://localhost:3000
5. No hardware? In a second terminal run `npm run fake` to send fake readings.

## Run the Pico

1. Copy `pico/main.py` to the Pico and save it as `main.py`.
2. Copy `pico/config_example.py` to `config.py` on the Pico and fill in your Wi-Fi, the server address (IPv4 of the computer, `ipconfig`) and the same `API_KEY`.
3. Reset the Pico. It starts by itself.

## API

| Method | Address | What it does |
|---|---|---|
| GET | `/api/readings?limit=50` | Newest readings (max 500), oldest first |
| POST | `/api/readings` | Saves one reading. Header `x-api-key` is required. Body: `{"temperature": 24.5, "humidity": 48, "fan_on": 0}` |

## Security

- No passwords or keys in the code: the server reads `API_KEY` from `.env`, the Pico reads its settings from `config.py`. Both files are in `.gitignore`.
- Parameterized SQL: every query uses `?` placeholders, so user input is never glued into the SQL text (stops SQL injection).
- POST is refused with 401 for a wrong API key and with 400 for values that make no sense.




Smart Workstation Ergonomics System

An IoT device that helps desk workers stay healthier. A Raspberry Pi Pico W (MicroPython) on a Joy-iT RB-P-XPLR board reminds you to take breaks, keeps the room cool with an automatic fan, and sends every measurement to a small web server that shows it live on a dashboard.

Tech stack: MicroPython | Wi-Fi | DHT22 | Relay | Node.js | Express | SQLite | WebSocket

Desk Log dashboard

Why we built it
Problem	What the device does
People forget to take breaks when they focus deeply	A work/rest timer with LEDs, a buzzer and a screen
A warm room lowers concentration	The temperature is measured and a fan switches on automatically
Nobody sees how the room feels over time	A live dashboard with a graph of temperature and humidity
Features
Work / rest timer: 45 minutes of work (green LEDs), then 15 minutes of rest (red LEDs). The buzzer sounds when the mode changes. A button press resets the timer.
Climate monitoring: a DHT22 sensor measures temperature and humidity.
Automatic fan: a relay switches a 12 V fan ON above 26 °C and OFF below 25 °C (hysteresis, so the relay does not chatter).
Onboard TFT screen: shows the mode, the countdown, temperature, humidity and the fan state.
Backend: the Pico sends each reading to an Express server (POST). The server saves it in SQLite.
Live dashboard: the browser gets new readings instantly through a WebSocket, with no page refresh.
How it works
Pico W  --POST /api/readings-->  server.js  --save-->  database.db
                                     |
Browser <--WebSocket (live)----------+
Browser --GET /api/readings--> server.js   (old readings when the page opens)

The Pico runs one main loop that never blocks for long: it updates the timer, reads the sensor, controls the fan, and uploads the data. If Wi-Fi or the server is down, the Pico keeps working and only the upload fails.

Timer (two states)

State	Length	LEDs
WORK	45 minutes	Green
REST	15 minutes	Red

When a work session ends, the buzzer beeps and the rest starts. When the rest ends, a new work session starts.

Fan control with hysteresis

Temperature	Fan
Above 26 °C	ON
Between 25 °C and 26 °C	Keeps its current state
Below 25 °C	OFF

Two limits are used so the fan does not switch on and off all the time when the room temperature hovers around one value. That would be noisy and wear out the relay.

The dashboard ("Desk Log")

Open the server address in any browser. The page shows:

Part	What it shows
Stamp (top right)	LIVE = connected and getting data, NO DATA = the Pico has been silent for 45 s, OFFLINE = the server connection is lost
Thermometer and big number	The latest temperature. Blue = cool (below 20 °C), green = fine, red = the fan is running
Fan icon	Spins while the relay is ON
Temperature graph	The last 50 readings. The shaded band is the 25-26 °C fan zone. A filled dot means the fan was ON
Humidity graph	The same readings, humidity only
Fan switches	A list of the moments the fan turned ON or OFF
Logbook	The latest readings as text

Hover over a graph to read a single value. The dashboard uses no external libraries: the graphs are drawn with plain SVG.

Hardware (Joy-iT RB-P-XPLR)
Part	Pin / note
DHT22 (external)	GP15 (data), 3V3, GND
Onboard RGB LEDs (4x)	GP1, switch LEDS = ON
Onboard buzzer	GP27, switch BUZZER = ON
Onboard relay	GP28, switch RELAY = ON
Onboard button	GP11, switch BUTTONS = ON
Onboard TFT (ST7735R)	SCK GP18, MOSI GP19, CS GP17, DC GP3, RST GP6, BL GP2, switch TFT = ON
Fan 12 V	adapter + to COM, fan + to NO, fan - to adapter -

The Pico pin cannot power a 12 V fan, so the relay works as a switch: the Pico commands it and a separate 12 V adapter powers the fan.

The board needs two USB cables: Micro-USB on the Pico (programming) and USB-C on the board (power for the LEDs, relay and buzzer).

Project structure
smart-work-station/
  server.js            Express server: API, SQLite, WebSocket
  fake_sender.js       Pretends to be the Pico (test without hardware)
  package.json         Node.js packages and scripts
  .env.example         Template for the server secrets
  .gitignore           Keeps secrets and the database out of GitHub
  public/
    index.html         The dashboard (HTML, CSS and JavaScript in one file)
  pico/
    main.py            The Pico program (timer, sensor, fan, TFT, upload)
    config_example.py  Template for the Pico secrets (Wi-Fi, server, key)
  docs/
    dashboard.png      Screenshot used in this README
Getting started
1. Run the server
Install Node.js 22.13 or newer (SQLite is built into Node, so nothing else has to be compiled).
In the project folder run npm install.
Copy .env.example to .env and set API_KEY to your own long random text.
Run npm start and open http://localhost:3000.

Node prints an ExperimentalWarning about SQLite. That is normal. On Windows PowerShell, if npm says that running scripts is disabled, use npm.cmd instead (for example npm.cmd start).

2. Try it without hardware

In a second terminal run npm run fake. It sends a fake reading every 3 seconds, and the dashboard starts moving: the temperature slowly rises, the fan switches on above 26 °C, and the thermometer turns red.

3. Run the Pico
Copy pico/main.py to the Pico and save it as main.py.
Copy pico/config_example.py to config.py on the Pico and fill in your Wi-Fi name and password (2.4 GHz only), the server address, and the same API_KEY as in the server .env.
The server address is http://<IPv4 of the computer>:3000/api/readings. Find the IPv4 address with ipconfig.
The Pico and the computer must be on the same Wi-Fi.
Switch on the slide switches for LEDS, BUZZER, RELAY, BUTTONS and TFT.
Reset the Pico. It starts by itself, and after a few seconds the dashboard shows the first reading.
API
Method	Address	What it does
GET	/api/readings?limit=50	Newest readings (max 500), oldest first
POST	/api/readings	Saves one reading. The header x-api-key is required. Body: {"temperature": 24.5, "humidity": 48, "fan_on": 0}

Status codes: 201 stored, 400 invalid values, 401 wrong or missing key. The WebSocket uses the same port as the server.

Test with curl:

curl -X POST http://localhost:3000/api/readings -H "Content-Type: application/json" -H "x-api-key: YOUR_KEY" -d "{\"temperature\":24.5,\"humidity\":48,\"fan_on\":0}"
Security
No secrets in the code: the server reads API_KEY from .env, and the Pico reads its settings from config.py. Both files are in .gitignore, and the repository only contains the *_example templates.
Parameterized SQL: every query uses ? placeholders, so user input is never glued into the SQL text. This stops SQL injection.
Checked input: a POST gets 401 for a wrong API key and 400 for values that make no sense (for example humidity above 100).
Safe page output: the dashboard writes readings into the page with textContent, so received data can never run as code.

Known limits: the server uses HTTP (not HTTPS) and has no rate limiting. That is fine for a local demo; a real product would add both.

Troubleshooting
Problem	Likely cause and fix
Missing API_KEY when starting the server	The .env file does not exist or has no API_KEY. Copy .env.example to .env
ERR_UNKNOWN_BUILTIN_MODULE: node:sqlite	Node.js is too old. Install version 22.13 or newer
Dashboard says OFFLINE	The server is not running, or you opened index.html as a file instead of the server address
Dashboard says NO DATA	The server works but the Pico is not sending. Check the Pico's Shell output in Thonny
Pico prints Status: 401	BACKEND_API_KEY in config.py differs from API_KEY in .env
Pico prints Upload failed / ECONNABORTED	Wrong server IP (it changes with the network), a firewall blocking port 3000, or a Wi-Fi that does not let devices talk to each other. A phone hotspot for both devices is a good test
[Wi-Fi] Connection failed	Wrong name or password, or a 5 GHz network. The Pico W only supports 2.4 GHz
LEDs, relay and buzzer stay silent	The board is missing its USB-C power cable, or the slide switch is OFF
Fan does not spin	Poor terminal contact: strip 8-10 mm of wire and insert it fully
Sensor read timeout	Loose data wire: reseat GP15, 3V3 and GND
Screen colors look wrong	In pico/main.py set TFT_MADCTL = 0xC0

Lesson from the build: check power, wiring and network before blaming the code.

Limitations and next steps
The dashboard shows the climate and the fan. The work/rest countdown is shown on the board's TFT screen only.
The server runs on a computer in the same network. A public host would let the Pico and the dashboard be in different places.
Next: webhook alerts for high temperature, HTTPS, offline buffering of readings, temperature limits editable from the dashboard, and a more accurate sensor such as a BME280.
Team
Hardware and firmware: Pico code (timer, sensor, LEDs, buzzer, relay and fan control, TFT, upload), wiring and testing.
Backend and dashboard: Express API, SQLite, API key and validation, WebSocket and the Desk Log dashboard, integrated with the Pico.
