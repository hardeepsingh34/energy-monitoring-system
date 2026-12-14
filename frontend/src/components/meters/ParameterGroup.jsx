
import {
  Activity,
  Zap,
  Waves,
  Gauge,
  BatteryCharging,
} from "lucide-react";

const groupIcons = {
  general: Gauge,
  voltage_ln: Zap,
  voltage_ll: Zap,
  current: Activity,
  voltage_thd: Waves,
  current_thd: Waves,
  power_energy: BatteryCharging,
};

const phaseColors = {
  voltage_l1: "phase-r",
  voltage_l2: "phase-y",
  voltage_l3: "phase-b",

  voltage_l12: "phase-r",
  voltage_l23: "phase-y",
  voltage_l31: "phase-b",

  current_l1: "phase-r",
  current_l2: "phase-y",
  current_l3: "phase-b",

  voltage_thd_l1: "phase-r",
  voltage_thd_l2: "phase-y",
  voltage_thd_l3: "phase-b",

  current_thd_l1: "phase-r",
  current_thd_l2: "phase-y",
  current_thd_l3: "phase-b",
};

function formatValue(parameter) {
  if (
    parameter.quality !== "good" ||
    typeof parameter.value !== "number" ||
    !Number.isFinite(parameter.value)
  ) {
    return "--";
  }

  const precision = Math.min(
    10,
    Math.max(0, parameter.precision ?? 3)
  );

  return parameter.value.toFixed(precision);
}

export default function ParameterGroup({
  group,
  parameters,
}) {
  const Icon = groupIcons[group.id] ?? Gauge;

  const readings = group.parameters
    .map((name) => parameters[name])
    .filter(Boolean);

  if (!readings.length) return null;

  return (
    <section className="parameter-group">

      <div className="parameter-group-header">
        <Icon size={19} />
        <h3>{group.label}</h3>
      </div>

      <div className="parameter-grid">

        {readings.map((parameter) => (
          <div
            className="parameter-item"
            key={parameter.name}
          >

            <span className="parameter-label">
              {parameter.label}
            </span>

            <div className="parameter-reading">

              <strong className={
                parameter.quality === "good"
                  ? phaseColors[parameter.name] ?? ""
                  : "text-muted"
              }>
                {formatValue(parameter)}
              </strong>

              <span className="parameter-unit">
                {parameter.unit}
              </span>

            </div>

            <div className="parameter-quality">
              <span className={`status-dot ${
                parameter.quality === "good"
                  ? "green"
                  : "amber"
              }`} />

              {parameter.quality}
            </div>

          </div>
        ))}

      </div>

    </section>
  );
}
