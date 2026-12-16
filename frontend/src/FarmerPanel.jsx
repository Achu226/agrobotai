import React, { useCallback, useEffect, useRef, useState } from 'react';
import FieldPanel from './FieldPanel';
import { LangSwitch, getLang, t, t as tr, useLang } from './i18n';
import { BookOpen, Bug, CalendarDays, FlaskConical, ShoppingBasket, CloudSun, Download, Leaf, LogOut, Megaphone, Package, Sprout, Store, Trash2, TrendingUp, Volume2, Wallet, Wheat, MessagesSquare } from 'lucide-react';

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
      <div className="section-title"><CloudSun size={18} /> {t('Weather & spray planner')}</div>
      <form onSubmit={(e) => { e.preventDefault(); load(place); }} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input value={place} onChange={(e) => setPlace(e.target.value)} placeholder={t('Village or town')} style={{ ...input, marginTop: 0 }} />
        <button className="btn-primary" type="submit">{t('Check')}</button>
      </form>
      {data?.loading && <p style={muted}>Loading…</p>}
      {data?.error && <p style={{ color: '#b91c1c' }}>{data.error}</p>}
      {cur && <p style={{ margin: '0 0 10px' }}><b>{cur.temp_c}°C</b> · {t('humidity')} {cur.humidity}% · {t('wind')} {cur.wind_kph} km/h · {cur.condition}</p>}
      {s && !s.ok && <p style={{ color: '#b91c1c' }}>{s.error}</p>}
      {s?.ok && (
        <>
          <p style={{ fontSize: 18, fontWeight: 700, color: s.ok_now ? '#15803d' : '#b45309', margin: '0 0 6px' }}>
            {s.ok_now ? t('✅ Good time to spray now') : t('⚠️ Not now: {why}', { why: s.now_problems.map((c) => (SPRAY_REASONS[c] ? t(SPRAY_REASONS[c]) : c)).join(', ') })}
          </p>
          <p style={{ margin: 0 }}>
            {s.best_window
              ? <>{t('Best window: ')}<b>{hour(s.best_window.start)} – {hour(new Date(new Date(s.best_window.end).getTime() + 3600e3))}</b> ({s.best_window.hours} h)</>
              : t('No safe spraying window in the next 24 h.')}
          </p>
          <p style={muted}>{s.location} · rules: no rain for {s.rules.rain_free_hours} h, wind {s.rules.wind_kph[0]}–{s.rules.wind_kph[1]} km/h, below {s.rules.max_temp_c}°C</p>
        </>
      )}
      {data?.warnings?.map((w, i) => (
        <p key={i} style={{ color: '#b45309', fontWeight: 600, margin: '8px 0 0' }}>⚠️ {t(WEATHER_WARN[w.code])} {w.when}: {w.value}{w.code === 'heat' ? '°C' : w.code === 'heavy_rain' ? ' mm' : ' km/h gusts'}</p>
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
        <span><Leaf size={18} /> {t('My scans')}</span>
        {scans?.length > 0 && <button type="button" className="btn-secondary" onClick={() => download('/api/v1/export.csv?what=scans', 'agrobotai_scans.csv')}><Download size={14} /> {t('Excel file')}</button>}
      </div>
      {!scans && <p style={muted}>{t('Loading…')}</p>}
      {scans?.length === 0 && <p style={muted}>{t('No scans yet. Scan a leaf with the phone app and it appears here.')}</p>}
      {scans?.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Date', 'Plot', 'Crop', 'Result', 'Affected', ''].map((h) => <th key={h} style={th}>{h && t(h)}</th>)}</tr></thead>
          <tbody>{scans.map((x) => (
            <tr key={x.id}>
              <td style={td}>{(x.captured_at || x.received_at || '').slice(0, 10)}</td>
              <td style={td}>{x.plot || '—'}</td>
              <td style={td}>{x.crop_reported || x.crop_selected || '—'}</td>
              <td style={td}><b>{[x.disease_state === 'disease_detected' && x.disease_label, x.pest_state === 'pest_detected' && x.pest_label].filter(Boolean).join(' + ') || (RESULTS[x.summary_state] ? t(RESULTS[x.summary_state]) : x.summary_state) || '—'}</b></td>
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
      <div className="section-title"><Megaphone size={18} /> {t('Disease alerts near {place}', { place: data.location })}</div>
      {data.alerts.length === 0
        ? <p style={muted}>{t('No disease or pest was confirmed near {place} in the last {days} days.', { place: data.location, days: data.days })}</p>
        : (
          <ul style={{ margin: 0 }}>
            {data.alerts.map((a) => (
              <li key={a.label}><b>{a.display_name}</b> <span style={muted}>· {a.kind} · {t('{count} confirmed scans', { count: a.count })} · {t('last on {date}', { date: a.last_seen.slice(0, 10) })}</span></li>
            ))}
            <li style={muted}>{t('Found by other farmers in the last {days} days. Check your crop for the same signs.', { days: data.days })}</li>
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
      <div className="section-title"><Store size={18} /> {t('Market prices (Tamil Nadu)')}</div>
      <select value={commodity} onChange={(e) => setCommodity(e.target.value)} style={{ ...input, marginTop: 0, marginBottom: 10 }}>
        {Object.entries(COMMODITIES).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}
      </select>
      {!data && <p style={muted}>{t('Loading…')}</p>}
      {data && !data.ok && <p style={{ color: '#64748b' }}>{data.error}</p>}
      {data?.ok && rows.length === 0 && <p style={muted}>{t('No prices published today for this crop in Tamil Nadu.')}</p>}
      {rows.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Market', 'District', 'Variety', 'Date', 'Modal', 'Min–Max'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' }}>{t(h)}</th>)}</tr></thead>
          <tbody>{rows.slice(0, 20).map((r, i) => (
            <tr key={i}>
              <td style={{ padding: 6 }}>{r.market}</td><td style={{ padding: 6 }}>{r.district}</td><td style={{ padding: 6 }}>{r.variety}</td>
              <td style={{ padding: 6 }}>{r.arrival_date}</td><td style={{ padding: 6, fontWeight: 700 }}>{rs(r.modal_price)}</td>
              <td style={{ padding: 6 }}>{rs(r.min_price)}–{rs(r.max_price)}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
      {data?.ok && <p style={muted}>{t('Price per quintal (100 kg). Source: Agmarknet, Government of India.')}</p>}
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
    setNote(t('Reading the card… (up to a minute the first time)'));
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api('/api/v1/soil-card', { method: 'POST', body });
      const rec = r.recommended || {};
      if (!r.is_soil_card || [rec.n, rec.p2o5, rec.k2o].every((v) => v == null)) {
        setNote(t('Could not find the fertilizer recommendation on this photo. Type the numbers instead.'));
        return;
      }
      setF({ ...f, n: rec.n ?? '', p2o5: rec.p2o5 ?? '', k2o: rec.k2o ?? '', dose_per: rec.per || f.dose_per });
      setNote(t('Read from the photo. Check these numbers against your card before calculating.'));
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
      <div className="section-title"><Package size={18} /> {t('Fertilizer bag calculator')}</div>
      <p style={muted}>{t('Type the N-P-K (kg) from your Soil Health Card or agriculture officer, or ')}
        <label style={{ color: '#047857', fontWeight: 600, cursor: 'pointer' }}>{t('upload a photo of the card')}<input type="file" accept="image/*" onChange={readCard} style={{ display: 'none' }} /></label>.</p>
      {note && <p style={{ color: '#b45309' }}>{note}</p>}
      <form onSubmit={calc} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))', gap: 8, alignItems: 'end' }}>
        {[['n', 'N (kg)'], ['p2o5', 'P₂O₅ (kg)'], ['k2o', 'K₂O (kg)']].map(([k, label]) => (
          <label key={k}>{label}<input type="number" min="0" step="any" value={f[k]} onChange={set(k)} style={input} /></label>
        ))}
        <label>{t('Dose is')}<select value={f.dose_per} onChange={set('dose_per')} style={input}><option value="acre">{t('kg per acre')}</option><option value="hectare">{t('kg per hectare')}</option></select></label>
        <label>{t('Field size (acres)')}<input type="number" min="0.01" step="any" required value={f.acres} onChange={set('acres')} style={input} /></label>
        <button className="btn-primary" type="submit">{t('Calculate bags')}</button>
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
      <div className="section-title"><CalendarDays size={18} /> {t('Crop calendar')}</div>
      <form onSubmit={show} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8, alignItems: 'end' }}>
        <label>{t('Crop')}<select required value={f.crop} onChange={set('crop')} style={input}><option value="">{t('Choose…')}</option>{crops.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>{t('Sowing / transplanting date')}<input type="date" required value={f.sown_on} onChange={set('sown_on')} style={input} /></label>
        <label>{t('Plot / field name')}<input maxLength={60} value={f.plot} onChange={set('plot')} style={input} /></label>
        <button className="btn-primary" type="submit">{t('Show calendar')}</button>
      </form>
      {plan && (
        <>
          <p style={muted}>{plan.note} Harvest around <b>{plan.harvest_on}</b>.</p>
          <ul>{plan.tasks.map((t, i) => <li key={i}><b>{t.date}</b> (day {t.day}) — {t.task}</li>)}</ul>
          <button className="btn-secondary" disabled={!f.plot.trim()} onClick={save}>{f.plot.trim() ? t('Save as diary reminders') : t('Type a plot name to save')}</button>
        </>
      )}
      {msg && <p style={{ marginTop: 8 }}>{msg}</p>}
    </div>
  );
}

// Spray safety, government schemes, crop rotation and the crop-insurance premium (same text as the app)
function FarmGuides({ api }) {
  const [g, setG] = useState(null);
  const lang = getLang();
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
      <div className="section-title"><BookOpen size={18} /> {t('Farm guides')}</div>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>{t('🧤 Spray safety')}</summary>
        <ol>{g.spray_safety.map((s, i) => <li key={i}>{s}</li>)}</ol></details>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>{t('🏛️ Government schemes')}</summary>
        {g.schemes.map((s) => (
          <p key={s.link}><b>{s.name}</b> — {s.what}<br /><span style={muted}>{s.how}</span> <a href={s.link} target="_blank" rel="noreferrer">{s.link}</a></p>
        ))}
        <p style={muted}>{g.schemes_note}</p></details>
      {g.soils && <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>{t('🪨 Know your soil')}</summary>
        {g.soils.map((x) => <p key={x.key}><b>{x.name}</b> — {x.look}<br /><b>{lang === 'ta' ? 'ஏற்ற பயிர்கள்:' : 'Good crops:'}</b> {x.crops.join(', ')}<br /><span style={muted}>{x.care}</span></p>)}
        <p style={muted}>{g.soil_note}</p></details>}
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>{t('🔄 Crop rotation: what to grow next')}</summary>
        <label>{t('Last crop on the plot ')}<select defaultValue="" onChange={(e) => api(`/api/v1/rotation?last_crop=${encodeURIComponent(e.target.value)}`).then(setRot, () => setRot(null))} style={input}>
          <option value="" disabled>{t('Choose…')}</option>{g.rotation_crops.map((c) => <option key={c}>{c}</option>)}</select></label>
        {rot && <p><b style={{ color: '#15803d' }}>{lang === 'ta' ? 'அடுத்து நல்லது:' : 'Good next:'} {rot.good_next.join(', ')}</b><br /><span style={{ color: '#b91c1c' }}>{lang === 'ta' ? 'தவிர்க்கவும்:' : 'Avoid:'} {rot.avoid.join(', ')}</span><br />{rot.why[lang]}</p>}
      </details>
      <details><summary style={{ cursor: 'pointer', fontWeight: 600 }}>{t('🛡️ Crop insurance premium (PMFBY)')}</summary>
        <form onSubmit={calc} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 8, alignItems: 'end' }}>
          <label>{t('Season')}<select value={ins.season} onChange={(e) => setIns({ ...ins, season: e.target.value })} style={input}>
            <option value="kharif">{lang === 'ta' ? 'காரீப் உணவு / எண்ணெய் வித்து: 2%' : 'Kharif food / oilseed: 2%'}</option><option value="rabi">{lang === 'ta' ? 'ரபி உணவு / எண்ணெய் வித்து: 1.5%' : 'Rabi food / oilseed: 1.5%'}</option>
            <option value="commercial">{lang === 'ta' ? 'வணிகப் பயிர் / தோட்டக்கலை: 5%' : 'Commercial / horticulture: 5%'}</option></select></label>
          <label>{t('Sum insured per acre (₹, from your bank)')}<input type="number" min="1" required value={ins.sum} onChange={(e) => setIns({ ...ins, sum: e.target.value })} style={input} /></label>
          <label>{t('Acres')}<input type="number" min="0.01" step="any" required value={ins.acres} onChange={(e) => setIns({ ...ins, acres: e.target.value })} style={input} /></label>
          <button className="btn-primary" type="submit">{t('Calculate')}</button>
        </form>
        {msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
        {premium && <p><b>{lang === 'ta' ? `நீங்கள் செலுத்த வேண்டியது ₹${premium.farmer_pays.toLocaleString()}` : `You pay ₹${premium.farmer_pays.toLocaleString()}`}</b> {lang === 'ta' ? `(காப்பீட்டுத் தொகை ₹${premium.sum_insured.toLocaleString()}).` : `for a sum insured of ₹${premium.sum_insured.toLocaleString()}.`} <span style={muted}>{premium.note}</span></p>}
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
      <b>👷 {t('Labour book')}</b>
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr>{['Worker', 'Days', 'Paid', 'Last day'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '1px solid #e2e8f0' }}>{t(h)}</th>)}</tr></thead>
        <tbody>{workers.map((w) => <tr key={w.name}><td style={{ padding: 6 }}>{w.name}</td><td style={{ padding: 6 }}>{w.days}</td><td style={{ padding: 6 }}>₹{Math.round(w.paid).toLocaleString()}</td><td style={{ padding: 6 }}>{w.last}</td></tr>)}</tbody>
      </table>
      <p style={muted}>{getLang() === 'ta' ? 'கூலியை நாட்குறிப்புப் பதிவாகச் சேருங்கள்: தொழிலாளர் பெயரைப் பொருளாகவும், நாட்களை அளவாகவும், கூலியைத் தொகையாகவும் உள்ளிடவும்.' : 'Add labour as a diary entry: worker name as the item, days as the quantity, wages as the amount.'}</p>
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
      <div className="section-title"><Sprout size={18} /> {t('Plot: {plot}', { plot })}</div>
      <p>{scans.length} scan(s){last ? <> · latest {last.captured_at?.slice(0, 10)}: <b>{last.disease_label || last.pest_label || last.summary_state}</b></> : ''}</p>
      <button className="btn-secondary" onClick={() => download(`/api/v1/plots/report.pdf?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_season.pdf`)}><Download size={14} /> {t('Season report')}</button>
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
    setMsg(t('Reading the bill… (up to a minute)'));
    setBill(null);
    try {
      const body = new FormData();
      body.append('file', file);
      const r = await api('/api/v1/read/bill', { method: 'POST', body });
      if (!r.is_bill || !r.items.length) { setMsg(t('This does not look like a shop bill. Take the photo straight, in good light.')); return; }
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
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block' }}>{t('📷 Upload a shop bill photo')}<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <span style={{ marginLeft: 8, color: '#b45309' }}>{msg}</span>}
      {bill && (
        <div style={{ border: '1px solid #e2e8f0', borderRadius: 10, padding: 10, marginTop: 8 }}>
          <b>{bill.shop || 'Bill'}{bill.date ? ` · ${bill.date}` : ''}</b> <span style={muted}>{t('Check each line against the bill.')}</span>
          {bill.items.map((it, i) => (
            <label key={i} style={{ display: 'block' }}><input type="checkbox" checked={pick[i]} onChange={(e) => setPick(pick.map((v, j) => (j === i ? e.target.checked : v)))} />
              {' '}{it.name} · {KINDS[it.kind] ? t(KINDS[it.kind]) : it.kind} · {it.quantity || '—'} · {it.amount != null ? rs(it.amount) : '—'}</label>
          ))}
          {bill.total != null && <p style={muted}>Bill total: {rs(bill.total)}</p>}
          <label>{t('Plot')} <input value={plot} onChange={(e) => setPlot(e.target.value)} maxLength={60} style={input} /></label>
          <button className="btn-primary" disabled={!plot.trim()} onClick={save}>{t('Save ticked items')}</button>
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
    setMsg(t('Reading the label… (up to a minute)')); setR(null);
    try {
      const body = new FormData();
      body.append('file', file);
      if (scanId) body.append('scan_id', scanId);
      setR(await api('/api/v1/read/pesticide', { method: 'POST', body })); setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><FlaskConical size={18} /> {t('Pesticide bottle check')}</div>
      <p style={muted}>{t('Photograph the front of the bottle or packet before spraying. The laptop reads the label.')}</p>
      <label>{t('For which scan? ')}<select value={scanId} onChange={(e) => setScanId(e.target.value)} style={input}>
        <option value="">{t('— no scan —')}</option>{scans.map((x) => <option key={x.id} value={x.id}>#{x.id} {x.disease_label || x.pest_label} ({x.received_at?.slice(0, 10)})</option>)}</select></label>
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block', marginTop: 8 }}>{t('📷 Upload label photo')}<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <p style={{ color: '#b45309' }}>{msg}</p>}
      {r && !r.is_label && <p>{t('This does not look like a pesticide label.')}</p>}
      {r?.is_label && (
        <div style={{ marginTop: 8 }}>
          <b>{r.product}</b> · {r.active_ingredients.map((i) => `${i.name} ${i.percent || ''}`).join(', ')} · {r.type}
          {r.banned.length > 0 && <p style={{ background: '#fee2e2', color: '#991b1b', padding: 8, borderRadius: 8, fontWeight: 700 }}>⛔ BANNED in India: {r.banned.join(', ')}. Do not use it. <span style={{ fontWeight: 400 }}>{r.banned_note}</span></p>}
          {r.fit && <p style={{ color: r.fit.verdict === 'listed' ? '#15803d' : '#b45309', fontWeight: 600 }}>{r.fit.message}</p>}
          {r.waiting_days != null && <p>Waiting period {r.waiting_days} days: harvest from <b>{r.harvest_safe_from}</b>.</p>}
          <p style={muted}>{t('Read from the photo. Check the label yourself before spraying.')}</p>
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
    setMsg(t('Checking…')); setR(null);
    try {
      const body = new FormData();
      body.append('file', file);
      setR(await api('/api/v1/produce-quality', { method: 'POST', body })); setMsg(null);
    } catch (err) { setMsg(err.message); }
  };
  const label = { fresh: t('✅ Fresh'), rotten: t('⚠️ Rotten or damaged'), not_produce: t('❓ Not a fruit or vegetable') };
  return (
    <div className="card-section">
      <div className="section-title"><ShoppingBasket size={18} /> {t('Fruit & vegetable quality')}</div>
      <p style={muted}>{t('Photograph one fruit or vegetable close up before selling or storing.')}</p>
      <label className="btn-secondary" style={{ cursor: 'pointer', display: 'inline-block' }}>{t('📷 Upload photo')}<input type="file" accept="image/*" onChange={read} style={{ display: 'none' }} /></label>
      {msg && <p style={{ color: '#b45309' }}>{msg}</p>}
      {r && <p style={{ fontSize: 18 }}><b>{r.label ? label[r.label] : t('Not sure: take a closer photo of one fruit')}</b> <span style={muted}>({r.confidence}%)</span><br />{r.advice}</p>}
    </div>
  );
}

function ProfitBook({ api, download, onChanged }) {
  const [entries, setEntries] = useState(null);
  const [error, setError] = useState(null);
  const [form, setForm] = useState({ plot: '', kind: 'sale', product: '', quantity: '', cost: '', done_on: today() });
  const load = useCallback(() => api('/api/v1/diary').then((b) => setEntries(b.entries), (e) => setError(e.message)), [api]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { onChanged?.(); }, [entries]); // eslint-disable-line react-hooks/exhaustive-deps -- refresh the yield table after any diary change
  const cropKind = form.kind === 'harvest' || form.kind === 'sale';
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const add = async (e) => {
    e.preventDefault();
    try {
      await api('/api/v1/diary', { method: 'POST', body: JSON.stringify({ ...form, cost: form.cost === '' ? null : Number(form.cost) }) });
      setForm({ ...form, product: '', quantity: '', cost: '' });
      setError(null);
      load();
    } catch (err) {
      setError(err.message);
    }
  };
  const remove = async (id) => {
    if (!window.confirm(t('Delete this diary entry?'))) return;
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
        <span><Wallet size={18} /> {t('Profit & expenses')}</span>
        {entries?.length > 0 && <button type="button" className="btn-secondary" onClick={() => download('/api/v1/export.csv?what=diary', 'agrobotai_diary.csv')}><Download size={14} /> {t('Excel file')}</button>}
      </div>
      <form onSubmit={add} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 8, alignItems: 'end', marginBottom: 14 }}>
        <label>{t('Plot')}<input required maxLength={60} value={form.plot} onChange={set('plot')} style={input} /></label>
        <label>{t('What')}<select value={form.kind} onChange={set('kind')} style={input}>{Object.entries(KINDS).map(([k, v]) => <option key={k} value={k}>{t(v)}</option>)}</select></label>
        <label>{cropKind ? t('Crop name (e.g. Tomato)') : t('Item / note')}<input maxLength={80} value={form.product} onChange={set('product')} style={input} /></label>
        {cropKind && <label>{form.kind === 'harvest' ? t('Quantity harvested') : t('Quantity sold')}{t(' (e.g. 8 quintal, 350 kg)')}<input maxLength={40} value={form.quantity} onChange={set('quantity')} style={input} /></label>}
        <label>{form.kind === 'sale' ? t('Amount received (₹)') : t('Cost (₹)')}<input type="number" min="0" step="any" value={form.cost} onChange={set('cost')} style={input} /></label>
        <label>{t('Date')}<input type="date" required value={form.done_on} onChange={set('done_on')} style={input} /></label>
        <button className="btn-primary" type="submit">{t('Add')}</button>
      </form>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {!entries && !error && <p style={muted}>{t('Loading…')}</p>}
      {entries && Object.keys(rows).length === 0 && <p style={muted}>{t('No costs or sales yet. Add what you spent (seed, spray, labour…) and what you sold.')}</p>}
      {Object.keys(rows).length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 14 }}>
          <thead><tr>{['Plot', 'Spent', 'Earned', 'Profit'].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' }}>{t(h)}</th>)}</tr></thead>
          <tbody>
            {Object.entries(rows).map(([plot, r]) => <tr key={plot}><td style={{ padding: 6 }}>{plot} <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} title={t('Season report for the bank or a crop-insurance claim')} onClick={() => download(`/api/v1/plots/report.pdf?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_season.pdf`)}><Download size={12} /> PDF</button> <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} title={t('Print a QR sticker: any phone camera opens this plot')} onClick={() => download(`/api/v1/plots/qr.svg?plot=${encodeURIComponent(plot)}`, `agrobotai_${plot.replace(/[^A-Za-z0-9]/g, '_')}_qr.svg`)}>QR</button></td><td style={{ padding: 6 }}>{rs(r.spent)}</td><td style={{ padding: 6 }}>{rs(r.earned)}</td>{profitCell(r)}</tr>)}
            {Object.keys(rows).length > 1 && <tr style={{ borderTop: '2px solid #e2e8f0' }}><td style={{ padding: 6 }}><b>{t('All plots')}</b></td><td style={{ padding: 6 }}>{rs(total.spent)}</td><td style={{ padding: 6 }}>{rs(total.earned)}</td>{profitCell(total)}</tr>}
          </tbody>
        </table>
      )}
      {money.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Date', 'Plot', 'What', 'Item', 'Amount', ''].map((h) => <th key={h} style={{ textAlign: 'left', padding: 6, borderBottom: '1px solid #e2e8f0', fontSize: 13 }}>{h && t(h)}</th>)}</tr></thead>
          <tbody>{money.map((x) => (
            <tr key={x.id}>
              <td style={{ padding: 6 }}>{x.done_on}</td><td style={{ padding: 6 }}>{x.plot}</td><td style={{ padding: 6 }}>{KINDS[x.kind] ? t(KINDS[x.kind]) : x.kind}</td>
              <td style={{ padding: 6 }}>{x.product || x.note || ''}</td>
              <td style={{ padding: 6, color: x.kind === 'sale' ? '#15803d' : undefined }}>{x.kind === 'sale' ? '+' : ''}{rs(x.cost)}</td>
              <td style={{ padding: 6 }}><button type="button" className="btn-secondary" aria-label={t('Delete entry')} onClick={() => remove(x.id)}><Trash2 size={14} /></button></td>
            </tr>
          ))}</tbody>
        </table>
      )}
      <BillUpload api={api} onSaved={load} />
      <LabourBook api={api} entries={entries} />
      <p style={muted}>{t("Profit = money from sales − all costs written in the diary. The phone app's farm diary shows the same entries.")}</p>
    </div>
  );
}

const bar = (value, max, color) => <div style={{ background: color, height: 10, borderRadius: 5, width: `${max > 0 ? Math.max(2, (value / max) * 100) : 0}%` }} />;
const th = { textAlign: 'left', padding: 6, borderBottom: '2px solid #e2e8f0' };
const td = { padding: 6 };

// Harvest per plot and season from the diary's Harvest / Sale entries, with kg per acre bars; plot size is editable
function HarvestYield({ api, refresh }) {
  const [data, setData] = useState(null);
  const [acres, setAcres] = useState({});
  const [msg, setMsg] = useState(null);
  useEffect(() => { api('/api/v1/yield').then(setData, (e) => setData({ error: e.message })); }, [api, refresh]);
  const saveArea = async (plot) => {
    const v = (acres[plot] ?? '').trim();
    try {
      await api('/api/v1/plots/area', { method: 'PUT', body: JSON.stringify({ plot, acres: v === '' ? null : Number(v) }) });
      setAcres(({ [plot]: _, ...rest }) => rest);
      setMsg(null);
      setData(await api('/api/v1/yield'));
    } catch (e) { setMsg(e.message); }
  };
  const rows = data?.rows || [];
  const plots = [...new Set(rows.map((r) => r.plot))];
  const maxKpa = Math.max(0, ...rows.map((r) => r.kg_per_acre || 0));
  const money = (v) => (v < 0 ? '−' : '') + rs(Math.abs(v));
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Wheat size={18} /> {t('Harvest & yield')}</div>
      {data?.error && <p style={{ color: '#b91c1c' }}>{data.error}</p>}
      {!data && <p style={muted}>{t('Loading…')}</p>}
      {data && !data.error && rows.length === 0 && <p style={muted}>{getLang() === 'ta' ? 'இன்னும் அறுவடைப் பதிவு இல்லை. கீழுள்ள நாட்குறிப்பில் "அறுவடை", பயிரின் பெயர், 8 குவிண்டால் அல்லது 350 கிலோ போன்ற அளவைத் தேர்ந்தெடுக்கவும்.' : 'No harvest yet. In the diary below choose "Harvest", the crop name and a quantity such as 8 quintal or 350 kg.'}</p>}
      {rows.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Plot', 'Season', 'Crop', 'Harvest (kg)', 'Acres', 'kg per acre ', 'Spent', 'Earned', 'Profit', 'Profit per kg'].map((h) => <th key={h} style={th}>{t(h)}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => (
            <tr key={i}>
              <td style={td}>{r.plot}</td><td style={td}>{r.season}</td><td style={td}>{r.crop || '—'}</td>
              <td style={td}>{Math.round(r.harvest_kg).toLocaleString('en-IN')}{r.unclear_entries > 0 && <span style={muted} title="Entries like 'bags' cannot be converted to kg"> +{r.unclear_entries} unclear</span>}</td>
              <td style={td}>{r.acres ?? '—'}</td>
              <td style={{ ...td, minWidth: 110 }}>{r.kg_per_acre != null ? <><b>{Math.round(r.kg_per_acre).toLocaleString('en-IN')}</b>{bar(r.kg_per_acre, maxKpa, '#16a34a')}</> : '—'}</td>
              <td style={td}>{rs(r.spent)}</td><td style={td}>{rs(r.earned)}</td>
              <td style={{ ...td, fontWeight: 700, color: r.profit < 0 ? '#b91c1c' : '#15803d' }}>{money(r.profit)}</td>
              <td style={td}>{r.profit_per_kg != null ? `${r.profit_per_kg < 0 ? '−' : ''}₹${Math.abs(r.profit_per_kg).toFixed(1)}` : '—'}</td>
            </tr>
          ))}</tbody>
        </table>
      )}
      {plots.length > 0 && (
        <div style={{ marginTop: 12 }}>
          <b>{t('Plot size (acres)')}</b>
          {plots.map((p) => (
            <form key={p} onSubmit={(e) => { e.preventDefault(); saveArea(p); }} style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 6, flexWrap: 'wrap' }}>
              <span style={{ minWidth: 100 }}>{p}</span>
              <input type="number" min="0.01" step="any" aria-label={`Acres of ${p}`} placeholder="acres" value={acres[p] ?? data.areas?.[p] ?? ''} onChange={(e) => setAcres({ ...acres, [p]: e.target.value })} style={{ ...input, marginTop: 0, width: 110 }} />
              <button className="btn-secondary" type="submit">{t('Save')}</button>
            </form>
          ))}
          <p style={muted}>{t('Needed for kg per acre. Leave empty and save to remove the size.')}</p>
        </div>
      )}
      {msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
    </div>
  );
}

