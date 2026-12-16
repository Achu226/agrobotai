import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Camera, Droplets, Radio } from 'lucide-react';
import { t } from './i18n';

// Live field: real readings of the Raspberry Pi sensor agent (iot/raspberry_pi), the last photo of the field camera and
// the "Water now" / "Take photo now" buttons. Nothing is simulated: no reading, no tile.
const READINGS = {
  soil_moisture_pct: ['Soil moisture', '%'], soil_temp_c: ['Soil temperature', ' °C'], air_temp_c: ['Air temperature', ' °C'],
  humidity_pct: ['Air humidity', '%'], light_lux: ['Light', ' lux'], leaf_wetness_pct: ['Leaf wetness', '%'],
  leaf_temp_c: ['Leaf temperature', ' °C'],
  battery_v: ['Battery', ' V'], battery_w: ['Solar power (+ charging, − in use)', ' W'],
  soil_ph: ['Soil pH', ''], soil_ec: ['Soil EC', ' µS/cm'], n: ['Nitrogen (N)', ' mg/kg'], p: ['Phosphorus (P)', ' mg/kg'], k: ['Potassium (K)', ' mg/kg'],
};
const ALERTS = {
  soil_dry: 'Soil is dry ({value}% moisture at {device}). Water the field.',
  waterlogged: 'Soil is waterlogged ({value}% moisture at {device}). Stop irrigation and drain the excess water.',
  heat: 'Very hot air ({value} °C at {device}). Irrigate in the evening and watch for wilting.',
  blight_weather: 'Cool and very humid ({value}% humidity at {device}): high risk of blight. Inspect the leaves today.',
  leaf_wet: 'Leaves have been wet for {value} hours at {device}: high risk of fungal disease. Inspect the leaves today.',
  plant_thirsty: 'Leaves are {value} °C hotter than the air at {device}: the plants are short of water. Check the soil and water them.',
  frost: 'Frost risk: {value} °C at {device}. Cover young plants tonight and water the field lightly in the evening.',
  soil_hot: 'Soil is very hot ({value} °C at {device}). Cover the soil with dry leaves or straw and water in the evening.',
  tank_empty: 'The water tank at {device} is empty. The pump stays off until you fill it.',
  sensor_offline: 'Sensor {device} has sent no data for {value} min.',
};
const GAP_MS = 15 * 60e3; // a longer silence is drawn as a break, never bridged by a line
const muted = { color: '#64748b', fontSize: 13 };
const show = (v) => (Number.isInteger(v) ? v.toLocaleString('en-IN') : v.toFixed(1));
const clock = (ms) => new Date(ms).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
const ago = (s) => (s < 90 ? t('{n} s ago', { n: s }) : s < 5400 ? t('{n} min ago', { n: Math.round(s / 60) }) : t('{n} h ago', { n: (s / 3600).toFixed(1) }));

function Trend({ points, unit, label }) {
  const [hover, setHover] = useState(null);
  const W = 240; const H = 52; const PAD = 5;
  const xs = points.map((p) => p[0]); const ys = points.map((p) => p[1]);
  const [x0, x1, lo, hi] = [xs[0], xs[xs.length - 1], Math.min(...ys), Math.max(...ys)];
  const x = (ms) => PAD + ((ms - x0) / (x1 - x0 || 1)) * (W - 2 * PAD);
  const y = (v) => (hi === lo ? H / 2 : H - PAD - ((v - lo) / (hi - lo)) * (H - 2 * PAD));
  const d = points.map(([ms, v], i) => `${i === 0 || ms - points[i - 1][0] > GAP_MS ? 'M' : 'L'}${x(ms).toFixed(1)},${y(v).toFixed(1)}`).join('');
  const move = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const at = ((e.clientX - box.left) / box.width) * W;
    setHover(points.reduce((best, p) => (Math.abs(x(p[0]) - at) < Math.abs(x(best[0]) - at) ? p : best)));
  };
  const dot = hover || points[points.length - 1];
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', display: 'block', marginTop: 6, touchAction: 'pan-y' }} role="img"
        aria-label={`${label}, 24 h: ${show(lo)}–${show(hi)}${unit}`} onPointerMove={move} onPointerLeave={() => setHover(null)}>
        <rect width={W} height={H} fill="transparent" />
        {hover && <line x1={x(hover[0])} x2={x(hover[0])} y1={0} y2={H} stroke="#94a3b8" strokeWidth="1" />}
        <path d={d} fill="none" stroke="#047857" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
        <circle cx={x(dot[0])} cy={y(dot[1])} r="4" fill="#047857" stroke="#fff" strokeWidth="2" />
      </svg>
      <div style={{ ...muted, fontSize: 12 }}>
        {hover ? <><b style={{ color: '#0f172a' }}>{show(hover[1])}{unit}</b> · {clock(hover[0])}</> : `24 h: ${show(lo)} – ${show(hi)}${unit}`}
      </div>
    </>
  );
}

