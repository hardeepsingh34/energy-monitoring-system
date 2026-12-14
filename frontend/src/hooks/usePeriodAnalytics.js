
import { useCallback } from "react";

import {
  useAnalysisPeriod,
} from "../context/AnalysisPeriodContext";

import {
  shiftAnalyticsApi,
} from "../api/shiftAnalyticsApi";

import {
  shiftPerformanceApi,
} from "../api/shiftPerformanceApi";

import {
  energyPerformanceApi,
} from "../api/energyPerformanceApi";

import {
  usePollingResource,
} from "./usePollingResource";


export function usePeriodAnalytics(deviceId) {

  const period = useAnalysisPeriod();

  const shiftId =
    period.selectedShift?.shift_id;

  const shiftDate =
    period.selectedShift?.shift_date;

  const periodKey =
    period.periodKey;

  const enabled = Boolean(

    deviceId &&
    shiftId &&
    shiftDate &&
    period.isShiftMode &&
    !period.error

  );


  // ======================================
  // SHIFT CONSUMPTION AND DEMAND
  // ======================================

  const fetchAnalytics = useCallback(

    signal => shiftAnalyticsApi.getSelected(

      deviceId,

      shiftId,

      shiftDate,

      signal
    ),

    [
      deviceId,
      shiftId,
      shiftDate,
    ]
  );


  const analytics = usePollingResource({

    resourceKey: `${deviceId}:${periodKey}`,

    fetcher: fetchAnalytics,

    interval: 60000,

    enabled,

  });


  // ======================================
  // SHIFT ENERGY PERFORMANCE
  // ======================================

  const fetchPerformance = useCallback(

    signal => shiftPerformanceApi.getSelected(

      deviceId,

      shiftId,

      shiftDate,

      signal
    ),

    [
      deviceId,
      shiftId,
      shiftDate,
    ]
  );


  const performance = usePollingResource({

    resourceKey: `${deviceId}:${periodKey}`,

    fetcher: fetchPerformance,

    interval: 60000,

    enabled,

  });


  const refreshPerformance =
    performance.refresh;


  // ======================================
  // SAVE SHIFT PRODUCTION
  // ======================================

  const saveProduction = useCallback(

    async payload => {

      if (!deviceId || !shiftId || !shiftDate) {

        throw new Error(
          "No meter or shift selected"
        );
      }

      const result =
        await shiftPerformanceApi.saveProduction(

          deviceId,

          {
            production_mt: payload.production_mt,

            remarks: payload.remarks,

            shift_id: shiftId,

            shift_date: shiftDate,
          }
        );

      refreshPerformance();

      return result;

    },

    [
      deviceId,
      shiftId,
      shiftDate,
      refreshPerformance,
    ]
  );


  // ======================================
  // SAVE ENERGY BASELINE
  // ======================================

  const saveBaseline = useCallback(

    async payload => {

      if (!deviceId) {

        throw new Error("No meter selected");
      }

      const result =
        await energyPerformanceApi.saveBaseline(

          deviceId,

          payload
        );

      refreshPerformance();

      return result;

    },

    [
      deviceId,
      refreshPerformance,
    ]
  );


  return {

    shift: period.selectedShift,

    analytics: analytics.data,

    performance: performance.data,

    consumption:
      analytics.data?.consumption || null,

    demand:
      analytics.data?.demand || null,

    trend:
      analytics.data?.trend || [],

    loading:
      analytics.loading ||
      performance.loading,

    refreshing:
      analytics.refreshing ||
      performance.refreshing,

    error:
      analytics.error ||
      performance.error,

    performanceResource: {

      data: performance.data,

      loading: performance.loading,

      refreshing: performance.refreshing,

      error: performance.error,

      refresh: performance.refresh,

      saveProduction,

      saveBaseline,

    },

    refresh() {

      analytics.refresh();

      performance.refresh();
    },

  };
}