// Own sale prices, village averages, mandi price, and a "tell me when it is above Rs X" target for one crop
function CropPrices({ api }) {
  const [crop, setCrop] = useState('Tomato');
  const [q, setQ] = useState('Tomato');
  const [t, setT] = useState(null);
  const [target, setTarget] = useState('');
  const [alerts, setAlerts] = useState([]);
  const [msg, setMsg] = useState(null);
  const load = useCallback(async (c) => {
    setT(null);
    try {
      const [trend, al] = await Promise.all([api(`/api/v1/prices/trend?crop=${encodeURIComponent(c)}`), api('/api/v1/alerts').catch(() => ({ alerts: [] }))]);
      setT(trend); setTarget(trend.target_rs_per_kg ?? ''); setAlerts(al.alerts.filter((a) => a.code === 'price_target'));
    } catch (e) { setT({ error: e.message }); }
  }, [api]);
  useEffect(() => { load(crop); }, [load, crop]);
  const saveTarget = async (e) => {
    e.preventDefault();
    try {
      await api('/api/v1/prices/target', { method: 'PUT', body: JSON.stringify({ crop, rs_per_kg: String(target).trim() === '' ? null : Number(target) }) });
      setMsg(String(target).trim() === '' ? tr('Target removed.') : tr('Target saved.'));
      load(crop);
    } catch (err) { setMsg(err.message); }
  };
  const n = (v) => Number(v.toFixed(2));
  const maxV = Math.max(0, ...(t?.village || []).map((v) => v.rs_per_kg));
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><TrendingUp size={18} /> {tr('Crop prices & sell alert')}</div>
      <form onSubmit={(e) => { e.preventDefault(); if (q.trim()) setCrop(q.trim()); }} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={tr('Crop, e.g. Tomato')} maxLength={60} style={{ ...input, marginTop: 0 }} />
        <button className="btn-primary" type="submit">{tr('Show')}</button>
      </form>
      {alerts.map((a) => (
        <p key={a.device} style={{ background: '#dcfce7', color: '#166534', padding: 8, borderRadius: 8, fontWeight: 700 }}>
          {tr("{crop} price is Rs {v}/kg - above your target Rs {th}. Good time to sell.", { crop: a.crop, v: n(a.value), th: n(a.threshold) })}
        </p>
      ))}
      {!t && <p style={muted}>{tr('Loading…')}</p>}
      {t?.error && <p style={{ color: '#b91c1c' }}>{t.error}</p>}
      {t && !t.error && (
        <>
          <p style={{ fontSize: 18, margin: '0 0 6px' }}>
            {t.latest
              ? <><b>{t.crop}: Rs {n(t.latest.rs_per_kg)}/kg</b> <span style={muted}>· {t.latest.source === 'mandi' ? 'mandi (Agmarknet)' : 'village farmers\' sales'} · {t.latest.date}</span></>
              : <span style={muted}>No price known for {t.crop} yet. Record your sales in the diary (crop name, quantity, amount received).</span>}
          </p>
          {t.mandi?.code === 'not_configured' && <p style={muted}>Mandi prices are not set up on this server, so only sales entered by farmers are shown.</p>}
          {t.mine.length > 0 && (
            <>
              <b>{tr('My sale prices')}</b>
              <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 8 }}>
                <tbody>{t.mine.map((m, i) => <tr key={i}><td style={td}>{m.date}</td><td style={td}>Rs {n(m.rs_per_kg)}/kg</td></tr>)}</tbody>
              </table>
            </>
          )}
          {t.village.length > 0 && (
            <>
              <b>{tr('Village weekly average')}</b>
              <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 8 }}>
                <tbody>{t.village.map((v) => (
                  <tr key={v.week}><td style={td}>{tr('Week of {week}', { week: v.week })}</td><td style={{ ...td, width: '50%' }}>{bar(v.rs_per_kg, maxV, '#0ea5e9')}</td><td style={td}>Rs {n(v.rs_per_kg)}/kg <span style={muted}>({tr('{n} farmers', { n: v.farmers })})</span></td></tr>
                ))}</tbody>
              </table>
            </>
          )}
          <form onSubmit={saveTarget} style={{ display: 'flex', gap: 8, alignItems: 'end', flexWrap: 'wrap' }}>
            <label>{tr('Tell me when {crop} is above (Rs per kg)', { crop: t.crop })}
              <input type="number" min="0" step="any" value={target} onChange={(e) => setTarget(e.target.value)} style={{ ...input, width: 140 }} /></label>
            <button className="btn-secondary" type="submit">{tr('Save target')}</button>
          </form>
          <p style={muted}>{msg || tr('Leave empty and save to remove the target.')}{t.sell_now ? tr(' It is above your target now.') : ''}</p>
        </>
      )}
    </div>
  );
}

