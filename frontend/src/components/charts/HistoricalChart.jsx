
import { useMemo } from "react";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  Brush,
} from "recharts";

const COLORS = [
  "#f87171",
  "#facc15",
  "#60a5fa",
  "#4ade80",
  "#c084fc",
  "#22d3ee",
  "#fb923c",
  "#f472b6",
];

function formatTime(value) {
  return new Date(value).toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
}

function formatLabel(name) {
  return name
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function HistoricalChart({
  points = [],
  parameters = [],
  metadata = {},
  statistic = "avg",
}) {
  const chartData = useMemo(() => {
    return points.map((point) => {
      const row = {
        timestamp: point.timestamp,
      };

      parameters.forEach((name) => {
        row[name] =
          point.parameters?.[name]?.[statistic] ?? null;
      });

      return row;
    });
  }, [points, parameters, statistic]);

  const units = [
    ...new Set(
      parameters.map(
        (name) => metadata[name]?.unit ?? ""
      )
    ),
  ];

  if (!chartData.length) {
    return (
      <div className="empty-state">
        No historical readings for this period.
      </div>
    );
  }

  return (
    <div className="historical-chart">

      <ResponsiveContainer width="100%" height={420}>

        <LineChart
          data={chartData}
          margin={{
            top: 15,
            right: 25,
            bottom: 10,
            left: 15,
          }}
        >

          <CartesianGrid
            stroke="#253349"
            strokeDasharray="3 4"
          />

          <XAxis
            dataKey="timestamp"
            tickFormatter={formatTime}
            stroke="#64748b"
            tick={{ fontSize: 11 }}
            minTickGap={45}
          />

          {units.map((unit, index) => (
            <YAxis
              key={unit}
              yAxisId={unit}
              orientation={
                index % 2 === 0 ? "left" : "right"
              }
              stroke="#94a3b8"
              tick={{ fontSize: 11 }}
              domain={["auto", "auto"]}
              width={80}
              unit={unit ? ` ${unit}` : ""}
            />
          ))}

          <Tooltip
            labelFormatter={formatTime}
            formatter={(value, name, item) => [
              `${Number(value).toFixed(6)} ${
                metadata[item.dataKey]?.unit ?? ""
              }`,
              name,
            ]}
            contentStyle={{
              background: "#111c2e",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#e2e8f0",
            }}
            labelStyle={{
              color: "#94a3b8",
              marginBottom: "8px",
            }}
          />

          <Legend />

          {parameters.map((name, index) => (
            <Line
              key={name}
              type="linear"
              dataKey={name}
              name={
                metadata[name]?.label ??
                formatLabel(name)
              }
              yAxisId={metadata[name]?.unit ?? ""}
              stroke={COLORS[index % COLORS.length]}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4 }}
              connectNulls={false}
              isAnimationActive={false}
            />
          ))}

          {chartData.length > 1 && (
            <Brush
              dataKey="timestamp"
              height={28}
              stroke="#38bdf8"
              fill="#0b1120"
              tickFormatter={formatTime}
              travellerWidth={8}
            />
          )}

        </LineChart>

      </ResponsiveContainer>

    </div>
  );
}
