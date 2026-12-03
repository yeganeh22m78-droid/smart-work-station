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


