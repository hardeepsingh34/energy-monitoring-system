
import axiosClient from "./axiosClient";

export const shiftAnalyticsApi = {

  getCurrent(deviceId, signal) {

    return axiosClient.get(
      `/shift-analytics/${deviceId}/current`,
      { signal }
    );
  },

  getPrevious(deviceId, signal) {

    return axiosClient.get(
      `/shift-analytics/${deviceId}/previous`,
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
      `/shift-analytics/${deviceId}/selected`,
      {
        params: {
          shift_id: shiftId,
          shift_date: shiftDate,
        },
        signal,
      }
    );
  },

};
