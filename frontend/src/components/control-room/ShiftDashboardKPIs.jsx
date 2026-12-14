
import {
  Zap,
  Gauge,
  Activity,
  Factory,
  Leaf,
  Calculator,
  Percent,
  Database,
} from "lucide-react";


function formatValue(value) {

  return Number.isFinite(value)

    ? value.toLocaleString("en-IN", {
        maximumFractionDigits: 2,
      })

    : "—";
}


function MetricCard({
  label,
  value,
  unit,
  icon: Icon,
  color,
}) {

  return (

    <article className="ps-kpi">

      <Icon size={26} style={{ color }} />

      <div>

        <span>{label}</span>

        <strong>

          {formatValue(value)}

          {Number.isFinite(value) && (
            <small> {unit}</small>
          )}

        </strong>

      </div>

    </article>

  );
}


export default function ShiftDashboardKPIs({
  data,
}) {

  const consumption = data.consumption;

  const demand = data.demand;

  const performance = data.performance;


  const metrics = [

    {
      label: "Shift Consumption",
      value: consumption?.value,
      unit: "kWh",
      icon: Zap,
      color: "#38bdf8",
    },

    {
      label: "Maximum Demand",
      value: demand?.maximum?.value,
      unit: "kW",
      icon: Gauge,
      color: "#f59e0b",
    },

    {
      label: "Minimum Demand",
      value: demand?.minimum?.value,
      unit: "kW",
      icon: Gauge,
      color: "#a78bfa",
    },

    {
      label: "Average Demand",
      value: demand?.average,
      unit: "kW",
      icon: Activity,
      color: "#38bdf8",
    },

    {
      label: "Shift Production",
      value: performance?.production_mt,
      unit: "MT",
      icon: Factory,
      color: "#2dd4bf",
    },

    {
      label: "Energy Saved",
      value: performance?.energy_saved_kwh,
      unit: "kWh",
      icon: Leaf,
      color:
        performance?.energy_saved_kwh < 0
          ? "#f87171"
          : "#4ade80",
    },

    {
      label: "Specific Energy",
      value: performance?.specific_energy_kwh_per_mt,
      unit: "kWh/MT",
      icon: Calculator,
      color: "#38bdf8",
    },

    {
      label: "Energy Savings",
      value: performance?.energy_savings_percent,
      unit: "%",
      icon: Percent,
      color:
        performance?.energy_savings_percent < 0
          ? "#f87171"
          : "#4ade80",
    },

    {
      label: "Data Coverage",
      value: consumption?.coverage_percent,
      unit: "%",
      icon: Database,
      color:
        consumption?.coverage_percent >= 95
          ? "#4ade80"
          : "#f59e0b",
    },

  ];


  return (

    <section className="ps-kpi-section">

      <div className="ps-kpi-header">

        <h2>Shift Analytics</h2>

        <button
          type="button"
          onClick={data.refresh}
          disabled={data.refreshing || !data.shift}
        >

          {data.refreshing
            ? "Refreshing..."
            : "Refresh"}

        </button>

      </div>

      {data.loading && (
        <p className="ps-note">
          Loading shift analytics...
        </p>
      )}

      {data.error && (
  <p className="ps-warning">
    Shift analytics error: {String(data.error)}
  </p>
)}

      <div className="ps-kpi-grid">

        {metrics.map(metric => (

          <MetricCard
            key={metric.label}
            {...metric}
          />

        ))}

      </div>

      {data.consumption?.quality === "partial" && (
  <div className="ps-warning">

    <strong>
      Provisional shift calculations
    </strong>

    <p>
      Energy history is incomplete.
      Consumption and efficiency calculations
      are based on recorded energy only.
    </p>

    <p>
      Average demand is calculated over valid
      recorded intervals.
    </p>

    <p>
      At least 95% coverage is required for
      reliable final reporting.
    </p>

  </div>
)}

    </section>

  );
}
