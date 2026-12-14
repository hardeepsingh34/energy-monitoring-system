import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, Zap, Gauge, Leaf, Maximize, Minimize, Bell, ArrowLeft, Network, Factory, Database, Clock, RefreshCw } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip } from 'recharts';
import { dashboardApi } from '../api/dashboardApi';
import { alertApi } from '../api/alertApi';
import HierarchySLD from "../pages/HierarchySLD";
import img from "../assets/LOGO.png";
import { useMeterHierarchy } from "../hooks/useMeterHierarchy";
import {useControlRoomData,} from "../hooks/useControlRoomData";
import { useMeters } from "../hooks/useMeters";
import '../styles/control-room.css';
import MasterDashboardKPIs from "../components/control-room/MasterDashboardKPIs";
import MasterDashboardCharts from "../components/control-room/MasterDashboardCharts";
import LiveClock from "../components/control-room/LiveClock";
import EnergyPerformance from "../components/control-room/EnergyPerformance";
import PeriodSelector from "../components/control-room/PeriodSelector";
import ShiftDashboardKPIs from "../components/control-room/ShiftDashboardKPIs";
import { useAnalysisPeriod,} from "../context/AnalysisPeriodContext";
import {usePeriodAnalytics,} from "../hooks/usePeriodAnalytics";
import ShiftGroupAnalytics from "../components/control-room/ShiftGroupAnalytics";
import { useShiftGroupAnalytics } from "../hooks/useShiftGroupAnalytics";


const fmt = (v, digits = 2) => Number.isFinite(v) ? v.toLocaleString('en-IN', { maximumFractionDigits: digits }) : '—';
const val = (m, k) => {
    const p = m?.parameters?.[k];
    return m?.status === 'online' && p?.quality === 'good'
        &&
            Number.isFinite(p.value) ? p.value : null;
};
const clock = d => d.toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour12: false });

function Panel({ title, icon: Icon, children, className = '' }) {
    return <section className={'cr-panel ' + className}>
            <h2>{Icon && <Icon size={17}/>} 
    {title}
    </h2>
            <div className="cr-panel-body">{children}</div>
        </section>;
}
function KPI({ title, value, unit, icon: Icon, tone, note }) {
    return <div className={'cr-kpi ' + tone}>
            <Icon size={32}/>
            <div>
                <small>{title}</small>
                <strong>
                    {fmt(value)} 
                    <em>{unit}</em>
                </strong>
                <small>{note}</small>
            </div>
        </div>;
}
function Equipment({ type }) {
    return <svg viewBox="0 0 100 65" aria-hidden="true" className="cr-equipment">
            <g fill="#345d86" stroke="#9ac7e9" strokeWidth="1.5">
        {type === 'furnace' ? <>
                    <rect x="20" y="8" width="60" height="48" rx="4"/>
                    <rect x="33" y="23" width="34" height="30" fill="#e98a32"/>
                    <path d="M42 49 Q30 39 48 27 Q43 42 56 35 Q69 47 57 51" fill="#ffe08a"/>
                </> : type === 'light' ? <>{[20, 50, 80].map(x => <g key={x}>
                        <path d={`M${x} 5 V22 L${x - 12} 40 H${x + 12} L${x} 22`} fill="#adc9e0"/>
                        <ellipse cx={x} cy="42" rx="12" ry="3" fill="#fff5bc"/>
                    </g>)}</> : type === 'motor' ? <>
                    <rect x="24" y="15" width="58" height="37" rx="6"/>
                    <ellipse cx="24" cy="33" rx="13" ry="18"/>
                    <path d="M11 33 H2" strokeWidth="6"/>
                    {[34, 43, 52, 61, 70].map(x => <path key={x} d={`M${x} 17 V50`} stroke="#183c60" strokeWidth="4"/>)}
                    <path d="M17 56 H85" strokeWidth="5"/>
                </> : <>
                    <rect x="25" y="4" width="50" height="56" rx="5"/>
                    <rect x="32" y="12" width="36" height="22" fill="#9ed7cd"/>
                    <path d="M38 43 H62 M38 50 H62"/>
                </>}</g>
        </svg>;
}
function GaugeView({ label, value, max, unit }) { const pct = Number.isFinite(value) ? Math.max(0, Math.min(100, Math.abs(value) / max * 100)) : 0; return <div className="cr-gauge">
            <svg viewBox="0 0 120 80">
                <path d="M12 64 A48 48 0 0 1 108 64" fill="none" stroke="#294460" strokeWidth="12"/>
                <path d="M12 64 A48 48 0 0 1 108 64" pathLength="100" strokeDasharray={`${pct} 100`} fill="none" stroke="#39c5f3" strokeWidth="12"/>
                <text x="60" y="45" textAnchor="middle" fill="#b4c9e0" fontSize="12">{label}</text>
                <text x="60" y="64" textAnchor="middle" fill="white" fontSize="17" fontWeight="700">{fmt(value)}{Number.isFinite(value) ? unit : ''}</text>
            </svg>
        </div>; }
