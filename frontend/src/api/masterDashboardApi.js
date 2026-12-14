import axiosClient from "./axiosClient";

export const masterDashboardApi = {

  getSummary(deviceId, signal) {

    return axiosClient.get(
      `/master-dashboard/${deviceId}`,
      { signal }
    );

  },

};