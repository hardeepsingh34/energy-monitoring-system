import {
  Network,
  Gauge,
  CircleAlert,
} from "lucide-react";

export default function MeterSelector({
  selection,
}) {
  const {
    hierarchies,
    hierarchyId,
    meterOptions,
    selectedNode,
    selectedNodeId,
    selectedMeter,
    selectHierarchy,
    selectMeter,
    error,
  } = selection;

  console.log("SLD Hierarchies:", hierarchies);
console.log("SLD Nodes:", meterOptions);
console.log("Selected Meter:", selectedMeter);

  return (
    <div className="ov-meter-selector">

      <div className="ov-selector-field">

        <label htmlFor="ov-hierarchy-select">
          <Network size={15} />
          Electrical Hierarchy
        </label>

        <select
          id="ov-hierarchy-select"
          value={hierarchyId}
          onChange={event =>
            selectHierarchy(event.target.value)
          }
          disabled={!hierarchies.length}
        >
          {!hierarchies.length && (
            <option value="">
              No hierarchy available
            </option>
          )}

          {hierarchies.map(hierarchy => (
            <option
              key={hierarchy.hierarchy_id}
              value={hierarchy.hierarchy_id}
            >
              {hierarchy.hierarchy_name ||
                hierarchy.hierarchy_id}
            </option>
          ))}
        </select>

      </div>


      <div className="ov-selector-field">

        <label htmlFor="ov-meter-select">
          <Gauge size={15} />
          Monitoring Meter
        </label>

        <select
          id="ov-meter-select"
          value={selectedNodeId}
          onChange={event =>
            selectMeter(event.target.value)
          }
          disabled={!meterOptions.length}
        >
          {!meterOptions.length && (
            <option value="">
              No meter available
            </option>
          )}

          {meterOptions.map(node => (
            <option
              key={node.node_id}
              value={node.node_id}
            >
              {"\u00A0\u00A0".repeat(node.depth)}

              {node.depth > 0 ? "↳ " : ""}

              {node.node_name}

              {node.isRoot
                ? " (Main Incomer)"
                : ""}
            </option>
          ))}
        </select>

      </div>


      {selectedNode && (
        <div className="ov-selected-meter">

          <div className="ov-selected-meter-info">
            <small>Monitoring scope</small>

            <strong>
              {selectedNode.node_name}
            </strong>
          </div>

          <span
            className={`ov-selected-status ${
              selectedMeter?.status || "unavailable"
            }`}
          >
            <i />

            {selectedMeter?.status ||
              "Unavailable"}
          </span>

        </div>
      )}


      {error && (
        <div className="ov-selector-error">
          <CircleAlert size={15} />
          {error}
        </div>
      )}

    </div>
  );
}