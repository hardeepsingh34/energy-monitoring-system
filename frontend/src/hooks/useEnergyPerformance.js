import { useCallback } from "react";

import { energyPerformanceApi } from
  "../api/energyPerformanceApi";

import { usePollingResource } from
  "./usePollingResource";


export function useEnergyPerformance(deviceId) {

  const fetchSummary = useCallback(
    (signal) => {
      return energyPerformanceApi.getSummary(
        deviceId,
        signal
      );
    },
    [deviceId]
  );

  const resource = usePollingResource({
    resourceKey: deviceId,
    fetcher: fetchSummary,
    interval: 60000,
    enabled: Boolean(deviceId),
  });


  const saveProduction = useCallback(
    async (payload) => {

      if (!deviceId) {
        throw new Error("No main meter selected");
      }

      const result =
        await energyPerformanceApi.saveProduction(
          deviceId,
          payload
        );

      resource.refresh();

      return result;
    },
    [deviceId, resource.refresh]
  );


  const saveBaseline = useCallback(
    async (payload) => {

      if (!deviceId) {
        throw new Error("No main meter selected");
      }

      const result =
        await energyPerformanceApi.saveBaseline(
          deviceId,
          payload
        );

      resource.refresh();

      return result;
    },
    [deviceId, resource.refresh]
  );


  return {
    data: resource.data,
    loading: resource.loading,
    refreshing: resource.refreshing,
    error: resource.error,
    updatedAt: resource.updatedAt,

    saveProduction,
    saveBaseline,

    refresh: resource.refresh,
  };
}