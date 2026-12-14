import axiosClient from "./axiosClient";

export const powerQualityApi = {

  getSummary(mainMeterId, meterIds, signal) {

    return axiosClient.post(
      "/power-quality/summary",
      {
        main_meter_id: mainMeterId,
        meter_ids: meterIds,
      },
      { signal }
    );

  },

  getRanking(meterIds, signal, limit = 10) {

    return axiosClient.post(
      "/power-quality/ranking",
      {
        meter_ids: meterIds,
        limit,
        include_normal: true,
        include_unavailable: false,
      },
      { signal }
    );

  },

  getThresholds(signal) {

    return axiosClient.get(
      "/power-quality/thresholds",
      { signal }
    );

  },

};