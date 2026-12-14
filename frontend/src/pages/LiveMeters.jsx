
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

import {
  Search,
  Gauge,
} from "lucide-react";

import { useMeters } from "../hooks/useMeters";
import MeterCard from "../components/meters/MeterCard";

export default function LiveMeters() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [searchParams, setSearchParams] = useSearchParams();
 

  const {
    meters,
    loading,
    totalDevices,
    onlineDevices,
    offlineDevices,
    apiError,
  } = useMeters();
   

  const filteredMeters = meters.filter((meter) => {
    const searchText = [
      meter.model,
      meter.manufacturer,
      meter.device_name,
      meter.ip_address,
    ].join(" ").toLowerCase();

    const matchesSearch = searchText.includes(
      search.toLowerCase()
    );

    const matchesStatus =
      statusFilter === "all" ||
      meter.status === statusFilter;

    return matchesSearch && matchesStatus;
  });
  const selectedDeviceId = searchParams.get("device");
  const displayedMeters = selectedDeviceId
  ? meters.filter(
      (meter) => meter.device_id === selectedDeviceId
    )
  : filteredMeters;
  
  return (
    <div className="page">

      <div className="page-heading">
        <div>
          <h1>Live Energy Meters</h1>
          <p>Real-time electrical parameter monitoring</p>
        </div>
      </div>

      <div className="meter-summary">

        <div>
          <span>Total meters</span>
          <strong>{totalDevices}</strong>
        </div>

        <div>
          <span>Online</span>
          <strong className="text-green">
            {onlineDevices}
          </strong>
        </div>

        <div>
          <span>Offline</span>
          <strong className="text-red">
            {offlineDevices}
          </strong>
        </div>

      </div>

      <div className="filter-bar">

        <div className="search-box">
          <Search size={19} />

          <input
            type="search"
            placeholder="Search meter, model or IP..."
            value={search}
            onChange={(event) =>
              setSearch(event.target.value)
            }
          />
        </div>

        <select
          value={statusFilter}
          onChange={(event) =>
            setStatusFilter(event.target.value)
          }
        >
          <option value="all">All statuses</option>
          <option value="online">Online</option>
          <option value="offline">Offline</option>
          <option value="stale">Stale</option>
          <option value="waiting">Waiting</option>
        </select>

      </div>

      {loading && (
        <div className="empty-state">
          Loading energy meters...
        </div>
      )}

      {apiError && (
        <div className="meter-warning">
          {apiError}
        </div>
      )}

      {!loading && !filteredMeters.length && (
        <div className="empty-state">
          <Gauge size={40} />
          <h3>No matching energy meters</h3>
          <p>Check the connection or search filters.</p>
        </div>
      )}

      <div className="meters-list">
      {selectedDeviceId && (
  <button
    className="back-to-meters"
    onClick={() => {
      setSearchParams((previous) => {
        const next = new URLSearchParams(previous);
        next.delete("device");
        return next;
      });
    }}
  >
    <ArrowLeft size={18} />
    Back to All Meters
  </button>
)}
        {displayedMeters.map((meter) => (
  <MeterCard
    key={`${meter.device_id}-${Boolean(selectedDeviceId)}`}
    meter={meter}
    defaultExpanded={Boolean(selectedDeviceId)}
  />
))}

      </div>

    </div>
  );
}