// 7-day weather outlook: days when the weather favours a crop disease (from /api/v1/disease-risk/forecast)
function DiseaseRisk({ api, location }) {
  const [place, setPlace] = useState(location || '');
  const [data, setData] = useState(null);
  const load = useCallback(async (p) => {
    setData({ loading: true });
    try {
      setData(await api(`/api/v1/disease-risk/forecast${p.trim() ? `?location=${encodeURIComponent(p.trim())}` : ''}`));
    } catch (e) {
      setData({ ok: false, error: e.message });
    }
  }, [api]);
  useEffect(() => { setPlace(location || ''); load(location || ''); }, [load, location]);
  const lang = getLang();
  const day = (d) => new Date(`${d}T00:00`).toLocaleDateString(lang === 'ta' ? 'ta-IN' : 'en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
  const problem = data?.ok === false && (data.code === 'no_location' ? t('Type your village or town to see the forecast.')
    : data.code === 'weather_unavailable' ? t('The weather forecast is not available right now. Try again later.') : data.error);
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Bug size={18} /> {t('Disease risk forecast')}{data?.ok ? ` · ${data.location}` : ''}</div>
      <form onSubmit={(e) => { e.preventDefault(); load(place); }} style={{ display: 'flex', gap: 8, marginBottom: 12 }}>
        <input value={place} onChange={(e) => setPlace(e.target.value)} placeholder={t('Village or town')} aria-label={t('Village or town')} style={{ ...input, marginTop: 0 }} />
        <button className="btn-primary" type="submit">{t('Show')}</button>
      </form>
      {data?.loading && <p style={muted}>{t('Loading…')}</p>}
      {problem && <p style={{ color: '#b45309' }}>{problem}</p>}
      {data?.ok && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, minmax(120px, 1fr))', gap: 8 }}>
          {data.days.map((d) => (
            <div key={d.date} style={{ border: '1px solid #e2e8f0', borderRadius: 10, padding: 8 }}>
              <b>{day(d.date)}</b>
              <div style={muted}>{d.avg_temp_c}°C · {d.avg_humidity}%</div>
              <div style={muted}>{t('rain')} {d.precip_mm} mm</div>
              <div style={{ marginTop: 6, display: 'flex', flexDirection: 'column', gap: 4 }}>
                {d.favourable.length === 0
                  ? <span style={{ background: '#dcfce7', color: '#166534', borderRadius: 999, padding: '2px 8px', fontSize: 12, fontWeight: 600 }}>{t('Low risk')}</span>
                  : d.favourable.map((n) => <span key={n} style={{ background: '#fee2e2', color: '#991b1b', borderRadius: 999, padding: '2px 8px', fontSize: 12, fontWeight: 600 }}>{n}</span>)}
              </div>
            </div>
          ))}
        </div>
      )}
      <p style={muted}>{t('Weather that favours a disease is not a diagnosis: check your crop more often on these days.')}</p>
    </div>
  );
}

