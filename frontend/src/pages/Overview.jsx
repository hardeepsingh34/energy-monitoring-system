import {
  Zap,
  Gauge,
  Activity,
  CalendarDays,
  RefreshCw,
  ArrowUpRight,
  ChartNoAxesColumnIncreasing,
} from "lucide-react";

import { Link } from "react-router-dom";

import {
  useOverviewData,
  readParameter,
} from "../hooks/useOverviewData";

import {
  formatNumber,
  OverviewPanel,
  StatCard,
  LivePowerChart,
  ElectricalParameters,
  MeterStatusChart,
  ConsumptionBarChart,
  TopEnergyConsumers,
  SystemStatus,
} from "../components/overview/OverviewComponents";
import PeriodSelector from
  "../components/control-room/PeriodSelector";
import "../styles/overview-dashboard.css";
import MeterSelector from
  "../components/overview/MeterSelector";

export default function Overview() {
  const data = useOverviewData();

  const today = data.consumption?.today;

  const month =
    data.consumption?.this_month;

  const currentDate =
    new Date().toLocaleDateString("en-IN", {
      timeZone: "Asia/Kolkata",
      day: "numeric",
      month: "short",
      year: "numeric",
    });
  const isShift = data.isShiftMode;

const consumption = isShift
  ? data.shiftConsumption
  : data.consumption?.today;

const maximumDemand = isShift
  ? data.shiftDemand?.maximum
  : data.demand?.md_today;

const performance = data.shiftPerformance;
  return (
    <div className="ov-dashboard">

      {/* DASHBOARD TOOLBAR */}

      <div className="ov-toolbar">
        <div className="ov-title">
          <h1>Energy Overview</h1>

         <p>
  {data.meterSelection?.selectedNode
    ? `Monitoring: ${
        data.meterSelection.selectedNode.node_name
      }`
    : "Industrial Energy Monitoring"}
</p>
        </div>

        <div className="ov-toolbar-actions">
          <div className="ov-date">
            <CalendarDays size={15} />
            {currentDate}
          </div>

          <button
            type="button"
            className="ov-refresh-button"
            onClick={() =>
              data.refreshAnalytics?.()
            }
          >
            <RefreshCw size={15} />
            Refresh
          </button>
        </div>
      </div>
      {data.meterSelection && (
  <MeterSelector
    selection={data.meterSelection}
  />
  
)}<PeriodSelector />
     
      {/* WARNINGS */}

      {!data.mainMeterId && (
        <div className="ov-notice">
          Configure a main incomer in the
          meter hierarchy to enable plant-level
          energy analytics.

          <Link to="/hierarchy">
            Configure Hierarchy
          </Link>
        </div>
      )}

      {data.analyticsError && (
        <div className="ov-notice">
          Some historical analytics are currently
          unavailable. Previously loaded values
          may be outdated.
        </div>
      )}


      {/* TOP KPI CARDS */}

      <div className="ov-kpi-grid">

        <StatCard
          label="Total Energy (Today)"
          value={today?.value}
          unit="kWh"
          icon={Zap}
          color="#2563eb"
          description={
            today?.quality === "good"
              ? "Today's consumption"
              : "Recorded energy · Check coverage"
          }
        />

        <StatCard
          label="Monthly Consumption"
          value={month?.value}
          unit="kWh"
          icon={CalendarDays}
          color="#16a34a"
          description={
            month?.quality === "good"
              ? "Current calendar month"
              : "Recorded monthly energy"
          }
        />

        <StatCard
          label="Maximum Demand"
          value={maximumDemand?.value}
          unit="kW"
          icon={ChartNoAxesColumnIncreasing}
          color="#9333ea"
          description="Today's valid demand peak"
        />

        <StatCard
          label="Active Power"
          value={data.activePower}
          unit="kW"
          icon={Activity}
          color="#f59e0b"
          description="Live main incomer"
          trend={data.liveTrend}
          dataKey="power"
        />

        <StatCard
          label="Power Factor"
          value={data.powerFactor}
          icon={Gauge}
          color="#0891b2"
          description="Live main incomer"
          trend={data.liveTrend}
          dataKey="powerFactor"
        />

      </div>


      {/* MAIN DASHBOARD GRID */}

      <div className="ov-main-grid">

        <LivePowerChart
          data={data.liveTrend}
        />

        <ElectricalParameters
          meter={data.mainMeter}
        />

        <MeterStatusChart
          data={data.meterStatus}
          total={data.totalDevices ?? 0}
        />

      </div>


      {/* ANALYTICS GRID */}

      <div className="ov-analytics-grid">

        <ConsumptionBarChart
          title="Daily Consumption (kWh)"
          data={data.consumptionComparison}
          color="#2563eb"
          description="Today so far vs full yesterday"
        />

        <ConsumptionBarChart
          title="Monthly Consumption (kWh)"
          data={data.monthlyComparison}
          color="#16a34a"
          description="Month to date vs previous full month"
        />

        <TopEnergyConsumers
          groups={data.topConsumers}
        />

        <SystemStatus data={data} />

      </div>




      {/* REGISTERED METERS */}

      <OverviewPanel
        title="Registered Energy Meters"
        action={
          <Link
            to="/meters"
            className="ov-link"
          >
            View All
            <ArrowUpRight size={13} />
          </Link>
        }
      >
        <div className="ov-table-wrapper">
          <table className="ov-device-table">

            <thead>
              <tr>
                <th>Device</th>
                <th>IP Address</th>
                <th>Frequency</th>
                <th>Active Power</th>
                <th>Power Factor</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>
              {data.meters.map((meter) => (
                <tr key={meter.device_id}>

                  <td>
                    <Link
                      className="ov-meter-link"
                      to={`/meters?device=${encodeURIComponent(
                        meter.device_id
                      )}`}
                    >
                      <strong>
                        {meter.device_name ||
                          meter.model}
                      </strong>

                      <small>
                        {meter.manufacturer}{" "}
                        {meter.model}
                      </small>
                    </Link>
                  </td>

                  <td>{meter.ip_address}</td>

                  <td>
                    {formatNumber(
                      readParameter(
                        meter,
                        "frequency",
                        "Hz"
                      )
                    )} Hz
                  </td>

                  <td>
                    {formatNumber(
                      readParameter(
                        meter,
                        "active_power",
                        "kW"
                      )
                    )} kW
                  </td>

                  <td>
                    {formatNumber(
                      readParameter(
                        meter,
                        "power_factor"
                      ),
                      3
                    )}
                  </td>

                  <td>
                    <span
                      className={`ov-device-status ${meter.status}`}
                    >
                      <i />
                      {meter.status}
                    </span>
                  </td>

                </tr>
              ))}
            </tbody>

          </table>

          {!data.meters.length && (
            <div className="ov-empty">
              No registered meters available.
            </div>
          )}
        </div>
      </OverviewPanel>

    </div>
  );
}