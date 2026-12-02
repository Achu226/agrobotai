import React, { useCallback, useEffect, useState } from 'react';
import { BarChart3, Bug, Cpu, LogOut, MessageCircleQuestionMark, MessagesSquare, RefreshCw, ShieldCheck, Users, Wifi, WifiOff } from 'lucide-react';

// Administrator view of the laptop website (open http://localhost:8000/#admin).
// Signs in with an admin account (created with manage_users.py) and shows who is logged in.
const TOKEN_KEY = 'agrobot_admin_token';

const fmt = (iso) => {
  if (!iso) return '—';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString();
};

const ago = (iso) => {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 90) return `${Math.round(s)} s ago`;
  if (s < 5400) return `${Math.round(s / 60)} min ago`;
  if (s < 172800) return `${(s / 3600).toFixed(1)} h ago`;
  return `${Math.round(s / 86400)} days ago`;
};

// Confirmed diseases/pests of the last 30 days from real scans, laptop and Pi combined (uncertain scans are not counted).
// Villages as dots placed by latitude/longitude (no map tiles, so it also works offline); size = confirmed scans
function OutbreakMap({ placeRows, coords }) {
  const byPlace = {};
  for (const p of placeRows) {
    const c = coords[p.location];
    if (!c) continue;
    const row = (byPlace[p.location] ||= { name: p.location, lat: c[0], lon: c[1], count: 0, labels: [] });
    row.count += p.count;
    row.labels.push(`${p.label} (${p.count})`);
  }
  const pts = Object.values(byPlace);
  if (pts.length === 0) return null;
  const pad = 0.3;
  const lats = pts.map((p) => p.lat), lons = pts.map((p) => p.lon);
  const [la0, la1, lo0, lo1] = [Math.min(...lats) - pad, Math.max(...lats) + pad, Math.min(...lons) - pad, Math.max(...lons) + pad];
  const W = 640, H = 360;
  const x = (lon) => 30 + ((lon - lo0) / (lo1 - lo0)) * (W - 60);
  const y = (lat) => H - 30 - ((lat - la0) / (la1 - la0)) * (H - 60);
  const max = Math.max(...pts.map((p) => p.count));
  const missing = placeRows.filter((p) => !coords[p.location]).map((p) => p.location);
  return (
    <div style={{ margin: '0 0 14px' }}>
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', maxWidth: W, background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 12 }}
        role="img" aria-label="Map of villages with confirmed diseases and pests">
        {pts.map((p) => (
          <g key={p.name}>
            <circle cx={x(p.lon)} cy={y(p.lat)} r={8 + 22 * Math.sqrt(p.count / max)} fill={p.count >= 5 ? '#dc2626' : '#f59e0b'} fillOpacity="0.55" stroke="#7c2d12">
              <title>{`${p.name}: ${p.labels.join(', ')}`}</title>
            </circle>
            <text x={x(p.lon)} y={y(p.lat) + 4} textAnchor="middle" fontSize="12" fontWeight="700">{p.count}</text>
            <text x={x(p.lon)} y={y(p.lat) - 14 - 22 * Math.sqrt(p.count / max)} textAnchor="middle" fontSize="12">{p.name}</text>
          </g>
        ))}
        <text x={W - 8} y={14} textAnchor="end" fontSize="11" fill="#64748b">N ↑ · positions from village names</text>
      </svg>
      {missing.length > 0 && <p style={{ fontSize: 12, color: '#64748b', margin: '4px 0 0' }}>Not on the map (name not found or no internet): {[...new Set(missing)].join(', ')}</p>}
    </div>
  );
}