function Trend({ points, dataKey, unit }) {
    return points.some(p => Number.isFinite(p[dataKey])) ?
        <div className="cr-chart">
            <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={points}>
                    <CartesianGrid stroke="#193954" strokeDasharray="3 3"/>
                    <XAxis dataKey="time" tick={{ fill: '#9db7d0', fontSize: 10 }} minTickGap={35}/>
                    <YAxis tick={{ fill: '#9db7d0', fontSize: 10 }} width={48}/>
                    <Tooltip contentStyle={{ background: '#102640', border: '1px solid #315575', color: 'white' }} formatter={v => [fmt(v), unit]}/>
                    <Area type="linear" dataKey={dataKey} stroke="#27b7fa" fill="#1262a0" fillOpacity={.25} connectNulls={false} isAnimationActive={false}/>
                </AreaChart>
            </ResponsiveContainer>
        </div> : <div className="cr-empty">Waiting for valid live samples</div>;
}
export default function ControlRoom() {
    const navigate = useNavigate();
    const [now, setNow] = useState(new Date());
    const [meters, setMeters] = useState([]);
    const [alarms, setAlarms] = useState([]);
    const [fresh, setFresh] = useState(false);
    const [alarmOK, setAlarmOK] = useState(false);
    const [db, setDb] = useState(null);
    const [points, setPoints] = useState([]);
    const [full, setFull] = useState(false);
    const [error, setError] = useState('');
    const [selected, setSelected] = useState(null);
    const [mainMeter, setMainMeter] = useState(null);
    const liveContext = useMeters();
    
const hierarchyModel = useMeterHierarchy(
  liveContext.meters
);

const controlRoom = useControlRoomData(
  hierarchyModel
);
const period = useAnalysisPeriod();

const periodData = usePeriodAnalytics(
  controlRoom.mainMeterDatabaseId
);
const shiftGroupData = useShiftGroupAnalytics(
  hierarchyModel
);
const handleShiftGroupClick = (group) => {

  const meter = hierarchyModel.live.get(
    String(group.device_id)
  );

  if (!meter?.device_id) {
    return;
  }

  navigate(
    `/meters?device=${encodeURIComponent(
      meter.device_id
    )}`
  );

};
const mainMeterQuality =
  controlRoom.quality?.watchlist?.find(
    meter =>
      meter.database_device_id ===
      controlRoom.mainMeterDatabaseId
  );

const voltageUnbalance =
  mainMeterQuality?.voltage_unbalance ?? null;

const currentUnbalance =
  mainMeterQuality?.current_unbalance ?? null;



    useEffect(() => {
        const t = setInterval(() => setNow(new Date()), 1000);
        const f = () => setFull(Boolean(document.fullscreenElement));
        document.addEventListener('fullscreenchange', f);
        return () => {
            clearInterval(t);
            document.removeEventListener('fullscreenchange', f);
        };
    }, []);

const mainMeterDatabaseId =  hierarchyModel.root?.device_id ?? null;

const hierarchyMainMeter =
  hierarchyModel.live.get(mainMeterDatabaseId) ?? null;
    useEffect(() => {
        setPoints([]);
        let stopped = false, timer, lastStamp;
        async function poll() {
            const results = await Promise.allSettled([dashboardApi.getOverview(), alertApi.getActiveAlerts(), dashboardApi.getDatabaseStatus()]);
            if (stopped)
                return;
            const [o, a, d] = results;
            if (o.status === 'fulfilled') {
                const payload = o.value;
                const list = payload.meters || [];
                const stamp = payload.timestamp;
                const age = Date.now() - Date.parse(stamp);
                const valid = Number.isFinite(age) && age >= -5000 && age < 10000;
                setMeters(list);
                setFresh(valid);
                if (stamp !== lastStamp) {
                    lastStamp = stamp;
                    const m = list.find(
                        x =>
                        String(x.database_device_id) ===
                        String(mainMeterDatabaseId)
                    );
                    setMainMeter(m);
                    setPoints(p => [...p, { time: clock(new Date()),
                            power: valid ? val(m, 'active_power') : null,
                            energy: valid ? val(m, 'total_energy') : null }].slice(-120));
                }
            }
            else {
                setFresh(false);
                setPoints(p => [...p, { time: clock(new Date()), power: null, energy: null }].slice(-120));
            }
            setAlarmOK(a.status === 'fulfilled');
            if (a.status === 'fulfilled')
                setAlarms(a.value.alerts || []);
            setDb(d.status === 'fulfilled' ? d.value : null);
            timer = setTimeout(poll, 2000);
        }
        poll();
        return () => {
            stopped = true;
            clearTimeout(timer);
        };
    }, [mainMeterDatabaseId]);
    const main = hierarchyMainMeter;
    const read = k => val(main, k);
    const active = alarms.filter(a => a.status === 'active');
    const meterFor = id => fresh ? meters.find(m => m.device_id === id) : null;
    async function toggleFull() { try {
        if (document.fullscreenElement)
            await document.exitFullscreen();
        else
            await document.documentElement.requestFullscreen();
        setError('');
    }
    catch (e) {
        setError(e.message);
    } }
    const statusFor = id => { if (!id)
        return 'Unmapped'; if (!fresh)
        return 'Stale'; if (meterFor(id)?.status !== 'online')
        return 'Offline'; if (!alarmOK)
        return 'Alarm status unknown'; if (active.some(a => a.device_id === id && a.severity === 'critical'))
        return 'Critical'; if (active.some(a => a.device_id === id && a.severity === 'warning'))
        return 'Warning'; return 'Online'; };
    const chosen = selected ? meterFor(selected.id) : null;
    return <main className="cr-root">

            <header className="cr-header">
                <div className="cr-brand">
                      <img src="https://venturekontrol.com/wp-content/uploads/2022/02/venture-kontrol-logo-web.png" alt="Logo" />   
                      <p className="cr-brand-text">Empowering Ventures Ensuring Kontrol</p>             </div>
                <div className="cr-title">
                    <h1>Energy Monitoring <span>System</span></h1>
                    <p>Real-Time Monitoring · Smart Analytics · Energy Efficiency</p>
                </div>
                <div className="cr-header-actions">
                    <span><LiveClock /> IST</span>
                    <span className={fresh ? 'cr-good' : 'cr-bad'}>● {fresh ? 'Live' : 'Stale'}</span>
                    <button onClick={toggleFull} title="Toggle fullscreen">{full ? <Minimize /> : <Maximize />}</button>
                    <Link to="/" title="Return to dashboard">
                        <ArrowLeft />
                    </Link>
                </div>
            </header>
            {error && <div role="alert">{error}</div>}
           <PeriodSelector />

{period.isShiftMode ? (

  <ShiftDashboardKPIs
    data={periodData}
  />

) : (

  <MasterDashboardKPIs
    data={controlRoom}
  />

)}
            <div className="cr-workspace">
 
                <div className="cr-center">
                    <Panel
                        title="Single Line Diagram (SLD)"
                        icon={Network}
                        className="cr-sld"
                    >
                    <HierarchySLD
                     model={hierarchyModel}
                    onSelect={(node, meter) => {
                    if (!meter) return;

                    setSelected({
                    id: meter.device_id,
                    name: node.node_name,
                    type: "meter",
                });
            }}
        />
                                       
                    </Panel>
                    <div className="cr-bottom">
                       <Panel title="Consumption Overview" icon={Zap}>

    <div className="cr-metrics">

        {period.isShiftMode && (
            <>
                <span>Shift consumption</span>

                <b>
                    {fmt(periodData.consumption?.value)} kWh
                </b>

                <span>Shift data coverage</span>

                <b>
                    {fmt(
                        periodData.consumption?.coverage_percent
                    )}%
                </b>
            </>
        )}

        <span>Cumulative active energy (Live)</span>

        <b>
            {fmt(read("total_energy"))} kWh
        </b>

        <span>Cumulative apparent energy (Live)</span>

        <b>
            {fmt(read("apparent_energy"))} kVAh
        </b>

    </div>

    <Link to="/consumption">
        Open consumption analytics
    </Link>

</Panel>
                        <Panel title="Active Power Trend" icon={Activity}>
                            <Trend points={points} dataKey="power" unit="kW"/>
                            <small>Recent browser-session samples · not billing demand</small>
                        </Panel>
                    </div>
                </div>
                <aside className="cr-right">
                    <Panel title="Power Quality" icon={Activity}>
                        <div className="cr-gauges">
                            <GaugeView label="PF" value={read('power_factor')} max={1} unit=""/>
                            <GaugeView label="V THD" value={read('voltage_thd_avg')} max={20} unit="%"/>
                            <GaugeView label="I THD" value={read('current_thd_avg')} max={30} unit="%"/>
                        </div>
                        <div className="cr-metrics">
                            <span>Voltage unbalance</span>
                            <b>{Number.isFinite(voltageUnbalance)
      ? `${voltageUnbalance.toFixed(2)}%`
      : "—"}</b>
                            <span>Current unbalance</span>
                            <b>{Number.isFinite(currentUnbalance)
      ? `${currentUnbalance.toFixed(2)}%`
      : "—"}</b>
                        </div>
                    </Panel>
                    <Panel
  title={
    period.isShiftMode
      ? "Shift Energy Trend"
      : "Cumulative Energy Trend (Live)"
  }
  icon={Activity}
>

  {period.isShiftMode ? (

    <>

      <Trend

        points={periodData.trend.map(block => ({

          time: new Date(
            block.start_at
          ).toLocaleTimeString("en-IN", {

            timeZone: "Asia/Kolkata",

            hour: "2-digit",

            minute: "2-digit",

            hour12: false,

          }),

          energy:
            block.coverage_percent >= 95
              ? block.energy_kwh
              : null,

        }))}

        dataKey="energy"

        unit="kWh"

      />

      <small>

        Energy consumed per 15-minute interval.
        Incomplete intervals are excluded.

      </small>

    </>

  ) : (

    <Trend
      points={points}
      dataKey="energy"
      unit="kWh"
    />

  )}

</Panel>
                    <Panel title="Energy Trend" icon={Activity}>
                        <Trend points={points} dataKey="energy" unit="kWh"/>
                        
                    </Panel>
                    <EnergyPerformance

  key={`${controlRoom.mainMeterDatabaseId}:${period.mode}:${period.periodKey}`}

  deviceId={controlRoom.mainMeterDatabaseId}

  powerFactor={read("power_factor")}

  periodData={periodData}

  isShiftMode={period.isShiftMode}

/>
                    <Panel title="Active Alarms" icon={Bell}>
                        {!alarmOK ? <p>Alarm data unavailable</p> : active.length ? active.slice(0, 3).map(a => <Link key={a.alert_id} className="cr-alarm" to="/alerts">{a.severity.toUpperCase()} · {a.alert_name}<small>{a.ip_address}</small></Link>) : <p>No active alarms reported</p>}
                        <Link to="/alerts">View alarm management</Link>
                    </Panel>
                </aside>
            </div>
            <MasterDashboardCharts
  data={controlRoom}
  onMeterClick={(meter) => {
    setSelected({
      id: meter.device_id,
      name: meter.device_name,
      type: "meter",
    });
  }}
/>
{period.isShiftMode && (

  <ShiftGroupAnalytics
    data={shiftGroupData}
    onMeterClick={handleShiftGroupClick}
  />

)}
            <footer className="cr-footer">
                <span>
                    <Activity size={15}/> 
                    {fresh ? 'Collector fresh' : 'Collector stale'}
                </span>
                <span>
                    <Database size={15}/> 
                    {db ? 'Database status API responded' : 'Database status unavailable'}
                </span>
                <span>Online meters: {fresh ? meters.filter(m => m.status === 'online').length : '—'} / {meters.length}</span>
                <span>Powered by Venture Kontrol Solution</span>
            </footer>
            {selected && <div className="cr-overlay" onClick={() => setSelected(null)}>
                <section className="cr-popup" role="dialog" aria-modal="true" aria-label={selected.name} onClick={e => e.stopPropagation()}>
                    <button className="cr-close" onClick={() => setSelected(null)}>Close</button>
                    <h2>{selected.name}</h2>
                    <p>{selected.id || 'Meter not assigned'} · {statusFor(selected.id)}</p>
                    <div className="cr-metrics">{[['L1 voltage', 'voltage_l1', 'V'], ['L2 voltage', 'voltage_l2', 'V'], ['L3 voltage', 'voltage_l3', 'V'], ['Current', 'current_avg', 'A'], ['Frequency', 'frequency', 'Hz'], ['Power factor', 'power_factor', ''], ['Active power', 'active_power', 'kW'], ['Energy', 'total_energy', 'kWh']].map(([label, key, unit]) => <div className="cr-metric-pair" key={key}>
                            <span>{label}</span>
                            <b>{fmt(val(chosen, key))} {unit}</b>
                        </div>)}</div>
                    {selected.id &&
                <button onClick={() => navigate('/meters?device=' + encodeURIComponent(selected.id))}>
    Open live meter</button>}
                </section>
            </div>}
        </main>;
}
