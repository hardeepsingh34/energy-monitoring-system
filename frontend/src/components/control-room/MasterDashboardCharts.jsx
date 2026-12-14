
import { memo, useMemo } from "react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
  Cell,
} from "recharts";

import {
  Gauge,
  Activity,
  Zap,
  AlertTriangle,
  BarChart3,
} from "lucide-react";

import "../../styles/master-dashboard-charts.css";


const COLORS = {
  blue: "#38bdf8",
  teal: "#2dd4bf",
  purple: "#818cf8",
  orange: "#fbbf24",
  red: "#f87171",
  muted: "#91aac3",
  grid: "#29445f",
};


function fmt(value, digits = 2) {
  return Number.isFinite(value)
    ? value.toLocaleString("en-IN", {
        maximumFractionDigits: digits,
      })
    : "—";
}


function getValue(data) {
  return typeof data === "number"
    ? data
    : data?.value ?? null;
}


function safeValue(value) {
  return Number.isFinite(value)
    ? value
    : null;
}


const tooltipStyle = {
  backgroundColor: "#102238",
  border: "1px solid #36536f",
  borderRadius: "6px",
  color: "#e7f0fa",
  fontSize: "12px",
};


const axisStyle = {
  fill: COLORS.muted,
  fontSize: 11,
};


function ChartPanel({
  title,
  subtitle,
  icon: Icon,
  children,
  className = "",
  stale = false,
}) {
  return (
    <section
      className={`mdc-panel ${className}`}
    >

      <header className="mdc-panel-header">

        <div className="mdc-panel-title">

          {Icon && <Icon size={19} />}

          <div>
            <h3>{title}</h3>
            {subtitle && <p>{subtitle}</p>}
          </div>

        </div>

        {stale && (
          <span className="mdc-stale">
            <AlertTriangle size={13} />
            Stale
          </span>
        )}

      </header>

      {children}

    </section>
  );
}


function EmptyState({ message }) {
  return (
    <div className="mdc-empty">
      <BarChart3 size={30} />
      <span>{message}</span>
    </div>
  );
}


/* ====================================
   MAXIMUM DEMAND VS CONTRACT
==================================== */

const DemandChart = memo(function DemandChart({
  demand,
  settings,
  stale,
}) {

  const contract = safeValue(
    settings?.contract_demand ??
    demand?.contract_demand
  );

  const warning = Number.isFinite(contract)
    ? contract *
      (settings?.warning_percent ?? 80) / 100
    : null;

  const critical = Number.isFinite(contract)
    ? contract *
      (settings?.critical_percent ?? 95) / 100
    : null;


  const chartData = useMemo(() => [
    {
      name: "Current",
      value: getValue(demand?.current_demand),
    },
    {
      name: "Last Block",
      value: getValue(demand?.last_block),
    },
    {
      name: "MD Today",
      value: getValue(demand?.md_today),
    },
    {
      name: "MD Month",
      value: getValue(demand?.md_this_month),
    },
  ], [demand]);


  const hasData = chartData.some(
    item => Number.isFinite(item.value)
  );


  function getBarColor(value) {

    if (!Number.isFinite(value)) {
      return COLORS.muted;
    }

    if (
      Number.isFinite(critical) &&
      value >= critical
    ) {
      return COLORS.red;
    }

    if (
      Number.isFinite(warning) &&
      value >= warning
    ) {
      return COLORS.orange;
    }

    return COLORS.blue;
  }


  const utilization = getValue(
    demand?.md_vs_contract
  );

  const remainingCapacity =
    demand?.contract_status?.remaining_capacity;


  return (
    <ChartPanel
      title="Demand vs Contract"
      subtitle="15-minute calculated demand comparison"
      icon={Gauge}
      stale={stale}
    >

      {hasData ? (

        <div className="mdc-chart">

          <ResponsiveContainer
            width="100%"
            height="100%"
          >

            <BarChart
              data={chartData}
              margin={{
                top: 15,
                right: 15,
                left: 0,
                bottom: 5,
              }}
            >

              <CartesianGrid
                stroke={COLORS.grid}
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="name"
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
              />

              <YAxis
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                width={55}
                domain={[0, "auto"]}
                tickFormatter={v => fmt(v, 1)}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                cursor={{
                  fill: "#ffffff08",
                }}
                formatter={value => [
                  `${fmt(value)} kW`,
                  "Demand",
                ]}
              />

              {Number.isFinite(contract) && (
                <ReferenceLine
                  y={contract}
                  stroke={COLORS.orange}
                  strokeWidth={2}
                  strokeDasharray="6 4"
                  ifOverflow="extendDomain"
                />
              )}

              <Bar
                dataKey="value"
                radius={[4, 4, 0, 0]}
                maxBarSize={65}
                isAnimationActive={false}
              >
                {chartData.map(item => (
                  <Cell
                    key={item.name}
                    fill={getBarColor(item.value)}
                  />
                ))}
              </Bar>

            </BarChart>

          </ResponsiveContainer>

        </div>

      ) : (

        <EmptyState
          message="Waiting for valid demand intervals"
        />

      )}


      <div className="mdc-summary-grid">

        <div>
          <span>Contract Demand</span>
          <strong>
            {fmt(contract)} kW
          </strong>
        </div>

        <div>
          <span>Monthly Utilization</span>
          <strong>
            {fmt(utilization)} %
          </strong>
        </div>

        <div>
          <span>Remaining Capacity</span>
          <strong
            className={
              remainingCapacity < 0
                ? "mdc-critical"
                : ""
            }
          >
            {fmt(remainingCapacity)} kW
          </strong>
        </div>

      </div>

      <div className="mdc-chart-note">
        Calculated demand, not certified billing demand.
      </div>

    </ChartPanel>
  );
});


