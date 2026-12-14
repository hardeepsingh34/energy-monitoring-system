
import { useEffect, useMemo, useState } from "react";

import {
  CalendarClock,
  Plus,
  Trash2,
  Save,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
} from "lucide-react";

import { shiftApi } from "../../api/shiftApi";

import "../../styles/shift-settings.css";


function plantDate(offset = 0) {

  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());

  const get = (type) =>
    parts.find((part) => part.type === type).value;

  const date = new Date(Date.UTC(
    Number(get("year")),
    Number(get("month")) - 1,
    Number(get("day")) + offset
  ));

  return date.toISOString().slice(0, 10);
}


function createShift(name, start, end) {

  return {
    key: crypto.randomUUID(),
    shift_name: name,
    start_time: start,
    end_time: end,
    enabled: true,
  };
}


function toMinutes(value) {

  if (!/^\d{2}:\d{2}$/.test(value)) {
    return NaN;
  }

  const [hours, minutes] = value.split(":").map(Number);

  if (hours > 23 || minutes > 59) {
    return NaN;
  }

  return hours * 60 + minutes;
}


function duration(shift) {

  return (
    toMinutes(shift.end_time)
    - toMinutes(shift.start_time)
    + 1440
  ) % 1440;
}


function errorMessage(error) {

  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join("; ");
  }

  return error.message || "Request failed";
}


