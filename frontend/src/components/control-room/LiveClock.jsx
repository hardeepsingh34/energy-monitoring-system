
import {
  memo,
  useEffect,
  useState,
} from "react";

import { Clock } from "lucide-react";


const LiveClock = memo(function LiveClock() {

  const [now, setNow] = useState(
    () => new Date()
  );


  useEffect(() => {

    const timer = setInterval(() => {
      setNow(new Date());
    }, 1000);

    return () => clearInterval(timer);

  }, []);


  const time = now.toLocaleTimeString(
    "en-IN",
    {
      timeZone: "Asia/Kolkata",
      hour12: false,
    }
  );


  const date = now.toLocaleDateString(
    "en-IN",
    {
      timeZone: "Asia/Kolkata",
      day: "2-digit",
      month: "short",
      year: "numeric",
    }
  );


  return (
    <div className="cr-live-clock">

      <Clock size={17} />

      <div>
        <strong>{time}</strong>
        <small>{date} IST</small>
      </div>

    </div>
  );
});


export default LiveClock;
