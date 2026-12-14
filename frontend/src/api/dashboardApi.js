
import axiosClient from "./axiosClient";

export const dashboardApi = {

  getOverview: () =>
    axiosClient.get("/dashboard/overview"),

  getMeter: (deviceId) =>
    axiosClient.get(
      `/dashboard/meters/${encodeURIComponent(deviceId)}`
    ),

  getParameters: () =>
    axiosClient.get("/dashboard/parameters"),

  getLatestReadings: () =>
    axiosClient.get("/readings/latest"),

  getSystemStatus: () =>
    axiosClient.get("/system/status"),

  getDatabaseStatus: () =>
    axiosClient.get("/database/status"),

  getHealth: () =>
    axiosClient.get("/health"),
};
