import React, { useCallback, useEffect, useState } from 'react';
import { BookOpen, CalendarDays, FlaskConical, ShoppingBasket, CloudSun, Download, Leaf, LogOut, Megaphone, Package, Sprout, Store, Trash2, Wallet } from 'lucide-react';

// Farmer's own page on the website (open http://localhost:8000/#farm): the same tools as the phone app's
// Weather tab and farm diary. Signs in with the farmer's app account; everything comes from /api/v1.
const TOKEN_KEY = 'agrobot_farmer_token';

const SPRAY_REASONS = {
  dark: 'Night', rain: 'Raining', rain_soon: 'Rain expected within 6 h', windy: 'Too windy (spray drifts)',
  too_calm: 'Air too calm (fine spray drifts)', hot: 'Too hot (spray dries before it works)',
  wind_unknown: 'Wind not known', no_forecast: 'No forecast',
};
const COMMODITIES = {
  Tomato: 'Tomato', Potato: 'Potato', Onion: 'Onion', 'Paddy(Dhan)(Common)': 'Paddy', Banana: 'Banana',
  Brinjal: 'Brinjal', 'Green Chilli': 'Green Chilli', Maize: 'Maize', Coconut: 'Coconut', Grapes: 'Grapes',
};
const KINDS = {
  spray: 'Spray', fertilizer: 'Fertilizer', irrigation: 'Irrigation', sowing: 'Sowing / seed', weeding: 'Weeding',
  harvest: 'Harvest', labour: 'Labour', sale: 'Sale (money received)', note: 'Note',
};

const hour = (iso) => new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
const rs = (v) => `₹${Math.round(v).toLocaleString('en-IN')}`;
const today = () => new Date().toLocaleDateString('sv'); // YYYY-MM-DD in local time
const input = { width: '100%', padding: 10, marginTop: 4, boxSizing: 'border-box' };
const muted = { color: '#64748b', fontSize: 13 };

// Profit per plot: a "sale" amount is money received, every other amount is a cost (same rule as the app).
export function profitByPlot(entries) {
  const rows = {};
  for (const e of entries) {
    if (typeof e.cost !== 'number') continue;
    const r = (rows[e.plot] ||= { spent: 0, earned: 0 });
    if (e.kind === 'sale') r.earned += e.cost; else r.spent += e.cost;
  }
  return rows;
}

const WEATHER_WARN = { heavy_rain: 'Heavy rain', heat: 'Very hot', strong_wind: 'Strong wind' };

function SprayAndWeather({ api, location }) {
  const [place, setPlace] = useState(location || '');
  const [data, setData] = useState(null);
  const load = useCallback(async (p) => {
    setData({ loading: true });
    try {
      const [spray, weather, water, alerts] = await Promise.all([
        api(`/api/v1/spray-plan?location=${encodeURIComponent(p)}`),
        p.trim().length >= 2 ? api(`/api/v1/weather?location=${encodeURIComponent(p)}`) : Promise.resolve(null),
        api(`/api/v1/irrigation?location=${encodeURIComponent(p)}`).catch(() => null),
        api('/api/v1/alerts').catch(() => ({ alerts: [] })),
      ]);
      setData({ spray, weather, water: water?.water_balance, warnings: alerts.alerts.filter((a) => WEATHER_WARN[a.code]) });
    } catch (e) {
      setData({ error: e.message });
    }
  }, [api]);
  useEffect(() => { load(location || ''); }, [load, location]);

  const s = data?.spray;
  const cur = data?.weather?.ok ? data.weather.weather.current : null;
  return (
    <div className="card-section">
      <div className="section-title"><CloudSun size={18} /> Weather & spray planner</div>
      <form onSubmit={(e) => { e.preventDefault(); load(place); }} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input value={place} onChange={(e) => setPlace(e.target.value)} placeholder="Village or town" style={{ ...input, marginTop: 0 }} />
        <button className="btn-primary" type="submit">Check</button>
      </form>
      {data?.loading && <p style={muted}>Loading…</p>}
      {data?.error && <p style={{ color: '#b91c1c' }}>{data.error}</p>}
      {cur && <p style={{ margin: '0 0 10px' }}><b>{cur.temp_c}°C</b> · humidity {cur.humidity}% · wind {cur.wind_kph} km/h · {cur.condition}</p>}
      {s && !s.ok && <p style={{ color: '#b91c1c' }}>{s.error}</p>}
      {s?.ok && (
        <>
          <p style={{ fontSize: 18, fontWeight: 700, color: s.ok_now ? '#15803d' : '#b45309', margin: '0 0 6px' }}>
            {s.ok_now ? '✅ Good time to spray now' : `⚠️ Not now: ${s.now_problems.map((c) => SPRAY_REASONS[c] || c).join(', ')}`}
          </p>
          <p style={{ margin: 0 }}>
            {s.best_window
              ? <>Best window: <b>{hour(s.best_window.start)} – {hour(new Date(new Date(s.best_window.end).getTime() + 3600e3))}</b> ({s.best_window.hours} h)</>
              : 'No safe spraying window in the next 24 h.'}
          </p>
          <p style={muted}>{s.location} · rules: no rain for {s.rules.rain_free_hours} h, wind {s.rules.wind_kph[0]}–{s.rules.wind_kph[1]} km/h, below {s.rules.max_temp_c}°C</p>
        </>
      )}
      {data?.warnings?.map((w, i) => (
        <p key={i} style={{ color: '#b45309', fontWeight: 600, margin: '8px 0 0' }}>⚠️ {WEATHER_WARN[w.code]} {w.when}: {w.value}{w.code === 'heat' ? '°C' : w.code === 'heavy_rain' ? ' mm' : ' km/h gusts'}</p>
      ))}
      {data?.water && (
        <p style={{ margin: '10px 0 0' }}>💧 Next {data.water.days} days: {data.water.net_need_mm > 0
          ? <>give about <b>{data.water.net_need_mm} mm</b> of water (≈ {data.water.litres_per_acre.toLocaleString()} litres per acre)</>
          : 'the forecast rain covers the water need'}
          <span style={muted}> · crop uses {data.water.crop_use_mm} mm, rain {data.water.rain_mm} mm (approximate)</span></p>
      )}
    </div>
  );
}

