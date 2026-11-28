require('dotenv').config(); // loads the secret settings from the .env file, so they are not written in the code
const express = require('express'); // express = the tool that builds our web server
const { DatabaseSync } = require('node:sqlite'); // built into Node (no install needed): a small database that lives in one file
const http = require('http'); // built-in Node tool, we need it because websockets share the server
const path = require('path'); // built-in Node tool for building file paths
const { WebSocketServer, WebSocket } = require('ws'); // websocket = a live "phone line" between server and browser

const PORT = process.env.PORT || 3000; // the door number of the server (hosting sites set PORT for us)
const API_KEY = process.env.API_KEY; // the secret password the Pico must send with every reading

if (!API_KEY) { // if we forgot to set the password...
  console.error('Missing API_KEY. Copy .env.example to .env and set it.'); // ...tell the person what to do
  process.exit(1); // ...and stop, so we never run without a password
}

const app = express(); // create the web app
app.use(express.json()); // lets the server understand JSON sent by the Pico
app.use(express.static(path.join(__dirname, 'public'))); // shows the dashboard page from the "public" folder

// ---------- Database ----------
const db = new DatabaseSync(process.env.DB_FILE || './database.db'); // open (or create) the database file
console.log('Connected to SQLite database.'); // say it worked

db.exec(`CREATE TABLE IF NOT EXISTS readings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  temperature REAL NOT NULL,
  humidity REAL NOT NULL,
  fan_on INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)`); // make the table once: one row = one reading (temperature, humidity, fan on/off, time)

// Prepared statements = parameterized SQL (values are never glued into the SQL text, so no SQL injection)
const selectLatest = db.prepare('SELECT id, temperature, humidity, fan_on, created_at FROM readings ORDER BY id DESC LIMIT ?');
const insertReading = db.prepare('INSERT INTO readings (temperature, humidity, fan_on) VALUES (?, ?, ?)');
const selectById = db.prepare('SELECT id, temperature, humidity, fan_on, created_at FROM readings WHERE id = ?');

// ---------- Websocket (live updates) ----------
const server = http.createServer(app); // one server that handles both normal requests and websockets
const wss = new WebSocketServer({ server }); // the websocket part, attached to the same server

function broadcast(data) { // send a message to every open dashboard
  const text = JSON.stringify(data); // turn the data into text
  wss.clients.forEach((client) => { // go through every connected browser
    if (client.readyState === WebSocket.OPEN) client.send(text); // send only if its connection is still open
  });
}

// ---------- API: GET the latest readings ----------
app.get('/api/readings', (req, res) => { // browser asks: "give me the last readings"
  let limit = parseInt(req.query.limit, 10); // read ?limit=... from the address and make it a number
  if (!Number.isInteger(limit) || limit < 1) limit = 50; // if it is missing or wrong, use 50
  if (limit > 500) limit = 500; // never send more than 500 rows
  try {
    const rows = selectLatest.all(limit); // the ? is filled safely with this value (parameterized SQL)
    res.json(rows.reverse()); // send oldest to newest, so the chart goes left to right
  } catch (err) {
    res.status(500).json({ error: 'Database error' }); // something went wrong on our side
  }
});

// ---------- API: POST a new reading (the Pico calls this) ----------
app.post('/api/readings', (req, res) => { // Pico says: "here is a new reading"
  if (req.get('x-api-key') !== API_KEY) { // check the secret password in the request header
    return res.status(401).json({ error: 'Wrong or missing API key' }); // wrong password = not allowed
  }

  const temperature = Number(req.body.temperature); // read the temperature and make sure it is a number
  const humidity = Number(req.body.humidity); // read the humidity and make sure it is a number
  const fanOn = req.body.fan_on ? 1 : 0; // turn true/false (or 1/0) into 1 or 0 for the database

  const badTemp = !Number.isFinite(temperature) || temperature < -40 || temperature > 80; // temperature must be a sensible number
  const badHum = !Number.isFinite(humidity) || humidity < 0 || humidity > 100; // humidity must be 0 to 100
  if (badTemp || badHum) { // if either one is wrong...
    return res.status(400).json({ error: 'temperature or humidity is not valid' }); // ...refuse it
  }

  try {
    const info = insertReading.run(temperature, humidity, fanOn); // values go in safely through the ? marks
    const row = selectById.get(info.lastInsertRowid); // read the saved row back
    broadcast({ type: 'reading', reading: row }); // push the new reading live to every open dashboard
    res.status(201).json(row); // answer the Pico: "saved" (201 = created)
  } catch (err) {
    res.status(500).json({ error: 'Database error' }); // saving failed
  }
});

server.listen(PORT, () => { // start the server
  console.log('Server running at http://localhost:' + PORT); // tell us where to open it
});
