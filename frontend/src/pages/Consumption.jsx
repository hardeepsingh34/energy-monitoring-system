
import {
  useEffect,
  useState,
} from "react";

import {
  Zap,
  Activity,
  IndianRupee,
  Database,
  CalendarDays,
  RefreshCw,
  AlertTriangle,
  Search,
} from "lucide-react";

import { historyApi } from "../api/historyApi";
import { consumptionApi } from "../api/consumptionApi";

import ConsumptionChart from
  "../components/charts/ConsumptionChart";

import "../styles/consumption.css";

const INTERVALS = [
  ["hour", "Hourly"],
  ["day", "Daily"],
  ["week", "Weekly"],
  ["month", "Monthly"],
  ["year", "Yearly"],
];

function toISTInput(date) {
  const shifted = new Date(
    date.getTime() + 330 * 60000
  );

  return shifted.toISOString().slice(0, 16);
}

function getTodayStart() {
  return `${toISTInput(new Date()).slice(0, 10)}T00:00`;
}

function formatNumber(value, decimals = 6) {
  if (!Number.isFinite(value)) {
    return "--";
  }

  return value.toLocaleString("en-IN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  return typeof detail === "string"
    ? detail
    : error.message || "Request failed";
}

function ConsumptionStat({
  icon: Icon,
  label,
  value,
  unit,
  color,
  description,
}) {
  return (
    <div className="consumption-stat">

      <div className={`stat-icon ${color}`}>
        <Icon size={23} />
      </div>

      <span>{label}</span>

      <strong>
        {value}
        <small> {unit}</small>
      </strong>

      <p>{description}</p>

    </div>
  );
}

function QualityPanel({ label, energy }) {
  const valid = energy?.valid_intervals ?? 0;

  const coverage = energy?.coverage_percent;

  const quality = energy?.quality ?? "unavailable";

  return (
    <div className="consumption-quality-card">

      <div className="quality-heading">
        <h3>{label}</h3>

        <span className={`quality-status ${quality}`}>
          {quality}
        </span>
      </div>

      <div className="quality-progress">
        <div
          style={{
            width: `${
              Number.isFinite(coverage)
                ? Math.max(0, Math.min(100, coverage))
                : 0
            }%`,
          }}
        />
      </div>

      <div className="quality-details">

        <span>
          Valid interval percentage
        </span>

        <strong>
          {formatNumber(coverage, 2)}%
        </strong>

        <span>Valid intervals</span>

        <strong>{valid.toLocaleString()}</strong>

        <span>Counter decreases</span>

        <strong>
          {energy?.counter_decreases ?? 0}
        </strong>

      </div>

    </div>
  );
}

export default function Consumption() {
  const [devices, setDevices] = useState([]);
  const [deviceId, setDeviceId] = useState("");

  const [startTime, setStartTime] =
    useState(getTodayStart);

  const [endTime, setEndTime] =
    useState(() => toISTInput(new Date()));

  const [interval, setInterval] =
    useState("hour");

  const [metric, setMetric] =
    useState("both");

  const [tariff, setTariff] =
    useState("8");

  const [result, setResult] =
    useState(null);

  const [initialLoading, setInitialLoading] =
    useState(true);

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState("");

  useEffect(() => {
    let active = true;

    async function loadDevices() {
      try {
        const response =
          await historyApi.getDevices();

        if (!active) return;

        const list = response.devices ?? [];

        setDevices(list);

        const preferred =
          list.find((device) => device.enabled) ??
          list[0];

        if (preferred) {
          setDeviceId(preferred.device_id);
        }

      } catch (error) {
        if (active) {
          setError(getErrorMessage(error));
        }

      } finally {
        if (active) {
          setInitialLoading(false);
        }
      }
    }

    loadDevices();

    return () => {
      active = false;
    };
  }, []);

  function applyPreset(preset) {
    const now = new Date();

    const today = new Date(
      `${getTodayStart()}:00+05:30`
    );

    let start = today;
    let end = now;
    let aggregation = "hour";

    switch (preset) {
      case "yesterday":
        start = new Date(
          today.getTime() - 86400000
        );
        end = today;
        break;

      case "7days":
        start = new Date(
          now.getTime() - 7 * 86400000
        );
        aggregation = "day";
        break;

      case "30days":
        start = new Date(
          now.getTime() - 30 * 86400000
        );
        aggregation = "day";
        break;

      case "year": {
        const year = toISTInput(now).slice(0, 4);

        start = new Date(
          `${year}-01-01T00:00:00+05:30`
        );

        aggregation = "month";
        break;
      }

      default:
        break;
    }

    setStartTime(toISTInput(start));
    setEndTime(toISTInput(end));
    setInterval(aggregation);
    setError("");
  }

  async function loadConsumption() {
    if (!deviceId) {
      setError("Select an energy meter.");
      return;
    }

    // Explicit IST conversion, independent of
    // the browser's configured local timezone.

    const start = new Date(
      `${startTime}:00+05:30`
    );

    const end = new Date(
      `${endTime}:00+05:30`
    );

    if (
      !Number.isFinite(start.getTime()) ||
      !Number.isFinite(end.getTime()) ||
      start >= end
    ) {
      setError("Invalid date range.");
      return;
    }

    if (
      end.getTime() - start.getTime() >
      366 * 86400000
    ) {
      setError(
        "Maximum consumption range is 366 days."
      );
      return;
    }

    const filters = {
      deviceId,
      startTime: start.toISOString(),
      endTime: end.toISOString(),
      interval,
      timezone: "Asia/Kolkata",
    };

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const [summary, trends] =
        await Promise.all([
          consumptionApi.getConsumption(filters),
          consumptionApi.getTrends(filters),
        ]);

      setResult({
        summary,
        trends,
        filters,
      });

    } catch (error) {
      setError(getErrorMessage(error));

    } finally {
      setLoading(false);
    }
  }

  const activeEnergy =
    result?.summary?.active_energy;

  const apparentEnergy =
    result?.summary?.apparent_energy;

  const activeConsumption =
    activeEnergy?.consumption;

  const tariffValue = Number(tariff);

  const validTariff =
    tariff.trim() !== "" &&
    Number.isFinite(tariffValue) &&
    tariffValue >= 0;

  const estimatedCost =
    Number.isFinite(activeConsumption) &&
    validTariff
      ? activeConsumption * tariffValue
      : null;

  const communicationGaps =
    result?.summary?.communication_gaps ?? 0;

  const totalIntervals =
    result?.summary?.total_intervals ?? 0;

  const partialData =
    result &&
    (
      activeEnergy?.quality !== "good" ||
      apparentEnergy?.quality !== "good" ||
      communicationGaps > 0
    );

  const controlsDisabled =
    initialLoading || loading;

  return (
    <div className="page consumption-page">

      <div className="page-heading">
        <div>
          <h1>Energy Consumption</h1>

          <p>
            Electrical energy usage and cost analysis
          </p>
        </div>
      </div>

      <section className="consumption-filter-panel">

        <div className="consumption-filter-heading">
          <CalendarDays size={20} />
          <h2>Consumption Configuration</h2>
        </div>

        <div className="consumption-filter-grid">

          <label className="consumption-field">
            <span>Energy meter</span>

            <select
              value={deviceId}
              disabled={controlsDisabled}
              onChange={(event) => {
                setDeviceId(event.target.value);
                setResult(null);
              }}
            >
              <option value="">
                Select energy meter
              </option>

              {devices.map((device) => (
                <option
                  key={device.device_id}
                  value={device.device_id}
                >
                  {device.model}
                  {" - "}
                  {device.ip_address}
                  {!device.enabled ? " (Disabled)" : ""}
                </option>
              ))}

            </select>
          </label>

          <label className="consumption-field">
            <span>Aggregation</span>

            <select
              value={interval}
              disabled={controlsDisabled}
              onChange={(event) =>
                setInterval(event.target.value)
              }
            >
              {INTERVALS.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>

          <label className="consumption-field">
            <span>Start date and time (IST)</span>

            <input
              type="datetime-local"
              value={startTime}
              disabled={controlsDisabled}
              onChange={(event) =>
                setStartTime(event.target.value)
              }
            />
          </label>

          <label className="consumption-field">
            <span>End date and time (IST)</span>

            <input
              type="datetime-local"
              value={endTime}
              disabled={controlsDisabled}
              onChange={(event) =>
                setEndTime(event.target.value)
              }
            />
          </label>

          <label className="consumption-field">
            <span>Electricity tariff (₹/kWh)</span>

            <input
              type="number"
              min="0"
              step="0.01"
              value={tariff}
              onChange={(event) =>
                setTariff(event.target.value)
              }
            />
          </label>

        </div>

        <div className="consumption-presets">

          {[
            ["Today", "today"],
            ["Yesterday", "yesterday"],
            ["Last 7 days", "7days"],
            ["Last 30 days", "30days"],
            ["This year", "year"],
          ].map(([label, value]) => (
            <button
              key={value}
              disabled={controlsDisabled}
              onClick={() => applyPreset(value)}
            >
              {label}
            </button>
          ))}

        </div>

        {error && (
          <div className="meter-warning" role="alert">
            {error}
          </div>
        )}

        <div className="consumption-actions">

          <button
            className="primary-button"
            disabled={controlsDisabled}
            onClick={loadConsumption}
          >
            {loading
              ? <RefreshCw
                  size={17}
                  className="consumption-spinning"
                />
              : <Search size={17} />
            }

            {loading
              ? "Calculating..."
              : "Calculate Consumption"}
          </button>

        </div>

      </section>

      {result && (
        <>

          <div className="consumption-result-period">
            Results for{" "}
            {toISTInput(
              new Date(result.filters.startTime)
            ).replace("T", " ")}
            {" — "}
            {toISTInput(
              new Date(result.filters.endTime)
            ).replace("T", " ")}
            {" IST"}
          </div>

          {partialData && (
            <div className="consumption-warning">

              <AlertTriangle size={22} />

              <div>
                <strong>Incomplete consumption data</strong>

                <p>
                  Some intervals are unavailable or invalid.
                  Calculated consumption and estimated
                  cost may be lower than actual usage.
                </p>
              </div>

            </div>
          )}

          <div className="consumption-stat-grid">

            <ConsumptionStat
              icon={Zap}
              label="Active energy consumed"
              value={formatNumber(activeConsumption)}
              unit="kWh"
              color="blue"
              description="Measured counter increase"
            />

            <ConsumptionStat
              icon={Activity}
              label="Apparent energy consumed"
              value={formatNumber(
                apparentEnergy?.consumption
              )}
              unit="kVAh"
              color="purple"
              description="Measured counter increase"
            />

            <ConsumptionStat
              icon={IndianRupee}
              label="Estimated electricity cost"
              value={formatNumber(estimatedCost, 2)}
              unit="₹"
              color="green"
              description={
                validTariff
                  ? `At ₹${tariffValue}/kWh`
                  : "Enter a valid tariff"
              }
            />

            <ConsumptionStat
              icon={Database}
              label="Communication gaps"
              value={communicationGaps}
              unit=""
              color="amber"
              description={
                `${totalIntervals} observed intervals`
              }
            />

          </div>

          <section className="overview-panel">

            <div className="panel-heading">

              <div>
                <h2>Energy Consumption Trends</h2>

                <p className="consumption-caption">
                  {result.trends.total_points ?? 0}
                  {" time buckets · "}
                  {result.filters.interval}
                  {" · IST"}
                </p>
              </div>

              <select
                className="consumption-metric-select"
                value={metric}
                onChange={(event) =>
                  setMetric(event.target.value)
                }
              >
                <option value="both">
                  kWh and kVAh
                </option>

                <option value="active">
                  Active energy (kWh)
                </option>

                <option value="apparent">
                  Apparent energy (kVAh)
                </option>
              </select>

            </div>

            <ConsumptionChart
              points={result.trends.points ?? []}
              interval={result.filters.interval}
              metric={metric}
            />

          </section>

          <section className="consumption-quality-grid">

            <QualityPanel
              label="Active Energy Data Quality"
              energy={activeEnergy}
            />

            <QualityPanel
              label="Apparent Energy Data Quality"
              energy={apparentEnergy}
            />

          </section>

          <p className="consumption-disclaimer">
            Cost is an estimate based on recorded active
            energy consumption. Demand charges, taxes,
            fixed charges and time-of-day tariffs are
            not included. Valid interval percentage does
            not represent complete time coverage.
          </p>

        </>
      )}

      {!result && !loading && (
        <section className="overview-panel">
          <div className="empty-state">

            <Zap size={45} />

            <h3>Energy Consumption Analysis</h3>

            <p>
              Select an energy meter and date range
              to calculate consumption.
            </p>

          </div>
        </section>
      )}

    </div>
  );
}