const RESULTS = {
  disease_detected: 'Disease found', pest_detected: 'Pest found', disease_and_pest_detected: 'Disease and pest found',
  healthy: 'Healthy', uncertain: 'Not sure', unsupported_crop: 'Not a supported crop',
};

// The farmer's own leaf scans (taken with the phone app), newest first, with the PDF report.
function MyScans({ api, download }) {
  const [scans, setScans] = useState(null);
  useEffect(() => { api('/api/v1/scans?limit=30').then((b) => setScans(b.scans), () => setScans([])); }, [api]);
  const th = { textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' };
  const td = { padding: 6 };
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title" style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <span><Leaf size={18} /> My scans</span>
        {scans?.length > 0 && <button type="button" className="btn-secondary" onClick={() => download('/api/v1/export.csv?what=scans', 'agrobotai_scans.csv')}><Download size={14} /> Excel file</button>}
      </div>
      {!scans && <p style={muted}>Loading…</p>}
      {scans?.length === 0 && <p style={muted}>No scans yet. Scan a leaf with the phone app and it appears here.</p>}
      {scans?.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Date', 'Plot', 'Crop', 'Result', 'Affected', ''].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>{scans.map((x) => (
            <tr key={x.id}>
              <td style={td}>{(x.captured_at || x.received_at || '').slice(0, 10)}</td>
              <td style={td}>{x.plot || '—'}</td>
              <td style={td}>{x.crop_reported || x.crop_selected || '—'}</td>
              <td style={td}><b>{[x.disease_state === 'disease_detected' && x.disease_label, x.pest_state === 'pest_detected' && x.pest_label].filter(Boolean).join(' + ') || RESULTS[x.summary_state] || x.summary_state || '—'}</b></td>
              <td style={td}>{typeof x.severity_pct === 'number' ? `${x.severity_pct.toFixed(1)}%` : '—'}</td>
              <td style={td}>{x.inference_status !== 'failed' && <button type="button" className="btn-secondary" onClick={() => download(`/api/v1/scans/${x.id}/report.pdf`, `agrobotai_scan_${x.id}.pdf`)}>PDF</button>}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}

// What other farmers' scans confirmed in this farmer's village (counts only). Hidden when the account has no location.
function NearbyAlerts({ api }) {
  const [data, setData] = useState(null);
  useEffect(() => { api('/api/v1/outbreaks/nearby').then(setData, () => setData(null)); }, [api]);
  if (!data?.ok) return null;
  return (
    <div className="card-section">
      <div className="section-title"><Megaphone size={18} /> Disease alerts near {data.location}</div>
      {data.alerts.length === 0
        ? <p style={muted}>No disease or pest was confirmed near {data.location} in the last {data.days} days.</p>
        : (
          <ul style={{ margin: 0 }}>
            {data.alerts.map((a) => (
              <li key={a.label}><b>{a.display_name}</b> <span style={muted}>· {a.kind} · {a.count} confirmed scans · last on {a.last_seen.slice(0, 10)}</span></li>
            ))}
            <li style={muted}>Found by other farmers in the last {data.days} days. Check your crop for the same signs.</li>
          </ul>
        )}
    </div>
  );
}

function MarketPrices({ api }) {
  const [commodity, setCommodity] = useState('Tomato');
  const [data, setData] = useState(null);
  useEffect(() => {
    let live = true;
    setData(null);
    api(`/api/v1/market-prices?commodity=${encodeURIComponent(commodity)}`)
      .then((d) => live && setData(d), (e) => live && setData({ ok: false, error: e.message }));
    return () => { live = false; };
  }, [api, commodity]);
  const rows = data?.records || [];
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Store size={18} /> Market prices (Tamil Nadu)</div>
      <select value={commodity} onChange={(e) => setCommodity(e.target.value)} style={{ ...input, marginTop: 0, marginBottom: 10 }}>
        {Object.entries(COMMODITIES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select>
      {!data && <p style={muted}>Loading…</p>}
      {data && !data.ok && <p style={{ color: '#64748b' }}>{data.error}</p>}
      {data?.ok && rows.length === 0 && <p style={muted}>No prices published today for this crop in Tamil Nadu.</p>}
      {rows.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Market', 'District', 'Variety', 'Date', 'Modal', 'Min–Max'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' }}>{h}</th>)}</tr></thead>
          <tbody>{rows.slice(0, 20).map((r, i) => (
            <tr key={i}>
              <td style={{ padding: 6 }}>{r.market}</td><td style={{ padding: 6 }}>{r.district}</td><td style={{ padding: 6 }}>{r.variety}</td>
              <td style={{ padding: 6 }}>{r.arrival_date}</td><td style={{ padding: 6, fontWeight: 700 }}>{rs(r.modal_price)}</td>
              <td style={{ padding: 6 }}>{rs(r.min_price)}–{rs(r.max_price)}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
      {data?.ok && <p style={muted}>Price per quintal (100 kg). Source: Agmarknet, Government of India.</p>}
    </div>
  );
}

function FertilizerCalculator({ api }) {
  const [f, setF] = useState({ n: '', p2o5: '', k2o: '', acres: '1', dose_per: 'acre' });
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const [note, setNote] = useState(null);
  // Photo of the Soil Health Card: the laptop's vision model reads the recommended dose into the boxes
  const readCard = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setNote('Reading the card… (up to a minute the first time)');
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api('/api/v1/soil-card', { method: 'POST', body });
      const rec = r.recommended || {};
      if (!r.is_soil_card || [rec.n, rec.p2o5, rec.k2o].every((v) => v == null)) {
        setNote('Could not find the fertilizer recommendation on this photo. Type the numbers instead.');
        return;
      }
      setF({ ...f, n: rec.n ?? '', p2o5: rec.p2o5 ?? '', k2o: rec.k2o ?? '', dose_per: rec.per || f.dose_per });
      setNote('Read from the photo. Check these numbers against your card before calculating.');
    } catch (err) {
      setNote(err.message);
    }
  };
  const calc = async (e) => {
    e.preventDefault();
    const q = new URLSearchParams({ n: f.n || '0', p2o5: f.p2o5 || '0', k2o: f.k2o || '0', acres: f.acres, dose_per: f.dose_per });
    try {
      setResult(await api(`/api/v1/fertilizer?${q}`));
      setError(null);
    } catch (err) {
      setError(err.message);
    }
  };
  return (
    <div className="card-section">
      <div className="section-title"><Package size={18} /> Fertilizer bag calculator</div>
      <p style={muted}>Type the N-P-K (kg) from your Soil Health Card or agriculture officer, or{' '}
        <label style={{ color: '#047857', fontWeight: 600, cursor: 'pointer' }}>upload a photo of the card<input type="file" accept="image/*" onChange={readCard} style={{ display: 'none' }} /></label>.</p>
      {note && <p style={{ color: '#b45309' }}>{note}</p>}
      <form onSubmit={calc} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 8, alignItems: 'end' }}>
        {[['n', 'N (kg)'], ['p2o5', 'P₂O₅ (kg)'], ['k2o', 'K₂O (kg)']].map(([k, label]) => (
          <label key={k}>{label}<input type="number" min="0" step="any" value={f[k]} onChange={set(k)} style={input} /></label>
        ))}
        <label>Dose is<select value={f.dose_per} onChange={set('dose_per')} style={input}><option value="acre">kg per acre</option><option value="hectare">kg per hectare</option></select></label>
        <label>Field size (acres)<input type="number" min="0.01" step="any" required value={f.acres} onChange={set('acres')} style={input} /></label>
        <button className="btn-primary" type="submit">Calculate bags</button>
      </form>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {result && (
        <ul style={{ marginTop: 12 }}>
          {result.items.filter((i) => i.kg > 0).map((i) => (
            <li key={i.product}><b>{i.product}: buy {i.bags_to_buy} bags</b> <span style={muted}>({i.kg} kg = {i.bags} × {i.bag_kg} kg · {i.gives})</span></li>
          ))}
          {result.extra_n_kg > 0 && <li style={{ color: '#b45309' }}>DAP already gives {result.extra_n_kg} kg more nitrogen than asked, so no urea is needed.</li>}
          <li style={muted}>All phosphorus from DAP, potash from MOP. Split urea into 2–3 doses as your officer advises.</li>
        </ul>
      )}
    </div>
  );
}

