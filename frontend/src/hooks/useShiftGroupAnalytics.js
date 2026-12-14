
import { useCallback } from "react";

import { useAnalysisPeriod } from
  "../context/AnalysisPeriodContext";

import { usePollingResource } from
  "./usePollingResource";

import { shiftGroupAnalyticsApi } from
  "../api/shiftGroupAnalyticsApi";


export function useShiftGroupAnalytics(
  hierarchyModel
) {

  const period = useAnalysisPeriod();

  const hierarchyId =
    hierarchyModel?.hierarchy?.hierarchy_id ||
    hierarchyModel?.id;

  const revision =
    hierarchyModel?.hierarchy?.revision;

  const rootNodeId =
    hierarchyModel?.root?.node_id;

  const shiftId =
    period.selectedShift?.shift_id;

  const shiftDate =
    period.selectedShift?.shift_date;

  const periodKey =
    period.periodKey;

  const enabled = Boolean(
    period.isShiftMode &&
    hierarchyId &&
    rootNodeId &&
    shiftId &&
    shiftDate &&
    !period.error
  );

  const fetcher = useCallback(

    (signal) => {

      return shiftGroupAnalyticsApi.getSummary(
        hierarchyId,
        rootNodeId,
        shiftId,
        shiftDate,
        signal,
        10
      );

    },

    [
      hierarchyId,
      rootNodeId,
      shiftId,
      shiftDate,
    ]
  );

  const resource = usePollingResource({

    resourceKey:
      `${hierarchyId}:${revision}:${rootNodeId}:${periodKey}`,

    fetcher,

    interval: 60000,

    enabled,

  });

  return {

    shift: period.selectedShift,

    summary: resource.data,

    groups: resource.data?.groups ?? [],

    topConsumers:
      resource.data?.top_consumers ?? [],

    loading: resource.loading,

    refreshing: resource.refreshing,

    error: resource.error,

    updatedAt: resource.updatedAt,

    refresh: resource.refresh,

    enabled,

  };
}
