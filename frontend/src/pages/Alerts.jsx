import { useEffect, useState, useMemo } from "react";

import {
  Bell,
  BellRing,
  AlertTriangle,
  AlertCircle,
  RefreshCw,
  Search,
  CheckCircle2,
  ExternalLink,
  ShieldAlert,
  Clock,
} from "lucide-react";

import { useNavigate } from "react-router-dom";

import { alertApi } from "../api/alertApi";

import "../styles/alert-page.css";


const EMPTY_SUMMARY = {
  total_active: 0,
  critical: 0,
  warning: 0,
  unacknowledged: 0,
  total_history: 0,
};


function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    dateStyle: "medium",
    timeStyle: "medium",
  });
}


function formatValue(value, unit) {
  if (
    value === null ||
    value === undefined ||
    !Number.isFinite(Number(value))
  ) {
    return "Unavailable";
  }

  return `${Number(value).toFixed(3)} ${unit || ""}`;
}


function formatDuration(start, end, now) {
  if (!start) return "—";

  const startTime = new Date(start).getTime();

  const endTime = end
    ? new Date(end).getTime()
    : now;

  const seconds = Math.max(
    0,
    Math.floor((endTime - startTime) / 1000)
  );

  if (!Number.isFinite(seconds)) return "—";

  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const remaining = seconds % 60;

  return [
    days > 0 ? `${days}d` : "",
    hours > 0 ? `${hours}h` : "",
    minutes > 0 ? `${minutes}m` : "",
    `${remaining}s`,
  ].filter(Boolean).join(" ");
}


function SummaryCard({
  label,
  value,
  icon: Icon,
  type,
}) {
  return (
    <div className={`alarm-summary-card ${type}`}>
      <div className="alarm-summary-top">
        <span>{label}</span>

        <div className="alarm-summary-icon">
          <Icon size={21} />
        </div>
      </div>

      <strong>{value}</strong>
    </div>
  );
}