function CropCalendar({ api }) {
  const [crops, setCrops] = useState([]);
  const [f, setF] = useState({ crop: '', plot: '', sown_on: new Date().toISOString().slice(0, 10) });
  const [plan, setPlan] = useState(null);
  const [msg, setMsg] = useState(null);
  useEffect(() => { api('/api/v1/calendar').then((b) => setCrops(b.crops), () => setCrops([])); }, [api]);
  const set = (k) => (e) => { setF({ ...f, [k]: e.target.value }); setPlan(null); setMsg(null); };
  const show = async (e) => {
    e.preventDefault();
    try { setPlan(await api(`/api/v1/calendar?${new URLSearchParams({ crop: f.crop, sown_on: f.sown_on })}`)); setMsg(null); } catch (err) { setMsg(err.message); }
  };
  const save = async () => {
    try {
      const r = await api('/api/v1/calendar', { method: 'POST', body: JSON.stringify(f) });
      setMsg(`${r.entries.length} reminders saved to the farm diary (the phone app reminds you on each date).`);
    } catch (err) { setMsg(err.message); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><CalendarDays size={18} /> Crop calendar</div>
      <form onSubmit={show} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8, alignItems: 'end' }}>
        <label>Crop<select required value={f.crop} onChange={set('crop')} style={input}><option value="">Choose…</option>{crops.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>Sowing / transplanting date<input type="date" required value={f.sown_on} onChange={set('sown_on')} style={input} /></label>
        <label>Plot / field name<input maxLength={60} value={f.plot} onChange={set('plot')} style={input} /></label>
        <button className="btn-primary" type="submit">Show calendar</button>
      </form>
      {plan && (
        <>
          <p style={muted}>{plan.note} Harvest around <b>{plan.harvest_on}</b>.</p>
          <ul>{plan.tasks.map((t, i) => <li key={i}><b>{t.date}</b> (day {t.day}) — {t.task}</li>)}</ul>
          <button className="btn-secondary" disabled={!f.plot.trim()} onClick={save}>{f.plot.trim() ? 'Save as diary reminders' : 'Type a plot name to save'}</button>
        </>
      )}
      {msg && <p style={{ marginTop: 8 }}>{msg}</p>}
    </div>
  );
}

