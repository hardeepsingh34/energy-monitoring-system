import axiosClient from "./axiosClient";

export const alertApi = {

  getActiveAlerts() {
    return axiosClient.get("/alerts/active");
  },

  getHistory() {
    return axiosClient.get("/alerts/history");
  },

  getSummary() {
    return axiosClient.get("/alerts/summary");
  },

  acknowledgeAlert(alertId) {
    return axiosClient.post(
      `/alerts/${alertId}/acknowledge`
    );
  },

};