// What the kit decided after the photo (src/field_check.py)
const checkNotes = (c) => (c ? [
  c.rechecked && t('The first photo gave no sure answer, so the kit took a second photo with its own light.'),
  c.reason === 'photos_disagree' && t('The two photos gave different answers.'),
  c.ask_expert && t('Still not sure. Show this photo to an agriculture officer.'),
  c.reason === 'wet_leaves' && t('The leaves were wet and this disease spreads in water, so automatic watering paused for up to {n} h.', { n: c.hold_hours }),
  c.reason === 'plant_thirsty' && t('The leaf was hotter than the air (a thirsty plant), so watering was not paused.'),
].filter(Boolean) : []);

function FieldPhoto({ raw, scan }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    let made = null; let live = true;
    raw(`/api/v1/scans/${scan.id}/image`).then((r) => (r.ok ? r.blob() : null))
      .then((b) => { if (b && live) { made = URL.createObjectURL(b); setUrl(made); } }, () => {});
    return () => { live = false; if (made) URL.revokeObjectURL(made); };
  }, [raw, scan.id]);
  const found = scan.check?.ask_expert ? [] : [scan.disease_state === 'disease_detected' && scan.disease_label, scan.pest_state === 'pest_detected' && scan.pest_label].filter(Boolean);
  return (
    <div style={{ flex: '1 1 260px', maxWidth: 420 }}>
      {url && <img src={url} alt={t('Last photo from the field camera')} style={{ width: '100%', maxHeight: 260, objectFit: 'cover', borderRadius: 14 }} />}
      <div style={{ fontWeight: 700, color: found.length ? '#b45309' : '#0f172a', marginTop: 6 }}>
        {found.length ? `⚠️ ${found.join(' + ').replaceAll('_', ' ')}` : scan.summary_state === 'healthy' && !scan.check?.ask_expert ? `✅ ${t('Healthy')}` : t('Not sure')}
      </div>
      {checkNotes(scan.check).map((note) => <div key={note} style={{ fontSize: 14, marginTop: 4 }}>{note}</div>)}
      <div style={muted}>{t('Last photo from the field camera')} · {new Date(scan.received_at).toLocaleString()}</div>
    </div>
  );
}

