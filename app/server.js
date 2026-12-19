/* Mirari India — storefront + superadmin. Single-origin Express app on port 3000. */
'use strict';
const path = require('path');
const fs = require('fs');
const crypto = require('crypto');
const express = require('express');
const session = require('express-session');

const ROOT = __dirname;
const DATA_DIR = path.join(ROOT, 'data');
const DB_FILE = path.join(DATA_DIR, 'db.json');
const PORT = 3000;

/* ---------- tiny JSON-file DB (atomic writes) ---------- */
const DEFAULTS = {
  settings: {
    shopName: 'Mirari Springs India',
    freeShipOver: 499,
    deliveryMinutes: 30,
    openHours: '7 AM – 11 PM IST',
    codEnabled: true,
    upiId: 'mirari@upi',
    adminUser: 'admin',
    adminPass: 'mirari2026' // change from the Admin panel after first login
  },
  products: [
    { id: 'w250', name: 'The Sip', sub: 'Miracle Water · 250 ml', category: 'water', price: 199, mrp: 249, stock: 120, active: true, tag: 'Trial size', image: '/img/water-250.jpg', bullets: ['Trial size, perfect for a handbag', 'One refreshing serving, chilled'] },
    { id: 'w750', name: 'The Bottle', sub: 'Miracle Water · 750 ml', category: 'water', price: 399, mrp: 499, stock: 80, active: true, tag: 'Most loved', image: '/img/water-750.jpg', bullets: ['Everyday table size for one or two', 'Resealable cap, use within 3 days'] },
    { id: 'w5l', name: 'The Reserve', sub: 'Miracle Water · 5 L', category: 'water', price: 999, mrp: 1199, stock: 40, active: true, tag: 'Best value', image: '/img/water-5l.jpg', bullets: ['About 20 glasses for the whole family', 'Keeps 7 days refrigerated after opening'] },
    { id: 'oil-30', name: 'Miracle Oil · 30 ml', sub: 'Cold-pressed · massage, skin and hair', category: 'oil', price: 349, mrp: 449, stock: 60, active: true, tag: 'Pocket size', image: '/img/oil-30.jpg', bullets: ['Fits in a pocket or gym bag', 'Lasts about two months of daily use'] },
    { id: 'oil-100', name: 'Miracle Oil · 100 ml', sub: 'Cold-pressed · family size', category: 'oil', price: 799, mrp: 999, stock: 45, active: true, tag: 'Family size', image: '/img/oil-100.jpg', bullets: ['Whole-household supply', 'Best for weekly scalp and body massage'] },
    { id: 'stones', name: 'Miracle Stones', sub: 'Set of 3 · cotton pouch', category: 'stones', price: 599, mrp: 749, stock: 35, active: true, tag: 'For the home', image: '/img/stone.jpg', bullets: ['Keep under the bed or at the entrance', 'Believed to guard against nazar · object of faith'] }
  ],
  orders: []
};

function readDB() {
  try {
    const db = JSON.parse(fs.readFileSync(DB_FILE, 'utf8'));
    db.settings = Object.assign({}, DEFAULTS.settings, db.settings);
    return db;
  } catch (e) {
    return JSON.parse(JSON.stringify(DEFAULTS));
  }
}
function writeDB(db) {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  const tmp = DB_FILE + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(db, null, 2));
  fs.renameSync(tmp, DB_FILE);
}

/* ---------- app ---------- */
const app = express();
app.disable('x-powered-by');
app.use(express.json({ limit: '200kb' }));
app.use(express.urlencoded({ extended: false }));
app.use(session({
  name: 'mirari.sid',
  secret: process.env.SESSION_SECRET || crypto.randomBytes(24).toString('hex'),
  resave: false,
  saveUninitialized: false,
  cookie: { httpOnly: true, sameSite: 'lax', maxAge: 1000 * 60 * 60 * 8 }
}));
app.use(express.static(path.join(ROOT, 'public'), { maxAge: '1h', index: false }));
app.use((req, _res, next) => { req.db = readDB(); next(); }); // fresh DB per request

/* ---------- helpers ---------- */
const rup = n => '₹' + Number(n).toLocaleString('en-IN', { maximumFractionDigits: 0 });
const bad = (res, code, msg) => res.status(code).json({ error: msg });
function requireAdmin(req, res, next) {
  if (req.session && req.session.admin) return next();
  return bad(res, 401, 'Login required');
}

