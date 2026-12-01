import { LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, ResponsiveContainer } from "recharts";

export default function VitalsChart({ readings, type }) {
  const data = readings
    .filter((r) => r.vital_type === type)     // keep only the chosen vital
    .slice()                                   // copy, so we don't alter the original
    .reverse()                                 // server sends newest first; charts need oldest first
    .map((r) => ({
      time: new Date(r.measured_at).toLocaleDateString(),
      value: r.value,
      value2: r.value2,                        // diastolic, only used for BP
    }));

  if (data.length === 0) return <p>No readings yet for this vital.</p>;

  return (
    <ResponsiveContainer width="100%" height={260}>
      {/* ResponsiveContainer makes the chart fit the width of its box */}
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />      {/* the dotted grid lines */}
        <XAxis dataKey="time" />                     {/* x axis shows the "time" field */}
        <YAxis domain={["auto", "auto"]} />
        <Tooltip />                                  {/* the box that appears on hover */}
        <Line type="monotone" dataKey="value" stroke="#2563eb" name={type === "bp" ? "Systolic" : type} />
        {type === "bp" && (
          <Line type="monotone" dataKey="value2" stroke="#dc2626" name="Diastolic" />
        )}
      </LineChart>
    </ResponsiveContainer>
  );
}