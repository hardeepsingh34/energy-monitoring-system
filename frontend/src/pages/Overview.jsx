
import {
  Gauge,
  Wifi,
  WifiOff,
  Zap,
  Activity,
  ArrowUpRight,
} from "lucide-react";

import { Link } from "react-router-dom";
import { useMeters } from "../hooks/useMeters";
import { useNavigate } from "react-router-dom";

function StatCard({
  label,
  value,
  icon: Icon,
  color,
  description,
  unit
}) {
  return (
    <div className="overview-stat">
       {/* <div className="label-value-container">
        <div className={`stat-icon ${color}`}>
        <Icon size={18} />
      </div>
      </div> */}
   
        <span>{label}</span>
        <div className="value-container">
          <strong>{value}</strong>
          <span className="unit">{unit}</span>
        </div>
      </div>
  );
}

export default function Overview() {
  const {
    meters,
    onlineMeters,
    totalDevices,
    onlineDevices,
    offlineDevices,
    unavailableDevices,
    cycleTimeMs,
  } = useMeters();

  const navigate = useNavigate();

const handleMeterClick = (meter) => {
  navigate(
    `/meters?device=${encodeURIComponent(meter.device_id)}`
  );
};
  const powerReadings = onlineMeters
    .map((meter) => meter.parameters?.active_power)
    .filter(
      (parameter) =>
        parameter?.quality === "good" &&
        parameter.unit === "kW" &&
        Number.isFinite(parameter.value)
    );

  const totalPower = powerReadings.reduce(
    (sum, parameter) => sum + parameter.value,
    0
  );

  return (
    <div className="page">
      <div className="page-heading">
          

        {/* <Link
          to="/meters"
          className="primary-button"
        >
          Live meters
          <ArrowUpRight size={17} />
        </Link> */}
      </div>

      <div className="overview-grid">

        {/* <StatCard
          label="Registered meters"
          value={totalDevices}
          icon={Gauge}
          color="blue"
          description="Configured devices"
        /> */}

        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />

        <StatCard
          label="Active power"
          value={
            powerReadings.length
              ? `${totalPower.toFixed(3)}`
              : "--"
          }
          icon={Zap}
          color="amber"
          description={
            `${powerReadings.length}/${totalDevices} meters contributing`
          }
          unit="kW"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />

        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />
        <StatCard
          label="Online meters"
          value={`${onlineDevices}/${totalDevices}`}
          icon={Wifi}
          color="green"
          description="Active communication"
        />

      </div>

      <section className="overview-panel">

        <div className="panel-heading">
          <h2>Registered Energy Meters</h2>

          <span className="cycle-label">
            <Activity size={16} />
            {cycleTimeMs?.toFixed(0) ?? "--"} ms cycle
          </span>
        </div>

        <div className="table-wrapper">

          <table className="device-table">

            <thead>
              <tr>
                <th>Device</th>
                <th>IP Address</th>
                <th>Frequency</th>
                <th>Active Power</th>
                <th>Parameters</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {meters.map((meter) => (
                <tr
  key={meter.device_id}
  className="clickable-meter-row"
  onClick={() => handleMeterClick(meter)}
  tabIndex={0}
  onKeyDown={(event) => {
    if (event.key === "Enter") {
      handleMeterClick(meter);
    }
  }}
>

                  <td>
                    <strong>{meter.model}</strong>
                    <small>{meter.manufacturer}</small>
                  </td>

                  <td>{meter.ip_address}</td>

                  <td>
                    {meter.parameters?.frequency?.value
                      ?.toFixed(3) ?? "--"} Hz
                  </td>

                  <td>
                    {meter.parameters?.active_power?.value
                      ?.toFixed(6) ?? "--"} kW
                  </td>

                  <td>
                    {Object.keys(
                      meter.parameters ?? {}
                    ).length}
                  </td>

                  <td>
                    <span className={`meter-status ${meter.status}`}>
                      {meter.status}
                    </span>
                  </td>

                </tr>
              ))}

            </tbody>

          </table>

          {!meters.length && (
            <div className="empty-state">
              No registered meters available.
            </div>
          )}

        </div>

      </section>

    </div>
  );
}
