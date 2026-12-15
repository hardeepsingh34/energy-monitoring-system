import { useEffect, useState } from "react";

import { useMeters } from "./useMeters";
import { useMeterHierarchy } from "./useMeterHierarchy";
import { useControlRoomData } from "./useControlRoomData";
import {
  useOverviewMeterSelection,
} from "./useOverviewMeterSelection";
import {
  useAnalysisPeriod,
} from "../context/AnalysisPeriodContext";

import {
  usePeriodAnalytics,
} from "./usePeriodAnalytics";

import {
  useShiftGroupAnalytics,
} from "./useShiftGroupAnalytics";

export function readParameter(meter, name, unit) {
  if (meter?.status !== "online") return null;

  const parameter = meter.parameters?.[name];

  if (
    parameter?.quality !== "good" ||
    !Number.isFinite(parameter.value)
  ) {
    return null;
  }

  if (unit && parameter.unit !== unit) {
    return null;
  }

  return parameter.value;
}

export function useOverviewData() {
  const meterContext = useMeters();

  const hierarchyModel = useMeterHierarchy(
  meterContext.meters
);

const meterSelection =
  useOverviewMeterSelection(hierarchyModel);

const controlRoom = useControlRoomData(
  meterSelection.scopedHierarchyModel
);

  const mainMeter = controlRoom.mainMeter;

  const mainMeterId =
    controlRoom.mainMeterDatabaseId;

  const activePower = readParameter(
    mainMeter,
    "active_power",
    "kW"
  );
  const period = useAnalysisPeriod();

const periodData = usePeriodAnalytics(
  controlRoom.mainMeterDatabaseId
);

const shiftGroupData = useShiftGroupAnalytics(
  meterSelection.scopedHierarchyModel
);

  const powerFactor = readParameter(
    mainMeter,
    "power_factor"
  );

  const [history, setHistory] = useState({
    meterId: null,
    points: [],
  });

  // Collect a short live trend every 5 seconds.
  useEffect(() => {
    if (!mainMeterId) return;

    const timestamp = Date.now();

    setHistory((previous) => {
      const points =
        previous.meterId === mainMeterId
          ? previous.points
          : [];

      const lastPoint = points.at(-1);

      if (
        lastPoint &&
        timestamp - lastPoint.timestamp < 5000
      ) {
        return previous;
      }

      const point = {
        timestamp,

        time: new Date(timestamp).toLocaleTimeString(
          "en-IN",
          {
            timeZone: "Asia/Kolkata",
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit",
            hour12: false,
          }
        ),

        power: activePower,
        powerFactor: powerFactor,
      };

      return {
        meterId: mainMeterId,
        points: [...points, point].slice(-120),
      };
    });
  }, [
    mainMeterId,
    activePower,
    powerFactor,
    meterContext.cycleCount,
  ]);

  const liveTrend =
    history.meterId === mainMeterId
      ? history.points
      : [];

  const consumption = controlRoom.consumption;
  const demand = controlRoom.demand;

  const meterStatus = [
    {
      name: "Online",
      value: meterContext.onlineDevices ?? 0,
      color: "#22c55e",
    },
    {
      name: "Offline",
      value: meterContext.offlineDevices ?? 0,
      color: "#ef4444",
    },
    {
      name: "Unavailable",
      value: meterContext.unavailableDevices ?? 0,
      color: "#f59e0b",
    },
  ];

  const consumptionComparison = [
    {
      name: "Yesterday",
      energy: consumption?.yesterday?.value ?? null,
    },
    {
      name: "Today",
      energy: consumption?.today?.value ?? null,
    },
  ];

  const monthlyComparison = [
    {
      name: "Last Month",
      energy: consumption?.last_month?.value ?? null,
    },
    {
      name: "This Month",
      energy: consumption?.this_month?.value ?? null,
    },
  ];

  return {
  ...meterContext,

  meterSelection, // IMPORTANT

  mainMeter,
  mainMeterId,
  activePower,
  powerFactor,

  consumption,
  demand,

  liveTrend,
  meterStatus,

  consumptionComparison,
  monthlyComparison,

  meterSelection,

period,
periodData,
shiftGroupData,

isShiftMode: period.isShiftMode,

shift: periodData.shift,

shiftConsumption: periodData.consumption,

shiftDemand: periodData.demand,

shiftPerformance: periodData.performance,

shiftTrend: periodData.trend,

shiftTopConsumers:
  shiftGroupData.topConsumers ?? [],

  topConsumers:
    controlRoom.topConsumers ?? [],

  analyticsError:
    controlRoom.hasError,

  refreshAnalytics:
    controlRoom.refreshAll,
};
}