/* ====================================
   GROUP LOAD DISTRIBUTION
==================================== */

const GroupLoadChart = memo(function GroupLoadChart({
  groups,
  summary,
  stale,
}) {

  const chartData = useMemo(() => {

    return (groups ?? [])
      .filter(group =>
        Number.isFinite(group.active_power)
      )
      .map(group => ({
        id: group.node_id,
        name: group.group_name,
        label: `${group.group_name} · ${
          group.device_id.slice(0, 4)
        }`,
        value: group.active_power,
        share: group.load_share_percent,
      }))
      .sort((a, b) => b.value - a.value);

  }, [groups]);


  return (
    <ChartPanel
      title="Active Load by Group"
      subtitle="Direct child meters of selected main meter"
      icon={Activity}
      stale={stale}
    >

      {chartData.length ? (

        <div className="mdc-scroll-chart">

          <div
            style={{
              height: Math.max(
                220,
                chartData.length * 34
              ),
            }}
          >

            <ResponsiveContainer
              width="100%"
              height="100%"
            >

              <BarChart
                layout="vertical"
                data={chartData}
                margin={{
                  top: 5,
                  right: 20,
                  left: 10,
                  bottom: 5,
                }}
              >

                <CartesianGrid
                  stroke={COLORS.grid}
                  strokeDasharray="3 3"
                  horizontal={false}
                />

                <XAxis
                  type="number"
                  tick={axisStyle}
                  axisLine={false}
                  tickLine={false}
                />

                <YAxis
                  type="category"
                  dataKey="label"
                  width={125}
                  tick={axisStyle}
                  axisLine={false}
                  tickLine={false}
                  interval={0}
                />

                <Tooltip
                  contentStyle={tooltipStyle}
                  cursor={{
                    fill: "#ffffff08",
                  }}
                  formatter={value => [
                    `${fmt(value)} kW`,
                    "Active load",
                  ]}
                />

                <Bar
                  dataKey="value"
                  fill={COLORS.teal}
                  radius={[0, 4, 4, 0]}
                  maxBarSize={20}
                  isAnimationActive={false}
                />

              </BarChart>

            </ResponsiveContainer>

          </div>

        </div>

      ) : (

        <EmptyState
          message="No valid group load readings"
        />

      )}


      <div className="mdc-summary-grid">

        <div>
          <span>Main Meter</span>
          <strong>
            {fmt(summary?.main_power)} kW
          </strong>
        </div>

        <div>
          <span>Group Total</span>
          <strong>
            {fmt(summary?.total_group_load)} kW
          </strong>
        </div>

        <div>
          <span>Load Difference</span>
          <strong>
            {fmt(summary?.unaccounted_power)} kW
          </strong>
        </div>

      </div>


      {summary?.unaccounted_power < 0 && (
        <div className="mdc-warning-box">
          <AlertTriangle size={15} />

          Group load exceeds main meter load.
          Check hierarchy, meter scaling and
          measurement consistency.
        </div>
      )}

      <div className="mdc-chart-note">
        Available groups:{" "}
        {summary?.available_groups ?? "—"} /{" "}
        {summary?.total_groups ?? "—"}
      </div>

    </ChartPanel>
  );
});


/* ====================================
   TOP ENERGY CONSUMERS
==================================== */

