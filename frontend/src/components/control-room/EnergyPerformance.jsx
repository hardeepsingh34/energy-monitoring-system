
import { useState } from "react";

import {
  Leaf,
  Settings,
  AlertTriangle,
  RefreshCw,
} from "lucide-react";

import {
  useEnergyPerformance,
} from "../../hooks/useEnergyPerformance";

import ProductionSettingsModal from
  "./ProductionSettingsModal";

import ShiftProductionModal from
  "./ShiftProductionModal";

import "../../styles/energy-performance.css";


function fmt(value, digits = 2) {

  return Number.isFinite(value)

    ? value.toLocaleString("en-IN", {
        maximumFractionDigits: digits,
      })

    : "—";
}


function ValueRow({

  label,

  value,

  unit = "",

  className = "",

  digits = 2,

}) {

  return (

    <div className="ep-value-row">

      <span>{label}</span>

      <strong className={className}>

        {fmt(value, digits)}

        {Number.isFinite(value) && unit
          ? ` ${unit}`
          : ""}

      </strong>

    </div>

  );
}


function PerformancePanel({

  deviceId,

  powerFactor,

  performance,

  shift = null,

  isShiftMode = false,

}) {

  const [editing, setEditing] = useState(false);

  const data = performance?.data;

  const coverage = data?.energy_coverage_percent;


  const savingsClass =

    !Number.isFinite(data?.energy_saved_kwh)

      ? ""

      : data.energy_saved_kwh >= 0

        ? "ep-positive"

        : "ep-negative";


  const canEdit = Boolean(

    deviceId &&
    data &&
    !performance.loading &&
    !performance.error &&
    (!isShiftMode || shift)

  );


  return (

    <section className="ep-panel">

      <header className="ep-header">

        <div className="ep-title">

          <Leaf size={21} />

          <h3>Energy Performance</h3>

        </div>

        <div className="ep-actions">

          <button
            type="button"
            title="Refresh performance"
            aria-label="Refresh performance"
            disabled={
              !deviceId ||
              performance.refreshing ||
              (isShiftMode && !shift)
            }
            onClick={performance.refresh}
          >

            <RefreshCw
              size={15}
              className={
                performance.refreshing
                  ? "ep-spinning"
                  : ""
              }
            />

          </button>

          <button
            type="button"
            title="Production settings"
            aria-label="Production settings"
            disabled={!canEdit}
            onClick={() => setEditing(true)}
          >

            <Settings size={18} />

          </button>

        </div>

      </header>


      <div className="ep-body">

        <div className="ep-note">

          {isShiftMode
            ? shift
              ? `${shift.shift_name} · ${shift.shift_date}`
              : "No shift selected"
            : "Today's energy performance"}

        </div>

        {performance.loading && (

          <div className="ep-note">

            Loading energy performance...

          </div>

        )}

        {performance.error && (

          <div className="ep-warning">

            <AlertTriangle size={15} />

            {data
              ? "Refresh failed. Showing previous data."
              : "Energy performance unavailable."}

          </div>

        )}


        <ValueRow
          label="Actual energy"
          value={data?.actual_energy_kwh}
          unit="kWh"
        />

        <ValueRow
          label="Energy saved"
          value={data?.energy_saved_kwh}
          unit="kWh"
          className={savingsClass}
        />

        <ValueRow
          label="Production (MT)"
          value={data?.production_mt}
        />

        <ValueRow
          label="kWh / MT"
          value={data?.specific_energy_kwh_per_mt}
        />

        <ValueRow
          label="Power factor (Live)"
          value={powerFactor}
          digits={3}
        />

        <ValueRow
          label="Baseline SEC"
          value={data?.baseline_kwh_per_mt}
          unit="kWh/MT"
        />

        <ValueRow
          label="Expected energy"
          value={data?.expected_energy_kwh}
          unit="kWh"
        />

        <ValueRow
          label="Energy savings"
          value={data?.energy_savings_percent}
          unit="%"
          className={savingsClass}
        />


        <div className="ep-coverage">

          <div className="ep-value-row">

            <span>Energy data coverage</span>

            <strong>

              {Number.isFinite(coverage)
                ? `${fmt(coverage)}%`
                : "—"}

            </strong>

          </div>

          <div className="ep-progress-track">

            <div
              className={
                coverage >= 95
                  ? "ep-progress-fill ep-good"
                  : "ep-progress-fill ep-partial"
              }
              style={{
                width: `${
                  Number.isFinite(coverage)
                    ? Math.min(
                        100,
                        Math.max(0, coverage)
                      )
                    : 0
                }%`,
              }}
            />

          </div>

        </div>


        {isShiftMode && data?.energy_quality === "partial" && (
  <div className="ps-warning">

    <strong>Provisional energy performance</strong>

    <p>
      These values are calculated using available
      energy readings. Missing readings may affect
      the accuracy of efficiency calculations.
    </p>

  </div>
)}

        {data && data.production_mt == null && (

          <div className="ep-note">

            {isShiftMode
              ? "Configure production for this shift."
              : "Configure today's production."}

          </div>

        )}

        {data && data.baseline_kwh_per_mt == null && (

          <div className="ep-note">

            Configure the energy baseline.

          </div>

        )}

        <div className="ep-note">

          {data?.production_source === "manual"
            ? "Manual production"
            : "Production source unavailable"}

          {data?.status === "provisional"
            ? " · Provisional"
            : ""}

        </div>

      </div>


      {editing && isShiftMode && shift && (

        <ShiftProductionModal

          key={`${deviceId}:${shift.shift_instance_key}`}

          shift={shift}

          data={data}

          onClose={() => setEditing(false)}

          onSaveProduction={performance.saveProduction}

          onSaveBaseline={performance.saveBaseline}

        />

      )}


      {editing && !isShiftMode && (

        <ProductionSettingsModal

          key={deviceId}

          data={data}

          deviceId={deviceId}

          onClose={() => setEditing(false)}

          onSaveProduction={performance.saveProduction}

          onSaveBaseline={performance.saveBaseline}

        />

      )}

    </section>

  );
}


function DailyPerformance({
  deviceId,
  powerFactor,
}) {

  const performance = useEnergyPerformance(
    deviceId
  );

  return (

    <PerformancePanel

      deviceId={deviceId}

      powerFactor={powerFactor}

      performance={performance}

    />

  );
}


export default function EnergyPerformance({

  deviceId,

  powerFactor,

  periodData,

  isShiftMode = false,

}) {

  if (!isShiftMode) {

    return (

      <DailyPerformance

        key={deviceId}

        deviceId={deviceId}

        powerFactor={powerFactor}

      />

    );
  }


  return (

    <PerformancePanel

      key={`${deviceId}:${periodData.shift?.shift_instance_key}`}

      deviceId={deviceId}

      powerFactor={powerFactor}

      performance={periodData.performanceResource}

      shift={periodData.shift}

      isShiftMode

    />

  );
}
