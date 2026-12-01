import { useEffect, useState } from "react";
import { getMyPatient, getVitals, addVital, sendSymptoms, getCarePlans } from "./api";
import VitalsChart from "./VitalsChart";

const VITAL_TYPES = ["bp", "glucose", "hemoglobin", "platelets", "weight", "height"];

export default function PatientDashboard() {
  const [patient, setPatient] = useState(null);
  const [vitals, setVitals] = useState([]);
  const [plans, setPlans] = useState([]);
  const [chartType, setChartType] = useState("bp");
  const [vForm, setVForm] = useState({ vital_type: "bp", value: "", value2: "" });
  const [symptoms, setSymptoms] = useState("");
  const [symResult, setSymResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function loadAll() {
    // Fetches the patient profile, vitals and approved plans from the server.
    try {
      const p = await getMyPatient();
      setPatient(p);
      setVitals(await getVitals(p.id));
      setPlans(await getCarePlans(p.id));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { loadAll(); }, []);
  // useEffect runs after the screen first appears. The empty [] means "only once".

  async function submitVital(e) {
    e.preventDefault();
    setError("");
    try {
      const body = { vital_type: vForm.vital_type, value: Number(vForm.value) };
      // Number() converts the typed text "150" into the number 150.
      if (vForm.vital_type === "bp") body.value2 = Number(vForm.value2);
      await addVital(patient.id, body);
      setVForm({ ...vForm, value: "", value2: "" });   // clear the boxes
      setChartType(vForm.vital_type);                  // show the chart for what was just added
      setVitals(await getVitals(patient.id));          // reload the list
    } catch (err) {
      setError(err.message);
    }
  }

  async function submitSymptoms(e) {
    e.preventDefault();
    setError("");
    setSymResult(null);
    setBusy(true);          // the AI can take a while, so show a waiting message
    try {
      setSymResult(await sendSymptoms(patient.id, symptoms));
      setSymptoms("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!patient) return <p>{error || "Loading..."}</p>;

  return (
    <div>
      <h2>Welcome, {patient.name}</h2>
      {error && <p className="error">{error}</p>}

      <div className="card">
        <h3>Add a vital reading</h3>
        <form onSubmit={submitVital} className="row">
          <select value={vForm.vital_type} onChange={(e) => setVForm({ ...vForm, vital_type: e.target.value })}>
            {VITAL_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
            {/* .map turns each item in the list into an <option>. "key" helps React track items. */}
          </select>
          <input type="number" step="any" placeholder={vForm.vital_type === "bp" ? "Systolic" : "Value"}
            value={vForm.value} onChange={(e) => setVForm({ ...vForm, value: e.target.value })} required />
          {vForm.vital_type === "bp" && (
            <input type="number" step="any" placeholder="Diastolic"
              value={vForm.value2} onChange={(e) => setVForm({ ...vForm, value2: e.target.value })} required />
          )}
          <button>Save</button>
        </form>
      </div>

      <div className="card">
        <h3>Trend</h3>
        <select value={chartType} onChange={(e) => setChartType(e.target.value)}>
          {VITAL_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
        <VitalsChart readings={vitals} type={chartType} />
      </div>

      <div className="card">
        <h3>Recent readings</h3>
        <table>
          <thead><tr><th>Date</th><th>Vital</th><th>Value</th><th>Status</th></tr></thead>
          <tbody>
            {vitals.slice(0, 10).map((r) => (
              <tr key={r.id}>
                <td>{new Date(r.measured_at).toLocaleString()}</td>
                <td>{r.vital_type}</td>
                <td>{r.value2 ? `${r.value}/${r.value2}` : r.value} {r.unit}</td>
                <td><span className={`badge ${r.status}`}>{r.status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h3>Describe your symptoms</h3>
        <form onSubmit={submitSymptoms}>
          <textarea rows={4} value={symptoms} onChange={(e) => setSymptoms(e.target.value)}
            placeholder="What are you feeling? Since when? How severe?" required minLength={5} />
          <button disabled={busy}>{busy ? "Sending, please wait..." : "Send to my doctor"}</button>
        </form>
        {symResult && (
          <p className={symResult.emergency ? "alert" : "ok"}>{symResult.message}</p>
        )}
      </div>

      <div className="card">
        <h3>Care plans approved by your doctor</h3>
        {plans.length === 0 && <p>No approved plans yet.</p>}
        {plans.map((p) => (
          <div key={p.id} className="plan">
            <p><b>{new Date(p.created_at).toLocaleDateString()}</b>: {p.plan.summary}</p>
            <h4>Medicines</h4>
            <ul>{p.plan.medicines.map((m, i) => (
              <li key={i}>{m.name}, {m.dose}, {m.frequency}, {m.duration}</li>
            ))}</ul>
            <h4>Exercises</h4>
            <ul>{p.plan.exercises.map((x, i) => <li key={i}>{x}</li>)}</ul>
            <h4>Diet and precautions</h4>
            <ul>{p.plan.diet_and_precautions.map((x, i) => <li key={i}>{x}</li>)}</ul>
            <h4>Seek help urgently if</h4>
            <ul>{p.plan.warning_signs.map((x, i) => <li key={i}>{x}</li>)}</ul>
            <p>Follow-up in {p.plan.follow_up_days} days.</p>
            {p.doctor_notes && <p><b>Doctor's note:</b> {p.doctor_notes}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}