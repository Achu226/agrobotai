import React, { useEffect, useMemo, useState } from 'react';

// Public disease & pest library (no login): the verified fact sheets the app uses, in Tamil or English,
// with a big-print poster for agriculture officers to print and pin up. Open http://<server>:8000/#library
export default function LibraryPage({ apiBase }) {
  const [lang, setLang] = useState('ta');
  const [entries, setEntries] = useState(null);
  const [error, setError] = useState(null);
  const [q, setQ] = useState('');
  const [poster, setPoster] = useState(null);

  useEffect(() => {
    setEntries(null);
    fetch(`${apiBase}/api/v1/library?language=${lang}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`Server error ${r.status}`))))
      .then((b) => { setEntries(b.entries); setError(null); }, (e) => setError(e.message));
  }, [apiBase, lang]);

  const groups = useMemo(() => {
    const out = {};
    for (const e of entries || []) {
      if (q && !`${e.name} ${e.english_name || ''} ${e.crop || ''}`.toLowerCase().includes(q.toLowerCase())) continue;
      (out[e.kind === 'pest' ? (lang === 'ta' ? 'பூச்சிகள்' : 'Insect pests') : e.crop] ||= []).push(e);
    }
    return out;
  }, [entries, q, lang]);

  if (poster) {
    return (
      <div className="poster">
        <style>{`@media print { .no-print { display: none !important; } body { background: white; } }
          .poster { max-width: 820px; margin: 0 auto; padding: 28px; font-family: 'Noto Sans Tamil', sans-serif; }
          .poster h1 { font-size: 46px; color: #14532d; margin: 0 0 6px; } .poster li { font-size: 24px; line-height: 1.5; margin-bottom: 14px; }`}</style>
        <div className="no-print" style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          <button className="btn-primary" onClick={() => window.print()}>Print poster</button>
          <button className="btn-secondary" onClick={() => setPoster(null)}>← Back</button>
        </div>
        <div style={{ border: '6px solid #15803d', borderRadius: 18, padding: 28 }}>
          <div style={{ fontSize: 20, color: '#15803d', fontWeight: 700 }}>AGROBOTAI · {poster.kind === 'pest' ? (lang === 'ta' ? 'பூச்சி' : 'Pest') : poster.crop}</div>
          <h1>{poster.name}</h1>
          {poster.english_name && poster.english_name !== poster.name && <div style={{ fontSize: 22, color: '#475569', marginBottom: 12 }}>{poster.english_name}</div>}
          <ul>{poster.facts.map((f, i) => <li key={i}>{f}</li>)}</ul>
          <div style={{ fontSize: 18, borderTop: '2px solid #bbf7d0', paddingTop: 12, marginTop: 12 }}>
            {lang === 'ta' ? 'மருந்து தெளிக்கும் முன் லேபிளைப் படியுங்கள். இலவச உதவி: கிசான் கால் சென்டர் 1800-180-1551'
              : 'Read the label before spraying. Free help: Kisan Call Centre 1800-180-1551'}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '1.5rem' }}>
      <div className="agri-header-card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
        <h1 className="agri-app-title" style={{ margin: 0 }}>{lang === 'ta' ? 'நோய் & பூச்சி வழிகாட்டி' : 'Disease & pest guide'}</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className={lang === 'ta' ? 'btn-primary' : 'btn-secondary'} onClick={() => setLang('ta')}>தமிழ்</button>
          <button className={lang === 'en' ? 'btn-primary' : 'btn-secondary'} onClick={() => setLang('en')}>English</button>
          <a href="#" className="btn-secondary" style={{ textDecoration: 'none' }}>← Diagnosis</a>
        </div>
      </div>
      <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={lang === 'ta' ? 'தேடுங்கள்…' : 'Search…'}
        style={{ width: '100%', padding: 10, margin: '12px 0', borderRadius: 10, border: '1px solid #cbd5e1' }} />
      {error && <p style={{ color: '#b91c1c' }}>{error}</p>}
      {!entries && !error && <p>Loading…</p>}
      {Object.entries(groups).map(([group, list]) => (
        <div key={group} className="card-section">
          <div className="section-title">{group}</div>
          {list.map((e) => (
            <details key={e.key} style={{ padding: '6px 0', borderBottom: '1px solid #f1f5f9' }}>
              <summary style={{ cursor: 'pointer', fontWeight: 600 }}>{e.name}</summary>
              <ul>{e.facts.map((f, i) => <li key={i}>{f}</li>)}</ul>
              <button className="btn-secondary" onClick={() => setPoster(e)}>{lang === 'ta' ? 'சுவரொட்டி அச்சிடு' : 'Print poster'}</button>
            </details>
          ))}
        </div>
      ))}
    </div>
  );
}
