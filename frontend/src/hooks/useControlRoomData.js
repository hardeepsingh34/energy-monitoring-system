import {
  useMemo,
  useCallback,
} from "react";

import {
  masterDashboardApi,
} from "../api/masterDashboardApi";

import {
  powerQualityApi,
} from "../api/powerQualityApi";

import {
  groupAnalyticsApi,
} from "../api/groupAnalyticsApi";

import {
  demandSettingsApi,
} from "../api/demandSettingsApi";

import {
  usePollingResource,
} from "./usePollingResource";


const REFRESH_INTERVALS = {

  masterDashboard: 60000,

  powerQuality: 3000,

  powerQualityRanking: 5000,

  groupAnalytics: 60000,

  demandSettings: 0,

};


function getSubtreeNodes(nodes, rootNodeId) {

  if (!rootNodeId) return [];

  const childrenMap = new Map();

  for (const node of nodes) {

    const parentId = node.parent_id;

    if (!childrenMap.has(parentId)) {

      childrenMap.set(parentId, []);

    }

    childrenMap.get(parentId).push(node);

  }

  const root = nodes.find(
    node => node.node_id === rootNodeId
  );

  if (!root) return [];

  const result = [];

  const stack = [root];

  const visited = new Set();

  while (stack.length > 0) {

    const node = stack.pop();

    if (visited.has(node.node_id)) {
      continue;
    }

    visited.add(node.node_id);

    result.push(node);

    const children =
      childrenMap.get(node.node_id) || [];

    stack.push(...children);

  }

  return result;

}