// Many leaf photos for one survey: sent to /api/v1/analyze strictly one at a time (the GPU scans one photo at once)
function BulkCheck({ api, download }) {
  const [files, setFiles] = useState([]);
  const [name, setName] = useState(() => t('Survey {date}', { date: today() }));
  const [rows, setRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(null);
  const [survey, setSurvey] = useState(null); // name the finished run was saved under
  const [failed, setFailed] = useState(0);
  const urls = useRef([]);
  useEffect(() => () => urls.current.forEach((u) => URL.revokeObjectURL(u)), []);
  const run = async (e) => {
    e.preventDefault();
    const plot = name.trim() || t('Survey {date}', { date: today() });
    urls.current.forEach((u) => URL.revokeObjectURL(u));
    urls.current = [];
    setRows([]); setSurvey(null); setBusy(true);
    let bad = 0;
    setFailed(0);
    for (const [i, file] of files.entries()) {
      setProgress({ i: i + 1, n: files.length });
      const url = URL.createObjectURL(file);
      urls.current.push(url);
      try {
        const body = new FormData();
        body.append('file', file);
        body.append('plot', plot);
        body.append('include_advice', 'false');
        body.append('language', getLang());
        const r = (await api('/api/v1/analyze', { method: 'POST', body })).scan?.result || {};
        const found = r.disease?.label ? r.disease.display_name : null;
        setRows((prev) => [...prev, {
          url, file: file.name, plant: r.crop?.reported || null,
          condition: found || (RESULTS[r.summary?.state] ? t(RESULTS[r.summary.state]) : r.summary?.state || '—'),
          confidence: typeof r.disease?.calibrated_confidence === 'number' ? `${Math.round(r.disease.calibrated_confidence)}%` : '—',
          pest: r.pest?.state === 'pest_detected' ? r.pest.display_name : '—',
        }]);
      } catch (err) {
        bad += 1;
        setRows((prev) => [...prev, { url, file: file.name, error: err.status === 422 ? t('Too blurry or not a leaf: take it again.') : err.message }]);
        if (err.status === 401) break; // signed out: the rest would fail too
      }
    }
    setBusy(false); setProgress(null); setSurvey(plot); setFailed(bad);
  };
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Leaf size={18} /> {t('Bulk photo check')}</div>
      <p style={muted}>{t('Choose many leaf photos at once. They are checked one by one and saved under the survey name.')}</p>
      <form onSubmit={run} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 8, alignItems: 'end' }}>
        <label>{t('Survey name')}<input maxLength={60} value={name} onChange={(e) => setName(e.target.value)} style={input} disabled={busy} /></label>
        <label>{t('Photos')}<input type="file" accept="image/*" multiple disabled={busy} onChange={(e) => setFiles([...e.target.files])} style={input} /></label>
        <button className="btn-primary" type="submit" disabled={busy || files.length === 0}>{t('Check all photos')}</button>
      </form>
      {files.length > 0 && !busy && !survey && <p style={muted}>{t('{n} photos chosen', { n: files.length })}</p>}
      {progress && <p role="status" style={{ color: '#b45309', fontWeight: 600 }}>{t('Checking photo {i} of {n}…', progress)}</p>}
      {survey && <p role="status" style={{ fontWeight: 600 }}>{t('Done: {ok} checked, {bad} failed.', { ok: rows.length - failed, bad: failed })}</p>}
      {rows.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse', marginTop: 8 }}>
          <thead><tr>{['Photo', 'Plant', 'Condition', 'Confidence', 'Pest'].map((h) => <th key={h} style={th}>{t(h)}</th>)}</tr></thead>
          <tbody>{rows.map((x, i) => (
            <tr key={i}>
              <td style={td}>{x.error ? '⚠️' : <img src={x.url} alt={x.file} style={{ width: 56, height: 56, objectFit: 'cover', borderRadius: 6 }} />}</td>
              {x.error
                ? <td style={{ ...td, color: '#b91c1c' }} colSpan={4}>{x.file}: {x.error}</td>
                : <><td style={td}>{x.plant || t('not sure')}</td><td style={td}><b>{x.condition}</b></td><td style={td}>{x.confidence}</td><td style={td}>{x.pest}</td></>}
            </tr>
          ))}</tbody>
        </table>
      )}
      {survey && rows.length > failed && (
        <button type="button" className="btn-secondary" style={{ marginTop: 10 }}
          onClick={() => download(`/api/v1/plots/report.pdf?plot=${encodeURIComponent(survey)}&since=${today()}`, `agrobotai_${survey.replace(/[^A-Za-z0-9]/g, '_')}_survey.pdf`)}>
          <Download size={14} /> {t('Download PDF report')}
        </button>
      )}
    </div>
  );
}

