
import {
  useEffect,
  useRef,
  useState,
} from "react";

import {
  ChartNoAxesCombined,
  Search,
  Download,
  CalendarDays,
  RefreshCw,
} from "lucide-react";

import { historyApi } from "../api/historyApi";
import { dashboardApi } from "../api/dashboardApi";

import HistoricalChart from
  "../components/charts/HistoricalChart";

import HistoricalSummary from
  "../components/charts/HistoricalSummary";

import "../styles/history.css";

const INTERVALS = [
  ["1m", "1 minute"],
  ["5m", "5 minutes"],
  ["15m", "15 minutes"],
  ["30m", "30 minutes"],
  ["1h", "1 hour"],
  ["2h", "2 hours"],
  ["4h", "4 hours"],
  ["1d", "1 day"],
];

function toLocalInput(date) {
  const local = new Date(
    date.getTime() -
    date.getTimezoneOffset() * 60000
  );

  return local.toISOString().slice(0, 16);
}

function getErrorMessage(error) {
  const detail = error.response?.data?.detail;

  return typeof detail === "string"
    ? detail
    : error.message || "Request failed";
}

export default function HistoricalTrends() {
  const [devices, setDevices] = useState([]);
  const [deviceId, setDeviceId] = useState("");

  const [availableParameters, setAvailableParameters] =
    useState([]);

  const [parameterMetadata, setParameterMetadata] =
    useState({});

  const [selectedParameters, setSelectedParameters] =
    useState([]);

  const [startTime, setStartTime] = useState(
    () => toLocalInput(
      new Date(Date.now() - 24 * 60 * 60 * 1000)
    )
  );

  const [endTime, setEndTime] = useState(
    () => toLocalInput(new Date())
  );

  const [interval, setInterval] = useState("5m");
  const [statistic, setStatistic] = useState("avg");

  const [result, setResult] = useState(null);

  const [initialLoading, setInitialLoading] =
    useState(true);

  const [parametersLoading, setParametersLoading] =
    useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const requestId = useRef(0);

  // Load historical devices and dashboard metadata.

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const [deviceResponse, metadataResponse] =
          await Promise.all([
            historyApi.getDevices(),
            dashboardApi.getParameters(),
          ]);

        if (!active) return;

        const list = deviceResponse.devices ?? [];

        setDevices(list);

        setParameterMetadata(
          metadataResponse.parameters ?? {}
        );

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

    initialize();

    return () => {
      active = false;
      requestId.current += 1;
    };
  }, []);

  // Load supported parameters whenever the meter changes.

  useEffect(() => {
    if (!deviceId) return;

    let active = true;

    requestId.current += 1;

    setLoading(false);
    setParametersLoading(true);
    setResult(null);
    setError("");
    setAvailableParameters([]);
    setSelectedParameters([]);

    async function loadParameters() {
      try {
        const response =
          await historyApi.getParameters(deviceId);

        if (!active) return;

        const parameters = response.parameters ?? [];

        setAvailableParameters(parameters);

        const preferred = [
          "voltage_l1",
          "voltage_l2",
          "voltage_l3",
        ].filter((name) =>
          parameters.some((item) => item.name === name)
        );

        setSelectedParameters(
          preferred.length
            ? preferred
            : parameters.slice(0, 1).map(
                (item) => item.name
              )
        );

      } catch (error) {
        if (active) {
          setError(getErrorMessage(error));
        }

      } finally {
        if (active) {
          setParametersLoading(false);
        }
      }
    }

    loadParameters();

    return () => {
      active = false;
    };
  }, [deviceId]);

  const metadata = Object.fromEntries(
    availableParameters.map((parameter) => [
      parameter.name,
      {
        ...parameterMetadata[parameter.name],
        ...parameter,
      },
    ])
  );

  function selectParameter(name) {
    setError("");

    if (selectedParameters.includes(name)) {
      setSelectedParameters((previous) =>
        previous.filter((item) => item !== name)
      );

      return;
    }

    if (selectedParameters.length >= 6) {
      setError("Select a maximum of six parameters.");
      return;
    }

    const next = [...selectedParameters, name];

    const units = new Set(
      next.map((item) => metadata[item]?.unit ?? "")
    );

    if (units.size > 2) {
      setError(
        "Select parameters with a maximum of two units."
      );

      return;
    }

    setSelectedParameters(next);
  }

  function applyPreset(hours, aggregation) {
    const end = new Date();

    const start = new Date(
      end.getTime() - hours * 60 * 60 * 1000
    );

    setStartTime(toLocalInput(start));
    setEndTime(toLocalInput(end));
    setInterval(aggregation);
  }

  function validateFilters(maxDays = 366) {
    if (!deviceId) {
      throw new Error("Select an energy meter.");
    }

    if (!selectedParameters.length) {
      throw new Error(
        "Select at least one measurement parameter."
      );
    }

    const start = new Date(startTime);
    const end = new Date(endTime);

    if (
      !Number.isFinite(start.getTime()) ||
      !Number.isFinite(end.getTime()) ||
      start >= end
    ) {
      throw new Error("Invalid date range.");
    }

    if (
      end.getTime() - start.getTime() >
      maxDays * 24 * 60 * 60 * 1000
    ) {
      throw new Error(
        `Maximum date range is ${maxDays} days.`
      );
    }

    return {
      deviceId,
      parameters: [...selectedParameters],
      startTime: start.toISOString(),
      endTime: end.toISOString(),
      interval,
    };
  }

  async function loadHistoricalData() {
    let filters;

    try {
      filters = validateFilters();
    } catch (error) {
      setError(error.message);
      return;
    }

    const currentRequest = ++requestId.current;

    setLoading(true);
    setError("");
    setResult(null);

    try {
      const [trends, summary] = await Promise.all([
        historyApi.getTrends(filters),
        historyApi.getSummary(filters),
      ]);

      if (currentRequest !== requestId.current) {
        return;
      }

      setResult({
        trends,
        summary,
        filters,
        metadata,
      });

    } catch (error) {
      if (currentRequest === requestId.current) {
        setError(getErrorMessage(error));
      }

    } finally {
      if (currentRequest === requestId.current) {
        setLoading(false);
      }
    }
  }

  function exportData() {
    try {
      const filters = validateFilters(31);

      historyApi.exportCSV({
        ...filters,
        includeQuality: true,
      });

    } catch (error) {
      setError(error.message);
    }
  }

  const controlsDisabled =
    initialLoading || parametersLoading || loading;

  return (
    <div className="page historical-page">

      <div className="page-heading">

        <div>
          <h1>Historical Trends</h1>
          <p>
            Analyze stored electrical measurements
          </p>
        </div>

        <button
          className="primary-button"
          onClick={exportData}
          disabled={controlsDisabled}
        >
          <Download size={17} />
          Export CSV
        </button>

      </div>

      <section className="history-filter-panel">

        <div className="history-filter-heading">
          <CalendarDays size={20} />
          <h2>Analysis Configuration</h2>
        </div>

        <div className="history-filter-grid">

          <label className="history-field">

            <span>Energy meter</span>

            <select
              value={deviceId}
              disabled={controlsDisabled}
              onChange={(event) =>
                setDeviceId(event.target.value)
              }
            >

              <option value="">Select meter</option>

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

          <label className="history-field">

            <span>Aggregation interval</span>

            <select
              value={interval}
              disabled={loading}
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

          <label className="history-field">

            <span>Start date and time (local)</span>

            <input
              type="datetime-local"
              value={startTime}
              disabled={loading}
              onChange={(event) =>
                setStartTime(event.target.value)
              }
            />

          </label>

          <label className="history-field">

            <span>End date and time (local)</span>

            <input
              type="datetime-local"
              value={endTime}
              disabled={loading}
              onChange={(event) =>
                setEndTime(event.target.value)
              }
            />

          </label>

        </div>

        <div className="history-presets">

          {[
            ["Last hour", 1, "1m"],
            ["Last 6 hours", 6, "5m"],
            ["Last 24 hours", 24, "5m"],
            ["Last 7 days", 168, "1h"],
            ["Last 30 days", 720, "4h"],
          ].map(([label, hours, aggregation]) => (
            <button
              key={label}
              disabled={loading}
              onClick={() =>
                applyPreset(hours, aggregation)
              }
            >
              {label}
            </button>
          ))}

        </div>

        <div className="parameter-selection-heading">

          <h3>Measurement Parameters</h3>

          <span>
            {selectedParameters.length}/6 selected
            {" · "}
            {availableParameters.length} available
          </span>

        </div>

        {parametersLoading && (
          <p>Loading supported parameters...</p>
        )}

        <div className="history-parameter-grid">

          {availableParameters.map((parameter) => (
            <label
              key={parameter.name}
              className={`history-parameter-option ${
                selectedParameters.includes(parameter.name)
                  ? "selected"
                  : ""
              }`}
            >

              <input
                type="checkbox"
                disabled={controlsDisabled}
                checked={selectedParameters.includes(
                  parameter.name
                )}
                onChange={() =>
                  selectParameter(parameter.name)
                }
              />

              <span>
                {
                  metadata[parameter.name]?.label ??
                  parameter.name.replaceAll("_", " ")
                }
              </span>

              <small>{parameter.unit}</small>

            </label>
          ))}

        </div>

        {error && (
          <div className="meter-warning" role="alert">
            {error}
          </div>
        )}

        <div className="history-actions">

          <button
            className="primary-button"
            disabled={controlsDisabled}
            onClick={loadHistoricalData}
          >
            {loading
              ? <RefreshCw size={17} className="spinning" />
              : <Search size={17} />}

            {loading
              ? "Loading historical data..."
              : "Apply Filters"}
          </button>

        </div>

      </section>

      {result && (
        <>

          <section className="overview-panel">

            <div className="panel-heading">

              <div>
                <h2>Historical Measurement Trends</h2>

                <p className="history-result-caption">
                  {result.trends.total_points} data points
                  {" · "}
                  {result.filters.interval} interval
                  {" · IST"}
                </p>
              </div>

              <select
                className="statistic-select"
                value={statistic}
                onChange={(event) =>
                  setStatistic(event.target.value)
                }
              >
                <option value="avg">Average</option>
                <option value="min">Minimum</option>
                <option value="max">Maximum</option>
              </select>

            </div>

            <HistoricalChart
              points={result.trends.points ?? []}
              parameters={result.filters.parameters}
              metadata={result.metadata}
              statistic={statistic}
            />

          </section>

          <HistoricalSummary
            summary={result.summary.summary ?? {}}
            metadata={result.metadata}
          />

        </>
      )}

      {!result && !loading && (
        <section className="overview-panel">

          <div className="empty-state">
            <ChartNoAxesCombined size={45} />

            <h3>Historical Data Analysis</h3>

            <p>
              Select measurements and apply filters
              to generate historical graphs.
            </p>
          </div>

        </section>
      )}

    </div>
  );
}
