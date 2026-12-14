import { memo, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import "../styles/hierarchy-sld.css";

const value = (m, k) =>
  m?.status === "online" &&
  m.parameters?.[k]?.quality === "good" &&
  Number.isFinite(m.parameters[k].value)
    ? m.parameters[k].value
    : null;

const fmt = (v) =>
  v == null
    ? "—"
    : v.toLocaleString("en-IN", {
        maximumFractionDigits: 2,
      });

const Meter = memo(function Meter({
  node,
  meter,
  childrenCount,
  collapsed,
  onToggle,
  onSelect,
}) {
  const status = meter?.status || "unavailable";

  return (
    <div className="hs-meter">
      <button
        className="hs-reading"
        onClick={() => onSelect(node, meter)}
      >
        <span>{node.node_name}</span>

        <strong>
          {fmt(value(meter, "active_power"))} kW
        </strong>

        <small>
          PF {fmt(value(meter, "power_factor"))} · {status}
        </small>
      </button>
      {/* {childrenCount > 0 && (
        <button
          className="hs-expand"
          onClick={() => onToggle(node.node_id)}
          aria-expanded={!collapsed}
        >
          {collapsed ? "Expand" : "Collapse"} ({childrenCount})
        </button>
      )} */}
      
    </div>
  );
});

export default function HierarchySLD({ model, onSelect }) {
  const {
    hierarchy,
    root,
    live,
    list,
    id,
    setId,
    error,
    reload,
  } = model;

  const [collapsed, setCollapsed] = useState(new Set());
  const [focus, setFocus] = useState(null);
  const [zoom, setZoom] = useState(1);

  const tree = useMemo(() => {
    const nodes = hierarchy?.nodes || [];

    const byId = new Map(
      nodes.map((n) => [n.node_id, n])
    );

    const children = new Map();

    for (const n of nodes) {
      const a = children.get(n.parent_id) || [];

      a.push(n);

      children.set(n.parent_id, a);
    }

    for (const a of children.values()) {
      a.sort(
        (a, b) => a.display_order - b.display_order
      );
    }

    return {
      byId,
      children,
    };
  }, [hierarchy]);

  const layout = useMemo(() => {
    const start = tree.byId.get(focus) || root;

    if (!start) {
      return {
        nodes: [],
        edges: [],
        width: 0,
        height: 0,
      };
    }

    const stack = [
      {
        n: start,
        depth: 0,
      },
    ];

    const ordered = [];
    const seen = new Set();
    const pos = new Map();

    let leaf = 0;
    let maxDepth = 0;

    while (stack.length) {
      const item = stack.pop();

      if (seen.has(item.n.node_id)) {
        continue;
      }

      seen.add(item.n.node_id);

      ordered.push(item);

      maxDepth = Math.max(maxDepth, item.depth);

      const kids = collapsed.has(item.n.node_id)
        ? []
        : tree.children.get(item.n.node_id) || [];

      for (const n of [...kids].reverse()) {
        stack.push({
          n,
          depth: item.depth + 1,
        });
      }
    }

    // Assign leaf slots in traversal order,
    // then center parents bottom-up.

    for (const { n, depth } of ordered) {
      const kids = collapsed.has(n.node_id)
        ? []
        : tree.children.get(n.node_id) || [];

      if (!kids.length) {
        pos.set(n.node_id, {
          x: leaf++ * 210 + 15,
          y: depth * 150 + 15,
        });
      }
    }

    for (const { n, depth } of [...ordered].reverse()) {
      if (pos.has(n.node_id)) {
        continue;
      }

      const kids = (tree.children.get(n.node_id) || [])
        .map((k) => pos.get(k.node_id))
        .filter(Boolean);

      pos.set(n.node_id, {
        x: kids.length
          ? (kids[0].x + kids.at(-1).x) / 2
          : leaf++ * 210 + 15,

        y: depth * 150 + 15,
      });
    }

    const edges = ordered
      .filter(
        ({ n }) =>
          n.node_id !== start.node_id &&
          pos.has(n.parent_id)
      )
      .map(({ n }) => ({
        id: n.node_id,
        a: pos.get(n.parent_id),
        b: pos.get(n.node_id),
      }));

    return {
      nodes: ordered.map(({ n }) => ({
        n,
        ...pos.get(n.node_id),
      })),

      edges,

      width: Math.max(210, leaf * 210 + 30),

      height: (maxDepth + 1) * 150 + 15,
    };
  }, [tree, root, focus, collapsed]);

  function toggle(key) {
    setCollapsed((old) => {
      const next = new Set(old);

      next.has(key)
        ? next.delete(key)
        : next.add(key);

      return next;
    });
  }

  return (
    <div className="hs-root">
      <div className="hs-toolbar">
        <select
          aria-label="Distribution hierarchy"
          value={id}
          onChange={(e) => {
            setId(e.target.value);
            setFocus(null);
            setCollapsed(new Set());
          }}
        >
          <option value="" disabled>
            Select hierarchy
          </option>

          {list.map((h) => (
            <option
              key={h.hierarchy_id}
              value={h.hierarchy_id}
            >
              {h.hierarchy_name}
            </option>
          ))}
        </select>

        <button onClick={reload}>
          Refresh
        </button>

        <Link to="/hierarchy">
          Edit hierarchy
        </Link>

        <button
          onClick={() =>
            setZoom((z) => Math.max(0.4, z - 0.1))
          }
        >
          −
        </button>

        <button
          onClick={() =>
            setZoom((z) => Math.min(1.5, z + 0.1))
          }
        >
          +
        </button>

        <button
          onClick={() => {
            setFocus(null);
            setCollapsed(new Set());
            setZoom(1);
          }}
        >
          Reset view
        </button>
      </div>

      {error ? (
        <p role="alert">
          {error}
        </p>
      ) : !root ? (
        <p>
          No saved hierarchy loaded. Create one in Meter
          Hierarchy.
        </p>
      ) : (
        <>
          <small>
            Revision {hierarchy.revision} · configured topology,
            not verified energization
          </small>

          <div className="hs-scroll">
            <div
              style={{
                width: layout.width * zoom,
                height: layout.height * zoom,
                position: "relative",
              }}
            >
              <div
                className="hs-canvas"
                style={{
                  width: layout.width,
                  height: layout.height,
                  transform: `scale(${zoom})`,
                }}
              >
                <svg
                  className="hs-wires"
                  width={layout.width}
                  height={layout.height}
                  aria-hidden="true"
                >
                  {layout.edges.map(({ id, a, b }) => (
                    <path
                      key={id}
                      d={`M${a.x + 90} ${a.y + 110} V${a.y + 130} H${b.x + 90} V${b.y}`}
                    />
                  ))}
                </svg>

                {layout.nodes.map(({ n, x, y }) => (
                  <div
                    key={n.node_id}
                    className="hs-node"
                    style={{
                      left: x,
                      top: y,
                    }}
                  >
                    <Meter
                      node={n}
                      meter={live.get(n.device_id)}
                      childrenCount={
                        tree.children.get(n.node_id)?.length || 0
                      }
                      collapsed={collapsed.has(n.node_id)}
                      onToggle={toggle}
                      onSelect={onSelect}
                    />

                    {/* {(tree.children.get(n.node_id)?.length ||
                      0) > 0 && (
                      // <button
                      //   className="hs-focus"
                      //   onClick={() => setFocus(n.node_id)}
                      // >
                      //   View branch
                      // </button>
                    )} */}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}