// Today's farm news as text, then read aloud by the server's speech endpoint (same one the phone app uses)
function DailyBriefing({ api, raw }) {
  const [text, setText] = useState(null);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const language = getLang();
  const listen = async () => {
    setBusy(true); setMsg(null);
    try {
      const b = await api(`/api/v1/briefing?language=${language}`);
      setText(b.text);
      const res = await raw('/api/v1/voice/speak', { method: 'POST', body: JSON.stringify({ text: b.text, language }) });
      if (!res.ok) throw new Error(`Could not make the voice (${res.status}). The text is shown above.`);
      const url = URL.createObjectURL(await res.blob());
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      await audio.play();
    } catch (e) { setMsg(e.message); } finally { setBusy(false); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><Volume2 size={18} /> {t('Daily farm news')}</div>
      <button className="btn-primary" disabled={busy} onClick={listen}>{busy ? t('Please wait…') : `🔊 ${t("Listen to today's farm news")}`}</button>
      {text && <p style={{ whiteSpace: 'pre-wrap' }}>{text}</p>}
      {msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
    </div>
  );
}

// Photo of a board post: needs the Bearer header, so fetch as a blob
function PostPhoto({ raw, id }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    let made = null; let live = true;
    raw(`/api/v1/community/${id}/photo`).then((r) => (r.ok ? r.blob() : null)).then((b) => { if (b && live) { made = URL.createObjectURL(b); setUrl(made); } }, () => {});
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
  }, [raw, id]);
  return url ? <img src={url} alt="Photo from the post" style={{ maxWidth: '100%', maxHeight: 240, borderRadius: 8, marginTop: 6 }} /> : null;
}

