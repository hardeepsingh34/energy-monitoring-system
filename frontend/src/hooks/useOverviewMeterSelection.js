import {
  useEffect,
  useMemo,
  useState,
} from "react";

const HIERARCHY_KEY = "overview.selectedHierarchy";
const METER_KEY = "overview.selectedMeters";

function loadSavedMeters() {
  try {
    return JSON.parse(
      localStorage.getItem(METER_KEY) || "{}"
    ) || {};
  } catch {
    return {};
  }
}

export function useOverviewMeterSelection(
  hierarchyModel
) {
  const {
    list,
    id,
    setId,
    hierarchy,
    root,
    live,
  } = hierarchyModel;

  const [savedHierarchyId, setSavedHierarchyId] =
    useState(() =>
      localStorage.getItem(HIERARCHY_KEY) || ""
    );

  const [savedMeters, setSavedMeters] =
    useState(loadSavedMeters);


  // Restore the previously selected hierarchy.

  useEffect(() => {
    if (!list.length) return;

    const exists = list.some(
      item =>
        item.hierarchy_id === savedHierarchyId
    );

    if (exists && id !== savedHierarchyId) {
      setId(savedHierarchyId);
    }
  }, [
    list,
    id,
    savedHierarchyId,
    setId,
  ]);


  // Build meter options in SLD tree order.

  const meterOptions = useMemo(() => {
    if (!hierarchy || !root) return [];

    const childrenMap = new Map();

    for (const node of hierarchy.nodes) {
      const parentId = node.parent_id;

      if (!childrenMap.has(parentId)) {
        childrenMap.set(parentId, []);
      }

      childrenMap.get(parentId).push(node);
    }

    for (const children of childrenMap.values()) {
      children.sort(
        (a, b) =>
          (a.display_order ?? 0) -
          (b.display_order ?? 0)
      );
    }

    const result = [];
    const visited = new Set();

    function visit(node, depth) {
      if (visited.has(node.node_id)) return;

      visited.add(node.node_id);

      result.push({
        ...node,
        depth,
        isRoot: depth === 0,
      });

      const children =
        childrenMap.get(node.node_id) || [];

      children.forEach(child =>
        visit(child, depth + 1)
      );
    }

    visit(root, 0);

    return result;

  }, [hierarchy, root]);


  const savedNodeId = savedMeters[id];

  const selectedNode =
    meterOptions.find(
      node => node.node_id === savedNodeId
    ) || root || null;


  const selectedMeter = selectedNode
    ? live.get(selectedNode.device_id)
    : null;


  function selectHierarchy(hierarchyId) {
    setSavedHierarchyId(hierarchyId);
    setId(hierarchyId);

    localStorage.setItem(
      HIERARCHY_KEY,
      hierarchyId
    );
  }


  function selectMeter(nodeId) {
    const exists = meterOptions.some(
      node => node.node_id === nodeId
    );

    if (!exists) return;

    const updated = {
      ...savedMeters,
      [id]: nodeId,
    };

    setSavedMeters(updated);

    localStorage.setItem(
      METER_KEY,
      JSON.stringify(updated)
    );
  }


  // Use the selected node as the analytical root,
  // without changing the original SLD hierarchy.

  const scopedHierarchyModel = useMemo(
    () => ({
      ...hierarchyModel,
      root: selectedNode,
    }),
    [hierarchyModel, selectedNode]
  );


  return {
    hierarchies: list,
    hierarchyId: id,

    meterOptions,

    selectedNode,
    selectedMeter,

    selectedNodeId:
      selectedNode?.node_id || "",

    selectedMeterId:
      selectedNode?.device_id || null,

    selectHierarchy,
    selectMeter,

    scopedHierarchyModel,

    error: hierarchyModel.error,
  };
}