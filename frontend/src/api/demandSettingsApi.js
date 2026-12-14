import axiosClient from "./axiosClient";

export const demandSettingsApi = {

  getSettings(deviceId, signal) {

    return axiosClient.get(
      `/demand-settings/${deviceId}`,
      { signal }
    );

  },

  saveSettings(deviceId, settings) {

    return axiosClient.put(
      `/demand-settings/${deviceId}`,
      settings
    );

  },

  deleteSettings(deviceId) {

    return axiosClient.delete(
      `/demand-settings/${deviceId}`
    );

  },

};