// Pretends to be the Pico, so you can test the dashboard without any hardware.
// Run the server in one terminal, and this file in a second terminal:  npm run fake
require('dotenv').config(); // read API_KEY (and PORT) from the .env file

const URL = process.env.SERVER_URL || 'http://localhost:' + (process.env.PORT || 3000) + '/api/readings'; // where to send the fake readings
const API_KEY = process.env.API_KEY; // the same secret password as the server
const EVERY_MS = Number(process.env.FAKE_INTERVAL_MS) || 3000; // send every 3 seconds (the real Pico uses 15 s)

let temp = 24; // starting temperature
let fan = false; // the fan starts OFF

async function sendOne() { // make one fake reading and send it
  temp += (Math.random() - 0.5) * 0.8 + (fan ? -0.15 : 0.1); // temperature wiggles a bit; it slowly rises, and falls when the fan is on
  temp = Math.min(30, Math.max(20, temp)); // keep it between 20 and 30 degrees
  if (temp > 26) fan = true; // above 26: fan ON (same rule as main.py)
  if (temp < 25) fan = false; // below 25: fan OFF
  const humidity = 40 + (Math.random() - 0.5) * 6; // humidity around 40 %

  const body = {
    temperature: Math.round(temp * 10) / 10, // one decimal
    humidity: Math.round(humidity * 10) / 10,
    fan_on: fan ? 1 : 0,
  };

  try {
    const res = await fetch(URL, { // POST the reading, like the Pico does
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-api-key': API_KEY },
      body: JSON.stringify(body),
    });
    console.log('Sent', body, '->', res.status); // 201 = saved
  } catch (err) {
    console.log('Could not reach the server:', err.message); // server not running?
  }
}

sendOne(); // send one right away
setInterval(sendOne, EVERY_MS); // then keep sending
