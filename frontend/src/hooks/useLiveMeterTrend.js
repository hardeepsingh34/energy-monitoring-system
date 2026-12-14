
import {
  useEffect,
  useRef,
  useState,
} from "react";


function readParameter(meter, key) {

  if (!meter || meter.status !== "online") {
    return null;
  }

  const parameter = meter.parameters?.[key];

  if (parameter?.quality !== "good") {
    return null;
  }

  return Number.isFinite(parameter.value)
    ? parameter.value
    : null;
}


export function useLiveMeterTrend(
  meter,
  meterId,
  {
    interval = 2000,
    maxPoints = 120,
  } = {}
) {

  const latestMeterRef = useRef(meter);

  const [trend, setTrend] = useState({
    meterId: null,
    points: [],
  });


  useEffect(() => {
    latestMeterRef.current = meter;
  }, [meter]);


  useEffect(() => {

    setTrend({
      meterId,
      points: [],
    });

    if (!meterId) return;


    function sampleMeter() {

      const current = latestMeterRef.current;

      const point = {
        timestamp: Date.now(),

        time: new Date().toLocaleTimeString(
          "en-IN",
          {
            timeZone: "Asia/Kolkata",
            hour12: false,
          }
        ),

        power: readParameter(
          current,
          "active_power"
        ),

        energy: readParameter(
          current,
          "total_energy"
        ),

        powerFactor: readParameter(
          current,
          "power_factor"
        ),

        voltageTHD: readParameter(
          current,
          "voltage_thd_avg"
        ),

        currentTHD: readParameter(
          current,
          "current_thd_avg"
        ),
      };


      setTrend(previous => {

        const previousPoints =
          previous.meterId === meterId
            ? previous.points
            : [];

        return {
          meterId,
          points: [
            ...previousPoints,
            point,
          ].slice(-maxPoints),
        };
      });
    }


    sampleMeter();

    const timer = setInterval(
      sampleMeter,
      interval
    );


    return () => {
      clearInterval(timer);
    };

  }, [meterId, interval, maxPoints]);


  return trend.meterId === meterId
    ? trend.points
    : [];
}
