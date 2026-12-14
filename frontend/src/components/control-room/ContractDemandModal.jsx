
import { useEffect, useState } from "react";

import {
  X,
  Save,
  Settings,
  Trash2,
  AlertTriangle,
} from "lucide-react";


export default function ContractDemandModal({
  settings,
  meterName,
  meterId,
  onSave,
  onDelete,
  onClose,
}) {

  const [contractDemand, setContractDemand] =
    useState(settings?.contract_demand ?? "");

  const [warningPercent, setWarningPercent] =
    useState(settings?.warning_percent ?? 80);

  const [criticalPercent, setCriticalPercent] =
    useState(settings?.critical_percent ?? 95);

  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");


  useEffect(() => {

    function handleKeyDown(event) {
      if (event.key === "Escape" && !saving) {
        onClose();
      }
    }

    document.addEventListener(
      "keydown",
      handleKeyDown
    );

    return () => {
      document.removeEventListener(
        "keydown",
        handleKeyDown
      );
    };

  }, [onClose, saving]);


  const demand = Number(contractDemand);
  const warning = Number(warningPercent);
  const critical = Number(criticalPercent);


  async function handleSave(event) {

    event.preventDefault();
    setError("");

    if (
      !Number.isFinite(demand) ||
      demand <= 0
    ) {
      setError(
        "Contract demand must be greater than zero."
      );
      return;
    }

    if (
      !Number.isFinite(warning) ||
      warning <= 0 ||
      warning >= 100
    ) {
      setError(
        "Warning threshold must be between 0 and 100%."
      );
      return;
    }

    if (
      !Number.isFinite(critical) ||
      critical <= warning ||
      critical > 100
    ) {
      setError(
        "Critical threshold must exceed warning and cannot exceed 100%."
      );
      return;
    }

    try {

      setSaving(true);

      await onSave({
        contract_demand: demand,
        warning_percent: warning,
        critical_percent: critical,
      });

      onClose();

    } catch (err) {

      const detail = err?.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : err?.message ||
            "Unable to save contract settings."
      );

    } finally {
      setSaving(false);
    }
  }


  async function handleDelete() {

    const confirmed = window.confirm(
      "Remove contract demand settings for this meter?"
    );

    if (!confirmed) return;

    try {

      setSaving(true);
      setError("");

      await onDelete();

      onClose();

    } catch (err) {

      setError(
        err?.message ||
        "Unable to remove contract settings."
      );

    } finally {
      setSaving(false);
    }
  }


  return (
    <div
      className="md-modal-overlay"
      onClick={() => !saving && onClose()}
    >

      <section
        className="md-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="md-contract-title"
        onClick={event => event.stopPropagation()}
      >

        <header className="md-modal-header">

          <div className="md-modal-title">
            <Settings size={22} />

            <h2 id="md-contract-title">
              Contract Demand Settings
            </h2>
          </div>

          <button
            type="button"
            className="md-close-button"
            onClick={onClose}
            disabled={saving}
            aria-label="Close contract settings"
          >
            <X size={22} />
          </button>

        </header>


        <div className="md-meter-info">
          <small>Selected main meter</small>
          <strong>{meterName ?? "Main meter"}</strong>
          <span>{meterId}</span>
        </div>


        <form onSubmit={handleSave}>

          <div className="md-field">

            <label htmlFor="contract-demand">
              Contract Demand (kW)
            </label>

            <input
              id="contract-demand"
              type="number"
              min="0.01"
              step="any"
              required
              autoFocus
              disabled={saving}
              value={contractDemand}
              onChange={event =>
                setContractDemand(event.target.value)
              }
              placeholder="Enter contract demand"
            />

          </div>


          <div className="md-field-row">

            <div className="md-field">

              <label htmlFor="warning-percent">
                Warning (%)
              </label>

              <input
                id="warning-percent"
                type="number"
                min="0.01"
                max="99.99"
                step="any"
                required
                disabled={saving}
                value={warningPercent}
                onChange={event =>
                  setWarningPercent(event.target.value)
                }
              />

            </div>


            <div className="md-field">

              <label htmlFor="critical-percent">
                Critical (%)
              </label>

              <input
                id="critical-percent"
                type="number"
                min="0.01"
                max="100"
                step="any"
                required
                disabled={saving}
                value={criticalPercent}
                onChange={event =>
                  setCriticalPercent(event.target.value)
                }
              />

            </div>

          </div>


          <div className="md-limit-preview">

            <div>
              <span>Warning limit</span>
              <strong className="md-warning-text">
                {demand > 0 && Number.isFinite(warning)
                  ? (demand * warning / 100).toFixed(2)
                  : "—"} kW
              </strong>
            </div>

            <div>
              <span>Critical limit</span>
              <strong className="md-critical-text">
                {demand > 0 && Number.isFinite(critical)
                  ? (demand * critical / 100).toFixed(2)
                  : "—"} kW
              </strong>
            </div>

          </div>


          {error && (
            <div className="md-form-error" role="alert">
              <AlertTriangle size={16} />
              {error}
            </div>
          )}


          <div className="md-modal-actions">

            {settings?.configured && (
              <button
                type="button"
                className="md-delete-button"
                disabled={saving}
                onClick={handleDelete}
              >
                <Trash2 size={16} />
                Remove
              </button>
            )}

            <button
              type="button"
              className="md-button"
              disabled={saving}
              onClick={onClose}
            >
              Cancel
            </button>

            <button
              type="submit"
              className="md-save-button"
              disabled={saving}
            >
              <Save size={16} />
              {saving ? "Saving..." : "Save Settings"}
            </button>

          </div>

        </form>

      </section>

    </div>
  );
}
