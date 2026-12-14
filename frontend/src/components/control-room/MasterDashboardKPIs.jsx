
import { memo, useState } from "react";

import {
  Zap,
  Activity,
  Gauge,
  Clock,
  CalendarDays,
  TrendingUp,
  Settings,
  RefreshCw,
  AlertTriangle,
} from "lucide-react";

import ContractDemandModal from "./ContractDemandModal";

import "../../styles/master-dashboard.css";


function formatValue(value, digits = 2) {
  if (!Number.isFinite(value)) return "—";

  return value.toLocaleString("en-IN", {
    maximumFractionDigits: digits,
  });
}


function getValue(data) {
  if (typeof data === "number") return data;

  return data?.value ?? null;
}


function getConsumptionNote(data) {
  if (!data || !Number.isFinite(data.value)) {
    return "Data unavailable";
  }

  if (data.quality === "partial") {
    return `Partial · ${formatValue(data.coverage, 1)}% coverage`;
  }

  if (data.quality === "good") {
    return "Recorded consumption";
  }

  return "Data quality unavailable";
}


function getDemandNote(data) {
  if (!Number.isFinite(getValue(data))) {
    return "Insufficient recorded data";
  }

  if (data?.timestamp) {
    const date = new Date(data.timestamp);

    if (!Number.isNaN(date.getTime())) {
      return date.toLocaleString("en-IN", {
        timeZone: "Asia/Kolkata",
        day: "2-digit",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });
    }
  }

  return "15-minute demand";
}


const MetricCard = memo(function MetricCard({
  title,
  value,
  unit,
  icon: Icon,
  tone = "blue",
  note,
  digits = 2,
  partial = false,
  stale = false,
  loading = false,
}) {
  const available = Number.isFinite(value);

  return (
    <article className={`md-kpi md-${tone}`}>

      <div className="md-kpi-heading">

        <span>{title}</span>

        <div className="md-kpi-icon">
          {Icon && <Icon size={19} />}
        </div>

      </div>

      <div className="md-kpi-value">
        <strong>
          {loading && !available
            ? "..."
            : formatValue(value, digits)}
        </strong>

        {available && unit && <small>{unit}</small>}
      </div>

      <div
        className={`md-kpi-note ${
          partial || stale ? "md-warning-text" : ""
        }`}
      >
        {(partial || stale) && (
          <AlertTriangle size={12} />
        )}

        <span>
          {stale
            ? "Stale · last received value"
            : loading && !available
              ? "Loading readings"
              : note}
        </span>
      </div>

    </article>
  );
});


function MetricSection({
  title,
  subtitle,
  icon: Icon,
  children,
  action,
}) {
  return (
    <section className="md-section">

      <div className="md-section-header">

        <div className="md-section-title">

          <Icon size={19} />

          <div>
            <h2>{title}</h2>
            <p>{subtitle}</p>
          </div>

        </div>

        {action}

      </div>

      <div className="md-kpi-grid">
        {children}
      </div>

    </section>
  );
}