// Neighbour chat: posts of farmers in the same village (set in the profile), replies indented under their post
function VillageBoard({ api, raw, userId }) {
  const [board, setBoard] = useState(null);
  const [text, setText] = useState('');
  const [file, setFile] = useState(null);
  const [replyTo, setReplyTo] = useState(null);
  const [msg, setMsg] = useState(null);
  const load = useCallback(() => api('/api/v1/community').then(setBoard, (e) => setBoard({ error: e.message })), [api]);
  useEffect(() => { load(); }, [load]);
  const send = async (e) => {
    e.preventDefault();
    try {
      const body = new FormData();
      body.append('text', text.trim());
      if (replyTo) body.append('reply_to', String(replyTo));
      if (file) body.append('file', file);
      await api('/api/v1/community', { method: 'POST', body });
      setText(''); setFile(null); setReplyTo(null); setMsg(null);
      e.target.reset();
      load();
    } catch (err) { setMsg(err.message); }
  };
  const remove = async (id) => {
    if (!window.confirm(t('Delete this post (and its replies)?'))) return;
    try { await api(`/api/v1/community/${id}`, { method: 'DELETE' }); } catch (err) { setMsg(err.message); }
    load();
  };
  const posts = board?.posts || [];
  const tops = posts.filter((p) => !p.reply_to);
  const item = (p, reply) => (
    <div key={p.id} style={{ marginLeft: reply ? 28 : 0, padding: '8px 10px', borderLeft: reply ? '3px solid #e2e8f0' : undefined, borderBottom: reply ? undefined : '1px solid #e2e8f0' }}>
      <b>{p.author}</b> <span style={muted}>· {(p.created_at || '').slice(0, 16).replace('T', ' ')}</span>
      <div style={{ whiteSpace: 'pre-wrap' }}>{p.text}</div>
      {p.has_photo && <PostPhoto raw={raw} id={p.id} />}
      <div style={{ marginTop: 4, display: 'flex', gap: 6 }}>
        {!reply && <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} onClick={() => setReplyTo(p.id)}>{t('Reply')}</button>}
        {userId != null && p.user_id === userId && <button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} aria-label={t('Delete post')} onClick={() => remove(p.id)}><Trash2 size={12} /></button>}
      </div>
    </div>
  );
  return (
    <div className="card-section">
      <div className="section-title"><MessagesSquare size={18} /> {t('Village board')}{board?.village ? ` · ${board.village}` : ''}</div>
      {board?.error && <p style={{ color: '#b45309' }}>{board.error}</p>}
      {!board && <p style={muted}>{t('Loading…')}</p>}
      {board && !board.error && (
        <>
          <form onSubmit={send} style={{ marginBottom: 12 }}>
            {replyTo && <p style={muted}>{t('Replying to a post. ')}<button type="button" className="btn-secondary" style={{ padding: '2px 8px', fontSize: 12 }} onClick={() => setReplyTo(null)}>{t('Cancel')}</button></p>}
            <textarea required maxLength={500} rows={2} value={text} onChange={(e) => setText(e.target.value)} placeholder={t('Write to farmers in your village')} aria-label={t('Write to farmers in your village')} style={input} />
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 6, flexWrap: 'wrap' }}>
              <input type="file" accept="image/jpeg,image/png" aria-label="Photo (optional)" onChange={(e) => setFile(e.target.files?.[0] || null)} />
              <button className="btn-primary" type="submit" disabled={!text.trim()}>{replyTo ? t('Send reply') : t('Post')}</button>
            </div>
          </form>
          {msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
          {tops.length === 0 && <p style={muted}>{t('No posts yet in your village.')}</p>}
          {tops.map((p) => (
            <div key={p.id}>
              {item(p, false)}
              {posts.filter((r) => r.reply_to === p.id).reverse().map((r) => item(r, true))}
            </div>
          ))}
        </>
      )}
      {board?.error && msg && <p style={{ color: '#b91c1c' }}>{msg}</p>}
    </div>
  );
}

