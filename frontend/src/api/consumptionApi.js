
import axiosClient from "./axiosClient";

export const consumptionApi = {

  getConsumption: ({
    deviceId,
    startTime,
    endTime,
    timezone = "Asia/Kolkata",
  }) =>
    axiosClient.get("/history/consumption", {
      params: {
        device_id: deviceId,
        start_time: startTime,
        end_time: endTime,
        timezone_name: timezone,
      },
    }),

  getTrends: ({
    deviceId,
    startTime,
    endTime,
    interval = "hour",
    timezone = "Asia/Kolkata",
  }) =>
    axiosClient.get("/history/consumption/trends", {
      params: {
        device_id: deviceId,
        start_time: startTime,
        end_time: endTime,
        interval,
        timezone_name: timezone,
      },
    }),
};
