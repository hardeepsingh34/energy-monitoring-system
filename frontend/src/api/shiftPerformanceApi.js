
import axiosClient from "./axiosClient";

export const shiftPerformanceApi = {

  getCurrent(deviceId, signal) {

    return axiosClient.get(
      `/shift-performance/${deviceId}/current`,
      { signal }
    );
  },

  getPrevious(deviceId, signal) {

    return axiosClient.get(
      `/shift-performance/${deviceId}/previous`,
      { signal }
    );
  },

  getSelected(
    deviceId,
    shiftId,
    shiftDate,
    signal
  ) {

    return axiosClient.get(
      `/shift-performance/${deviceId}/selected`,
      {
        params: {
          shift_id: shiftId,
          shift_date: shiftDate,
        },
        signal,
      }
    );
  },

  saveProduction(deviceId, payload) {

    return axiosClient.put(
      `/shift-performance/${deviceId}/production`,
      payload
    );
  },

};
