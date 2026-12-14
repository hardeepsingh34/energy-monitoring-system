
import { useState } from "react";

import {
  Gauge,
  ChevronDown,
  ChevronUp,
  Network,
  Clock,
} from "lucide-react";

import ParameterGroup from "./ParameterGroup";

export default function MeterCard({
  meter,
  defaultExpanded = false,
}) {
  const [expanded, setExpanded] = useState(defaultExpanded);
  const parameters = meter.parameters ?? {};

  const totalParameters = Object.keys(
    parameters
  ).length;

  const goodParameters = Object.values(
    parameters
  ).filter(
    (parameter) => parameter.quality === "good"
  ).length;

  return (
    <article className="meter-card">

      <div className="meter-header">

        <div className="meter-identity">

          <div className="meter-icon">
            <Gauge size={30} />
          </div>

          <div>
            <h2>{meter.model}</h2>

            <p>
              {meter.manufacturer}
              {" · "}
              {meter.device_name}
            </p>
          </div>

        </div>

        <div className="meter-header-actions">

          <span className={`meter-status ${meter.status}`}>
            <span className={`status-dot ${
              meter.status === "online"
                ? "green"
                : meter.status === "offline"
                  ? "red"
                  : "amber"
            }`} />

            {meter.status}
          </span>

          <button
            className="icon-button"
            onClick={() => setExpanded(!expanded)}
            aria-expanded={expanded}
            aria-label={
              expanded
                ? "Collapse meter"
                : "Expand meter"
            }
          >
            {expanded
              ? <ChevronUp />
              : <ChevronDown />}
          </button>

        </div>

      </div>

      <div className="meter-information">

        <span>
          <Network size={15} />
          {meter.ip_address}:{meter.port}
        </span>

        <span>
          Unit ID: {meter.unit_id}
        </span>

        <span>
          {meter.protocol}
        </span>

        <span>
          <Clock size={15} />
          {meter.read_time_ms?.toFixed(0) ?? "--"} ms
        </span>

        <span>
          {goodParameters}/{totalParameters} valid
        </span>

      </div>

      {meter.status !== "online" && (
        <div className="meter-warning">
          Live measurements are currently unavailable.
          {meter.last_error && (
            <span> {meter.last_error}</span>
          )}
        </div>
      )}

      {expanded && (
        <div className="meter-parameter-groups">

          {(meter.groups ?? []).map((group) => (
            <ParameterGroup
              key={group.id}
              group={group}
              parameters={parameters}
            />
          ))}

        </div>
      )}

    </article>
  );
}
