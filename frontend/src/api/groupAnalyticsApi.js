import axiosClient from "./axiosClient";

export const groupAnalyticsApi = {

  getSummary(
    hierarchyId,
    rootNodeId,
    signal,
    topLimit = 10
  ) {

    return axiosClient.post(
      "/group-analytics/summary",
      {
        hierarchy_id: hierarchyId,
        root_node_id: rootNodeId || null,
        top_limit: topLimit,
      },
      { signal }
    );

  },

};