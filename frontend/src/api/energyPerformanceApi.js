import axiosClient from "./axiosClient";

export const energyPerformanceApi = {

  getSummary(deviceId, signal) {
    return axiosClient.get(
      `/energy-performance/${deviceId}`,
      { signal }
    );
  },

  saveProduction(deviceId, payload) {
    return axiosClient.put(
      `/energy-performance/${deviceId}/production`,
      payload
    );
  },

  saveBaseline(deviceId, payload) {
    return axiosClient.put(
      `/energy-performance/${deviceId}/baseline`,
      payload
    );
  },

};