const TopConsumersChart = memo(function TopConsumersChart({
  consumers,
  stale,
}) {

  const chartData = useMemo(() => {

    return (consumers ?? [])
      .filter(item =>
        Number.isFinite(item.consumption_today)
      )
      .map(item => ({
        id: item.node_id,
        name: item.group_name,
        label: `${item.group_name} · ${
          item.device_id.slice(0, 4)
        }`,
        value: item.consumption_today,
        coverage: item.coverage_percent,
        quality: item.consumption_quality,
      }))
      .sort((a, b) => b.value - a.value)
      .slice(0, 10);

  }, [consumers]);


  const partial = chartData.some(
    item => item.quality === "partial"
  );


  return (
    <ChartPanel
      title="Top Energy Consumers Today"
      subtitle="Ranked by recorded active energy"
      icon={Zap}
      stale={stale}
    >

      {chartData.length ? (

        <div className="mdc-chart">

          <ResponsiveContainer
            width="100%"
            height="100%"
          >

            <BarChart
              data={chartData}
              margin={{
                top: 15,
                right: 15,
                left: 0,
                bottom: 35,
              }}
            >

              <CartesianGrid
                stroke={COLORS.grid}
                strokeDasharray="3 3"
                vertical={false}
              />

              <XAxis
                dataKey="label"
                tick={{
                  ...axisStyle,
                  fontSize: 10,
                }}
                angle={-20}
                textAnchor="end"
                height={55}
                interval={0}
                axisLine={false}
                tickLine={false}
              />

              <YAxis
                tick={axisStyle}
                axisLine={false}
                tickLine={false}
                width={55}
              />

              <Tooltip
                contentStyle={tooltipStyle}
                cursor={{
                  fill: "#ffffff08",
                }}
                content={({ active, payload }) => {

                  if (
                    !active ||
                    !payload?.length
                  ) {
                    return null;
                  }

                  const item = payload[0].payload;

                  return (
                    <div className="mdc-tooltip">

                      <strong>{item.name}</strong>

                      <span>
                        Consumption:{" "}
                        {fmt(item.value)} kWh
                      </span>

                      <span>
                        Coverage:{" "}
                        {fmt(item.coverage)}%
                      </span>

                      <span>
                        Quality: {item.quality}
                      </span>

                    </div>
                  );
                }}
              />

              <Bar
                dataKey="value"
                radius={[4, 4, 0, 0]}
                maxBarSize={55}
                isAnimationActive={false}
              >
                {chartData.map(item => (
                  <Cell
                    key={item.id}
                    fill={
                      item.quality === "partial"
                        ? COLORS.orange
                        : COLORS.purple
                    }
                  />
                ))}
              </Bar>

            </BarChart>

          </ResponsiveContainer>

        </div>

      ) : (

        <EmptyState
          message="No recorded group consumption available"
        />

      )}


      {partial && (
        <div className="mdc-warning-box">
          <AlertTriangle size={15} />

          Some meters have incomplete historical
          coverage. Rankings are provisional.
        </div>
      )}

      <div className="mdc-chart-note">
        Energy consumption measured in kWh.
      </div>

    </ChartPanel>
  );
});


/* ====================================
   POWER QUALITY WATCHLIST
==================================== */

function Severity({ value }) {

  const severity = [
    "critical",
    "warning",
    "normal",
    "unknown",
    "unavailable",
  ].includes(value)
    ? value
    : "unknown";

  return (
    <span
      className={`mdc-severity mdc-${severity}`}
    >
      <i />
      {severity.toUpperCase()}
    </span>
  );
}


function QualityValue({
  meter,
  parameter,
  digits = 2,
  unit = "",
}) {

  const result = meter.parameters?.[parameter];

  const value = meter[parameter];

  const status = result?.status;

  const className =
    status === "critical"
      ? "mdc-critical"
      : status === "warning"
        ? "mdc-warning"
        : "";

  return (
    <span className={className}>
      {fmt(value, digits)}
      {Number.isFinite(value) ? unit : ""}
    </span>
  );
}


