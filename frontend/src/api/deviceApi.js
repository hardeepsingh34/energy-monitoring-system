
import axiosClient from "./axiosClient";

export const deviceApi = {

  getDevices: () =>
    axiosClient.get("/devices"),

  getDrivers: () =>
    axiosClient.get("/drivers"),

  getNetworkInterfaces: () =>
    axiosClient.get("/network/interfaces"),

  scanDevices: () =>
    axiosClient.post("/devices/scan"),

  registerDevice: ({
    ipAddress,
    port = 502,
    unitId = 1,
    manufacturer,
    modelName,
  }) =>
    axiosClient.post("/devices/register", {
      ip_address: ipAddress,
      port,
      unit_id: unitId,
      manufacturer,
      model_name: modelName,
    }),

  getRestorationStatus: () =>
    axiosClient.get("/devices/restoration/status"),
};
