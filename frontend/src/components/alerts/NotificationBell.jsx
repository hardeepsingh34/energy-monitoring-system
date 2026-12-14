import { useEffect, useState } from "react";
import { Bell, AlertTriangle, X } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { alertApi } from "../../api/alertApi";

import "../../styles/alerts.css";


export default function NotificationBell() {

  const [alerts, setAlerts] = useState([]);
  const [open, setOpen] = useState(false);
  const [connected, setConnected] = useState(false);

  const navigate = useNavigate();

  useEffect(() => {

    let disposed = false;
    let timer;

    async function refreshAlerts() {

      try {

        const response =
          await alertApi.getActiveAlerts();

        if (!disposed) {
          setAlerts(response.alerts || []);
          setConnected(true);
        }

      } catch (error) {

        if (!disposed) {
          setConnected(false);
        }

        console.error("Alert fetch failed:", error);

      } finally {

        if (!disposed) {
          timer = setTimeout(refreshAlerts, 1000);
        }

      }

    }

    refreshAlerts();

    return () => {
      disposed = true;
      clearTimeout(timer);
    };

  }, []);

  const unread = alerts.filter(
    (alert) => !alert.acknowledged
  ).length;

  function openMeter(alert) {

    setOpen(false);

    navigate(
      `/meters?device=${encodeURIComponent(
        alert.device_id
      )}`
    );

  }

  async function acknowledge(alertId) {

    try {

      await alertApi.acknowledgeAlert(alertId);

      setAlerts((previous) =>
        previous.map((alert) =>
          alert.alert_id === alertId
            ? { ...alert, acknowledged: true }
            : alert
        )
      );

    } catch (error) {

      console.error("Acknowledgment failed:", error);

    }

  }

  return (

    <div className="notification-container">

      <button
        className={`notification-button ${
          unread > 0 ? "has-alerts" : ""
        }`}
        onClick={() => setOpen(!open)}
        aria-label="Notifications"
        aria-expanded={open}
        title={connected
          ? "Notifications"
          : "Alert service unavailable"}
      >

        <Bell size={22} />

        {unread > 0 && (
          <span className="notification-count">
            {unread > 99 ? "99+" : unread}
          </span>
        )}

      </button>

      {open && (

        <div className="notification-dropdown">

          <div className="notification-header">

            <div>
              <h3>Notifications</h3>
              <small>{alerts.length} active alerts</small>
            </div>

            <button
              className="icon-button"
              onClick={() => setOpen(false)}
              aria-label="Close notifications"
            >
              <X size={18} />
            </button>

          </div>

          {!connected && (
            <div className="notification-empty">
              Alert service unavailable.
              Displayed alerts may be outdated.
            </div>
          )}

          {connected && alerts.length === 0 && (

            <div className="notification-empty">
              No active alerts
            </div>

          )}

          <div className="notification-list">

            {alerts.map((alert) => (

              <div
                key={alert.alert_id}
                className={`notification-item ${
                  alert.acknowledged
                    ? "acknowledged"
                    : ""
                }`}
              >

                <AlertTriangle
                  size={20}
                  className="critical-icon"
                />

                <div className="notification-content">

                  <strong>{alert.alert_name}</strong>

                  <small>
                    {alert.device_name}
                    {" · "}
                    {alert.ip_address}:{alert.port}
                  </small>

                  <p>
                    Voltage:{" "}
                    {Number.isFinite(alert.current_value)
                      ? `${alert.current_value.toFixed(3)} V`
                      : "Unavailable"}
                  </p>

                  <small>
                    {new Date(
                      alert.triggered_at
                    ).toLocaleString("en-IN", {
                      timeZone: "Asia/Kolkata"
                    })}
                  </small>

                  <div className="notification-actions">

                    <button
                      onClick={() => openMeter(alert)}
                    >
                      View Meter
                    </button>

                    {!alert.acknowledged && (

                      <button
                        onClick={() =>
                          acknowledge(alert.alert_id)
                        }
                      >
                        Acknowledge
                      </button>

                    )}

                  </div>

                </div>

              </div>

            ))}

          </div>

        </div>

      )}

    </div>

  );

}