
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

import {
  X,
  Save,
  Factory,
  Gauge,
} from "lucide-react";


function getToday() {

  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}


export default function ProductionSettingsModal({
  data,
  deviceId,
  onClose,
  onSaveProduction,
  onSaveBaseline,
}) {

  const today = getToday();

  const [production, setProduction] = useState(
    data?.production_mt ?? ""
  );

  const [baseline, setBaseline] = useState(
    data?.baseline_kwh_per_mt ?? ""
  );

  const [effectiveDate, setEffectiveDate] =
    useState(today);

  const [busy, setBusy] = useState("");

  const [error, setError] = useState("");

  const [message, setMessage] = useState("");


  useEffect(() => {

    function handleKey(event) {

      if (event.key === "Escape" && !busy) {
        onClose();
      }
    }

    window.addEventListener("keydown", handleKey);

    return () => {
      window.removeEventListener(
        "keydown",
        handleKey
      );
    };

  }, [onClose, busy]);


  async function saveProduction(event) {

    event.preventDefault();

    const value = Number(production);

    if (
      String(production).trim() === "" ||
      !Number.isFinite(value) ||
      value < 0
    ) {
      setError("Enter valid production tonnage.");
      return;
    }

    setBusy("production");
    setError("");
    setMessage("");

    try {

      await onSaveProduction({
        production_date: today,
        production_mt: value,
        remarks: "Control Room manual entry",
      });

      setMessage("Production saved successfully.");

    } catch (err) {

      setError(
        typeof err.response?.data?.detail === "string"
          ? err.response.data.detail
          : err.message || "Failed to save production."
      );

    } finally {
      setBusy("");
    }
  }


  async function saveBaseline(event) {

    event.preventDefault();

    const value = Number(baseline);

    if (
      !Number.isFinite(value) ||
      value <= 0 ||
      !effectiveDate
    ) {
      setError("Enter a valid positive baseline.");
      return;
    }

    setBusy("baseline");
    setError("");
    setMessage("");

    try {

      await onSaveBaseline({
        effective_from: effectiveDate,
        baseline_kwh_per_mt: value,
        remarks: "Control Room baseline configuration",
      });

      setMessage("Energy baseline saved successfully.");

    } catch (err) {

      setError(
        typeof err.response?.data?.detail === "string"
          ? err.response.data.detail
          : err.message || "Failed to save baseline."
      );

    } finally {
      setBusy("");
    }
  }


  return createPortal(

    <div
      className="ep-modal-overlay"
      onClick={() => !busy && onClose()}
    >

      <section
        className="ep-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ep-modal-title"
        onClick={event => event.stopPropagation()}
      >

        <header className="ep-modal-header">

          <h3 id="ep-modal-title">
            Energy Performance Settings
          </h3>

          <button
            type="button"
            aria-label="Close settings"
            disabled={Boolean(busy)}
            onClick={onClose}
          >
            <X size={20} />
          </button>

        </header>


        <div className="ep-modal-body">

          <div className="ep-note">
            Meter: {deviceId}
          </div>


          <form
            className="ep-form"
            onSubmit={saveProduction}
          >

            <h4>
              <Factory size={18} />
              Today's Production
            </h4>

            <label htmlFor="ep-production-date">
              Production date
            </label>

            <input
              id="ep-production-date"
              type="date"
              value={today}
              readOnly
            />

            <label htmlFor="ep-production">
              Total production (MT)
            </label>

            <input
              id="ep-production"
              type="number"
              min="0"
              step="any"
              required
              value={production}
              onChange={event =>
                setProduction(event.target.value)
              }
              placeholder="Enter production tonnage"
            />

            <small>
              Enter today's cumulative production,
              not additional production.
            </small>

            <button
              type="submit"
              disabled={Boolean(busy)}
            >
              <Save size={16} />

              {busy === "production"
                ? "Saving..."
                : "Save Production"}
            </button>

          </form>


          <form
            className="ep-form"
            onSubmit={saveBaseline}
          >

            <h4>
              <Gauge size={18} />
              Energy Baseline
            </h4>

            <label htmlFor="ep-effective-date">
              Effective from
            </label>

            <input
              id="ep-effective-date"
              type="date"
              required
              value={effectiveDate}
              onChange={event =>
                setEffectiveDate(event.target.value)
              }
            />

            <label htmlFor="ep-baseline">
              Baseline energy (kWh/MT)
            </label>

            <input
              id="ep-baseline"
              type="number"
              min="0"
              step="any"
              required
              value={baseline}
              onChange={event =>
                setBaseline(event.target.value)
              }
              placeholder="Enter baseline SEC"
            />

            <small>
              Use an approved historical energy
              performance baseline.
            </small>

            <button
              type="submit"
              disabled={Boolean(busy)}
            >
              <Save size={16} />

              {busy === "baseline"
                ? "Saving..."
                : "Save Baseline"}
            </button>

          </form>


          {error && (
            <div className="ep-error-message" role="alert">
              {error}
            </div>
          )}

          {message && (
            <div className="ep-success-message" role="status">
              {message}
            </div>
          )}

        </div>

      </section>

    </div>,

    document.fullscreenElement || document.body
  );
}
