import { useEffect, useMemo, useState } from 'react';
import { hierarchyApi } from '../api/hierarchyApi';

export function useMeterHierarchy(meters) {
  const [list, setList] = useState([]);
  const [devices, setDevices] = useState([]);
  const [id, setId] = useState('');
  const [config, setConfig] = useState(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    setError('');
    Promise.all([hierarchyApi.list(), hierarchyApi.devices()]).then(([h,d]) => {
      if (!active) return;
      const rows = Array.isArray(d) ? d : d.devices;
      if (!Array.isArray(h) || !Array.isArray(rows)) throw new Error('Unexpected API response');
      setList(h); setDevices(rows);
      setId(old => h.some(x => x.hierarchy_id === old) ? old : h[0]?.hierarchy_id || '');
    }).catch(e => { if (active) { setError(e.message); setConfig(null); } });
    return () => { active = false; };
  }, [refresh]);
  useEffect(() => {
    let active = true;
    setConfig(null);
    if (id) hierarchyApi.get(id).then(c => { if (active) setConfig(c); }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [id, refresh]);
  const endpoints = useMemo(() => new Map(devices.filter(d => d.enabled !== false).map(d => [d.device_id, `${d.ip_address}:${d.port ?? 502}:${d.unit_id ?? 1}`])), [devices]);
  const live = useMemo(() => {
    const byEndpoint = new Map(meters.map(m => [m.device_id, m]));
    const byUuid = new Map(meters.filter(m => m.database_device_id).map(m => [m.database_device_id, m]));
    return new Map([...endpoints].map(([uuid, endpoint]) => [uuid, byUuid.get(uuid) || byEndpoint.get(endpoint)]));
  }, [meters, endpoints]);
  const hierarchy = config?.hierarchy_id === id && !error ? config : null;
  const root = hierarchy?.nodes.find(n => n.parent_id === null);
  return { list, id, setId, hierarchy, root, live, error, reload: () => setRefresh(x => x + 1) };
}
