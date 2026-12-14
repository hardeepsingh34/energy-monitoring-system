import { useEffect, useState } from "react";
import { Download, FileSpreadsheet, CalendarDays } from "lucide-react";
import { historyApi } from "../api/historyApi";
import { dashboardApi } from "../api/dashboardApi";
import "../styles/reports.css";

const DAY = 86400000;
const istInput = date => new Date(date.getTime() + 330 * 60000).toISOString().slice(0, 16);
const parseIST = value => new Date(`${value}:00+05:30`);
const errorText = error => typeof error.response?.data?.detail === "string" ? error.response.data.detail : error.message || "Request failed";

export default function Reports() {
  const [devices, setDevices] = useState([]);
  const [deviceId, setDeviceId] = useState("");
  const [metadata, setMetadata] = useState({});
  const [groups, setGroups] = useState([]);
  const [parameters, setParameters] = useState([]);
  const [selected, setSelected] = useState([]);
  const [start, setStart] = useState(() => istInput(new Date(Date.now() - DAY)));
  const [end, setEnd] = useState(() => istInput(new Date()));
  const [quality, setQuality] = useState(true);
  const [initialLoading, setInitialLoading] = useState(true);
  const [parameterLoading, setParameterLoading] = useState(false);
  const [loadedDevice, setLoadedDevice] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([historyApi.getDevices(), dashboardApi.getParameters()])
      .then(([d, m]) => {
        if (!active) return;
        const list = d.devices ?? [];
        setDevices(list);
        setMetadata(m.parameters ?? {});
        setGroups(m.groups ?? []);
        setDeviceId((list.find(item => item.enabled) ?? list[0])?.device_id ?? "");
      })
      .catch(e => { if (active) setError(errorText(e)); })
      .finally(() => { if (active) setInitialLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!deviceId) return;
    let active = true;
    setParameterLoading(true);
    setParameters([]);
    setSelected([]);
    setLoadedDevice("");
    setError("");
    setNotice("");
    historyApi.getParameters(deviceId)
      .then(response => {
        if (!active) return;
        const list = response.parameters ?? [];
        setParameters(list);
        setSelected(list.map(p => p.name));
        setLoadedDevice(deviceId);
      })
      .catch(e => { if (active) setError(errorText(e)); })
      .finally(() => { if (active) setParameterLoading(false); });
    return () => { active = false; };
  }, [deviceId]);

  const grouped = parameters.reduce((result, parameter) => {
    const group = metadata[parameter.name]?.group ?? "additional";
    (result[group] ??= []).push(parameter);
    return result;
  }, {});
  const duration = parseIST(end) - parseIST(start);
  const validRange = Number.isFinite(duration) && duration > 0 && duration <= 31 * DAY;
  const rows = validRange ? Math.ceil(duration / 5000) : null;
  const columns = 3 + selected.length * (quality ? 2 : 1);
  const ready = !initialLoading && !parameterLoading && !!deviceId && loadedDevice === deviceId;

  function toggle(names, checked) {
    setNotice("");
    setSelected(previous => checked ? [...new Set([...previous, ...names])] : previous.filter(name => !names.includes(name)));
  }

  function preset(days) {
    const now = new Date();
    setStart(istInput(new Date(now.getTime() - days * DAY)));
    setEnd(istInput(now));
    setNotice("");
  }

  function download() {
    setError("");
    setNotice("");
    if (!ready || !selected.length || selected.length > 50) {
      setError("Select a meter and between 1 and 50 parameters.");
      return;
    }
    if (!validRange) {
      setError("Select a valid date range of no more than 31 days.");
      return;
    }
    try {
      historyApi.exportCSV({ deviceId, parameters: selected, startTime: parseIST(start).toISOString(), endTime: parseIST(end).toISOString(), includeQuality: quality });
      setNotice("Download requested. Check your browser downloads. If the server rejects the request, inspect the response in the browser Network tab.");
    } catch (e) { setError(errorText(e)); }
  }

  return (
    <div className="page reports-page">
      <div className="page-heading"><div><h1>Reports &amp; Exports</h1><p>Download historical electrical measurements</p></div><FileSpreadsheet size={30} /></div>
      <section className="reports-panel">
        <h2><CalendarDays size={20} /> Report configuration</h2>
        <div className="reports-fields">
          <label>Energy meter<select value={deviceId} disabled={initialLoading} onChange={e => {setDeviceId(e.target.value); setNotice(""); setError("");}}><option value="">Select meter</option>{devices.map(d => <option key={d.device_id} value={d.device_id}>{d.model} — {d.ip_address}{!d.enabled ? " (Disabled)" : ""}</option>)}</select></label>
          <label>Report format<input value="CSV (Excel compatible)" readOnly /></label>
          <label>Start date and time (IST)<input type="datetime-local" value={start} onChange={e => {setStart(e.target.value); setNotice("");}} /></label>
          <label>End date and time (IST)<input type="datetime-local" value={end} onChange={e => {setEnd(e.target.value); setNotice("");}} /></label>
        </div>
        <div className="reports-buttons">{[1, 7, 15, 30].map(days => <button key={days} onClick={() => preset(days)}>Last {days} {days === 1 ? "day" : "days"}</button>)}</div>
        {!validRange && <p className="reports-warning">Choose a valid range of up to 31 days.</p>}
      </section>
      <section className="reports-panel">
        <div className="reports-heading"><h2>Measurement parameters</h2><span>{selected.length} / {parameters.length} selected</span></div>
        <div className="reports-buttons"><button disabled={!ready} onClick={() => toggle(parameters.map(p => p.name), true)}>Select all</button><button disabled={!ready} onClick={() => toggle(parameters.map(p => p.name), false)}>Clear all</button></div>
        {parameterLoading && <p>Loading parameters...</p>}
        {ready && !parameters.length && <p>No historical parameters available.</p>}
        <div className="reports-groups">{Object.entries(grouped).map(([group, list]) => <div className="reports-group" key={group}>
          <label className="reports-group-title"><input type="checkbox" checked={list.every(p => selected.includes(p.name))} onChange={e => toggle(list.map(p => p.name), e.target.checked)} />{groups.find(g => g.id === group)?.label ?? group.replaceAll("_", " ")}</label>
          {list.map(p => <label className="reports-option" key={p.name}><input type="checkbox" checked={selected.includes(p.name)} onChange={e => toggle([p.name], e.target.checked)} /><span>{metadata[p.name]?.label ?? p.name.replaceAll("_", " ")}</span><small>{p.unit}</small></label>)}
        </div>)}</div>
        <label className="reports-quality"><input type="checkbox" checked={quality} onChange={e => {setQuality(e.target.checked); setNotice("");}} /> Include data quality columns</label>
      </section>
      <section className="reports-panel">
        <h2>Report summary</h2>
        <div className="reports-stats"><div><span>Estimated data rows</span><strong>{rows === null ? "--" : rows.toLocaleString("en-IN")}</strong></div><div><span>CSV columns</span><strong>{columns}</strong></div><div><span>Logging interval</span><strong>5 seconds</strong></div></div>
        <p className="reports-note">Row estimate assumes uninterrupted five-second logging. Actual records may differ. Invalid or offline measurements are exported as blank values. The end time is exclusive.</p>
        {error && <p className="reports-warning" role="alert">{error}</p>}
        {notice && <p className="reports-note" role="status">{notice}</p>}
        <button className="primary-button" disabled={!ready || !selected.length || selected.length > 50 || !validRange} onClick={download}><Download size={18} /> Download CSV report</button>
      </section>
    </div>
  );
}
