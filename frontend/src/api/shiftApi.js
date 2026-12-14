
import axiosClient from "./axiosClient";

export const shiftApi = {

  getSchedule(targetDate, signal) {
    return axiosClient.get("/shifts/schedule", {
      params: targetDate
        ? { target_date: targetDate }
        : {},
      signal,
    });
  },

  getHistory(signal) {
    return axiosClient.get("/shifts/history", {
      signal,
    });
  },

  validateSchedule(payload) {
    return axiosClient.post(
      "/shifts/validate",
      payload
    );
  },

  saveSchedule(payload) {
    return axiosClient.post(
      "/shifts/schedule",
      payload
    );
  },

  getContext(signal) {
    return axiosClient.get("/shifts/context", {
      signal,
    });
  },

  getShiftsByDate(shiftDate, signal) {
    return axiosClient.get("/shifts/by-date", {
      params: {
        shift_date: shiftDate,
      },
      signal,
    });
  },

  getSelectedShift(shiftId, shiftDate, signal) {
    return axiosClient.get("/shifts/selected", {
      params: {
        shift_id: shiftId,
        shift_date: shiftDate,
      },
      signal,
    });
  },

};