// Spray safety, government schemes, crop rotation and the crop-insurance premium (same text as the app)
function FarmGuides({ api }) {
  const [g, setG] = useState(null);
  const [lang, setLang] = useState('en');
  const [rot, setRot] = useState(null);
  const [ins, setIns] = useState({ season: 'kharif', sum: '', acres: '1' });
  const [premium, setPremium] = useState(null);
  const [msg, setMsg] = useState(null);
  useEffect(() => { api(`/api/v1/guides?language=${lang}`).then(setG, () => setG(null)); }, [api, lang]);
  if (!g) return null;
  const calc = async (e) => {
    e.preventDefault();
    try {
      setPremium(await api(`/api/v1/insurance-premium?${new URLSearchParams({ season: ins.season, sum_insured_per_acre: ins.sum, acres: ins.acres })}`));
      setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><BookOpen size={18} /> Farm guides
        <button type="button" className="btn-secondary" style={{ marginLeft: 12, padding: '2px 10px' }} onClick={() => setLang(lang === 'en' ? 'ta' : 'en')}>{lang === 'en' ? 'தமிழ்' : 'English'}</button>
      </div>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>🧤 Spray safety</summary>
        <ol>{g.spray_safety.map((s, i) => <li key={i}>{s}</li>)}</ol></details>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>🏛️ Government schemes</summary>
        {g.schemes.map((s) => (
          <p key={s.link}><b>{s.name}</b> — {s.what}<br /><span style={muted}>{s.how}</span> <a href={s.link} target="_blank" rel="noreferrer">{s.link}</a></p>
        ))}
        <p style={muted}>{g.schemes_note}</p></details>
      {g.soils && <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>🪨 Know your soil</summary>
        {g.soils.map((x) => <p key={x.key}><b>{x.name}</b> — {x.look}<br /><b>Good crops:</b> {x.crops.join(', ')}<br /><span style={muted}>{x.care}</span></p>)}
        <p style={muted}>{g.soil_note}</p></details>}
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>🔄 Crop rotation: what to grow next</summary>
        <label>Last crop on the plot <select defaultValue="" onChange={(e) => api(`/api/v1/rotation?last_crop=${encodeURIComponent(e.target.value)}`).then(setRot, () => setRot(null))} style={input}>
          <option value="" disabled>Choose…</option>{g.rotation_crops.map((c) => <option key={c}>{c}</option>)}</select></label>
        {rot && <p><b style={{ color: '#15803d' }}>Good next: {rot.good_next.join(', ')}</b><br /><span style={{ color: '#b91c1c' }}>Avoid: {rot.avoid.join(', ')}</span><br />{rot.why[lang]}</p>}
      </details>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>🛡️ Crop insurance premium (PMFBY)</summary>
        <form onSubmit={calc} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8, alignItems: 'end' }}>
          <label>Season<select value={ins.season} onChange={(e) => setIns({ ...ins, season: e.target.value })} style={input}>
            <option value="kharif">Kharif food / oilseed: 2%</option><option value="rabi">Rabi food / oilseed: 1.5%</option>
            <option value="commercial">Commercial / horticulture: 5%</option></select></label>
          <label>Sum insured per acre (₹, from your bank)<input type="number" min="1" required value={ins.sum} onChange={(e) => setIns({ ...ins, sum: e.target.value })} style={input} /></label>
          <label>Acres<input type="number" min="0.01" step="any" required value={ins.acres} onChange={(e) => setIns({ ...ins, acres: e.target.value })} style={input} /></label>
          <button className="btn-primary" type="submit">Calculate</button>
        </form>
        {msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
        {premium && <p><b>You pay ₹{premium.farmer_pays.toLocaleString()}</b> for a sum insured of ₹{premium.sum_insured.toLocaleString()}. <span style={muted}>{premium.note}</span></p>}
      </details>
    </div>
  );
}

