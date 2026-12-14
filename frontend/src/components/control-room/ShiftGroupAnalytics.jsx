
import {
  Network,
  RefreshCw,
  Zap,
  AlertTriangle,
  ChartNoAxesColumnIncreasing,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

import "../../styles/shift-group-analytics.css";


function formatNumber(value, digits = 2) {

  if (!Number.isFinite(value)) {
    return "—";
  }

  return value.toLocaleString("en-IN", {
    maximumFractionDigits: digits,
  });
}


function EnergyMetric({
  label,
  value,
  unit = "kWh",
  color = "",
}) {

  return (

    <div className="sga-metric">

      <span>{label}</span>

      <div className={`sga-metric-value ${color}`}>

        <strong>
          {formatNumber(value)}
        </strong>

        <small>{unit}</small>

      </div>

    </div>

  );
}


function QualityIndicator({ quality }) {

  return (

    <span
      className={`sga-quality ${quality || "unavailable"}`}
    >

      <i />

      {quality === "good"
        ? "Good"
        : quality === "partial"
        ? "Provisional"
        : "Unavailable"}

    </span>

  );
}


function EnergyTooltip({ active, payload }) {

  if (!active || !payload?.length) {
    return null;
  }

  const group = payload[0].payload;

  return (

    <div className="sga-tooltip">

      <strong>{group.group_name}</strong>

      <p>
        Consumption:{" "}
        {formatNumber(group.consumption_kwh)} kWh
      </p>

      <p>
        Coverage:{" "}
        {formatNumber(group.coverage_percent)}%
      </p>

      <QualityIndicator
        quality={group.consumption_quality}
      />

    </div>

  );
}


export default function ShiftGroupAnalytics({
  data,
  onMeterClick,
}) {

  const {
    summary,
    groups,
    topConsumers,
    loading,
    refreshing,
    error,
    refresh,
    shift,
  } = data;

  const chartData = groups.filter(
    (group) =>
      Number.isFinite(group.consumption_kwh)
  );

  const highestConsumption = Math.max(
    0,

    ...topConsumers.map(
      (group) => group.consumption_kwh || 0
    )
  );

  return (

    <section className="sga-section">

      <div className="sga-header">

        <div className="sga-heading">

          <Network size={19} />

          <div>

            <h2>Shift Group Analytics</h2>

            <span>
              {shift?.shift_name || "No shift selected"}
              {" · "}
              {shift?.shift_date || "—"}
            </span>

          </div>

        </div>

        <button
          type="button"
          className="sga-refresh"
          onClick={refresh}
          disabled={refreshing || !shift}
        >

          <RefreshCw
            size={15}
            className={
              refreshing ? "sga-spinning" : ""
            }
          />

          Refresh

        </button>

      </div>

      {loading && (
        <div className="sga-message">
          Loading shift group analytics...
        </div>
      )}

      {error && (

        <div className="sga-warning">

          <AlertTriangle size={17} />

          <span>
            Group analytics refresh failed.
            Retained values may be stale.
            {" "}
            {String(error)}
          </span>

        </div>

      )}

      {!loading && !error && !summary && (

        <div className="sga-message">
          No group analytics available.
        </div>

      )}

      {summary && (

        <>

          <div className="sga-metrics">

            <EnergyMetric
              label="Main Consumption"
              value={summary.main_consumption?.value}
              color="blue"
            />

            <EnergyMetric
              label="Total Group Consumption"
              value={
                summary.total_group_consumption_kwh
              }
              color="green"
            />

            <EnergyMetric
              label="Unaccounted Energy"
              value={summary.unaccounted_energy_kwh}
              color="amber"
            />

            <EnergyMetric
              label="Main Meter Coverage"
              value={
                summary.main_consumption?.coverage_percent
              }
              unit="%"
            />

            <EnergyMetric
              label="Available Groups"
              value={summary.available_groups}
              unit={`/ ${summary.total_groups}`}
            />

          </div>

          <div className="sga-chart-grid">

            <div className="sga-panel">

              <div className="sga-panel-heading">

                <Zap size={17} />

                <h3>Group Energy Consumption</h3>

              </div>

              {chartData.length ? (

                <div className="sga-chart">

                  <ResponsiveContainer
                    width="100%"
                    height="100%"
                  >

                    <BarChart data={chartData}>

                      <CartesianGrid
                        stroke="#29445f"
                        strokeDasharray="3 3"
                        vertical={false}
                      />

                      <XAxis
                        dataKey="group_name"
                        tick={{
                          fill: "#94a3b8",
                          fontSize: 11,
                        }}
                        interval="preserveStartEnd"
                      />

                      <YAxis
                        tick={{
                          fill: "#94a3b8",
                          fontSize: 11,
                        }}
                        unit=" kWh"
                      />

                      <Tooltip
                        content={<EnergyTooltip />}
                        cursor={{
                          fill: "rgba(148,163,184,0.08)",
                        }}
                      />

                      <Bar
                        dataKey="consumption_kwh"
                        radius={[4, 4, 0, 0]}
                        maxBarSize={48}
                        isAnimationActive={false}
                      >

                        {chartData.map((group) => (

                          <Cell
                            key={group.device_id}
                            fill={
                              group.consumption_quality
                                === "good"
                                ? "#38bdf8"
                                : "#eab308"
                            }
                          />

                        ))}

                      </Bar>

                    </BarChart>

                  </ResponsiveContainer>

                </div>

              ) : (

                <div className="sga-message">
                  No valid group consumption readings.
                </div>

              )}

              <div className="sga-legend">

                <span>
                  <i className="good" />
                  Good coverage
                </span>

                <span>
                  <i className="partial" />
                  Provisional
                </span>

              </div>

            </div>

            <div className="sga-panel">

              <div className="sga-panel-heading">

                <ChartNoAxesColumnIncreasing
                  size={17}
                />

                <h3>Top Energy Consumers</h3>

              </div>

              <div className="sga-ranking">

                {topConsumers.map((group) => {

                  const width =
                    highestConsumption > 0
                      ? (
                          group.consumption_kwh /
                          highestConsumption
                        ) * 100
                      : 0;

                  return (

                    <button
                      type="button"
                      key={group.device_id}
                      className="sga-ranking-item"
                      disabled={!onMeterClick}
                      onClick={() =>
                        onMeterClick?.(group)
                      }
                    >

                      <div className="sga-ranking-heading">

                        <span>
                          #{group.rank}
                          {" "}
                          {group.group_name}
                        </span>

                        <strong>
                          {formatNumber(
                            group.consumption_kwh
                          )} kWh
                        </strong>

                      </div>

                      <div className="sga-progress">

                        <div
                          className={
                            group.consumption_quality
                              === "good"
                              ? "good"
                              : "partial"
                          }
                          style={{
                            width: `${width}%`,
                          }}
                        />

                      </div>

                      <div className="sga-ranking-footer">

                        <span>
                          Coverage:{" "}
                          {formatNumber(
                            group.coverage_percent
                          )}%
                        </span>

                        <QualityIndicator
                          quality={
                            group.consumption_quality
                          }
                        />

                      </div>

                    </button>

                  );

                })}

                {!topConsumers.length && (

                  <div className="sga-message">
                    No consumers available for ranking.
                  </div>

                )}

              </div>

            </div>

          </div>

          <div className="sga-panel">

            <div className="sga-panel-heading">

              <Network size={17} />

              <h3>Group Consumption Details</h3>

            </div>

            <div className="sga-table-wrapper">

              <table className="sga-table">

                <thead>

                  <tr>
                    <th>Group</th>
                    <th>Consumption</th>
                    <th>Energy Share</th>
                    <th>Coverage</th>
                    <th>Quality</th>
                  </tr>

                </thead>

                <tbody>

                  {groups.map((group) => (

                    <tr key={group.device_id}>

                      <td>

                        <button
                          type="button"
                          className="sga-meter-link"
                          disabled={!onMeterClick}
                          onClick={() =>
                            onMeterClick?.(group)
                          }
                        >
                          {group.group_name}
                        </button>

                      </td>

                      <td>
                        {formatNumber(
                          group.consumption_kwh
                        )} kWh
                      </td>

                      <td>
                        {formatNumber(
                          group.energy_share_percent
                        )}%
                      </td>

                      <td>
                        {formatNumber(
                          group.coverage_percent
                        )}%
                      </td>

                      <td>

                        <QualityIndicator
                          quality={
                            group.consumption_quality
                          }
                        />

                      </td>

                    </tr>

                  ))}

                </tbody>

              </table>

              {!groups.length && (

                <div className="sga-message">
                  No child meters configured.
                </div>

              )}

            </div>

          </div>

          {summary.ranking_provisional && (

            <div className="sga-warning">

              <AlertTriangle size={17} />

              <span>
                Ranking is provisional because the
                shift is active or group energy
                history is incomplete.
              </span>

            </div>

          )}

        </>

      )}

    </section>

  );
}