export default function FarmerPanel({ apiBase }) {
  useLang(); // re-render the whole page when the language is switched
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

  // Same login header, but returns the raw Response (images and audio are not JSON)
  const raw = useCallback((path, options = {}) => fetch(`${apiBase}${path}`, {
    ...options, headers: { ...(options.body ? { 'Content-Type': 'application/json' } : {}), Authorization: `Bearer ${token}` },
  }), [apiBase, token]);

  const [diaryTick, setDiaryTick] = useState(0);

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
        <h1 className="agri-app-title" style={{ margin: 0 }}><Sprout size={26} /> {t('My farm')}{user ? ` · ${user.full_name || user.username}` : ''}</h1>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <LangSwitch />
          <a href="#" className="btn-secondary" style={{ textDecoration: 'none' }}>{t('← Back to diagnosis')}</a>
          {token && <button className="btn-secondary" onClick={signOut}><LogOut size={14} /> {t('Sign out')}</button>}
        </div>
      </div>
      {!token ? (
        <form className="card-section" onSubmit={signIn} style={{ maxWidth: 420, margin: '2rem auto' }}>
          <div className="section-title">{t('Sign in with your AGROBOTAI app account')}</div>
          <label style={{ display: 'block', marginBottom: 8 }}>{t('Username')}
            <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required style={input} />
          </label>
          <label style={{ display: 'block', marginBottom: 12 }}>{t('Password')}
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required style={input} />
          </label>
          {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
          <button className="btn-primary" type="submit" style={{ width: '100%' }}>{t('Sign in')}</button>
          <p style={muted}>{t('No account? Create one in the phone app (Register), then sign in here.')}</p>
        </form>
      ) : (
        <>
          <FieldPanel api={api} raw={raw} />
          <PlotFromQr api={api} download={download} />
          <NearbyAlerts api={api} />
          <SprayAndWeather api={api} location={user?.location || ''} />
          <DiseaseRisk api={api} location={user?.location || ''} />
          <DailyBriefing api={api} raw={raw} />
          <MarketPrices api={api} />
          <CropPrices api={api} />
          <FertilizerCalculator api={api} />
          <CropCalendar api={api} />
          <FarmGuides api={api} />
          <PesticideCheck api={api} />
          <ProduceCheck api={api} />
          <BulkCheck api={api} download={download} />
          <MyScans api={api} download={download} />
          <ProfitBook api={api} download={download} onChanged={() => setDiaryTick((t) => t + 1)} />
          <HarvestYield api={api} refresh={diaryTick} />
          <VillageBoard api={api} raw={raw} userId={user?.id} />
        </>
      )}
    </div>
  );
}