const PowerQualityWatchlist = memo(
  function PowerQualityWatchlist({
    watchlist,
    summary,
    stale,
    onMeterClick,
  }) {

    return (
      <ChartPanel
        title="Power Quality Watchlist"
        subtitle="Worst performing meters first"
        icon={AlertTriangle}
        className="mdc-watchlist-panel"
        stale={stale}
      >

        <div className="mdc-status-summary">

          <div>
            <span>Total</span>
            <strong>
              {summary?.total_meters ?? "—"}
            </strong>
          </div>

          <div>
            <span>Normal</span>
            <strong className="mdc-normal">
              {summary?.normal_meters ?? "—"}
            </strong>
          </div>

          <div>
            <span>Warning</span>
            <strong className="mdc-warning">
              {summary?.warning_meters ?? "—"}
            </strong>
          </div>

          <div>
            <span>Critical</span>
            <strong className="mdc-critical">
              {summary?.critical_meters ?? "—"}
            </strong>
          </div>

          <div>
            <span>Unavailable</span>
            <strong>
              {summary?.unavailable_meters ?? "—"}
            </strong>
          </div>

        </div>


        <div className="mdc-table-scroll">

          <table className="mdc-table">

            <thead>
              <tr>
                <th>Rank</th>
                <th>Meter</th>
                <th>Active Power</th>
                <th>PF</th>
                <th>V THD</th>
                <th>I THD</th>
                <th>V Unbalance</th>
                <th>I Unbalance</th>
                <th>Score</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {(watchlist ?? []).map(meter => (

                <tr key={meter.device_id}>

                  <td>#{meter.rank}</td>

                  <td>
                    <button
                      className="mdc-meter-link"
                      onClick={() =>
                        onMeterClick?.(meter)
                      }
                    >
                      <strong>
                        {meter.device_name}
                      </strong>

                      <small>
                        {meter.device_id}
                      </small>
                    </button>
                  </td>

                  <td>
                    {fmt(meter.active_power)} kW
                  </td>

                  <td>
                    <QualityValue
                      meter={meter}
                      parameter="power_factor"
                      digits={3}
                    />
                  </td>

                  <td>
                    <QualityValue
                      meter={meter}
                      parameter="voltage_thd"
                      unit="%"
                    />
                  </td>

                  <td>
                    <QualityValue
                      meter={meter}
                      parameter="current_thd"
                      unit="%"
                    />
                  </td>

                  <td>
                    <QualityValue
                      meter={meter}
                      parameter="voltage_unbalance"
                      unit="%"
                    />
                  </td>

                  <td>
                    <QualityValue
                      meter={meter}
                      parameter="current_unbalance"
                      unit="%"
                    />
                  </td>

                  <td>
                    <div className="mdc-score">

                      <strong>
                        {fmt(meter.severity_score)}
                      </strong>

                      <div className="mdc-score-track">

                        <div
                          className={
                            `mdc-score-fill ${
                              meter.severity === "critical"
                                ? "mdc-score-red"
                                : meter.severity === "warning"
                                  ? "mdc-score-orange"
                                  : ""
                            }`
                          }
                          style={{
                            width: `${
                              Number.isFinite(
                                meter.severity_score
                              )
                                ? Math.min(
                                    100,
                                    Math.max(
                                      0,
                                      meter.severity_score
                                    )
                                  )
                                : 0
                            }%`,
                          }}
                        />

                      </div>

                    </div>
                  </td>

                  <td>
                    <Severity
                      value={meter.severity}
                    />
                  </td>

                </tr>

              ))}


              {!watchlist?.length && (
                <tr>
                  <td
                    colSpan={10}
                    className="mdc-table-empty"
                  >
                    No power quality ranking data
                    available.
                  </td>
                </tr>
              )}

            </tbody>

          </table>

        </div>

        <div className="mdc-chart-note">
          Screening thresholds and weighted severity
          scores are not electrical compliance
          certification.
        </div>

      </ChartPanel>
    );
  }
);


/* ====================================
   MAIN COMPONENT
==================================== */

export default function MasterDashboardCharts({
  data,
  onMeterClick,
}) {

  return (
    <div className="mdc-dashboard">

      <div className="mdc-section-heading">

        <BarChart3 size={21} />

        <div>
          <h2>Energy Analytics</h2>
          <p>
            Demand, distribution and power quality
          </p>
        </div>

      </div>

      <div className="mdc-grid">

        <DemandChart
          demand={data.demand}
          settings={data.contractSettings}
          stale={!!data.errors?.masterDashboard}
        />

        <GroupLoadChart
          groups={data.groups}
          summary={data.groupSummary}
          stale={!!data.errors?.groupAnalytics}
        />

        <TopConsumersChart
          consumers={data.topConsumers}
          stale={!!data.errors?.groupAnalytics}
        />

        <PowerQualityWatchlist
          watchlist={data.watchlist}
          summary={data.rankingSummary}
          stale={!!data.errors?.powerQualityRanking}
          onMeterClick={onMeterClick}
        />

      </div>

    </div>
  );
}
