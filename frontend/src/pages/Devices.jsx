import { useEffect, useState } from 'react';
import { deviceApi } from '../api/deviceApi';
import '../styles/devices.css';

const initial = { ipAddress: '', port: '502', unitId: '1', manufacturer: '', modelName: '' };
const message = e => typeof e.response?.data?.detail === 'string' ? e.response.data.detail : e.message || 'Request failed';
export default function Devices() {
  const [form, setForm] = useState(initial);
  const [drivers, setDrivers] = useState([]);
  const [interfaces, setInterfaces] = useState([]);
  const [devices, setDevices] = useState([]);
  const [discovered, setDiscovered] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [statusError, setStatusError] = useState('');
  const [ready, setReady] = useState(false);
  const manufacturers = [...new Set(drivers.map(d => d.manufacturer))].filter(Boolean).sort();
  const models = drivers.filter(d => d.manufacturer === form.manufacturer);
  const driver = models.find(d => d.model === form.modelName);
  useEffect(() => {
    let active = true;
    let timer;
    async function poll() {
      try {
        const response = await deviceApi.getDevices();
        if (active) { setDevices(response.devices ?? []); setStatusError(''); }
      } catch (e) { if (active) setStatusError(message(e)); }
      finally { if (active) timer = setTimeout(poll, 5000); }
    }
    Promise.all([deviceApi.getDrivers(), deviceApi.getNetworkInterfaces()]).then(([d,n]) => {
      if (active) { setDrivers(d.drivers ?? []); setInterfaces(n.interfaces ?? []); setReady(true); }
    }).catch(e => { if (active) setError(message(e)); });
    poll();
    return () => { active = false; clearTimeout(timer); };
  }, []);
  function change(name, value) {
    setForm(old => ({ ...old, [name]: value, ...(name === 'manufacturer' ? {modelName: ''} : {}) }));
  }
  async function register(e) {
    e.preventDefault(); setError(''); setNotice('');
    const ip = form.ipAddress.trim();
    const parts = ip.split('.');
    if (parts.length !== 4 || parts.some(p => !/^\d{1,3}$/.test(p) || Number(p)>255 || String(Number(p)) !== p)) { setError('Enter a valid IPv4 address.'); return; }
    if (!driver) { setError('Select a supported manufacturer and model.'); return; }
    const port = Number(form.port), unitId = Number(form.unitId);
    if (!Number.isInteger(port) || port < 1 || port > 65535 || !Number.isInteger(unitId) || unitId < 1 || unitId > 247) { setError('Invalid port or unit ID.'); return; }
    if (devices.some(d => d.device?.ip_address === ip && Number(d.device?.port) === port && Number(d.device?.unit_id) === unitId)) { setError('This endpoint is already registered.'); return; }
    setBusy(true);
    try {
      await deviceApi.registerDevice({...form, ipAddress: ip, port, unitId});
      setNotice('Registration accepted. Wait for a successful polling cycle to verify readings.');
      setForm(initial);
    } catch(e) { setError(message(e)); } finally { setBusy(false); }
  }
  async function scan() {
    setBusy(true); setError(''); setNotice('');
    try {
      const result = await deviceApi.scanDevices();
      setDiscovered(result.devices ?? []);
      setNotice(`Local simulator scan completed: ${result.discovered_devices ?? 0} discovered, ${result.supported_devices ?? 0} supported. Supported devices are registered automatically.`);
    } catch(e) { setError(message(e)); } finally { setBusy(false); }
  }
  const online = devices.filter(d => d.status === 'online').length;
  const offline = devices.filter(d => d.status === 'offline').length;
  return <div className="page device-management">
    <div className="page-heading"><div><h1>Device Management</h1><p>Configure Modbus TCP energy meters</p></div></div>
    <div className="dm-stats">{[['Registered',devices.length],['Online',online],['Offline',offline],['Other',devices.length-online-offline]].map(([label,value]) => <div className="dm-panel" key={label}><span>{label}</span><strong>{statusError ? '—' : value}</strong></div>)}</div>
    {statusError && <p className="dm-error" role="alert">Status refresh failed: {statusError}. Listed statuses may be stale.</p>}
    <section className="dm-panel"><h2>Network interfaces</h2><div className="dm-table"><table><thead><tr><th>Interface</th><th>IPv4</th><th>Network</th><th>Speed (Mbps)</th></tr></thead><tbody>{interfaces.map((n,i)=><tr key={i}><td>{n.interface}</td><td>{n.ip_address}</td><td>{n.network}</td><td>{n.speed_mbps ?? '—'}</td></tr>)}</tbody></table></div>{!interfaces.length && <p>No interfaces loaded.</p>}<p>Interface information only. Registration uses the operating system routing table.</p></section>
    <section className="dm-panel"><h2>Manual registration</h2><form onSubmit={register}><fieldset disabled={busy || !ready}><div className="dm-fields">
      <label>Manufacturer<select required value={form.manufacturer} onChange={e=>change('manufacturer',e.target.value)}><option value="">Select manufacturer</option>{manufacturers.map(m=><option key={m}>{m}</option>)}</select></label>
      <label>Model<select required value={form.modelName} onChange={e=>change('modelName',e.target.value)}><option value="">Select model</option>{models.map(d=><option key={d.driver_id} value={d.model}>{d.hardware_model || d.model}</option>)}</select></label>
      <label>IPv4 address<input required placeholder="192.168.1.122" value={form.ipAddress} onChange={e=>change('ipAddress',e.target.value)}/></label>
      <label>Protocol<input readOnly value="Modbus TCP"/></label>
      <label>Port<input required type="number" min="1" max="65535" value={form.port} onChange={e=>change('port',e.target.value)}/></label>
      <label>Unit ID<input required type="number" min="1" max="247" value={form.unitId} onChange={e=>change('unitId',e.target.value)}/></label>
    </div>{driver && <p>Driver: {driver.driver_id} · {Object.keys(driver.registers ?? {}).length + Object.keys(driver.calculated_parameters ?? {}).length} configured parameters</p>}<button className="primary-button" type="submit">{busy?'Please wait…':'Register device'}</button></fieldset></form></section>
    <section className="dm-panel"><h2>Simulator discovery</h2><p>Development only: scans localhost ports 1500–1510 and automatically registers supported simulators. Does not scan the plant network.</p><button className="primary-button" disabled={busy} onClick={scan}>Scan local simulators</button>{discovered.map((d,i)=><p key={i}>{d.ip_address}:{d.port} — {d.model_name} — {d.supported?'Supported':'Unsupported'}</p>)}</section>
    {error && <p className="dm-error" role="alert">{error}</p>}{notice && <p className="dm-notice" role="status">{notice}</p>}
    <section className="dm-panel"><h2>Registered devices</h2><div className="dm-table"><table><thead><tr><th>Model</th><th>Endpoint</th><th>Unit</th><th>Driver</th><th>Status</th><th>Read time</th><th>Last error</th></tr></thead><tbody>{devices.map(d=><tr key={d.device_id}><td>{d.device?.model_name}</td><td>{d.device?.ip_address}:{d.device?.port}</td><td>{d.device?.unit_id}</td><td>{d.driver_id}</td><td className={statusError?'':`dm-${d.status}`}>{statusError?'stale':d.status}</td><td>{Number.isFinite(d.read_time_ms)?`${d.read_time_ms.toFixed(1)} ms`:'—'}</td><td>{d.last_error || '—'}</td></tr>)}</tbody></table></div>{!devices.length && <p>No registered devices loaded.</p>}</section>
    <section className="dm-panel"><h2>Available drivers ({drivers.length})</h2><div className="dm-table"><table><thead><tr><th>Manufacturer</th><th>Model</th><th>Driver ID</th><th>Parameters</th></tr></thead><tbody>{drivers.map(d=><tr key={d.driver_id}><td>{d.manufacturer}</td><td>{d.hardware_model || d.model}</td><td>{d.driver_id}</td><td>{Object.keys(d.registers ?? {}).length+Object.keys(d.calculated_parameters ?? {}).length}</td></tr>)}</tbody></table></div></section>
  </div>;
}