// Days and wages per worker, from the diary's Labour entries (item = worker name, quantity = days)
function LabourBook({ api, entries }) {
  const [workers, setWorkers] = useState([]);
  useEffect(() => { api('/api/v1/labour').then((b) => setWorkers(b.workers), () => setWorkers([])); }, [api, entries]);
  if (!workers.length) return null;
  return (
    <div style={{ marginTop: 12 }}>
      <b>👷 Labour book</b>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr>{['Worker', 'Days', 'Paid', 'Last day'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '1px solid #e2e8f0' }}>{h}</th>)}</tr></thead>
        <tbody>{workers.map((w) => <tr key={w.name}><td style={{ padding: 6 }}>{w.name}</td><td style={{ padding: 6 }}>{w.days}</td><td style={{ padding: 6 }}>₹{Math.round(w.paid).toLocaleString()}</td><td style={{ padding: 6 }}>{w.last}</td></tr>)}</tbody>
      </table>
      <p style={muted}>Add labour as a diary entry: worker name as the item, days as the quantity, wages as the amount.</p>
    </div>
  );
}

// Opened from a plot QR sticker (#farm&plot=North): that plot's latest scans and its season report
function PlotFromQr({ api, download }) {
  const plot = decodeURIComponent((window.location.hash.match(/[#&]plot=([^&]+)/) || [])[1] || '');
  const [scans, setScans] = useState([]);
  useEffect(() => { if (plot) api('/api/v1/plots').then((b) => setScans((b.plots.find((p) => p.plot === plot) || {}).scans || []), () => setScans([])); }, [api, plot]);
  if (!plot) return null;
  const last = scans[scans.length - 1];
  return (
    <div className="card-section" style={{ borderLeft: '6px solid #15803d' }}>
      <div className="section-title"><Sprout size={18} /> Plot: {plot}</div>
      <p>{scans.length} scan(s){last ? <> · latest {last.captured_at?.slice(0, 10)}: <b>{last.disease_label || last.pest_label || last.summary_state}</b></> : ''}</p>
      <button className="btn-secondary" onClick={() => download(`/api/v1/plots/report.pdf?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_season.pdf`)}><Download size={14} /> Season report</button>
    </div>
  );
}

// Shop bill photo -> the laptop reads the items -> tick and save them into the diary
function BillUpload({ api, onSaved }) {
  const [bill, setBill] = useState(null);
  const [pick, setPick] = useState([]);
  const [plot, setPlot] = useState('');
  const [msg, setMsg] = useState(null);
  const read = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setMsg('Reading the bill… (up to a minute)');
    setBill(null);
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api('/api/v1/read/bill', { method: 'POST', body });
      if (!r.is_bill || !r.items.length) { setMsg('This does not look like a shop bill. Take the photo straight, in good light.'); return; }
      setBill(r); setPick(r.items.map(() => true)); setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  const save = async () => {
    let n = 0;
    for (const [i, it] of bill.items.entries()) {
      if (!pick[i]) continue;
      await api('/api/v1/diary', { method: 'POST', body: JSON.stringify({ plot, kind: it.kind, product: it.name, quantity: it.quantity || '',
        cost: it.amount, note: [bill.shop, 'from a bill photo'].filter(Boolean).join(' • '), done_on: bill.date || today() }) });
      n += 1;
    }
    setBill(null); setMsg(`${n} entries saved in the diary.`); onSaved();
  };
  return (
    <div style={{ margin: '8px 0' }}>
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block' }}>📷 Upload a shop bill photo<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <span style={{ marginLeft: 8, color: '#b45309' }}>{msg}</span>}
      {bill && (
        <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, padding: 10, marginTop: 8 }}>
          <b>{bill.shop || 'Bill'}{bill.date ? ` · ${bill.date}` : ''}</b> <span style={muted}>Check each line against the bill.</span>
          {bill.items.map((it, i) => (
            <label key={i} style={{ display: 'block' }}><input type="checkbox" checked={pick[i]} onChange={(e) => setPick(pick.map((v, j) => (j === i ? e.target.checked : v)))} />
              {' '}{it.name} · {KINDS[it.kind] || it.kind} · {it.quantity || '—'} · {it.amount != null ? rs(it.amount) : '—'}</label>
          ))}
          {bill.total != null && <p style={muted}>Bill total: {rs(bill.total)}</p>}
          <label>Plot <input value={plot} onChange={(e) => setPlot(e.target.value)} maxLength={60} style={input} /></label>
          <button className="btn-primary" disabled={!plot.trim()} onClick={save}>Save ticked items</button>
        </div>
      )}
    </div>
  );
}

// Pesticide label photo -> banned in India?, waiting period, and whether it fits one of the farmer's scans
function PesticideCheck({ api }) {
  const [scans, setScans] = useState([]);
  const [scanId, setScanId] = useState('');
  const [r, setR] = useState(null);
  const [msg, setMsg] = useState(null);
  useEffect(() => { api('/api/v1/scans?limit=20').then((b) => setScans(b.scans.filter((x) => x.disease_state === 'disease_detected' || x.pest_state === 'pest_detected')), () => setScans([])); }, [api]);
  const read = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setMsg('Reading the label… (up to a minute)'); setR(null);
    try {
      const body = new FormData();
      body.append('file', file);
      if (scanId) body.append('scan_id', scanId);
      setR(await api('/api/v1/read/pesticide', { method: 'POST', body })); setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><FlaskConical size={18} /> Pesticide bottle check</div>
      <p style={muted}>Photograph the front of the bottle or packet before spraying. The laptop reads the label.</p>
      <label>For which scan? <select value={scanId} onChange={(e) => setScanId(e.target.value)} style={input}>
        <option value="">— no scan —</option>{scans.map((x) => <option key={x.id} value={x.id}>#{x.id} {x.disease_label || x.pest_label} ({x.received_at?.slice(0, 10)})</option>)}</select></label>
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block', marginTop: 8 }}>📷 Upload label photo<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <p style={{ color: '#b45309' }}>{msg}</p>}
      {r && !r.is_label && <p>This does not look like a pesticide label.</p>}
      {r?.is_label && (
        <div style={{ marginTop: 8 }}>
          <b>{r.product}</b> · {r.active_ingredients.map((i) => `${i.name} ${i.percent || ''}`).join(', ')} · {r.type}
          {r.banned.length > 0 && <p style={{ background: '#fee2e2', color: '#991b1b', padding: 8, borderRadius: 8, fontWeight: 700 }}>⛔ BANNED in India: {r.banned.join(', ')}. Do not use it. <span style={{ fontWeight: 400 }}>{r.banned_note}</span></p>}
          {r.fit && <p style={{ color: r.fit.verdict === 'listed' ? '#15803d' : '#b45309', fontWeight: 600 }}>{r.fit.message}</p>}
          {r.waiting_days != null && <p>Waiting period {r.waiting_days} days: harvest from <b>{r.harvest_safe_from}</b>.</p>}
          <p style={muted}>Read from the photo. Check the label yourself before spraying.</p>
        </div>
      )}
    </div>
  );
}

// Fruit / vegetable photo -> fresh, rotten or not produce
function ProduceCheck({ api }) {
  const [r, setR] = useState(null);
  const [msg, setMsg] = useState(null);
  const read = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setMsg('Checking…'); setR(null);
    try {
      const body = new FormData();
      body.append('file', file);
      setR(await api('/api/v1/produce-quality', { method: 'POST', body })); setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  const label = { fresh: '✅ Fresh', rotten: '⚠️ Rotten or damaged', not_produce: '❓ Not a fruit or vegetable' };
  return (
    <div className="card-section">
      <div className="section-title"><ShoppingBasket size={18} /> Fruit & vegetable quality</div>
      <p style={muted}>Photograph one fruit or vegetable close up before selling or storing.</p>
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block' }}>📷 Upload photo<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <p style={{ color: '#b45309' }}>{msg}</p>}
      {r && <p style={{ fontSize: 18 }}><b>{r.label ? label[r.label] : 'Not sure: take a closer photo of one fruit'}</b> <span style={muted}>({r.confidence}%)</span><br />{r.advice}</p>}
    </div>
  );
}

function ProfitBook({ api, download }) {
  const [entries, setEntries] = useState(null);
  const [error, setError] = useState(null);
  const [form, setForm] = useState({ plot: '', kind: 'sale', product: '', cost: '', done_on: today() });
  const load = useCallback(() => api('/api/v1/diary').then((b) => setEntries(b.entries), (e) => setError(e.message)), [api]);
  useEffect(() => { load(); }, [load]);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const add = async (e) => {
    e.preventDefault();
    try {
      await api('/api/v1/diary', { method: 'POST', body: JSON.stringify({ ...form, cost: form.cost === '' ? null : Number(form.cost) }) });
      setForm({ ...form, product: '', cost: '' });
      setError(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  };
  const remove = async (id) => {
    if (!window.confirm('Delete this diary entry?')) return;
    try { await api(`/api/v1/diary/${id}`, { method: 'DELETE' }); } catch (err) { setError(err.message); }
    load();
  };
  const rows = profitByPlot(entries || []);
  const total = Object.values(rows).reduce((a, r) => ({ spent: a.spent + r.spent, earned: a.earned + r.earned }), { spent: 0, earned: 0 });
  const money = entries ? entries.filter((x) => typeof x.cost === 'number') : [];
  const profitCell = (r) => {
    const p = r.earned - r.spent;
    return <td style={{ padding: 6, fontWeight: 700, color: p < 0 ? '#b91c1c' : '#15803d' }}>{p < 0 ? '−' : ''}{rs(Math.abs(p))}</td>;
  };
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title" style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <span><Wallet size={18} /> Profit & expenses</span>
        {entries?.length > 0 && <button type="button" className="btn-secondary" onClick={() => download('/api/v1/export.csv?what=diary', 'agrobotai_diary.csv')}><Download size={14} /> Excel file</button>}
      </div>
      <form onSubmit={add} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 8, alignItems: 'end', marginBottom: 14 }}>
        <label>Plot<input required maxLength={60} value={form.plot} onChange={set('plot')} style={input} /></label>
        <label>What<select value={form.kind} onChange={set('kind')} style={input}>{Object.entries(KINDS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Item / note<input maxLength={80} value={form.product} onChange={set('product')} style={input} /></label>
        <label>{form.kind === 'sale' ? 'Amount received (₹)' : 'Cost (₹)'}<input type="number" min="0" step="any" value={form.cost} onChange={set('cost')} style={input} /></label>
        <label>Date<input type="date" required value={form.done_on} onChange={set('done_on')} style={input} /></label>
        <button className="btn-primary" type="submit">Add</button>
      </form>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {!entries && !error && <p style={muted}>Loading…</p>}
      {entries && Object.keys(rows).length === 0 && <p style={muted}>No costs or sales yet. Add what you spent (seed, spray, labour…) and what you sold.</p>}
      {Object.keys(rows).length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 14 }}>
          <thead><tr>{['Plot', 'Spent', 'Earned', 'Profit'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' }}>{h}</th>)}</tr></thead>
          <tbody>
            {Object.entries(rows).map(([plot, r]) => <tr key={plot}><td style={{ padding: 6 }}>{plot} <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} title="Season report for the bank or a crop-insurance claim" onClick={() => download(`/api/v1/plots/report.pdf?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_season.pdf`)}><Download size={12} /> PDF</button> <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} title="Print a QR sticker: any phone camera opens this plot" onClick={() => download(`/api/v1/plots/qr.svg?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_qr.svg`)}>QR</button></td><td style={{ padding: 6 }}>{rs(r.spent)}</td><td style={{ padding: 6 }}>{rs(r.earned)}</td>{profitCell(r)}</tr>)}
            {Object.keys(rows).length > 1 && <tr style={{ borderTop: '2px solid #e2e8f0' }}><td style={{ padding: 6 }}><b>All plots</b></td><td style={{ padding: 6 }}>{rs(total.spent)}</td><td style={{ padding: 6 }}>{rs(total.earned)}</td>{profitCell(total)}</tr>}
          </tbody>
        </table>
      )}
      {money.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Date', 'Plot', 'What', 'Item', 'Amount', ''].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '1px solid #e2e8f0', fontSize: 13 }}>{h}</th>)}</tr></thead>
          <tbody>{money.map((x) => (
            <tr key={x.id}>
              <td style={{ padding: 6 }}>{x.done_on}</td><td style={{ padding: 6 }}>{x.plot}</td><td style={{ padding: 6 }}>{KINDS[x.kind] || x.kind}</td>
              <td style={{ padding: 6 }}>{x.product || x.note || ''}</td>
              <td style={{ padding: 6, color: x.kind === 'sale' ? '#15803d' : undefined }}>{x.kind === 'sale' ? '+' : ''}{rs(x.cost)}</td>
              <td style={{ padding: 6 }}><button type="button" className="btn-secondary" aria-label="Delete entry" onClick={() => remove(x.id)}><Trash2 size={14} /></button></td>
            </tr>
          ))}</tbody>
        </table>
      )}
      <BillUpload api={api} onSaved={load} />
      <LabourBook api={api} entries={entries} />
      <p style={muted}>Profit = money from sales − all costs written in the diary. The phone app's farm diary shows the same entries.</p>
    </div>
  );
}

export default function FarmerPanel({ apiBase }) {
  const [token, setToken] = useState(() => {
    try { return sessionStorage.getItem(TOKEN_KEY); } catch { return null; }
  });
  const [user, setUser] = useState(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);

  const api = useCallback(async (path, options = {}) => {
    const res = await fetch(`${apiBase}${path}`, {
      ...options,
      headers: { ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), 'X-Client': 'AGROBOTAI website', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
    });
    const body = await res.json().catch(() => ({}));
    if (res.status === 401 && token) {
      try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* storage blocked */ }
      setToken(null);
    }
    if (!res.ok) throw Object.assign(new Error(typeof body.detail === 'string' ? body.detail : `Server error ${res.status}`), { status: res.status });
    return body;
  }, [apiBase, token]);

  // Files need the login token, so a plain link cannot fetch them: fetch, then hand the browser a temporary link
  const download = useCallback(async (path, filename) => {
    try {
      const res = await fetch(`${apiBase}${path}`, { headers: { Authorization: `Bearer ${token}` } });
      if (!res.ok) throw new Error(`Download failed (${res.status})`);
      const url = URL.createObjectURL(await res.blob());
      Object.assign(document.createElement('a'), { href: url, download: filename }).click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch (e) {
      window.alert(e.message);
    }
  }, [apiBase, token]);

  useEffect(() => {
    if (token) api('/api/v1/auth/me').then((b) => setUser(b.user || b), () => setUser(null));
  }, [api, token]);

  const signIn = async (e) => {
    e.preventDefault();
    setError(null);
    try {
      const body = await api('/api/v1/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) });
      try { sessionStorage.setItem(TOKEN_KEY, body.token); } catch { /* storage blocked: stays signed in until reload */ }
      setPassword('');
      setUser(body.user);
      setToken(body.token);
    } catch (err) {
      setError(err.message);
    }
  };

  const signOut = async () => {
    try { await api('/api/v1/auth/logout', { method: 'POST', body: '{}' }); } catch { /* already gone */ }
    try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* storage blocked */ }
    setToken(null);
    setUser(null);
  };

  return (
    <div style={{ maxWidth: '1100px', margin: '0 auto', padding: '1.5rem' }}>
      <div className="agri-header-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
        <h1 className="agri-app-title" style={{ margin: 0 }}><Sprout size={26} /> My farm{user ? ` · ${user.full_name || user.username}` : ''}</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <a href="#" className="btn-secondary" style={{ textDecoration: 'none' }}>← Back to diagnosis</a>
          {token && <button className="btn-secondary" onClick={signOut}><LogOut size={14} /> Sign out</button>}
        </div>
      </div>
      {!token ? (
        <form className="card-section" onSubmit={signIn} style={{ maxWidth: 420, margin: '2rem auto' }}>
          <div className="section-title">Sign in with your AGROBOTAI app account</div>
          <label style={{ display: 'block', marginBottom: 8 }}>Username
            <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required style={input} />
          </label>
          <label style={{ display: 'block', marginBottom: 12 }}>Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required style={input} />
          </label>
          {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
          <button className="btn-primary" type="submit" style={{ width: '100%' }}>Sign in</button>
          <p style={muted}>No account? Create one in the phone app (Register), then sign in here.</p>
        </form>
      ) : (
        <>
          <PlotFromQr api={api} download={download} />
          <NearbyAlerts api={api} />
          <SprayAndWeather api={api} location={user?.location || ''} />
          <MarketPrices api={api} />
          <FertilizerCalculator api={api} />
          <CropCalendar api={api} />
          <FarmGuides api={api} />
          <PesticideCheck api={api} />
          <ProduceCheck api={api} />
          <MyScans api={api} download={download} />
          <ProfitBook api={api} download={download} />
        </>
      )}
    </div>
  );
}
