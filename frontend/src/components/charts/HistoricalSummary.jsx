
function formatValue(value, precision = 6) {
  if (
    typeof value !== "number" ||
    !Number.isFinite(value)
  ) {
    return "--";
  }

  return value.toFixed(precision);
}

export default function HistoricalSummary({
  summary = {},
  metadata = {},
}) {
  const entries = Object.entries(summary);

  if (!entries.length) return null;

  return (
    <section className="overview-panel">

      <div className="panel-heading">
        <h2>Measurement Statistics</h2>
      </div>

      <div className="table-wrapper">

        <table className="device-table">

          <thead>
            <tr>
              <th>Parameter</th>
              <th>Minimum</th>
              <th>Maximum</th>
              <th>Average</th>
              <th>Valid Records</th>
              <th>Data Quality</th>
            </tr>
          </thead>

          <tbody>

            {entries.map(([name, reading]) => {
              const total = reading.total_records ?? 0;
              const valid = reading.valid_records ?? 0;

              const coverage = total
                ? (valid / total) * 100
                : null;

              const unit = reading.unit ?? "";

              const label =
                metadata[name]?.label ??
                name.replaceAll("_", " ");

              return (
                <tr key={name}>

                  <td>{label}</td>

                  <td>
                    {formatValue(reading.minimum)} {unit}
                  </td>

                  <td>
                    {formatValue(reading.maximum)} {unit}
                  </td>

                  <td>
                    {formatValue(reading.average)} {unit}
                  </td>

                  <td>
                    {valid.toLocaleString()}
                    {" / "}
                    {total.toLocaleString()}
                  </td>

                  <td>
                    <div className="quality-cell">

                      <div className="quality-track">
                        <div
                          className="quality-fill"
                          style={{
                            width: `${coverage ?? 0}%`,
                          }}
                        />
                      </div>

                      <span>
                        {coverage === null
                          ? "--"
                          : `${coverage.toFixed(1)}%`}
                      </span>

                    </div>
                  </td>

                </tr>
              );
            })}

          </tbody>

        </table>

      </div>

    </section>
  );
}