export function useControlRoomData(
  hierarchyModel
) {

  const hierarchy =
    hierarchyModel?.hierarchy;

  const root =
    hierarchyModel?.root;

  const liveMap =
    hierarchyModel?.live;


  const hierarchyId =
    hierarchy?.hierarchy_id ||
    hierarchyModel?.id ||
    null;


  const rootNodeId =
    root?.node_id || null;


  const mainMeterDatabaseId =
    root?.device_id || null;


  const mainMeter = mainMeterDatabaseId
    ? liveMap?.get(mainMeterDatabaseId)
    : null;


  const mainMeterEndpointId =
    mainMeter?.device_id || null;


  // ------------------------------------------------
  // Selected hierarchy subtree
  // ------------------------------------------------

  const subtreeNodes = useMemo(() => {

    return getSubtreeNodes(
      hierarchy?.nodes || [],
      rootNodeId
    );

  }, [
    hierarchy?.nodes,
    rootNodeId,
  ]);


  const databaseIdsKey = useMemo(() => {

    return JSON.stringify(
      [...new Set(
        subtreeNodes
          .map(node => node.device_id)
          .filter(Boolean)
      )].sort()
    );

  }, [subtreeNodes]);


  const databaseMeterIds = useMemo(() => {

    return JSON.parse(databaseIdsKey);

  }, [databaseIdsKey]);


  // Convert permanent UUIDs into live endpoint IDs
  // for the existing power quality summary API.

  const endpointIdsKey = useMemo(() => {

    const ids = databaseMeterIds
      .map(id => liveMap?.get(id)?.device_id)
      .filter(Boolean);

    return JSON.stringify(
      [...new Set(ids)].sort()
    );

  }, [
    databaseMeterIds,
    liveMap,
  ]);


  const endpointMeterIds = useMemo(() => {

    return JSON.parse(endpointIdsKey);

  }, [endpointIdsKey]);


  // ------------------------------------------------
  // Master dashboard
  // ------------------------------------------------

  const fetchMasterDashboard = useCallback(
    signal => masterDashboardApi.getSummary(
      mainMeterDatabaseId,
      signal
    ),
    [mainMeterDatabaseId]
  );


  const masterDashboard = usePollingResource({

    resourceKey: mainMeterDatabaseId,

    fetcher: fetchMasterDashboard,

    interval:
      REFRESH_INTERVALS.masterDashboard,

    enabled: !!mainMeterDatabaseId,

  });


  // ------------------------------------------------
  // Power quality summary
  // ------------------------------------------------

  const fetchPowerQuality = useCallback(
    signal => powerQualityApi.getSummary(
      mainMeterEndpointId,
      endpointMeterIds,
      signal
    ),
    [
      mainMeterEndpointId,
      endpointMeterIds,
    ]
  );


  const powerQuality = usePollingResource({

    resourceKey: mainMeterEndpointId
      ? `${mainMeterEndpointId}:${endpointIdsKey}`
      : null,

    fetcher: fetchPowerQuality,

    interval:
      REFRESH_INTERVALS.powerQuality,

    enabled:
      !!mainMeterEndpointId &&
      endpointMeterIds.length > 0,

  });


  // ------------------------------------------------
  // Power quality watchlist
  // ------------------------------------------------

  const fetchRanking = useCallback(
    signal => powerQualityApi.getRanking(
      databaseMeterIds,
      signal,
      10
    ),
    [databaseMeterIds]
  );


  const powerQualityRanking =
    usePollingResource({

      resourceKey: databaseIdsKey,

      fetcher: fetchRanking,

      interval:
        REFRESH_INTERVALS.powerQualityRanking,

      enabled: databaseMeterIds.length > 0,

    });


  // ------------------------------------------------
  // Group analytics
  // ------------------------------------------------

  const fetchGroupAnalytics = useCallback(
    signal => groupAnalyticsApi.getSummary(
      hierarchyId,
      rootNodeId,
      signal,
      10
    ),
    [
      hierarchyId,
      rootNodeId,
    ]
  );


  const groupAnalytics = usePollingResource({

    resourceKey: hierarchyId && rootNodeId
      ? `${hierarchyId}:${rootNodeId}:${hierarchy?.revision ?? 0}`
      : null,

    fetcher: fetchGroupAnalytics,

    interval:
      REFRESH_INTERVALS.groupAnalytics,

    enabled:
      !!hierarchyId &&
      !!rootNodeId,

  });


  // ------------------------------------------------
  // Contract demand settings
  // ------------------------------------------------

  const fetchDemandSettings = useCallback(
    signal => demandSettingsApi.getSettings(
      mainMeterDatabaseId,
      signal
    ),
    [mainMeterDatabaseId]
  );


  const demandSettings = usePollingResource({

    resourceKey: mainMeterDatabaseId,

    fetcher: fetchDemandSettings,

    interval:
      REFRESH_INTERVALS.demandSettings,

    enabled: !!mainMeterDatabaseId,

  });


  const refreshMaster =
    masterDashboard.refresh;

  const refreshSettings =
    demandSettings.refresh;


  const saveDemandSettings = useCallback(
    async settings => {

      if (!mainMeterDatabaseId) {

        throw new Error(
          "No main meter selected"
        );

      }

      const response =
        await demandSettingsApi.saveSettings(
          mainMeterDatabaseId,
          settings
        );

      refreshSettings();

      refreshMaster();

      return response;

    },
    [
      mainMeterDatabaseId,
      refreshSettings,
      refreshMaster,
    ]
  );


  const deleteDemandSettings = useCallback(
    async () => {

      if (!mainMeterDatabaseId) {

        throw new Error(
          "No main meter selected"
        );

      }

      const response =
        await demandSettingsApi.deleteSettings(
          mainMeterDatabaseId
        );

      refreshSettings();

      refreshMaster();

      return response;

    },
    [
      mainMeterDatabaseId,
      refreshSettings,
      refreshMaster,
    ]
  );


  // ------------------------------------------------
  // Combined dashboard state
  // ------------------------------------------------

  const resources = [

    masterDashboard,

    powerQuality,

    powerQualityRanking,

    groupAnalytics,

    demandSettings,

  ];


  const errors = {

    masterDashboard:
      masterDashboard.error,

    powerQuality:
      powerQuality.error,

    powerQualityRanking:
      powerQualityRanking.error,

    groupAnalytics:
      groupAnalytics.error,

    demandSettings:
      demandSettings.error,

  };


  return {

    hierarchyId,

    rootNodeId,

    mainMeterDatabaseId,

    mainMeterEndpointId,

    mainMeter,

    subtreeNodes,

    databaseMeterIds,

    endpointMeterIds,


    consumption:
      masterDashboard.data?.consumption ||
      null,

    demand:
      masterDashboard.data?.demand ||
      null,

    quality:
      powerQuality.data || null,

    groups:
      groupAnalytics.data?.groups || [],

    topConsumers:
      groupAnalytics.data?.top_consumers || [],

    groupSummary:
      groupAnalytics.data || null,

    watchlist:
      powerQualityRanking.data?.watchlist || [],

    rankingSummary:
      powerQualityRanking.data || null,

    contractSettings:
      demandSettings.data || null,


    loading:
      resources.some(item => item.loading),

    refreshing:
      resources.some(item => item.refreshing),

    hasError:
      Object.values(errors).some(Boolean),

    errors,


    updatedAt: {

      masterDashboard:
        masterDashboard.updatedAt,

      powerQuality:
        powerQuality.updatedAt,

      powerQualityRanking:
        powerQualityRanking.updatedAt,

      groupAnalytics:
        groupAnalytics.updatedAt,

      demandSettings:
        demandSettings.updatedAt,

    },


    saveDemandSettings,

    deleteDemandSettings,


    refreshAll() {

      resources.forEach(
        resource => resource.refresh()
      );

    },

  };

}