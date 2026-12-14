
import { useMemo } from "react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  Brush,
} from "recharts";

function formatTimestamp(timestamp, interval) {
  // Backend returns local bucket timestamps.
  // Do not convert these timestamps to UTC again.

  const [date, time = "00:00"] = timestamp.split("T");

  const [year, month, day] = date.split("-");

  if (interval === "hour") {
    return `${day}/${month} ${time.slice(0, 5)}`;
  }

  if (interval === "month") {
    return `${month}/${year}`;
  }

  if (interval === "year") {
    return year;
  }

  return `${day}/${month}/${year.slice(2)}`;
}

export default function ConsumptionChart({
  points = [],
  interval = "hour",
  metric = "both",
}) {
  const data = useMemo(() => {
    return points.map((point) => ({
      timestamp: point.timestamp,

      active:
        point.active_energy?.consumption ?? null,

      apparent:
        point.apparent_energy?.consumption ?? null,

      communicationGaps:
        point.communication_gaps ?? 0,
    }));
  }, [points]);

  const showActive =
    metric === "active" || metric === "both";

  const showApparent =
    metric === "apparent" || metric === "both";

  const hasData = data.some((row) =>
    (showActive && Number.isFinite(row.active)) ||
    (showApparent && Number.isFinite(row.apparent))
  );

  if (!hasData) {
    return (
      <div className="empty-state">
        No valid energy consumption measurements
        for the selected period.
      </div>
    );
  }

  return (
    <div className="consumption-chart">

      <ResponsiveContainer width="100%" height={400}>

        <BarChart
          data={data}
          margin={{
            top: 20,
            right: 20,
            left: 15,
            bottom: 10,
          }}
          barGap={4}
        >

          <CartesianGrid
            stroke="#253349"
            strokeDasharray="3 4"
            vertical={false}
          />

          <XAxis
            dataKey="timestamp"
            tickFormatter={(value) =>
              formatTimestamp(value, interval)
            }
            stroke="#64748b"
            tick={{ fontSize: 11 }}
            minTickGap={35}
          />

          <YAxis
            stroke="#94a3b8"
            tick={{ fontSize: 11 }}
            domain={[0, "auto"]}
            width={75}
          />

          <Tooltip
            labelFormatter={(value) =>
              `${formatTimestamp(value, interval)} IST`
            }
            formatter={(value, name) => [
              Number.isFinite(value)
                ? value.toFixed(6)
                : "Unavailable",
              name,
            ]}
            contentStyle={{
              background: "#111c2e",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
            }}
            cursor={{
              fill: "#334155",
              opacity: 0.2,
            }}
          />

          <Legend />

          {showActive && (
            <Bar
              dataKey="active"
              name="Active energy (kWh)"
              fill="#38bdf8"
              radius={[4, 4, 0, 0]}
              maxBarSize={45}
              isAnimationActive={false}
            />
          )}

          {showApparent && (
            <Bar
              dataKey="apparent"
              name="Apparent energy (kVAh)"
              fill="#a78bfa"
              radius={[4, 4, 0, 0]}
              maxBarSize={45}
              isAnimationActive={false}
            />
          )}

          {data.length > 10 && (
            <Brush
              dataKey="timestamp"
              height={28}
              stroke="#38bdf8"
              fill="#0b1120"
              tickFormatter={(value) =>
                formatTimestamp(value, interval)
              }
            />
          )}

        </BarChart>

      </ResponsiveContainer>

    </div>
  );
}
