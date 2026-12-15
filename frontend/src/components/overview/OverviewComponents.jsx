import {
  AreaChart,
  Area,
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";

import {
  Zap,
  Gauge,
  Network,
  Server,
  Database,
  Monitor,
  ArrowRight,
  ArrowUpRight,
  ShieldCheck,
  Activity,
} from "lucide-react";

import { Link } from "react-router-dom";

import {
  readParameter,
} from "../../hooks/useOverviewData";


export function formatNumber(value, digits = 2) {
  if (!Number.isFinite(value)) {
    return "—";
  }

  return value.toLocaleString("en-IN", {
    maximumFractionDigits: digits,
  });
}


export function OverviewPanel({
  title,
  action,
  children,
  className = "",
}) {
  return (
    <section className={`ov-panel ${className}`}>
      <div className="ov-panel-header">
        <h3>{title}</h3>
        {action}
      </div>

      {children}
    </section>
  );
}


export function StatCard({
  label,
  value,
  unit,
  icon: Icon,
  color,
  description,
  trend = [],
  dataKey,
}) {
  const hasTrend = trend.some(
    (point) => Number.isFinite(point[dataKey])
  );

  return (
    <article
      className="ov-stat-card"
      style={{ "--stat-color": color }}
    >
      <div className="ov-stat-top">
        <div className="ov-stat-icon">
          <Icon size={21} />
        </div>

        <div className="ov-stat-content">
          <span className="ov-stat-label">
            {label}
          </span>

          <div className="ov-stat-value">
            <strong>
              {formatNumber(value)}
            </strong>

            <span>{unit}</span>
          </div>

          <small>{description}</small>
        </div>
      </div>

      <div className="ov-sparkline">
        {hasTrend ? (
          <ResponsiveContainer
            width="100%"
            height="100%"
          >
            <LineChart data={trend}>
              <Line
                type="linear"
                dataKey={dataKey}
                stroke={color}
                strokeWidth={1.8}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <span className="ov-stat-note">
            {dataKey
              ? "Collecting live trend"
              : "Period summary"}
          </span>
        )}
      </div>
    </article>
  );
}


export function LivePowerChart({ data }) {
  return (
    <OverviewPanel
      title="Live Active Power (kW)"
      className="ov-power-chart"
      action={
        <span className="ov-live-label">
          <i /> Live
        </span>
      }
    >
      <div className="ov-chart-description">
        Main incomer · Last 10 minutes of live readings
      </div>

      <div className="ov-large-chart">
        {data.length > 0 ? (
          <ResponsiveContainer
            width="100%"
            height="100%"
          >
            <AreaChart
              data={data}
              margin={{
                top: 12,
                right: 10,
                left: 0,
                bottom: 0,
              }}
            >
              <defs>
                <linearGradient
                  id="ovPowerGradient"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop
                    offset="0%"
                    stopColor="#2563eb"
                    stopOpacity={0.22}
                  />

                  <stop
                    offset="100%"
                    stopColor="#2563eb"
                    stopOpacity={0.01}
                  />
                </linearGradient>
              </defs>

              <CartesianGrid
                stroke="var(--ov-border)"
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="time"
                tick={{ fontSize: 10 }}
                stroke="var(--ov-muted)"
                minTickGap={35}
                axisLine={false}
                tickLine={false}
              />

              <YAxis
                tick={{ fontSize: 11 }}
                stroke="var(--ov-muted)"
                width={48}
                axisLine={false}
                tickLine={false}
              />

              <Tooltip
                contentStyle={{
                  background: "var(--ov-panel)",
                  border: "1px solid var(--ov-border)",
                  borderRadius: 8,
                  color: "var(--ov-text)",
                }}
                formatter={(value) => [
                  `${formatNumber(value)} kW`,
                  "Active Power",
                ]}
              />

              <Area
                type="linear"
                dataKey="power"
                stroke="#2563eb"
                strokeWidth={2}
                fill="url(#ovPowerGradient)"
                connectNulls={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="ov-empty">
            Waiting for live meter readings
          </div>
        )}
      </div>
    </OverviewPanel>
  );
}


export function ElectricalParameters({ meter }) {
  const rows = [
    {
      name: "Voltage",
      unit: "V",
      keys: [
        "voltage_l1",
        "voltage_l2",
        "voltage_l3",
      ],
    },
    {
      name: "Current",
      unit: "A",
      keys: [
        "current_l1",
        "current_l2",
        "current_l3",
      ],
    },
    {
      name: "Voltage THD",
      unit: "%",
      keys: [
        "voltage_thd_l1",
        "voltage_thd_l2",
        "voltage_thd_l3",
      ],
    },
    {
      name: "Current THD",
      unit: "%",
      keys: [
        "current_thd_l1",
        "current_thd_l2",
        "current_thd_l3",
      ],
    },
  ];

  const totals = [
    ["Active Power", "active_power", "kW"],
    ["Reactive Power", "reactive_power", "kVAr"],
    ["Apparent Power", "apparent_power", "kVA"],
    ["Frequency", "frequency", "Hz"],
    ["Power Factor", "power_factor", ""],
  ];

  return (
    <OverviewPanel
      title="Live Electrical Parameters"
      action={
        meter && (
          <Link
            className="ov-link"
            to={`/meters?device=${encodeURIComponent(
              meter.device_id
            )}`}
          >
            View All
          </Link>
        )
      }
    >
      <div className="ov-electrical-table-wrap">
        <table className="ov-electrical-table">
          <thead>
            <tr>
              <th>Parameter</th>
              <th className="ov-phase-r">R (L1)</th>
              <th className="ov-phase-y">Y (L2)</th>
              <th className="ov-phase-b">B (L3)</th>
            </tr>
          </thead>

          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <td>
                  {row.name}
                  <small> ({row.unit})</small>
                </td>

                {row.keys.map((key) => (
                  <td key={key}>
                    {formatNumber(
                      readParameter(
                        meter,
                        key,
                        row.unit
                      )
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="ov-electrical-totals">
        {totals.map(([label, key, unit]) => (
          <div key={key}>
            <span>{label}</span>

            <strong>
              {formatNumber(
                readParameter(
                  meter,
                  key,
                  unit || undefined
                )
              )}{" "}
              <small>{unit}</small>
            </strong>
          </div>
        ))}
      </div>
    </OverviewPanel>
  );
}


export function MeterStatusChart({
  data,
  total,
}) {
  return (
    <OverviewPanel title="Energy Meters Overview">
      <div className="ov-donut-container">
        {total > 0 ? (
          <ResponsiveContainer
            width="100%"
            height="100%"
          >
            <PieChart>
              <Pie
                data={data}
                dataKey="value"
                nameKey="name"
                innerRadius="70%"
                outerRadius="94%"
                paddingAngle={2}
                stroke="none"
                isAnimationActive={false}
              >
                {data.map((entry) => (
                  <Cell
                    key={entry.name}
                    fill={entry.color}
                  />
                ))}
              </Pie>

              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        ) : (
          <div className="ov-donut-empty" />
        )}

        <div className="ov-donut-center">
          <span>Total Meters</span>
          <strong>{total}</strong>
        </div>
      </div>

      <div className="ov-meter-legend">
        {data.map((entry) => (
          <div key={entry.name}>
            <span
              className="ov-legend-dot"
              style={{
                background: entry.color,
              }}
            />

            <span>{entry.name}</span>

            <strong>{entry.value}</strong>

            <small>
              {total
                ? (
                    (entry.value / total) *
                    100
                  ).toFixed(1)
                : "0"}
              %
            </small>
          </div>
        ))}
      </div>

      <Link
        to="/meters"
        className="ov-primary-button"
      >
        View All Meters
        <ArrowUpRight size={14} />
      </Link>
    </OverviewPanel>
  );
}


export function ConsumptionBarChart({
  title,
  data,
  color = "#2563eb",
  description,
}) {
  return (
    <OverviewPanel title={title}>
      <div className="ov-chart-description">
        {description}
      </div>

      <div className="ov-small-chart">
        <ResponsiveContainer
          width="100%"
          height="100%"
        >
          <BarChart
            data={data}
            margin={{
              top: 10,
              left: 0,
              right: 8,
              bottom: 0,
            }}
          >
            <CartesianGrid
              stroke="var(--ov-border)"
              strokeDasharray="3 3"
              vertical={false}
            />

            <XAxis
              dataKey="name"
              stroke="var(--ov-muted)"
              tick={{ fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />

            <YAxis
              stroke="var(--ov-muted)"
              tick={{ fontSize: 10 }}
              width={45}
              axisLine={false}
              tickLine={false}
            />

            <Tooltip
              contentStyle={{
                background: "var(--ov-panel)",
                border: "1px solid var(--ov-border)",
                borderRadius: 8,
                color: "var(--ov-text)",
              }}
              formatter={(value) => [
                `${formatNumber(value)} kWh`,
                "Consumption",
              ]}
            />

            <Bar
              dataKey="energy"
              radius={[5, 5, 0, 0]}
              maxBarSize={48}
              isAnimationActive={false}
            >
              {data.map((entry, index) => (
                <Cell
                  key={entry.name}
                  fill={color}
                  fillOpacity={
                    index === data.length - 1
                      ? 1
                      : 0.3
                  }
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </OverviewPanel>
  );
}


export function TopEnergyConsumers({ groups }) {
  const validGroups = groups
    .filter((group) =>
      Number.isFinite(group.consumption_today)
    )
    .slice(0, 5);

  const maximum = Math.max(
    0,
    ...validGroups.map(
      (group) => group.consumption_today
    )
  );

  return (
    <OverviewPanel
      title="Top Energy Consumers"
      action={
        <Link
          to="/control-room"
          className="ov-link"
        >
          View All
        </Link>
      }
    >
      <div className="ov-consumers">
        {validGroups.map((group, index) => {
          const value =
            group.consumption_today;

          const width =
            maximum > 0
              ? Math.max(
                  0,
                  (value / maximum) * 100
                )
              : 0;

          return (
            <div
              className="ov-consumer"
              key={
                group.node_id ??
                group.device_id
              }
            >
              <div className="ov-consumer-label">
                <span>
                  {group.group_name}
                </span>

                <strong>
                  {formatNumber(value)} kWh
                </strong>
              </div>

              <div className="ov-progress-track">
                <div
                  className="ov-progress-fill"
                  style={{
                    width: `${width}%`,
                    background: [
                      "#2563eb",
                      "#38bdf8",
                      "#0891b2",
                      "#14b8a6",
                      "#22c55e",
                    ][index],
                  }}
                />
              </div>

              {group.consumption_quality !==
                "good" && (
                <small className="ov-warning">
                  Incomplete consumption data
                </small>
              )}
            </div>
          );
        })}

        {!validGroups.length && (
          <div className="ov-empty">
            No consumption data available
          </div>
        )}
      </div>
    </OverviewPanel>
  );
}


export function SystemStatus({ data }) {
  const states = [
    {
      label: "Backend API",
      online: data.apiConnected,
    },
    {
      label: "WebSocket",
      online: data.socketConnected,
    },
    {
      label: "Live Data Stream",
      online: data.streamFresh,
    },
  ];

  return (
    <OverviewPanel title="System Status">
      <div className="ov-system-heading">
        <ShieldCheck
          size={30}
          color={
            states.every((state) => state.online)
              ? "#22c55e"
              : "#f59e0b"
          }
        />

        <div>
          <strong>Communication Status</strong>

          <small>
            {states.every((state) => state.online)
              ? "All connections operational"
              : "Connection requires attention"}
          </small>
        </div>
      </div>

      <div className="ov-system-rows">
        {states.map((state) => (
          <div key={state.label}>
            <span>{state.label}</span>

            <strong
              className={
                state.online
                  ? "ov-good"
                  : "ov-warning"
              }
            >
              {state.online
                ? "Connected"
                : "Unavailable"}
            </strong>
          </div>
        ))}

        <div>
          <span>Energy Meters</span>
          <strong>
            {data.onlineDevices}/
            {data.totalDevices} Online
          </strong>
        </div>

        <div>
          <span>Read Cycle</span>

          <strong>
            {formatNumber(
              data.cycleTimeMs,
              0
            )} ms
          </strong>
        </div>
      </div>
    </OverviewPanel>
  );
}