/* ---------- public API ---------- */
app.get('/api/products', (req, res) => {
  const db = req.db;
  res.json({
    settings: { shopName: db.settings.shopName, freeShipOver: db.settings.freeShipOver, deliveryMinutes: db.settings.deliveryMinutes, openHours: db.settings.openHours, codEnabled: db.settings.codEnabled, upiId: db.settings.upiId },
    products: db.products.filter(p => p.active).map(p => ({ id: p.id, name: p.name, sub: p.sub, category: p.category, price: p.price, mrp: p.mrp, tag: p.tag, image: p.image, bullets: p.bullets, stock: p.stock }))
  });
});

const NAME_RE = /^[\p{L} .,'-]{2,60}$/u;
const PHONE_RE = /^[6-9]\d{9}$/;          // Indian mobile
const PIN_RE = /^[1-9]\d{5}$/;           // 6-digit PIN, not starting 0

app.post('/api/orders', (req, res) => {
  const db = req.db;
  const b = req.body || {};
  const items = Array.isArray(b.items) ? b.items : [];
  if (!items.length) return bad(res, 400, 'Cart is empty');
  if (items.length > 20 || items.some(i => typeof i.id !== 'string' || !Number.isInteger(i.qty) || i.qty < 1 || i.qty > 20)) {
    return bad(res, 400, 'Invalid cart items');
  }
  if (!NAME_RE.test(String(b.name || ''))) return bad(res, 400, 'Please enter a valid name');
  if (!PHONE_RE.test(String(b.phone || ''))) return bad(res, 400, 'Please enter a valid 10-digit Indian mobile number');
  if (!PIN_RE.test(String(b.pin || ''))) return bad(res, 400, 'Please enter a valid 6-digit PIN code');
  if (String(b.address || '').trim().length < 10) return bad(res, 400, 'Please enter your full delivery address');
  const pay = ['cod', 'upi'].includes(b.pay) ? b.pay : null;
  if (!pay) return bad(res, 400, 'Choose Cash on Delivery or UPI');

  const lines = [];
  for (const it of items) {
    const p = db.products.find(x => x.id === it.id && x.active);
    if (!p) return bad(res, 400, 'A product in your cart is unavailable');
    if (p.stock < it.qty) return bad(res, 400, `Only ${p.stock} left of ${p.name}`);
    lines.push({ id: p.id, name: p.name, price: p.price, qty: it.qty });
  }
  const sub = lines.reduce((s, l) => s + l.price * l.qty, 0);
  const ship = sub >= db.settings.freeShipOver ? 0 : 49;

  for (const l of lines) { const p = db.products.find(x => x.id === l.id); p.stock -= l.qty; }
  const order = {
    id: 'MR' + Date.now().toString(36).toUpperCase(),
    createdAt: new Date().toISOString(),
    status: 'new',
    name: String(b.name).trim(),
    phone: String(b.phone),
    pin: String(b.pin),
    address: String(b.address).trim(),
    pay,
    items: lines,
    subtotal: sub,
    shipping: ship,
    total: sub + ship
  };
  db.orders.unshift(order);
  writeDB(db);
  res.json({ id: order.id, total: order.total, shipping: ship, etaMinutes: db.settings.deliveryMinutes });
});

/* ---------- admin auth ---------- */
app.post('/api/admin/login', (req, res) => {
  const db = req.db;
  const { user, pass } = req.body || {};
  if (user === db.settings.adminUser && pass === db.settings.adminPass) {
    req.session.admin = true;
    return res.json({ ok: true });
  }
  return bad(res, 401, 'Wrong username or password');
});
app.post('/api/admin/logout', (req, res) => { req.session.destroy(() => res.json({ ok: true })); });
app.get('/api/admin/session', (req, res) => res.json({ admin: !!(req.session && req.session.admin) }));

/* ---------- admin: products ---------- */
app.get('/api/admin/products', requireAdmin, (req, res) => res.json(req.db.products));

function readProductInput(b, existing) {
  const p = {
    id: existing ? existing.id : (String(b.id || '').trim() || 'p' + Date.now().toString(36)),
    name: String(b.name || (existing && existing.name) || '').trim().slice(0, 60),
    sub: String(b.sub || (existing && existing.sub) || '').trim().slice(0, 90),
    category: ['water', 'oil', 'stones'].includes(b.category) ? b.category : (existing && existing.category) || 'water',
    price: Math.max(1, Math.round(Number(b.price ?? (existing && existing.price)) || 0)),
    mrp: Math.max(0, Math.round(Number(b.mrp ?? (existing && existing.mrp)) || 0)),
    stock: Math.max(0, Math.round(Number(b.stock ?? (existing && existing.stock)) || 0)),
    active: b.active === undefined ? (existing ? existing.active : true) : !!b.active,
    tag: String(b.tag || (existing && existing.tag) || '').trim().slice(0, 30),
    image: String(b.image || (existing && existing.image) || '').trim(),
    bullets: Array.isArray(b.bullets) ? b.bullets.map(x => String(x).slice(0, 90)).filter(Boolean).slice(0, 3) : (existing ? existing.bullets : [])
  };
  if (!p.name) return null;
  return p;
}

app.post('/api/admin/products', requireAdmin, (req, res) => {
  const db = req.db;
  const b = req.body || {};
  if (db.products.some(p => p.id === b.id)) return bad(res, 409, 'Product id already exists');
  const p = readProductInput(b, null);
  if (!p) return bad(res, 400, 'Name is required');
  db.products.push(p);
  writeDB(db);
  res.json(p);
});
app.put('/api/admin/products/:id', requireAdmin, (req, res) => {
  const db = req.db;
  const existing = db.products.find(p => p.id === req.params.id);
  if (!existing) return bad(res, 404, 'Product not found');
  const p = readProductInput(req.body || {}, existing);
  if (!p) return bad(res, 400, 'Name is required');
  Object.assign(existing, p);
  writeDB(db);
  res.json(existing);
});
app.delete('/api/admin/products/:id', requireAdmin, (req, res) => {
  const db = req.db;
  const i = db.products.findIndex(p => p.id === req.params.id);
  if (i === -1) return bad(res, 404, 'Product not found');
  db.products.splice(i, 1);
  writeDB(db);
  res.json({ ok: true });
});

/* ---------- admin: orders ---------- */
app.get('/api/admin/orders', requireAdmin, (req, res) => res.json(req.db.orders));
const STATUSES = ['new', 'packed', 'out', 'delivered', 'cancelled'];
app.put('/api/admin/orders/:id', requireAdmin, (req, res) => {
  const db = req.db;
  const o = db.orders.find(x => x.id === req.params.id);
  if (!o) return bad(res, 404, 'Order not found');
  const st = (req.body || {}).status;
  if (!STATUSES.includes(st)) return bad(res, 400, 'Invalid status');
  if (o.status === 'delivered' || o.status === 'cancelled') {
    // moving out of a terminal state restores stock that was deducted, unless cancelling now
    if (st !== 'cancelled') return bad(res, 400, 'Order already closed');
  }
  if (st === 'cancelled' && o.status !== 'cancelled') {
    for (const l of o.items) { const p = db.products.find(x => x.id === l.id); if (p) p.stock += l.qty; }
  }
  o.status = st;
  writeDB(db);
  res.json(o);
});

/* ---------- admin: settings ---------- */
app.get('/api/admin/settings', requireAdmin, (req, res) => {
  const s = { ...req.db.settings };
  delete s.adminPass;
  res.json(s);
});
app.put('/api/admin/settings', requireAdmin, (req, res) => {
  const db = req.db;
  const b = req.body || {};
  const s = db.settings;
  const num = (v, lo, hi, dflt) => { const n = Math.round(Number(v)); return Number.isFinite(n) ? Math.min(hi, Math.max(lo, n)) : dflt; };
  s.shopName = String(b.shopName ?? s.shopName).trim().slice(0, 60) || s.shopName;
  s.freeShipOver = num(b.freeShipOver, 0, 100000, s.freeShipOver);
  s.deliveryMinutes = num(b.deliveryMinutes, 10, 120, s.deliveryMinutes);
  s.openHours = String(b.openHours ?? s.openHours).trim().slice(0, 40) || s.openHours;
  s.codEnabled = b.codEnabled === undefined ? s.codEnabled : !!b.codEnabled;
  if (typeof b.upiId === 'string') s.upiId = b.upiId.trim().slice(0, 40);
  if (typeof b.adminUser === 'string' && b.adminUser.trim().length >= 3) s.adminUser = b.adminUser.trim().slice(0, 30);
  if (typeof b.adminPass === 'string' && b.adminPass.length >= 6) s.adminPass = b.adminPass.slice(0, 40);
  writeDB(db);
  const out = { ...s };
  delete out.adminPass;
  res.json(out);
});

/* ---------- pages ---------- */
const page = f => fs.readFileSync(path.join(ROOT, 'views', f), 'utf8');
app.get('/', (_req, res) => res.type('html').send(page('store.html')));
app.get('/admin', (_req, res) => res.type('html').send(page('admin.html')));
app.use((_req, res) => bad(res, 404, 'Not found'));

/* ---------- errors ---------- */
app.use((err, _req, res, _next) => {
  console.error(err);
  if (!res.headersSent) bad(res, 500, 'Server error');
});

app.listen(PORT, '0.0.0.0', () => console.log(`Mirari India listening on :${PORT}`));