function Device({ api, device, canControl }) {
  const [history, setHistory] = useState([]);
  const [msg, setMsg] = useState(null);
  const [busy, setBusy] = useState(false);
  const id = device.device_id; const r = device.readings || {};
  useEffect(() => {
    api(`/api/v1/sensors/history?device_id=${encodeURIComponent(id)}&hours=24`).then((b) => setHistory(b.readings), () => {});
  }, [api, id, device.received_at]);
  const series = useMemo(() => {
    const out = {};
    for (const row of history) {
      for (const [k, v] of Object.entries(row.readings || {})) if (typeof v === 'number') (out[k] ||= []).push([Date.parse(row.received_at), v]);
    }
    return out;
  }, [history]);
  const press = async (action) => {
    if (action === 'water' && !window.confirm(t('Start the pump in the field now?'))) return;
    setBusy(true);
    try {
      await api('/api/v1/sensors/command', { method: 'POST', body: JSON.stringify({ device_id: id, action }) });
      setMsg({ text: action === 'water' ? t('Sent. The pump starts in a few seconds, unless the tank is empty or the daily limit is reached.') : t('Sent. The new photo appears here in about half a minute.') });
    } catch (e) { setMsg({ text: e.message, bad: true }); } finally { setBusy(false); }
  };
  const tile = { padding: 14, borderRadius: 14, background: device.connected ? '#f0fdf4' : '#f1f5f9', border: '1px solid #e2e8f0' };
  return (
    <div style={{ marginBottom: 16 }}>
      <p style={{ margin: '0 0 10px' }}>
        <b>{id}</b> · <span style={{ color: device.connected ? '#047857' : '#b91c1c', fontWeight: 700 }}>{device.connected ? `● ${t('Connected')}` : `○ ${t('Disconnected')}`}</span>
        <span style={muted}> · {ago(device.seconds_since_last_reading)}</span>
      </p>
      {!device.connected && <p style={{ color: '#b91c1c', margin: '0 0 10px' }}>{t('These are the last values received, not live ones.')}</p>}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: 12 }}>
        {Object.entries(READINGS).filter(([k]) => typeof r[k] === 'number').map(([k, [label, unit]]) => (
          <div key={k} style={tile}>
            <div style={muted}>{t(label)}</div>
            <div style={{ fontSize: 26, fontWeight: 800, lineHeight: 1.2 }}>{show(r[k])}<span style={{ fontSize: 15, fontWeight: 600 }}>{unit}</span></div>
            {series[k]?.length > 1 && <Trend points={series[k]} unit={unit} label={t(label)} />}
          </div>
        ))}
        {typeof r.tank_ok === 'number' && (
          <div style={{ ...tile, ...(r.tank_ok ? {} : { background: '#fef2f2' }) }}>
            <div style={muted}>{t('Water tank')}</div>
            <div style={{ fontSize: 22, fontWeight: 800 }}>{r.tank_ok ? `✅ ${t('Has water')}` : `⚠️ ${t('Empty')}`}</div>
          </div>
        )}
        {r.watering_hold === 1 && (
          <div style={{ ...tile, background: '#fffbeb' }}>
            <div style={muted}>{t('Watering')}</div>
            <div style={{ fontSize: 22, fontWeight: 800 }}>⏸️ {t('Paused')}</div>
          </div>
        )}
        {typeof r.pump_runs_24h === 'number' && (
          <div style={tile}>
            <div style={muted}>{t('Pump runs in 24 h')}</div>
            <div style={{ fontSize: 26, fontWeight: 800 }}>{r.pump_runs_24h}</div>
          </div>
        )}
      </div>
      {canControl && device.connected && (typeof r.pump_runs_24h === 'number' || r.camera_on === 1) && (
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginTop: 14 }}>
          {typeof r.pump_runs_24h === 'number' && <button type="button" className="btn-primary" style={{ width: 'auto' }} disabled={busy} onClick={() => press('water')}><Droplets size={18} /> {t('Water now')}</button>}
          {r.camera_on === 1 && <button type="button" className="btn-primary" style={{ width: 'auto' }} disabled={busy} onClick={() => press('photo')}><Camera size={18} /> {t('Take photo now')}</button>}
        </div>
      )}
      {msg && <p role="status" style={{ color: msg.bad ? '#b91c1c' : '#047857', margin: '10px 0 0' }}>{msg.text}</p>}
    </div>
  );
}

export default function FieldPanel({ api, raw }) {
  const [data, setData] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState(null);
  const load = useCallback(() => {
    api('/api/v1/sensors/status').then((b) => { setData(b); setError(null); }, (e) => setError(e.message));
    api('/api/v1/alerts').then((b) => setAlerts(b.alerts.filter((a) => ALERTS[a.code] && !a.when)), () => {});
  }, [api]);
  useEffect(() => { load(); const timer = setInterval(load, 10000); return () => clearInterval(timer); }, [load]);
  return (
    <div className="card-section">
      <div className="section-title"><Radio size={18} /> {t('Live field')}</div>
      {!data && !error && <p style={muted}>{t('Loading…')}</p>}
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {alerts.map((a) => (
        <p key={`${a.code}-${a.device}`} style={{ background: '#fffbeb', border: '1px solid #fde68a', color: '#92400e', borderRadius: 12, padding: '10px 14px', margin: '0 0 10px', fontWeight: 600 }}>
          ⚠️ {t(ALERTS[a.code], { value: a.value, device: a.device })}
        </p>
      ))}
      {data?.devices.length === 0 && <p style={muted}>{t('No field device yet. When the Raspberry Pi sends its first real reading, it appears here.')}</p>}
      {data?.devices.map((d) => <Device key={d.device_id} api={api} device={d} canControl={data.can_control} />)}
      {data?.field_photo?.has_image && <FieldPhoto raw={raw} scan={data.field_photo} />}
    </div>
  );
}