export default function Alerts() {

  const navigate = useNavigate();

  const [summary, setSummary] =
    useState(EMPTY_SUMMARY);

  const [activeAlerts, setActiveAlerts] =
    useState([]);

  const [history, setHistory] =
    useState([]);

  const [tab, setTab] =
    useState("active");

  const [search, setSearch] =
    useState("");

  const [severity, setSeverity] =
    useState("all");

  const [acknowledgment, setAcknowledgment] =
    useState("all");

  const [statusFilter, setStatusFilter] =
    useState("all");

  const [startDate, setStartDate] =
    useState("");

  const [endDate, setEndDate] =
    useState("");

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [busyIds, setBusyIds] =
    useState([]);

  const [refreshKey, setRefreshKey] =
    useState(0);

  const [lastUpdated, setLastUpdated] =
    useState(null);

  const [now, setNow] =
    useState(Date.now());


  // Update alarm duration every second.

  useEffect(() => {

    const timer = setInterval(() => {
      setNow(Date.now());
    }, 1000);

    return () => clearInterval(timer);

  }, []);


  // Automatically refresh alarm data.

  useEffect(() => {

    let cancelled = false;
    let timer;

    async function loadAlerts() {

      try {

        const requests = [
          alertApi.getSummary(),
          alertApi.getActiveAlerts(),
        ];

        if (tab === "history") {
          requests.push(alertApi.getHistory());
        }

        const results = await Promise.all(requests);

        if (cancelled) return;

        setSummary(results[0]);

        setActiveAlerts(
          results[1].alerts || []
        );

        if (results[2]) {
          setHistory(results[2].alerts || []);
        }

        setLastUpdated(new Date());

        setError("");

      } catch (err) {

        if (!cancelled) {
          setError(
            err.message || "Unable to load alarms"
          );
        }

      } finally {

        if (!cancelled) {

          setLoading(false);

          timer = setTimeout(loadAlerts, 2000);
        }
      }
    }

    loadAlerts();

    return () => {
      cancelled = true;
      clearTimeout(timer);
    };

  }, [tab, refreshKey]);


  // Acknowledge an alarm.

  async function handleAcknowledge(alertId) {

    setBusyIds((previous) => [
      ...previous,
      alertId,
    ]);

    try {

      const response =
        await alertApi.acknowledgeAlert(alertId);

      const updated = response.alert;

      const updateAlert = (alert) => {

        if (alert.alert_id !== alertId) {
          return alert;
        }

        return {
          ...alert,
          acknowledged: updated.acknowledged,
          acknowledged_at: updated.acknowledged_at,
          acknowledged_by: updated.acknowledged_by,
        };
      };

      setActiveAlerts((previous) =>
        previous.map(updateAlert)
      );

      setHistory((previous) =>
        previous.map(updateAlert)
      );

      setRefreshKey((previous) => previous + 1);

    } catch (err) {

      setError(
        err.message || "Acknowledgment failed"
      );

    } finally {

      setBusyIds((previous) =>
        previous.filter((id) => id !== alertId)
      );
    }
  }


  // Navigate to the affected meter.

  function viewMeter(deviceId) {

    navigate(
      `/meters?device=${encodeURIComponent(deviceId)}`
    );
  }


  // Filter alarms.

  const filteredAlerts = useMemo(() => {

    const source =
      tab === "active" ? activeAlerts : history;

    const query = search.trim().toLowerCase();

    return source.filter((alert) => {

      const searchable = [
        alert.alert_name,
        alert.device_name,
        alert.ip_address,
        alert.parameter,
        alert.message,
      ].filter(Boolean).join(" ").toLowerCase();

      if (query && !searchable.includes(query)) {
        return false;
      }

      if (
        severity !== "all" &&
        alert.severity !== severity
      ) {
        return false;
      }

      if (
        acknowledgment === "acknowledged" &&
        !alert.acknowledged
      ) {
        return false;
      }

      if (
        acknowledgment === "unacknowledged" &&
        alert.acknowledged
      ) {
        return false;
      }

      if (tab === "history") {

        if (
          statusFilter !== "all" &&
          alert.status !== statusFilter
        ) {
          return false;
        }

        const triggered = new Date(
          alert.triggered_at
        ).getTime();

        if (startDate) {

          const start = new Date(
            `${startDate}T00:00:00+05:30`
          ).getTime();

          if (triggered < start) return false;
        }

        if (endDate) {

          const end = new Date(
            `${endDate}T23:59:59.999+05:30`
          ).getTime();

          if (triggered > end) return false;
        }
      }

      return true;
    });

  }, [
    tab,
    activeAlerts,
    history,
    search,
    severity,
    acknowledgment,
    statusFilter,
    startDate,
    endDate,
  ]);


  function resetFilters() {

    setSearch("");
    setSeverity("all");
    setAcknowledgment("all");
    setStatusFilter("all");
    setStartDate("");
    setEndDate("");
  }


  return (

    <div className="alarm-page">

      {/* Page heading */}

      <div className="alarm-page-heading">

        <div>
          <h1>
            <ShieldAlert size={27} />
            Alarm Management
          </h1>

          <p>
            Monitor, acknowledge and review
            industrial equipment alarms.
          </p>
        </div>

        <button
          className="alarm-refresh-button"
          onClick={() =>
            setRefreshKey((previous) => previous + 1)
          }
        >
          <RefreshCw size={16} />
          Refresh
        </button>

      </div>


      {/* Summary cards */}

      <div className="alarm-summary-grid">

        <SummaryCard
          label="Active Alarms"
          value={summary.total_active}
          icon={Bell}
          type="total"
        />

        <SummaryCard
          label="Critical"
          value={summary.critical}
          icon={AlertTriangle}
          type="critical"
        />

        <SummaryCard
          label="Warnings"
          value={summary.warning}
          icon={AlertCircle}
          type="warning"
        />

        <SummaryCard
          label="Unacknowledged"
          value={summary.unacknowledged}
          icon={BellRing}
          type="unacknowledged"
        />

      </div>


      {/* API and engine status */}

      <div className="alarm-engine-status">

        <span
          className={`alarm-status-dot ${
            !error && summary.running
              ? "online"
              : "offline"
          }`}
        />

        <span>
          {error
            ? "Alarm data unavailable"
            : summary.running
              ? "Alert engine running"
              : "Alert engine not confirmed running"}
        </span>

        <span className="alarm-update-time">
          <Clock size={14} />

          {lastUpdated
            ? `Updated ${formatDate(lastUpdated)}`
            : "Waiting for data"}
        </span>

      </div>


      {(error || summary.last_error) && (

        <div className="alarm-error">
          <AlertCircle size={18} />
          {error || summary.last_error}
        </div>

      )}


      <section className="alarm-table-panel">

        {/* Tabs */}

        <div className="alarm-tabs">

          <button
            className={tab === "active" ? "selected" : ""}
            onClick={() => setTab("active")}
          >
            <Bell size={17} />

            Active Alarms

            <span>{summary.total_active}</span>
          </button>

          <button
            className={tab === "history" ? "selected" : ""}
            onClick={() => setTab("history")}
          >
            <Clock size={17} />

            Alarm History

            <span>{summary.total_history}</span>
          </button>

        </div>


        {/* Filters */}

        <div className="alarm-filters">

          <div className="alarm-search">

            <Search size={17} />

            <input
              type="text"
              placeholder="Search alarms or meters..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />

          </div>

          <select
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            <option value="all">All severities</option>
            <option value="critical">Critical</option>
            <option value="warning">Warning</option>
            <option value="info">Information</option>
          </select>

          <select
            value={acknowledgment}
            onChange={(e) =>
              setAcknowledgment(e.target.value)
            }
          >
            <option value="all">All acknowledgments</option>
            <option value="acknowledged">
              Acknowledged
            </option>
            <option value="unacknowledged">
              Unacknowledged
            </option>
          </select>

          {tab === "history" && (

            <>

              <select
                value={statusFilter}
                onChange={(e) =>
                  setStatusFilter(e.target.value)
                }
              >
                <option value="all">All statuses</option>
                <option value="active">Active</option>
                <option value="cleared">Cleared</option>
              </select>

              <input
                type="date"
                aria-label="Start date"
                value={startDate}
                onChange={(e) =>
                  setStartDate(e.target.value)
                }
              />

              <input
                type="date"
                aria-label="End date"
                value={endDate}
                min={startDate || undefined}
                onChange={(e) =>
                  setEndDate(e.target.value)
                }
              />

            </>

          )}

          <button
            className="alarm-reset-button"
            onClick={resetFilters}
          >
            Reset
          </button>

        </div>


        <div className="alarm-result-count">

          Showing {filteredAlerts.length} alarms

          {tab === "history" &&
            summary.total_history > history.length && (
              <span>
                {" — filters apply to the latest "}
                {history.length} records
              </span>
          )}

        </div>


        {/* Alarm table */}

        <div className="alarm-table-wrapper">

          <table className="alarm-table">

            <thead>

              <tr>
                <th>Severity</th>
                <th>Alarm</th>
                <th>Meter</th>
                <th>Trigger Value</th>
                <th>Current Value</th>
                <th>Threshold</th>
                <th>Status</th>
                <th>Triggered At</th>
                <th>Duration</th>

                {tab === "history" && (
                  <th>Cleared At</th>
                )}

                <th>Acknowledgment</th>
                <th>Actions</th>
              </tr>

            </thead>

            <tbody>

              {filteredAlerts.map((alert) => (

                <tr key={alert.alert_id}>

                  <td>
                    <span
                      className={
                        `alarm-severity ${alert.severity}`
                      }
                    >
                      <AlertTriangle size={13} />
                      {alert.severity}
                    </span>
                  </td>

                  <td>
                    <div className="alarm-name">
                      {alert.alert_name}
                    </div>

                    <small>{alert.parameter}</small>
                  </td>

                  <td>
                    <div>{alert.device_name}</div>

                    <small>{alert.ip_address}</small>
                  </td>

                  <td>
                    {formatValue(
                      alert.trigger_value,
                      alert.unit
                    )}
                  </td>

                  <td>
                    <span
                      className={
                        alert.status === "active"
                          ? `alarm-value ${alert.severity}`
                          : ""
                      }
                    >
                      {formatValue(
                        alert.current_value,
                        alert.unit
                      )}
                    </span>

                    {alert.status === "active" &&
                      alert.data_quality !== "good" && (
                        <small>Data unavailable</small>
                    )}
                  </td>

                  <td>
                    {formatValue(
                      alert.threshold,
                      alert.unit
                    )}
                  </td>

                  <td>
                    <span
                      className={
                        `alarm-state ${alert.status}`
                      }
                    >
                      <span />
                      {alert.status}
                    </span>
                  </td>

                  <td>
                    {formatDate(alert.triggered_at)}
                  </td>

                  <td>
                    {formatDuration(
                      alert.triggered_at,
                      alert.cleared_at,
                      now
                    )}
                  </td>

                  {tab === "history" && (

                    <td>
                      {formatDate(alert.cleared_at)}
                    </td>

                  )}

                  <td>

                    {alert.acknowledged ? (

                      <div className="alarm-acknowledged">

                        <span>
                          <CheckCircle2 size={15} />
                          Acknowledged
                        </span>

                        <small>
                          {formatDate(
                            alert.acknowledged_at
                          )}
                        </small>

                      </div>

                    ) : (

                      <span className="alarm-pending">
                        Pending
                      </span>

                    )}

                  </td>

                  <td>

                    <div className="alarm-actions">

                      <button
                        title="View meter"
                        aria-label="View meter"
                        className="alarm-view-button"
                        onClick={() =>
                          viewMeter(alert.device_id)
                        }
                      >
                        <ExternalLink size={16} />
                      </button>

                      {!alert.acknowledged && (

                        <button
                          className="alarm-ack-button"
                          disabled={busyIds.includes(
                            alert.alert_id
                          )}
                          onClick={() =>
                            handleAcknowledge(
                              alert.alert_id
                            )
                          }
                        >
                          {busyIds.includes(alert.alert_id)
                            ? "Saving..."
                            : "Acknowledge"}
                        </button>

                      )}

                    </div>

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>


        {/* Empty state */}

        {filteredAlerts.length === 0 && (

          <div className="alarm-empty-state">

            {loading ? (

              <RefreshCw size={38} />

            ) : error ? (

              <AlertCircle size={38} />

            ) : (

              <Bell size={38} />

            )}

            <h3>
              {loading
                ? "Loading alarms..."
                : error
                  ? "Unable to retrieve alarms"
                  : "No matching alarms"}
            </h3>

            <p>
              {error
                ? "Check the backend connection."
                : "Alarms matching your filters will appear here."}
            </p>

          </div>

        )}

      </section>

    </div>
  );
}