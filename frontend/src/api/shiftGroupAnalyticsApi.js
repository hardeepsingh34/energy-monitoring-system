import axiosClient from "./axiosClient";

export const shiftGroupAnalyticsApi = {

  getSummary(
    hierarchyId,
    rootNodeId,
    shiftId,
    shiftDate,
    signal,
    topLimit = 10
  ) {

    return axiosClient.post(
      "/group-analytics/shift",

      {
        hierarchy_id: hierarchyId,
        root_node_id: rootNodeId,
        shift_id: shiftId,
        shift_date: shiftDate,
        top_limit: topLimit,
      },

      { signal }
    );
  },
};