function OutbreakSection({ sources, th, td, onExport }) {
  const conditions = {};
  const places = {};
  const used = [];
  const coords = {};
  for (const [name, o] of sources) {
    if (!o) continue;
    used.push(name);
    Object.assign(coords, o.coords || {});
    for (const c of o.by_condition || []) {
      const row = (conditions[c.label] ||= { label: c.label, kind: c.kind, count: 0, last: c.last_seen, places: new Set(), servers: new Set() });
      row.count += c.count;
      row.last = c.last_seen > row.last ? c.last_seen : row.last;
      c.places.forEach((p) => row.places.add(p));
      row.servers.add(name);
    }
    for (const p of o.by_location || []) {
      const key = `${p.location}|${p.label}`;
      (places[key] ||= { ...p, count: 0 }).count += p.count;
    }
  }
  const rows = Object.values(conditions).sort((a, b) => b.count - a.count);
  const placeRows = Object.values(places).sort((a, b) => a.location.localeCompare(b.location) || b.count - a.count);
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Bug size={18} /> Disease & pest outbreaks <span style={{ color: '#64748b', fontSize: 13, fontWeight: 400 }}>· last 30 days · confirmed scans only · {used.join(' + ') || 'no data'}</span>
        {rows.length > 0 && <button type="button" className="btn-secondary" style={{ marginLeft: 12 }} onClick={onExport}>Excel file (this server)</button>}
      </div>
      {rows.length === 0 ? <p style={{ margin: 0, color: '#64748b' }}>No confirmed disease or pest in the last 30 days.</p> : (
        <>
          <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 14 }}>
            <thead><tr>{['Condition', 'Type', 'Confirmed scans', 'Villages / places', 'Last seen', 'Server'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.label}>
                  <td style={td}><b>{r.label}</b></td>
                  <td style={td}>{r.kind}</td>
                  <td style={td}><span style={{ display: 'inline-block', minWidth: 28, padding: '2px 8px', borderRadius: 999, background: r.count >= 5 ? '#fee2e2' : '#fef3c7', fontWeight: 700 }}>{r.count}</span></td>
                  <td style={td}>{[...r.places].join(', ')}</td>
                  <td style={td}>{ago(r.last)}</td>
                  <td style={td}>{[...r.servers].join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <OutbreakMap placeRows={placeRows} coords={coords} />
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead><tr>{['Village / place', 'Condition', 'Confirmed scans'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
            <tbody>{placeRows.map((p) => <tr key={`${p.location}|${p.label}`}><td style={td}>{p.location}</td><td style={td}>{p.label}</td><td style={td}>{p.count}</td></tr>)}</tbody>
          </table>
        </>
      )}
    </div>
  );
}

// Raspberry Pi server: live health and its own logins, fetched through the laptop (/api/v1/admin/pi).
function PiSection({ pi, th, td }) {
  if (!pi.ok) {
    return (
      <div className="card-section">
        <div className="section-title"><Cpu size={18} /> Raspberry Pi <span style={{ color: '#b91c1c', fontSize: 14 }}>· offline</span></div>
        <p style={{ color: '#b91c1c', margin: 0 }}>{pi.error}</p>
      </div>
    );
  }
  const d = pi.device || {};
  const power = d.power;
  const up = d.uptime_s;
  const tiles = [
    ['CPU temperature', d.cpu_temp_c != null ? `${d.cpu_temp_c} °C` : '—', d.cpu_temp_c >= 80],
    ['Power', power ? (power.under_voltage_now ? 'Low voltage!' : power.under_voltage_since_boot ? 'Dipped since start' : 'OK') : '—',
      power?.under_voltage_now || power?.under_voltage_since_boot],
    ['Memory used', d.memory_used_pct != null ? `${Math.round(d.memory_used_pct)}%` : '—', d.memory_used_pct >= 90],
    ['Storage free', `${d.disk_free_gb} of ${d.disk_total_gb} GB`, d.disk_free_gb < 1],
    ['Running for', up != null ? `${Math.floor(up / 3600)} h ${Math.floor((up % 3600) / 60)} min` : '—', false],
    ['Scans on Pi', pi.stats?.successful_scans ?? '—', false],
  ];
  const sessions = pi.sessions || [];
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><Cpu size={18} /> Raspberry Pi <span style={{ color: '#047857', fontSize: 14 }}>· online</span>
        <span style={{ color: '#64748b', fontSize: 13, fontWeight: 400 }}> {d.device} · {pi.url}</span></div>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', marginBottom: 12 }}>
        {tiles.map(([label, value, warn]) => (
          <div key={label} style={{ flex: '1 1 140px', padding: 10, borderRadius: 10, background: warn ? '#fef2f2' : '#f0fdf4', textAlign: 'center' }}>
            <div style={{ fontSize: 20, fontWeight: 700, color: warn ? '#b91c1c' : '#0f172a' }}>{value}</div>
            <div style={{ color: '#64748b', fontSize: 13 }}>{label}</div>
          </div>
        ))}
      </div>
      {d.auto_off_idle_hours && <p style={{ color: '#64748b', fontSize: 13, marginTop: 0 }}>Turns off by itself after {d.auto_off_idle_hours} h without use.</p>}
      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead><tr>{['Status', 'User on Pi', 'Role', 'Device', 'IP address', 'Last seen'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
        <tbody>
          {sessions.length === 0 && <tr><td style={td} colSpan={6}>Nobody is signed in on the Pi.</td></tr>}
          {sessions.map((s, i) => (
            <tr key={i}>
              <td style={td}>{s.online ? <span style={{ color: '#047857', fontWeight: 600 }}><Wifi size={14} /> Online</span> : <span style={{ color: '#94a3b8' }}><WifiOff size={14} /> Idle</span>}</td>
              <td style={td}><b>{s.full_name || s.username}</b><br /><span style={{ color: '#64748b' }}>@{s.username}</span></td>
              <td style={td}>{s.role}</td>
              <td style={td}>{s.device || 'Unknown'}</td>
              <td style={td}>{s.ip || '—'}</td>
              <td style={td}>{ago(s.last_seen)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// The scan photo needs the login token, so it is fetched and shown from a temporary link
function ScanPhoto({ apiBase, token, id }) {
  const [url, setUrl] = useState(null);
  useEffect(() => {
    let u = null;
    fetch(`${apiBase}/api/v1/scans/${id}/image`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => (r.ok ? r.blob() : null)).then((b) => { if (b) { u = URL.createObjectURL(b); setUrl(u); } }).catch(() => {});
    return () => { if (u) URL.revokeObjectURL(u); };
  }, [apiBase, token, id]);
  return url ? <img src={url} alt={`Scan ${id}`} style={{ width: 120, height: 120, objectFit: 'cover', borderRadius: 10 }} /> : null;
}

// Farmers' "Ask an expert" questions; the answer is saved as the scan's review comment and shows in their app
function QuestionsSection({ questions, apiBase, token, onAnswer, classes }) {
  const [answers, setAnswers] = useState({});
  const [labels, setLabels] = useState({});
  const [busy, setBusy] = useState(null);
  const send = async (id, decision) => {
    setBusy(id);
    try { await onAnswer(id, decision, (answers[id] || '').trim(), decision === 'rejected' ? labels[id] || null : null); } catch (e) { window.alert(e.message); } finally { setBusy(null); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><MessageCircleQuestionMark size={18} /> Questions from farmers ({questions.length} waiting)</div>
      {questions.length === 0 && <p style={{ color: '#64748b' }}>No questions waiting.</p>}
      {questions.map((q) => (
        <div key={q.id} style={{ display: 'flex', gap: 14, flexWrap: 'wrap', padding: '12px 0', borderBottom: '1px solid #f1f5f9' }}>
          {q.has_image && <ScanPhoto apiBase={apiBase} token={token} id={q.id} />}
          <div style={{ flex: '1 1 280px' }}>
            <div style={{ fontSize: 13, color: '#64748b' }}>Scan #{q.id} · @{q.username} · {fmt(q.asked_at)}</div>
            <div style={{ margin: '4px 0' }}>Model: <b>{q.disease_label || q.pest_label || q.summary_state}</b>{q.crop_reported ? ` · ${q.crop_reported}` : ''}</div>
            <div style={{ background: '#f8fafc', padding: 8, borderRadius: 8 }}>“{q.question}”</div>
            <textarea value={answers[q.id] || ''} onChange={(e) => setAnswers({ ...answers, [q.id]: e.target.value })} maxLength={1000}
              placeholder="Your answer to the farmer (what it is, what to do)" rows={3} style={{ width: '100%', marginTop: 8, padding: 8 }} />
            <label style={{ display: 'block', fontSize: 13, color: '#475569', marginTop: 6 }}>If the model was wrong, what is it really? (becomes training data)
              <select value={labels[q.id] || ''} onChange={(e) => setLabels({ ...labels, [q.id]: e.target.value })} style={{ width: '100%', padding: 6, marginTop: 2 }}>
                <option value="">— not sure / not listed —</option>
                {classes.map((c) => <option key={c.key} value={c.key}>{c.name}</option>)}
              </select>
            </label>
            <div style={{ display: 'flex', gap: 8, marginTop: 6 }}>
              <button className="btn-primary" disabled={busy === q.id || !(answers[q.id] || '').trim()} onClick={() => send(q.id, 'approved')}>Answer · model was right</button>
              <button className="btn-secondary" disabled={busy === q.id || !(answers[q.id] || '').trim()} onClick={() => send(q.id, 'rejected')}>Answer · model was wrong</button>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// Real-world accuracy: how often the expert agreed with each model answer (from reviewed scans)
function AccuracySection({ acc, th, td }) {
  if (!acc) return null;
  const color = (p) => (p >= 90 ? '#047857' : p >= 70 ? '#b45309' : '#b91c1c');
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><BarChart3 size={18} /> Model accuracy on real farm photos</div>
      {acc.reviewed === 0 ? <p style={{ color: '#64748b' }}>No reviewed scans yet. Answer farmers' questions or review scans to build this.</p> : (
        <>
          <p><b style={{ fontSize: 24, color: color(acc.accuracy_pct) }}>{acc.accuracy_pct}%</b> agreed by the expert on {acc.reviewed} reviewed scans</p>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead><tr>{['Model said', 'Right', 'Wrong', 'Accuracy', 'Was really'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
            <tbody>
              {acc.by_answer.map((a) => (
                <tr key={a.answer}>
                  <td style={td}>{a.answer}</td><td style={td}>{a.approved}</td><td style={td}>{a.rejected}</td>
                  <td style={{ ...td, color: color(a.accuracy_pct), fontWeight: 700 }}>{a.accuracy_pct}%</td>
                  <td style={td}>{Object.entries(a.really).map(([k, n]) => `${k.replace(/_+/g, ' ')} (${n})`).join(', ') || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}

// Scans per day, most common conditions per village and expert agreement per week (plain CSS bars, no chart library)
function AnalyticsSection({ api, th, td }) {
  const [days, setDays] = useState(30);
  const [d, setD] = useState(null);
  const [err, setErr] = useState(null);
  useEffect(() => {
    let live = true;
    setD(null);
    api(`/api/v1/admin/analytics?days=${days}`).then((b) => { if (live) { setD(b); setErr(null); } }, (e) => { if (live) setErr(e.message); });
    return () => { live = false; };
  }, [api, days]);
  const perDay = d?.scans_per_day || [];
  const maxDay = Math.max(1, ...perDay.map((x) => x.scans));
  const top = d?.top_conditions || [];
  const maxTop = Math.max(1, ...top.map((x) => x.count));
  const weeks = d?.expert_agreement || [];
  const barBox = { background: '#e2e8f0', borderRadius: 5, height: 10, minWidth: 80 };
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title" style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}>
        <span><BarChart3 size={18} /> Analytics</span>
        <label style={{ fontSize: 14, fontWeight: 400 }}>Period{' '}
          <select value={days} onChange={(e) => setDays(Number(e.target.value))} style={{ padding: 4 }}>
            {[7, 30, 90].map((n) => <option key={n} value={n}>Last {n} days</option>)}
          </select>
        </label>
      </div>
      {err && <p style={{ color: '#b91c1c' }}>{err}</p>}
      {!d && !err && <p style={{ color: '#64748b' }}>Loading…</p>}
      {d && (
        <>
          <b>Scans per day</b>
          {perDay.length === 0 ? <p style={{ color: '#64748b', margin: '4px 0 14px' }}>No scans in this period.</p> : (
            <div role="img" aria-label="Bar chart of scans per day" style={{ display: 'flex', alignItems: 'flex-end', gap: 3, height: 130, margin: '8px 0 14px', overflowX: 'auto' }}>
              {perDay.map((x) => (
                <div key={x.date} title={`${x.date}: ${x.scans} scans`} style={{ flex: '1 0 14px', maxWidth: 40, textAlign: 'center', fontSize: 10, color: '#475569' }}>
                  {x.scans}
                  <div style={{ background: '#16a34a', borderRadius: '4px 4px 0 0', height: `${Math.max(3, (x.scans / maxDay) * 90)}px` }} />
                  <div>{x.date.slice(5)}</div>
                </div>
              ))}
            </div>
          )}
          <b>Most common conditions by village</b>
          {top.length === 0 ? <p style={{ color: '#64748b', margin: '4px 0 14px' }}>No confirmed disease or pest in this period.</p> : (
            <table style={{ width: '100%', borderCollapse: 'collapse', marginBottom: 14 }}>
              <thead><tr>{['Village', 'Condition', 'Scans', ''].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
              <tbody>{top.map((x) => (
                <tr key={`${x.location}|${x.label}`}>
                  <td style={td}>{x.location || '—'}</td><td style={td}>{x.display_name || x.label}</td><td style={td}>{x.count}</td>
                  <td style={{ ...td, width: '35%' }}><div style={barBox}><div style={{ background: '#f59e0b', height: 10, borderRadius: 5, width: `${(x.count / maxTop) * 100}%` }} /></div></td>
                </tr>
              ))}</tbody>
            </table>
          )}
          <b>Expert agreement per week</b>
          {weeks.length === 0 ? <p style={{ color: '#64748b', margin: '4px 0 0' }}>No reviewed scans in this period.</p> : (
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              <thead><tr>{['Week', 'Reviewed', 'Expert agreed', 'Agreement', ''].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
              <tbody>{weeks.map((x) => (
                <tr key={x.week}>
                  <td style={td}>{x.week}</td><td style={td}>{x.reviewed}</td><td style={td}>{x.approved}</td><td style={td}><b>{x.agree_pct}%</b></td>
                  <td style={{ ...td, width: '35%' }}><div style={barBox}><div style={{ background: x.agree_pct >= 90 ? '#047857' : x.agree_pct >= 70 ? '#b45309' : '#b91c1c', height: 10, borderRadius: 5, width: `${Math.min(100, x.agree_pct)}%` }} /></div></td>
                </tr>
              ))}</tbody>
            </table>
          )}
        </>
      )}
    </div>
  );
}

// All village-board posts (every village, hidden ones too); hide keeps the post but removes it from farmers' view
function CommunityModeration({ api, th, td }) {
  const [posts, setPosts] = useState(null);
  const [err, setErr] = useState(null);
  const load = useCallback(() => api('/api/v1/admin/community').then((b) => setPosts(b.posts), (e) => setErr(e.message)), [api]);
  useEffect(() => { load(); }, [load]);
  const toggle = async (p) => {
    try { await api(`/api/v1/admin/community/${p.id}/hide`, { method: 'POST', body: JSON.stringify({ hidden: !p.hidden }) }); setErr(null); } catch (e) { setErr(e.message); }
    load();
  };
  return (
    <div className="card-section" style={{ overflowX: 'auto' }}>
      <div className="section-title"><MessagesSquare size={18} /> Village board moderation</div>
      {err && <p style={{ color: '#b91c1c' }}>{err}</p>}
      {!posts && !err && <p style={{ color: '#64748b' }}>Loading…</p>}
      {posts?.length === 0 && <p style={{ color: '#64748b' }}>No posts yet.</p>}
      {posts?.length > 0 && (
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['When', 'Village', 'Author', 'Post', 'Status', ''].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>{posts.map((p) => (
            <tr key={p.id} style={p.hidden ? { opacity: 0.6 } : undefined}>
              <td style={td}>{fmt(p.created_at)}</td>
              <td style={td}>{p.location || '—'}</td>
              <td style={td}>{p.author}</td>
              <td style={{ ...td, paddingLeft: p.reply_to ? 24 : undefined, whiteSpace: 'pre-wrap' }}>{p.reply_to ? `↳ ${p.text}` : p.text}{p.has_photo ? ' 📷' : ''}</td>
              <td style={td}>{p.hidden ? 'Hidden' : 'Visible'}</td>
              <td style={td}><button type="button" className="btn-secondary" onClick={() => toggle(p)}>{p.hidden ? 'Unhide' : 'Hide'}</button></td>
            </tr>
          ))}</tbody>
        </table>
      )}
    </div>
  );
}

// One-click update of the Raspberry Pi with this laptop's code (runs scripts/deploy_to_pi.ps1 -UpdateOnly)
function PiUpdate({ api }) {
  const [st, setSt] = useState(null);
  const [err, setErr] = useState(null);
  const poll = useCallback(() => api('/api/v1/admin/pi/update').then(setSt, (e) => setErr(e.message)), [api]);
  useEffect(() => { poll(); }, [poll]);
  useEffect(() => {
    if (!st?.running) return undefined;
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, [st?.running, poll]);
  if (!st) return null;
  const start = async () => {
    if (!window.confirm(`Copy this laptop's code to the Pi (${st.host}) and restart its server? Scans on the Pi pause for about a minute.`)) return;
    try {
      const r = await api('/api/v1/admin/pi/update', { method: 'POST', body: '{}' });
      if (!r.started) setErr(r.error); else { setErr(null); setSt(r); }
    } catch (e) { setErr(e.message); }
  };
  return (
    <div className="card-section">
      <div className="section-title"><RefreshCw size={18} /> Update the Raspberry Pi {st.host && <span style={{ color: '#64748b', fontSize: 13, fontWeight: 400 }}>· {st.host}</span>}</div>
      {!st.available ? <p style={{ color: '#64748b' }}>{st.reason}</p> : (
        <button className="btn-primary" disabled={st.running} onClick={start}>{st.running ? 'Updating… (a few minutes)' : 'Update the Pi now'}</button>
      )}
      {err && <p style={{ color: '#b91c1c' }}>{err}</p>}
      {st.finished_at && !st.running && (
        <p style={{ fontWeight: 700, color: st.passed ? '#047857' : '#b91c1c' }}>
          {st.passed ? `✅ Pi updated and all checks passed (${fmt(st.finished_at)})` : `❌ Update did not finish (exit ${st.exit_code}). See the log; a weak Pi Wi-Fi often breaks the copy: try again.`}
        </p>
      )}
      {st.log?.length > 0 && <pre style={{ background: '#0f172a', color: '#e2e8f0', padding: 10, borderRadius: 8, fontSize: 12, maxHeight: 220, overflow: 'auto', whiteSpace: 'pre-wrap' }}>{st.log.join('\n')}</pre>}
    </div>
  );
}

export default function AdminPanel({ apiBase }) {
  const [token, setToken] = useState(() => {
    try { return sessionStorage.getItem(TOKEN_KEY); } catch { return null; }
  });
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const api = useCallback(async (path, options = {}) => {
    const res = await fetch(`${apiBase}${path}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', 'X-Client': 'AGROBOTAI web admin', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers },
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw Object.assign(new Error(body.detail || `Server error ${res.status}`), { status: res.status });
    return body;
  }, [apiBase, token]);

  // The export needs the login token, so a plain link cannot fetch it: fetch, then hand the browser a temporary link
  const exportOutbreaks = useCallback(async () => {
    try {
      const res = await fetch(`${apiBase}/api/v1/admin/outbreaks.csv`, { headers: { Authorization: `Bearer ${token}` } });
      if (!res.ok) throw new Error(`Download failed (${res.status})`);
      const url = URL.createObjectURL(await res.blob());
      Object.assign(document.createElement('a'), { href: url, download: 'agrobotai_outbreaks.csv' }).click();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    } catch (e) {
      window.alert(e.message);
    }
  }, [apiBase, token]);

  const signOut = useCallback(async () => {
    try { if (token) await api('/api/v1/auth/logout', { method: 'POST', body: '{}' }); } catch { /* already gone */ }
    try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* storage blocked */ }
    setToken(null);
    setData(null);
  }, [api, token]);

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      const [sessions, users, stats, pi, outbreaks, questions, library, accuracy] = await Promise.all([
        api('/api/v1/admin/sessions'), api('/api/v1/admin/users'), api('/api/v1/admin/stats'),
        // The Pi is optional: its failure must not hide the laptop's own data
        api('/api/v1/admin/pi').catch((e) => ({ configured: true, ok: false, error: e.message })),
        api('/api/v1/admin/outbreaks').catch(() => null),
        api('/api/v1/scans?asked=true&review_status=pending&limit=100').catch(() => ({ scans: [] })),
        api('/api/v1/library?language=en').catch(() => ({ entries: [] })),
        api('/api/v1/admin/accuracy').catch(() => null),
      ]);
      const classes = library.entries.filter((e) => e.kind !== 'pest').map((e) => ({ key: e.key, name: e.name }))
        .concat([{ key: 'Other_plant', name: 'Not a supported crop (other plant)' }]);
      setData({ ...sessions, users: users.users, stats, pi, outbreaks, questions: questions.scans, classes, accuracy, loadedAt: new Date() });
      setError(null);
    } catch (e) {
      if (e.status === 401 || e.status === 403) {
        setError(e.status === 403 ? 'This account is not an administrator.' : 'Session expired — please sign in again.');
        try { sessionStorage.removeItem(TOKEN_KEY); } catch { /* storage blocked */ }
        setToken(null);
      } else {
        setError(e.message);
      }
    } finally {
      setLoading(false);
    }
  }, [api, token]);

  useEffect(() => {
    load();
    const id = setInterval(load, 15000);
    return () => clearInterval(id);
  }, [load]);

  const signIn = async (e) => {
    e.preventDefault();
    setError(null);
    try {
      const body = await api('/api/v1/auth/login', { method: 'POST', body: JSON.stringify({ username, password }) });
      if (body.user.role !== 'admin') {
        setError('This account is not an administrator.');
        return;
      }
      try { sessionStorage.setItem(TOKEN_KEY, body.token); } catch { /* storage blocked: stays signed in until reload */ }
      setPassword('');
      setToken(body.token);
    } catch (err) {
      setError(err.message);
    }
  };

  const shell = (children) => (
    <div style={{ maxWidth: '1200px', margin: '0 auto', padding: '1.5rem' }}>
      <div className="agri-header-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '1rem', flexWrap: 'wrap' }}>
        <h1 className="agri-app-title" style={{ margin: 0 }}><ShieldCheck size={26} /> Administrator</h1>
        <a href="#" className="btn-secondary" style={{ textDecoration: 'none' }}>← Back to diagnosis</a>
      </div>
      {children}
    </div>
  );

  if (!token) {
    return shell(
      <form className="card-section" onSubmit={signIn} style={{ maxWidth: 420, margin: '2rem auto' }}>
        <div className="section-title">Administrator sign-in</div>
        <label style={{ display: 'block', marginBottom: 8 }}>Username
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required
            style={{ width: '100%', padding: 10, marginTop: 4 }} />
        </label>
        <label style={{ display: 'block', marginBottom: 12 }}>Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required
            style={{ width: '100%', padding: 10, marginTop: 4 }} />
        </label>
        {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
        <button className="btn-primary" type="submit" style={{ width: '100%' }}>Sign in</button>
        <p style={{ fontSize: 13, color: '#64748b', marginTop: 12 }}>
          Admin accounts are created on this laptop: <code>.venv\Scripts\python.exe manage_users.py create-admin</code>
        </p>
      </form>,
    );
  }

  const sessions = data?.sessions || [];
  const online = sessions.filter((s) => s.online);
  const th = { textAlign: 'left', padding: '8px 10px', borderBottom: '2px solid #e2e8f0', fontSize: 13, color: '#475569' };
  const td = { padding: '8px 10px', borderBottom: '1px solid #f1f5f9', fontSize: 14, verticalAlign: 'top' };

  return shell(
    <>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', margin: '1rem 0' }}>
        {[
          ['Online now', data ? data.online_users : '…'],
          ['Active logins', sessions.length],
          ['Farmers', data?.stats?.farmers ?? '…'],
          ['Scans', data?.stats?.successful_scans ?? '…'],
          ['Pending review', data?.stats?.pending_review ?? '…'],
        ].map(([label, value]) => (
          <div key={label} className="card-section" style={{ flex: '1 1 160px', margin: 0, textAlign: 'center' }}>
            <div style={{ fontSize: 30, fontWeight: 700 }}>{value}</div>
            <div style={{ color: '#64748b' }}>{label}</div>
          </div>
        ))}
      </div>
      <div style={{ display: 'flex', gap: 8, marginBottom: 12, alignItems: 'center', flexWrap: 'wrap' }}>
        <button className="btn-secondary" onClick={load} disabled={loading}><RefreshCw size={16} /> {loading ? 'Refreshing…' : 'Refresh'}</button>
        <button className="btn-secondary" onClick={signOut}><LogOut size={16} /> Sign out</button>
        {data && <span style={{ color: '#64748b', fontSize: 13 }}>Updated {data.loadedAt.toLocaleTimeString()} · refreshes every 15 s · "online" = active in the last 5 minutes</span>}
      </div>
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}

      <QuestionsSection questions={data?.questions || []} apiBase={apiBase} token={token} classes={data?.classes || []}
        onAnswer={async (id, decision, comment, label) => { await api(`/api/v1/scans/${id}/review`, { method: 'POST', body: JSON.stringify({ decision, comment, correct_label: label }) }); await load(); }} />

      <AccuracySection acc={data?.accuracy} th={th} td={td} />

      <AnalyticsSection api={api} th={th} td={td} />

      <OutbreakSection sources={[['Laptop', data?.outbreaks], ['Raspberry Pi', data?.pi?.ok ? data.pi.outbreaks : null]]} th={th} td={td} onExport={exportOutbreaks} />

      {data?.pi?.configured && <PiSection pi={data.pi} th={th} td={td} />}

      <PiUpdate api={api} />

      <CommunityModeration api={api} th={th} td={td} />

      <div className="card-section" style={{ overflowX: 'auto' }}>
        <div className="section-title"><Wifi size={18} /> Who is logged in ({online.length} online)</div>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['Status', 'User', 'Role', 'Device', 'IP address', 'Last seen', 'Signed in'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>
            {sessions.length === 0 && <tr><td style={td} colSpan={7}>Nobody is signed in.</td></tr>}
            {sessions.map((s, i) => (
              <tr key={i}>
                <td style={td}>{s.online
                  ? <span style={{ color: '#047857', fontWeight: 600 }}><Wifi size={14} /> Online</span>
                  : <span style={{ color: '#94a3b8' }}><WifiOff size={14} /> Idle</span>}</td>
                <td style={td}><b>{s.full_name || s.username}</b><br /><span style={{ color: '#64748b' }}>@{s.username}{s.location ? ` · ${s.location}` : ''}</span></td>
                <td style={td}>{s.role}</td>
                <td style={td}>{s.device || 'Unknown (older app)'}</td>
                <td style={td}>{s.ip || '—'}</td>
                <td style={td}>{ago(s.last_seen)}<br /><span style={{ color: '#94a3b8', fontSize: 12 }}>{fmt(s.last_seen)}</span></td>
                <td style={td}>{fmt(s.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card-section" style={{ overflowX: 'auto' }}>
        <div className="section-title"><Users size={18} /> All accounts</div>
        <table style={{ width: '100%', borderCollapse: 'collapse' }}>
          <thead><tr>{['User', 'Role', 'Farm / location', 'Scans', 'Created'].map((h) => <th key={h} style={th}>{h}</th>)}</tr></thead>
          <tbody>
            {(data?.users || []).map((u) => (
              <tr key={u.id}>
                <td style={td}><b>{u.full_name || u.username}</b><br /><span style={{ color: '#64748b' }}>@{u.username}</span></td>
                <td style={td}>{u.role}{u.is_active ? '' : ' (disabled)'}</td>
                <td style={td}>{[u.farm_name, u.location].filter(Boolean).join(' · ') || '—'}</td>
                <td style={td}>{u.scan_count ?? 0}</td>
                <td style={td}>{fmt(u.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>,
  );
}