export default function MasterDashboardKPIs({ data }) {

  const [settingsOpen, setSettingsOpen] =
    useState(false);

  const consumption = data.consumption;
  const demand = data.demand;
  const quality = data.quality;

  const settings =
    data.contractSettings ??
    demand?.settings;

  const contractStatus =
    demand?.contract_status?.status;

  const demandTone =
    contractStatus === "critical" ||
    contractStatus === "limit_reached"
      ? "red"
      : contractStatus === "warning"
        ? "orange"
        : "teal";

  const consumptionMetrics = [
    {
      title: "Today",
      key: "today",
      icon: Zap,
    },
    {
      title: "Yesterday",
      key: "yesterday",
      icon: CalendarDays,
    },
    {
      title: "This Hour",
      key: "this_hour",
      icon: Clock,
    },
    {
      title: "Last Hour",
      key: "last_hour",
      icon: Clock,
    },
    {
      title: "This Month",
      key: "this_month",
      icon: CalendarDays,
    },
    {
      title: "Last Month",
      key: "last_month",
      icon: CalendarDays,
    },
  ];

  const qualityMetrics = [
    {
      title: "Plant Load",
      value: quality?.plant_load,
      unit: "kW",
      icon: Activity,
      tone: "blue",
      note: "Selected main meter",
    },
    {
      title: "Average PF",
      value: quality?.average_pf,
      unit: "",
      icon: Gauge,
      tone: "teal",
      digits: 3,
      note: "Average of valid meter readings",
    },
    {
      title: "Lowest PF",
      value: quality?.lowest_pf,
      unit: "",
      icon: Gauge,
      tone: "orange",
      digits: 3,
      note: "Lowest valid power factor",
    },
    {
      title: "Voltage THD",
      value: quality?.voltage_thd,
      unit: "%",
      icon: Activity,
      tone: "purple",
      note: "Average voltage distortion",
    },
    {
      title: "Current THD",
      value: quality?.current_thd,
      unit: "%",
      icon: Activity,
      tone: "purple",
      note: "Average current distortion",
    },
    {
      title: "Voltage Unbalance",
      value: quality?.voltage_unbalance,
      unit: "%",
      icon: Activity,
      tone: "orange",
      note: "Average meter unbalance",
    },
  ];


  return (
    <div className="md-dashboard">

      <div className="md-toolbar">

        <div>
          <h2>Master Dashboard</h2>

          <p>
            Main meter:{" "}
            {data.mainMeter?.device_name ??
              "Not selected"}

            {data.mainMeterEndpointId
              ? ` · ${data.mainMeterEndpointId}`
              : ""}
          </p>
        </div>

        <button
          className="md-button"
          onClick={data.refreshAll}
          disabled={data.refreshing}
        >
          <RefreshCw
            size={16}
            className={
              data.refreshing ? "md-spin" : ""
            }
          />

          Refresh
        </button>

      </div>

      {!data.mainMeterDatabaseId && (
        <div className="md-message">
          Select a meter hierarchy to display analytics.
        </div>
      )}

      {data.hasError && (
        <div className="md-message md-error-message">
          <AlertTriangle size={16} />
          Some analytics are unavailable or stale.
        </div>
      )}


      {/* CONSUMPTION */}

      <MetricSection
        title="Consumption Analytics"
        subtitle="Recorded active energy consumption"
        icon={Zap}
      >
        {consumptionMetrics.map(metric => {
          const reading = consumption?.[metric.key];

          return (
            <MetricCard
              key={metric.key}
              title={metric.title}
              value={reading?.value}
              unit="kWh"
              icon={metric.icon}
              tone="blue"
              note={getConsumptionNote(reading)}
              partial={reading?.quality === "partial"}
              stale={!!data.errors?.masterDashboard}
              loading={data.loading}
            />
          );
        })}
      </MetricSection>


      {/* MAXIMUM DEMAND */}

      <MetricSection
        title="Maximum Demand"
        subtitle="Calculated using 15-minute energy blocks"
        icon={Gauge}
        action={
          <button
            className="md-button"
            disabled={
              !data.mainMeterDatabaseId ||
              !data.contractSettings ||
              !!data.errors?.demandSettings
            }
            onClick={() => setSettingsOpen(true)}
          >
            <Settings size={16} />
            Contract Settings
          </button>
        }
      >

        <MetricCard
          title="Current Demand"
          value={getValue(demand?.current_demand)}
          unit="kW"
          icon={Gauge}
          tone="teal"
          note="Current block estimate"
          stale={!!data.errors?.masterDashboard}
          loading={data.loading}
        />

        <MetricCard
          title="Last Block"
          value={getValue(demand?.last_block)}
          unit="kW"
          icon={Clock}
          tone="teal"
          note="Previous completed block"
          stale={!!data.errors?.masterDashboard}
          loading={data.loading}
        />

        <MetricCard
          title="MD Today"
          value={getValue(demand?.md_today)}
          unit="kW"
          icon={TrendingUp}
          tone="orange"
          note={getDemandNote(demand?.md_today)}
          stale={!!data.errors?.masterDashboard}
          loading={data.loading}
        />

        <MetricCard
          title="MD This Month"
          value={getValue(demand?.md_this_month)}
          unit="kW"
          icon={TrendingUp}
          tone="orange"
          note={getDemandNote(demand?.md_this_month)}
          stale={!!data.errors?.masterDashboard}
          loading={data.loading}
        />

        <MetricCard
          title="Contract Demand"
          value={settings?.contract_demand}
          unit="kW"
          icon={Settings}
          tone="purple"
          note={
            settings?.configured
              ? "Configured contract limit"
              : "Configuration required"
          }
          stale={!!data.errors?.demandSettings}
          loading={data.loading}
        />

        <MetricCard
          title="MD vs Contract"
          value={getValue(demand?.md_vs_contract)}
          unit="%"
          icon={Gauge}
          tone={demandTone}
          note={
            contractStatus
              ?.replaceAll("_", " ")
              ?.toUpperCase() ??
            "Contract utilization"
          }
          stale={!!data.errors?.masterDashboard}
          loading={data.loading}
        />

      </MetricSection>


      {/* POWER QUALITY */}

      <MetricSection
        title="Power Quality"
        subtitle={`Online meters: ${
          quality?.online_meters ?? "—"
        } / ${quality?.total_meters ?? "—"}`}
        icon={Activity}
      >
        {qualityMetrics.map(metric => (
          <MetricCard
            key={metric.title}
            {...metric}
            stale={!!data.errors?.powerQuality}
            loading={data.loading}
          />
        ))}
      </MetricSection>


      {settingsOpen && data.mainMeterDatabaseId && (
        <ContractDemandModal
          key={data.mainMeterDatabaseId}
          settings={settings}
          meterName={data.mainMeter?.device_name}
          meterId={data.mainMeterEndpointId}
          onSave={data.saveDemandSettings}
          onDelete={data.deleteDemandSettings}
          onClose={() => setSettingsOpen(false)}
        />
      )}

    </div>
  );
}
