
import {
  CalendarClock,
  RefreshCw,
  AlertTriangle,
} from "lucide-react";

import {
  useAnalysisPeriod,
} from "../../context/AnalysisPeriodContext";

import "../../styles/period-selector.css";


export default function PeriodSelector() {

  const period = useAnalysisPeriod();

  const shift = period.selectedShift;

  return (

    <section className="ps-panel">

      <div className="ps-toolbar">

        <div className="ps-heading">

          <CalendarClock size={21} />

          <div>

            <strong>Analysis Period</strong>

            <small>Plant timezone · IST</small>

          </div>

        </div>

        <div className="ps-controls">

          <select
            aria-label="Analysis period"
            value={period.mode}
            onChange={event =>
              period.setMode(event.target.value)
            }
          >

            <option value="current">
              Current Shift
            </option>

            <option value="previous">
              Previous Shift
            </option>

            <option value="selected">
              Select Shift
            </option>

            <option value="calendar">
              Calendar Dashboard
            </option>

          </select>

          {period.mode === "selected" && (

            <>

              <input
                type="date"
                aria-label="Shift date"
                value={period.shiftDate}
                max={period.today}
                onChange={event =>
                  period.setShiftDate(
                    event.target.value
                  )
                }
              />

              <select
                aria-label="Select shift"
                value={period.selectedShiftId}
                onChange={event =>
                  period.setSelectedShiftId(
                    event.target.value
                  )
                }
              >

                <option value="">
                  Select a shift
                </option>

                {period.availableShifts.map(item => (

                  <option
                    key={item.shift_id}
                    value={item.shift_id}
                  >

                    {item.shift_name}
                    {" · "}
                    {item.start_time}
                    {" - "}
                    {item.end_time}

                  </option>

                ))}

              </select>

            </>

          )}

          <button
            type="button"
            title="Refresh shift context"
            aria-label="Refresh shift context"
            onClick={period.refreshContext}
          >

            <RefreshCw size={17} />

          </button>

        </div>

      </div>


      {period.loading && (

        <div className="ps-note">
          Resolving shift...
        </div>

      )}


      {period.error && (

        <div className="ps-warning">

          <AlertTriangle size={16} />

          Shift information could not be refreshed.

        </div>

      )}


      {period.isShiftMode && shift && (

        <div className="ps-shift-status">

          <div className="ps-shift-name">

            <strong>{shift.shift_name}</strong>

            <span className={
              shift.status === "active"
                ? "ps-active"
                : "ps-completed"
            }>

              {shift.status === "active"
                ? "In progress"
                : "Completed"}

            </span>

          </div>

          <div className="ps-shift-time">

            <span>{shift.shift_date}</span>

            <strong>

              {shift.start_time}
              {" - "}
              {shift.end_time}

            </strong>

            {shift.overnight && (
              <small>Overnight</small>
            )}

          </div>

          <div className="ps-shift-progress">

            <div>

              <span>Shift progress</span>

              <strong>

                {shift.progress_percent}%

              </strong>

            </div>

            <div className="ps-progress-track">

              <div
                style={{
                  width: `${Math.min(
                    100,
                    Math.max(
                      0,
                      shift.progress_percent || 0
                    )
                  )}%`,
                }}
              />

            </div>

          </div>

          <div className="ps-remaining">

            <span>Remaining</span>

            <strong>

              {Math.floor(
                (shift.remaining_seconds || 0) / 3600
              )}h{" "}

              {Math.floor(
                ((shift.remaining_seconds || 0) % 3600)
                / 60
              )}m

            </strong>

          </div>

        </div>

      )}


      {period.isShiftMode &&
        !shift &&
        !period.loading &&
        !period.error && (

          <div className="ps-note">

            {period.mode === "selected"
              ? "Select a date and an available shift."
              : "No applicable shift found."}

          </div>

        )}


      {!period.isShiftMode && (

        <div className="ps-note">

          Showing existing daily and monthly analytics.

        </div>

      )}

    </section>

  );
}
