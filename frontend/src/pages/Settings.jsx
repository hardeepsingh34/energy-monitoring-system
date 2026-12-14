import { useEffect, useState } from 'react';
import { Settings as SettingsIcon, RefreshCw, Download } from 'lucide-react';
import { dashboardApi } from '../api/dashboardApi';
import { deviceApi } from '../api/deviceApi';
import { useMeters } from '../hooks/useMeters';
import '../styles/settings.css';
import ShiftSettings from "../components/settings/ShiftSettings";

const defaults = { name: 'Industrial IoT Platform', timezone: 'Asia/Kolkata' };
function readPrefs() {
  try { return { ...defaults, ...JSON.parse(localStorage.getItem('iot.settings') || '{}') }; }
  catch { return defaults; }
}
const show = v => v == null ? 'Unavailable' : typeof v === 'boolean' ? (v ? 'Running' : 'Stopped') : String(v);
function Fields({ fields }) {
  return <dl className="settings-fields">{fields.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{show(value)}</dd></div>)}</dl>;
}
export default function Settings() {
  const meters = useMeters();
  const [tab, setTab] = useState('General');
  const [prefs, setPrefs] = useState(readPrefs);
  const [data, setData] = useState({});
  const [errors, setErrors] = useState([]);
  const [notice, setNotice] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true, timer;
    async function load() {
      const requests = [['system', () => dashboardApi.getSystemStatus()], ['database', () => dashboardApi.getDatabaseStatus()], ['restoration', () => deviceApi.getRestorationStatus()]];
      const results = await Promise.allSettled(requests.map(([, fn]) => Promise.resolve().then(fn)));
      if (!active) return;
      const next = {}, failed = [];
      results.forEach((r, i) => { const key = requests[i][0]; if (r.status === 'fulfilled') next[key] = r.value; else failed.push(key); });
      setData(next); setErrors(failed);
      timer = setTimeout(load, 5000);
    }
    load(); return () => { active = false; clearTimeout(timer); };
  }, [refresh]);
  const s = data.system || {}, d = data.database || {}, r = data.restoration || {};
  function save(e) {
    e.preventDefault();
    try { localStorage.setItem('iot.settings', JSON.stringify(prefs)); setNotice('Browser preferences saved. Other pages are unchanged.'); }
    catch { setNotice('Unable to save browser preferences.'); }
  }
  function download() {
    const snapshot = { timestamp: new Date().toISOString(), system: s, database: { running: d.running, logging_interval: d.logging_interval, total_saved: d.total_saved, failed_writes: d.failed_writes, last_saved_at: d.last_saved_at }, restoration: { total_devices: r.total_devices, restored_devices: r.restored_devices, skipped_devices: r.skipped_devices, failed_devices: r.failed_devices }, websocket_connected: meters.socketConnected, unavailable_sections: errors };
    const url = URL.createObjectURL(new Blob([JSON.stringify(snapshot, null, 2)], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = 'iot-diagnostics.json'; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <div className="page settings-page">
    <div className="page-heading"><div><h1><SettingsIcon size={24}/> System Settings</h1><p>Configuration and runtime diagnostics</p></div><button className="primary-button" onClick={() => setRefresh(v => v + 1)}><RefreshCw size={16}/> Refresh</button></div>
    <nav className="settings-tabs" aria-label="Settings sections">{['General','Communication','Database','Diagnostics'].map(t => <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t}</button>)}</nav>
    {errors.length > 0 && <p role="alert" className="settings-warning">Unavailable API sections: {errors.join(', ')}</p>}
    <section className="settings-panel">
      <ShiftSettings />
      {tab === 'General' && <form onSubmit={save}><h2>Browser preferences</h2><p>These preferences are stored locally. They do not change the backend or other dashboard pages.</p><label>Application name<input required maxLength={100} value={prefs.name} onChange={e => setPrefs(p => ({...p, name: e.target.value}))}/></label><label>Preferred time zone<select value={prefs.timezone} onChange={e => setPrefs(p => ({...p, timezone: e.target.value}))}><option>Asia/Kolkata</option><option>UTC</option></select></label><button className="primary-button" type="submit">Save preferences</button>{notice && <p role="status">{notice}</p>}</form>}
      {tab === 'Communication' && <><h2>Communication</h2><Fields fields={[[ 'Protocol', 'Modbus TCP'], ['Default port', 502], ['Polling interval (seconds)', s.polling_interval], ['Cycle duration (ms)', s.cycle_time_ms], ['Registered devices', s.total_devices], ['Online devices', s.online_devices], ['Offline devices', s.offline_devices], ['Collector', s.collector_running]]}/><p>Runtime configuration is read-only.</p></>}
      {tab === 'Database' && <><h2>Database</h2><Fields fields={[[ 'Engine', 'PostgreSQL'], ['Logger', d.running], ['Logging interval (seconds)', d.logging_interval], ['Records saved this session', d.total_saved], ['Failed writes this session', d.failed_writes], ['Last saved at', d.last_saved_at], ['Last error', d.last_error || (data.database ? 'None reported' : null)], ['Retention target', '4 years (not enforced)']]}/></>}
      {tab === 'Diagnostics' && <><h2>System diagnostics</h2><Fields fields={[[ 'Backend API', data.system ? 'Reachable' : 'Unavailable'], ['WebSocket', meters.socketConnected ? 'Connected' : 'Disconnected'], ['Live stream', meters.streamFresh ? 'Fresh' : 'Not fresh'], ['Collector', s.collector_running], ['Logger', d.running], ['Collection cycles', s.cycle_count], ['Restored devices', r.restored_devices], ['Skipped devices', r.skipped_devices], ['Failed restorations', r.failed_devices]]}/><button className="primary-button" onClick={download}><Download size={16}/> Export diagnostics</button></>}
    </section>
  </div>;
}
