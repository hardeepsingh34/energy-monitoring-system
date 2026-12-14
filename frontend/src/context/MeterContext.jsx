import { createContext, useEffect, useMemo, useState } from "react";
import { dashboardApi } from "../api/dashboardApi";
import { useWebSocket } from "../hooks/useWebSocket";

export const MeterContext = createContext(null);

export function MeterProvider({ children }) {
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [apiConnected, setApiConnected] = useState(false);
  const [apiError, setApiError] = useState(null);
  const [now, setNow] = useState(Date.now());
  const { connected, latestData, lastMessageAt, error: socketError } = useWebSocket();

  useEffect(() => {
    let active = true;
    let timer;
    async function loadOverview() {
      try {
        const data = await dashboardApi.getOverview();
        if (!active) return;
        setOverview(data);
        setApiConnected(true);
        setApiError(null);
      } catch (error) {
        if (!active) return;
        setApiConnected(false);
        setApiError(error.message);
      } finally {
        if (active) {
          setLoading(false);
          timer = setTimeout(loadOverview, 5000);
        }
      }
    }
    loadOverview();
    return () => { active = false; clearTimeout(timer); };
  }, []);

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);

  const streamFresh = connected && lastMessageAt !== null && now - lastMessageAt < 10000;

  const meters = useMemo(() => {
    const liveMeters = new Map((latestData?.devices ?? []).map(meter => [meter.device_id, meter]));
    return (overview?.meters ?? []).map(meter => {
      const live = liveMeters.get(meter.device_id);
      const status = !streamFresh ? "stale" : live?.status ?? "waiting";
      const parameters = Object.fromEntries(Object.entries(meter.parameters ?? {}).map(([name, metadata]) => {
        const reading = live?.readings?.[name];
        const quality = status === "online" ? reading?.quality ?? "unavailable" : "stale";
        return [name, { ...metadata, value: quality === "good" ? reading?.value ?? null : null, quality }];
      }));
      return {
        ...meter, status, parameters,
        read_time_ms: live?.read_time_ms ?? meter.read_time_ms,
        last_success: live?.last_success ?? meter.last_success,
        last_error: live ? live.last_error : meter.last_error,
      };
    });
  }, [overview, latestData, streamFresh]);

  const onlineMeters = meters.filter(meter => meter.status === "online");
  const offlineMeters = meters.filter(meter => meter.status === "offline");
  const value = {
    meters, onlineMeters, offlineMeters,
    totalDevices: meters.length,
    onlineDevices: onlineMeters.length,
    offlineDevices: offlineMeters.length,
    unavailableDevices: meters.length - onlineMeters.length - offlineMeters.length,
    loading, apiConnected, apiError,
    socketConnected: connected, socketError, streamFresh, lastMessageAt,
    cycleCount: latestData?.cycle_count ?? 0,
    cycleTimeMs: latestData?.cycle_time_ms ?? null,
  };
  return <MeterContext.Provider value={value}>{children}</MeterContext.Provider>;
}