export default function ShiftSettings() {

  const [schedule, setSchedule] = useState(null);

  const [history, setHistory] = useState([]);

  const [name, setName] = useState(
    "Plant Shift Schedule"
  );

  const [effectiveDate, setEffectiveDate] =
    useState(plantDate());

  const [shifts, setShifts] = useState([]);

  const [loading, setLoading] = useState(true);

  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");

  const [message, setMessage] = useState("");

  const [loadFailed, setLoadFailed] = useState(false);


  async function loadConfiguration(signal) {

    setLoading(true);
    setError("");
    setLoadFailed(false);

    try {

      const [current, revisions] = await Promise.all([
        shiftApi.getSchedule(undefined, signal),
        shiftApi.getHistory(signal),
      ]);

      if (signal?.aborted) return;

      const records = revisions.schedules || [];

      setSchedule(current);
      setHistory(records);

      const latest = records[0];

      let editable = current;

      if (
        latest &&
        latest.effective_from > plantDate()
      ) {

        editable = await shiftApi.getSchedule(
          latest.effective_from,
          signal
        );
      }

      if (signal?.aborted) return;

      if (editable.configured) {

        setName(editable.name);

        setShifts(
          editable.shifts.map((shift) => ({
            ...shift,
            key: crypto.randomUUID(),
          }))
        );

      } else {

        setShifts([
          createShift("Shift A", "06:00", "14:00"),
          createShift("Shift B", "14:00", "22:00"),
          createShift("Shift C", "22:00", "06:00"),
        ]);
      }

      let minimum = plantDate(
        records.length > 0 ? 1 : 0
      );

      if (
        latest &&
        latest.effective_from >= minimum
      ) {

        const next = new Date(
          `${latest.effective_from}T00:00:00Z`
        );

        next.setUTCDate(next.getUTCDate() + 1);

        minimum = next.toISOString().slice(0, 10);
      }

      setEffectiveDate(minimum);

    } catch (error) {

      if (!signal?.aborted) {
        setError(errorMessage(error));
        setLoadFailed(true);
      }

    } finally {

      if (!signal?.aborted) {
        setLoading(false);
      }
    }
  }


  useEffect(() => {

    const controller = new AbortController();

    loadConfiguration(controller.signal);

    return () => controller.abort();

  }, []);


  const validation = useMemo(() => {

    const occupied = new Uint8Array(1440);

    const names = new Set();

    const errors = [];

    let enabledCount = 0;

    for (const shift of shifts) {

      const shiftName = shift.shift_name.trim();

      const normalized = shiftName.toLowerCase();

      if (!shiftName) {
        errors.push("Shift name cannot be empty.");
      }

      if (names.has(normalized)) {
        errors.push(`Duplicate shift: ${shiftName}`);
      }

      names.add(normalized);

      const start = toMinutes(shift.start_time);

      const length = duration(shift);

      if (!Number.isFinite(length) || length === 0) {

        errors.push(
          `${shiftName || "Shift"} has invalid timings.`
        );

        continue;
      }

      if (!shift.enabled) continue;

      enabledCount += 1;

      for (let i = 0; i < length; i++) {

        occupied[(start + i) % 1440] += 1;
      }
    }

    if (enabledCount === 0) {
      errors.push("Enable at least one shift.");
    }

    if (occupied.some((value) => value > 1)) {
      errors.push("Overlapping shifts detected.");
    }

    const covered = occupied.filter(
      (value) => value > 0
    ).length;

    return {
      errors,
      enabledCount,
      covered,
      uncovered: 1440 - covered,
      coverage: covered / 1440 * 100,
    };

  }, [shifts]);


  function updateShift(key, field, value) {

    setMessage("");

    setShifts((previous) =>
      previous.map((shift) =>
        shift.key === key
          ? { ...shift, [field]: value }
          : shift
      )
    );
  }


  function addShift() {

    setShifts((previous) => [

      ...previous,

      createShift(
        `Shift ${previous.length + 1}`,
        "08:00",
        "16:00"
      ),
    ]);
  }


  function removeShift(key) {

    setShifts((previous) =>
      previous.filter((shift) => shift.key !== key)
    );
  }


  async function saveSchedule(event) {

    event.preventDefault();

    if (
      busy ||
      loading ||
      loadFailed ||
      validation.errors.length > 0
    ) return;

    setError("");
    setMessage("");

    const payload = {

      name: name.trim(),

      effective_from: effectiveDate,

      shifts: shifts.map((shift, index) => ({

        shift_name: shift.shift_name.trim(),

        start_time: shift.start_time,

        end_time: shift.end_time,

        enabled: shift.enabled,

        display_order: index,

      })),
    };

    if (!payload.name || !effectiveDate) {

      setError("Schedule name and date are required.");

      return;
    }

    setBusy(true);

    try {

      await shiftApi.validateSchedule(payload);

      const result = await shiftApi.saveSchedule(
        payload
      );

      await loadConfiguration();

      setMessage(
        `Schedule revision ${result.revision} saved.`
      );

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setBusy(false);
    }
  }


  return (

    <section className="ss-panel">

      <header className="ss-header">

        <div className="ss-heading">

          <CalendarClock size={23} />

          <div>
            <h2>Shift Management</h2>
            <p>Configure plant operating shifts</p>
          </div>

        </div>

        <button
          type="button"
          className="ss-icon-button"
          title="Reload configuration"
          disabled={loading || busy}
          onClick={() => loadConfiguration()}
        >
          <RefreshCw size={18} />
        </button>

      </header>

      {loading ? (

        <div className="ss-loading">
          Loading shift configuration...
        </div>

      ) : (

        <form onSubmit={saveSchedule}>

          <div className="ss-summary">

            <div>
              <span>Active revision</span>
              <strong>
                {schedule?.revision ?? "Not configured"}
              </strong>
            </div>

            <div>
              <span>Timezone</span>
              <strong>Asia/Kolkata</strong>
            </div>

            <div>
              <span>Enabled shifts</span>
              <strong>{validation.enabledCount}</strong>
            </div>

          </div>

          <fieldset disabled={busy || loadFailed}>

            <div className="ss-config-grid">

              <label>
                Schedule name

                <input
                  value={name}
                  maxLength={100}
                  required
                  onChange={(event) =>
                    setName(event.target.value)
                  }
                />
              </label>

              <label>
                Effective from

                <input
                  type="date"
                  value={effectiveDate}
                  min={plantDate(
                    history.length ? 1 : 0
                  )}
                  required
                  onChange={(event) =>
                    setEffectiveDate(event.target.value)
                  }
                />
              </label>

            </div>

            <div className="ss-shift-list">

              {shifts.map((shift) => (

                <div
                  className="ss-shift-row"
                  key={shift.key}
                >

                  <label>
                    Shift name

                    <input
                      value={shift.shift_name}
                      maxLength={100}
                      required
                      onChange={(event) =>
                        updateShift(
                          shift.key,
                          "shift_name",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <label>
                    Start time

                    <input
                      type="time"
                      value={shift.start_time}
                      required
                      onChange={(event) =>
                        updateShift(
                          shift.key,
                          "start_time",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <label>
                    End time

                    <input
                      type="time"
                      value={shift.end_time}
                      required
                      onChange={(event) =>
                        updateShift(
                          shift.key,
                          "end_time",
                          event.target.value
                        )
                      }
                    />
                  </label>

                  <div className="ss-duration">

                    <span>Duration</span>

                    <strong>
                      {Number.isFinite(duration(shift))
                        ? `${(duration(shift) / 60).toFixed(2)} h`
                        : "—"}
                    </strong>

                    {toMinutes(shift.end_time) <
                      toMinutes(shift.start_time) && (

                      <small>Overnight</small>

                    )}

                  </div>

                  <label className="ss-checkbox">

                    <input
                      type="checkbox"
                      checked={shift.enabled}
                      onChange={(event) =>
                        updateShift(
                          shift.key,
                          "enabled",
                          event.target.checked
                        )
                      }
                    />

                    Enabled

                  </label>

                  <button
                    type="button"
                    className="ss-delete-button"
                    title="Remove shift"
                    aria-label={`Remove ${shift.shift_name}`}
                    onClick={() => removeShift(shift.key)}
                    disabled={shifts.length <= 1}
                  >
                    <Trash2 size={17} />
                  </button>

                </div>

              ))}

            </div>

            <button
              type="button"
              className="ss-add-button"
              onClick={addShift}
              disabled={shifts.length >= 24}
            >
              <Plus size={17} />
              Add Shift
            </button>

          </fieldset>

          <div className="ss-coverage">

            <div className="ss-coverage-header">

              <span>Schedule coverage</span>

              <strong>
                {validation.coverage.toFixed(2)}%
              </strong>

            </div>

            <div className="ss-progress">

              <div
                style={{
                  width: `${validation.coverage}%`,
                  background:
                    validation.errors.length
                      ? "#ef4444"
                      : validation.coverage === 100
                        ? "#22c55e"
                        : "#f59e0b",
                }}
              />

            </div>

            <small>
              {validation.covered} scheduled minutes
              {" / "}
              {validation.uncovered} unscheduled minutes
            </small>

          </div>

          {validation.errors.map((item, index) => (

            <div
              className="ss-warning"
              key={index}
            >
              <AlertTriangle size={16} />
              {item}
            </div>

          ))}

          {error && (

            <div className="ss-warning" role="alert">
              <AlertTriangle size={16} />
              {error}
            </div>

          )}

          {message && (

            <div className="ss-success" role="status">
              <CheckCircle2 size={16} />
              {message}
            </div>

          )}

          <footer className="ss-footer">

            <p>
              Saving creates a new schedule revision.
              Historical shift timings remain unchanged.
            </p>

            <button
              type="submit"
              className="ss-save-button"
              disabled={
                busy ||
                loadFailed ||
                validation.errors.length > 0
              }
            >
              <Save size={17} />

              {busy ? "Saving..." : "Save Schedule"}

            </button>

          </footer>

        </form>

      )}

      <div className="ss-history">

        <h3>Schedule History</h3>

        <div className="ss-table-wrapper">

          <table>

            <thead>
              <tr>
                <th>Revision</th>
                <th>Schedule</th>
                <th>Effective From</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {history.map((item) => (

                <tr key={item.schedule_id}>

                  <td>{item.revision}</td>

                  <td>{item.name}</td>

                  <td>{item.effective_from}</td>

                  <td>
                    {item.effective_from > plantDate()
                      ? "Scheduled"
                      : item.schedule_id ===
                        schedule?.schedule_id
                        ? "Active"
                        : "Historical"}
                  </td>

                </tr>

              ))}

              {history.length === 0 && (

                <tr>
                  <td colSpan={4}>
                    No schedule history
                  </td>
                </tr>

              )}

            </tbody>

          </table>

        </div>

      </div>

    </section>
  );
}
