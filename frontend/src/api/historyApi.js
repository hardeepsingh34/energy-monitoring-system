
import axiosClient from "./axiosClient";

export const historyApi = {

  getDevices: () =>
    axiosClient.get("/history/devices"),

  getParameters: (deviceId) =>
    axiosClient.get("/history/parameters", {
      params: {
        device_id: deviceId,
      },
    }),

  getReadings: ({
    deviceId,
    startTime,
    endTime,
    limit = 500,
    beforeId,
  }) =>
    axiosClient.get("/history/readings", {
      params: {
        device_id: deviceId,
        start_time: startTime,
        end_time: endTime,
        limit,
        before_id: beforeId,
      },
    }),

  getTrends: ({
    deviceId,
    parameters,
    startTime,
    endTime,
    interval = "5m",
  }) =>
    axiosClient.get("/history/trends", {
      params: {
        device_id: deviceId,
        parameters: parameters.join(","),
        start_time: startTime,
        end_time: endTime,
        interval,
      },
    }),

  getSummary: ({
    deviceId,
    parameters,
    startTime,
    endTime,
  }) =>
    axiosClient.get("/history/summary", {
      params: {
        device_id: deviceId,
        parameters: parameters.join(","),
        start_time: startTime,
        end_time: endTime,
      },
    }),

  exportCSV: ({
    deviceId,
    parameters,
    startTime,
    endTime,
    includeQuality = false,
  }) => {

    const query = new URLSearchParams({
      device_id: deviceId,
      timezone_name: "Asia/Kolkata",
      include_quality: String(includeQuality),
    });

    if (parameters?.length) {
      query.set("parameters", parameters.join(","));
    }

    if (startTime) {
      query.set("start_time", startTime);
    }

    if (endTime) {
      query.set("end_time", endTime);
    }

    const baseUrl = import.meta.env.VITE_API_BASE_URL;

    const link = document.createElement("a");

    link.href = `${baseUrl}/history/export?${query}`;
    link.download = "";

    document.body.appendChild(link);

    link.click();
    link.remove();
  },
};
