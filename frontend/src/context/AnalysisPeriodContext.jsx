
import {
  createContext,
  useContext,
  useState,
  useMemo,
  useCallback,
} from "react";

import { shiftApi } from "../api/shiftApi";

import {
  usePollingResource,
} from "../hooks/usePollingResource";


const AnalysisPeriodContext =
  createContext(null);


function getPlantDate() {

  const parts = new Intl.DateTimeFormat(
    "en-CA",
    {
      timeZone: "Asia/Kolkata",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
    }
  ).formatToParts(new Date());

  const get = type =>
    parts.find(part => part.type === type).value;

  return `${get("year")}-${get("month")}-${get("day")}`;
}


export function AnalysisPeriodProvider({
  children,
}) {

  const [mode, setMode] = useState("current");

  const [shiftDate, setShiftDate] =
    useState(getPlantDate);

  const [selectedShiftId, setSelectedShiftId] =
    useState("");


  // ======================================
  // AUTOMATIC SHIFT CONTEXT
  // ======================================

  const fetchContext = useCallback(
    signal => shiftApi.getContext(signal),
    []
  );

  const context = usePollingResource({

    resourceKey: "plant-shift-context",

    fetcher: fetchContext,

    interval: 10000,

    enabled: true,

  });


  // ======================================
  // SHIFTS AVAILABLE ON SELECTED DATE
  // ======================================

  const fetchDateShifts = useCallback(
    signal => shiftApi.getShiftsByDate(
      shiftDate,
      signal
    ),
    [shiftDate]
  );

  const dateShifts = usePollingResource({

    resourceKey: shiftDate,

    fetcher: fetchDateShifts,

    interval: 30000,

    enabled:
      mode === "selected" &&
      Boolean(shiftDate),

  });


  const availableShifts = useMemo(() => {

    return (
      dateShifts.data?.shifts || []
    ).filter(
      shift => shift.status !== "upcoming"
    );

  }, [dateShifts.data]);


  // ======================================
  // RESOLVE ACTIVE ANALYSIS PERIOD
  // ======================================

  const selectedShift = useMemo(() => {

    if (mode === "current") {

      return context.data?.current_shift || null;
    }

    if (mode === "previous") {

      return context.data?.previous_shift || null;
    }

    if (mode === "selected") {

      return availableShifts.find(
        shift => shift.shift_id === selectedShiftId
      ) || null;
    }

    return null;

  }, [
    mode,
    context.data,
    availableShifts,
    selectedShiftId,
  ]);


  const changeShiftDate = useCallback(date => {

    setShiftDate(date);

    setSelectedShiftId("");

  }, []);


  const value = {

    mode,

    setMode,

    shiftDate,

    setShiftDate: changeShiftDate,

    selectedShiftId,

    setSelectedShiftId,

    selectedShift,

    availableShifts,

    currentShift:
      context.data?.current_shift || null,

    previousShift:
      context.data?.previous_shift || null,

    nextShift:
      context.data?.next_shift || null,

    periodKey:
      selectedShift?.shift_instance_key || null,

    isShiftMode:
      mode !== "calendar",

    loading:
      context.loading ||
      dateShifts.loading,

    error:
      context.error ||
      dateShifts.error,

    refreshContext:
      context.refresh,

    today: getPlantDate(),

  };


  return (

    <AnalysisPeriodContext.Provider value={value}>

      {children}

    </AnalysisPeriodContext.Provider>

  );
}


export function useAnalysisPeriod() {

  const context = useContext(
    AnalysisPeriodContext
  );

  if (!context) {

    throw new Error(
      "useAnalysisPeriod must be used inside AnalysisPeriodProvider"
    );
  }

  return context;
}
