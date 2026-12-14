
import {
  useEffect,
  useState,
} from "react";

import { createPortal } from "react-dom";

import { X } from "lucide-react";


export default function ShiftProductionModal({

  shift,

  data,

  onClose,

  onSaveProduction,

  onSaveBaseline,

}) {

  const [production, setProduction] =
    useState(data?.production_mt ?? "");

  const [baseline, setBaseline] =
    useState(data?.baseline_kwh_per_mt ?? "");

  const [effectiveDate, setEffectiveDate] =
    useState(shift.shift_date);

  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");

  const [message, setMessage] = useState("");


  useEffect(() => {

    function handleKey(event) {

      if (event.key === "Escape" && !busy) {

        onClose();
      }
    }

    document.addEventListener(
      "keydown",
      handleKey
    );

    return () => document.removeEventListener(
      "keydown",
      handleKey
    );

  }, [busy, onClose]);


  function getError(error) {

    const detail = error.response?.data?.detail;

    return typeof detail === "string"
      ? detail
      : error.message || "Save failed";
  }


  async function saveProduction(event) {

    event.preventDefault();

    if (busy) return;

    setError("");
    setMessage("");

    const value = Number(production);

    if (
      production === "" ||
      !Number.isFinite(value) ||
      value < 0
    ) {

      setError("Enter a valid production value.");

      return;
    }

    setBusy(true);

    try {

      await onSaveProduction({

        production_mt: value,

        remarks: "Manual shift production",

      });

      setMessage("Shift production saved.");

    } catch (error) {

      setError(getError(error));

    } finally {

      setBusy(false);
    }
  }


  async function saveBaseline(event) {

    event.preventDefault();

    if (busy) return;

    setError("");
    setMessage("");

    const value = Number(baseline);

    if (
      baseline === "" ||
      !Number.isFinite(value) ||
      value <= 0 ||
      !effectiveDate
    ) {

      setError("Enter a valid baseline and date.");

      return;
    }

    if (!window.confirm(
      "Saving this baseline may change historical energy savings. Continue?"
    )) return;

    setBusy(true);

    try {

      await onSaveBaseline({

        effective_from: effectiveDate,

        baseline_kwh_per_mt: value,

        remarks: "Manual energy baseline",

      });

      setMessage("Energy baseline saved.");

    } catch (error) {

      setError(getError(error));

    } finally {

      setBusy(false);
    }
  }


  return createPortal(

    <div
      className="ps-modal-overlay"
      onClick={() => !busy && onClose()}
    >

      <section
        className="ps-modal"
        role="dialog"
        aria-modal="true"
        aria-label="Shift production settings"
        onClick={event => event.stopPropagation()}
      >

        <header className="ps-modal-header">

          <h3>Shift Production Settings</h3>

          <button
            type="button"
            aria-label="Close"
            disabled={busy}
            onClick={onClose}
          >
            <X size={19} />
          </button>

        </header>

        <div className="ps-modal-shift">

          <strong>{shift.shift_name}</strong>

          <span>

            {shift.shift_date}
            {" · "}
            {shift.start_time}
            {" - "}
            {shift.end_time}

          </span>

        </div>


        <form onSubmit={saveProduction}>

          <label>

            Total shift production (MT)

            <input
              type="number"
              min="0"
              step="any"
              required
              value={production}
              disabled={busy}
              onChange={event =>
                setProduction(event.target.value)
              }
            />

          </label>

          <small>

            Enter cumulative production for this shift,
            not incremental production.

          </small>

          <button
            type="submit"
            disabled={busy}
          >

            Save Production

          </button>

        </form>


        <form onSubmit={saveBaseline}>

          <label>

            Baseline SEC (kWh/MT)

            <input
              type="number"
              min="0.000001"
              step="any"
              required
              value={baseline}
              disabled={busy}
              onChange={event =>
                setBaseline(event.target.value)
              }
            />

          </label>

          <label>

            Effective from

            <input
              type="date"
              required
              value={effectiveDate}
              disabled={busy}
              onChange={event =>
                setEffectiveDate(event.target.value)
              }
            />

          </label>

          <button
            type="submit"
            disabled={busy}
          >

            Save Baseline

          </button>

        </form>

        {error && (
          <div className="ps-warning" role="alert">
            {error}
          </div>
        )}

        {message && (
          <div className="ps-success" role="status">
            {message}
          </div>
        )}

      </section>

    </div>,

    document.fullscreenElement || document.body

  );
}
