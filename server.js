const express = require('express');
const app = express();
app.use(express.json());

// ── Auth ──
const TOKEN = process.env.BRIDGE_TOKEN || 'changeme';
function auth(req, res, next) {
  const t = req.headers.authorization?.replace('Bearer ', '');
  if (t !== TOKEN) return res.status(401).json({ error: 'unauthorized' });
  next();
}

// ── Command Queue (in-memory, single-item) ──
let pending = null;    // latest command waiting to be picked up
let current = null;    // what the bridge is currently running (for status)

// POST /command  —  Claude/MCP sends a command here
app.post('/command', auth, (req, res) => {
  const { action, intensity, mode, pattern } = req.body;
  if (!action) return res.status(400).json({ error: 'missing action' });

  const cmd = {
    action,          // 'vibrate' | 'suck' | 'stop' | 'pattern'
    intensity: intensity ?? 0,   // 0-255 for vibrate, 1-5 for suck
    mode: mode ?? 1,             // 1-7 for suck mode
    pattern: pattern ?? null,    // future: pattern sequence
    ts: Date.now()
  };

  pending = cmd;
  current = cmd;
  console.log('[cmd]', cmd);
  res.json({ ok: true, cmd });
});

// GET /command  —  bridge.py polls this
app.get('/command', auth, (req, res) => {
  if (pending) {
    const cmd = pending;
    pending = null;   // consumed
    return res.json({ cmd });
  }
  res.json({ cmd: null });
});

// GET /status  —  check what's running
app.get('/status', auth, (req, res) => {
  res.json({ current, pending: !!pending });
});

// GET /health  —  Railway health check (no auth)
app.get('/health', (_req, res) => res.json({ ok: true }));

// ── Start ──
const PORT = process.env.PORT || 3000;
app.listen(PORT, () => console.log(`svakom-bridge relay on :${PORT}`));
