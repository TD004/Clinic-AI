import { useEffect, useState } from "react";
import { getQueue, getVitals, reviewPlan } from "./api";
import VitalsChart from "./VitalsChart";

const TABS = [
  { key: "draft", label: "Needs review" },
  { key: "approved", label: "Approved" },
  { key: "rejected", label: "Rejected" },
];

export default function DoctorDashboard() {
  const [tab, setTab] = useState("draft");
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(null);   // the case shown on the right
  const [error, setError] = useState("");

  async function loadQueue(status = tab) {
    setError("");
    try {
      const data = await getQueue(status);
      setItems(data);
      setSelected(data.length > 0 ? data[0] : null);   // auto-select the most urgent
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => { loadQueue(tab); }, [tab]);
  // Runs on first load, and again whenever the tab changes.

  return (
    <div>
      <div className="row tabs">
        {TABS.map((t) => (
          <button key={t.key} className={tab === t.key ? "" : "ghost"} onClick={() => setTab(t.key)}>
            {t.label}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}

      <div className="split">
        <div className="card queue">
          <h3>{items.length} case(s)</h3>
          {items.length === 0 && <p>Nothing here.</p>}
          {items.map((it) => (
            <div key={it.id}
                 className={`queue-item ${selected && selected.id === it.id ? "active" : ""}`}
                 onClick={() => setSelected(it)}>
              <span className={`badge ${it.urgency}`}>{it.urgency}</span>
              <b> {it.patient_name}</b>
              <div className="small">{it.patient_age}y, {it.patient_sex}</div>
              <div className="small">{new Date(it.created_at).toLocaleString()}</div>
            </div>
          ))}
        </div>

        <div>
          {selected ? (
            <CaseDetail key={selected.id} item={selected} onReviewed={() => loadQueue(tab)} />
            // key={selected.id}: a fresh CaseDetail (and fresh edit boxes) for every case.
          ) : (
            <div className="card"><p>Select a case.</p></div>
          )}
        </div>
      </div>
    </div>
  );
}

const toLines = (arr) => (arr || []).join("\n");
const fromLines = (s) => s.split("\n").map((x) => x.trim()).filter(Boolean);
// Lists are edited as one-item-per-line text, then converted back to a list.

function CaseDetail({ item, onReviewed }) {
  const [vitals, setVitals] = useState([]);
  const [chartType, setChartType] = useState("bp");
  const [plan, setPlan] = useState(() => JSON.parse(JSON.stringify(item.plan)));
  // A deep copy of the AI draft, so edits never change the original until saved.
  const [notes, setNotes] = useState(item.doctor_notes || "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const editable = item.status === "draft";

  useEffect(() => {
    getVitals(item.patient_id).then(setVitals).catch((e) => setError(e.message));
  }, [item.patient_id]);

  const setField = (field, value) => setPlan({ ...plan, [field]: value });

  function setMed(i, field, value) {
    const meds = plan.medicines.map((m, idx) => (idx === i ? { ...m, [field]: value } : m));
    setField("medicines", meds);
  }
  const removeMed = (i) => setField("medicines", plan.medicines.filter((_, idx) => idx !== i));
  const addMed = () =>
    setField("medicines", [
      ...plan.medicines,
      { name: "", dose: "", frequency: "", duration: "", rationale: "Added by doctor", warnings: [] },
    ]);

  async function decide(decision) {
    setError("");
    if (decision === "approved" && plan.medicines.some((m) => !m.name.trim())) {
      setError("Fill in or remove empty medicine rows first.");
      return;
    }
    setBusy(true);
    try {
      await reviewPlan(item.id, {
        decision,
        doctor_notes: notes || null,
        edited_plan: decision === "approved" ? plan : null,
        // We send the full plan (with any edits) when approving.
      });
      onReviewed();          // reload the queue; this case moves to the right tab
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="card">
        <h3>
          {item.patient_name} <span className={`badge ${item.urgency}`}>{item.urgency}</span>
        </h3>
        <p className="small">{item.patient_age} years, {item.patient_sex}</p>
        <h4>Patient reported</h4>
        <p className="quote">{item.symptom_text}</p>
      </div>

      <div className="card">
        <h4>Vitals</h4>
        <select value={chartType} onChange={(e) => setChartType(e.target.value)}>
          {["bp", "glucose", "hemoglobin", "platelets", "weight", "height"].map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <VitalsChart readings={vitals} type={chartType} />
        <table>
          <thead><tr><th>Date</th><th>Vital</th><th>Value</th><th>Status</th></tr></thead>
          <tbody>
            {vitals.slice(0, 8).map((r) => (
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
        <h3>AI draft {editable ? "(edit before approving)" : ""}</h3>
        <p className="warn">AI-generated draft. Verify every item before approving.</p>

        <label>Urgency</label>
        <select disabled={!editable} value={plan.urgency} onChange={(e) => setField("urgency", e.target.value)}>
          {["routine", "soon", "urgent", "emergency"].map((u) => <option key={u}>{u}</option>)}
        </select>

        <label>Summary</label>
        <textarea rows={3} disabled={!editable} value={plan.summary} onChange={(e) => setField("summary", e.target.value)} />

        <label>Possible conditions (one per line)</label>
        <textarea rows={3} disabled={!editable} value={toLines(plan.possible_conditions)}
          onChange={(e) => setField("possible_conditions", fromLines(e.target.value))} />

        <h4>Medicines</h4>
        {plan.medicines.map((m, i) => (
          <div key={i} className="med">
            <div className="row">
              <input disabled={!editable} placeholder="Name" value={m.name} onChange={(e) => setMed(i, "name", e.target.value)} />
              <input disabled={!editable} placeholder="Dose" value={m.dose} onChange={(e) => setMed(i, "dose", e.target.value)} />
              <input disabled={!editable} placeholder="Frequency" value={m.frequency} onChange={(e) => setMed(i, "frequency", e.target.value)} />
              <input disabled={!editable} placeholder="Duration" value={m.duration} onChange={(e) => setMed(i, "duration", e.target.value)} />
              {editable && <button className="danger" type="button" onClick={() => removeMed(i)}>Remove</button>}
            </div>
            <div className="small">Why: {m.rationale}</div>
            {m.warnings && m.warnings.length > 0 && <div className="small warn">Warnings: {m.warnings.join("; ")}</div>}
          </div>
        ))}
        {editable && <button type="button" className="ghost" onClick={addMed}>+ Add medicine</button>}

        <label>Exercises (one per line)</label>
        <textarea rows={3} disabled={!editable} value={toLines(plan.exercises)}
          onChange={(e) => setField("exercises", fromLines(e.target.value))} />

        <label>Diet and precautions (one per line)</label>
        <textarea rows={3} disabled={!editable} value={toLines(plan.diet_and_precautions)}
          onChange={(e) => setField("diet_and_precautions", fromLines(e.target.value))} />

        <label>Warning signs (one per line)</label>
        <textarea rows={3} disabled={!editable} value={toLines(plan.warning_signs)}
          onChange={(e) => setField("warning_signs", fromLines(e.target.value))} />

        <label>Follow-up in (days)</label>
        <input type="number" min={1} max={90} disabled={!editable} value={plan.follow_up_days}
          onChange={(e) => setField("follow_up_days", Math.min(90, Math.max(1, Number(e.target.value) || 1)))} />

        <p className="small"><b>AI confidence notes:</b> {plan.confidence_notes}</p>

        {plan.references && plan.references.length > 0 ? (
          <div className="refs">
            <h4>Sources given to the AI</h4>
            {plan.references.map((r) => (
              <p key={r.n} className="small">
                <b>[{r.n}] {r.source}</b> (match {r.score}): {r.text}
              </p>
            ))}
          </div>
        ) : (
          <p className="small warn">
            No knowledge-base passages matched. This draft relies on the model's own memory.
          </p>
        )}

        <label>Doctor's note to the patient</label>
        <textarea rows={2} disabled={!editable} value={notes} onChange={(e) => setNotes(e.target.value)} />

        {error && <p className="error">{error}</p>}

        {editable && (
          <div className="row">
            <button disabled={busy} onClick={() => decide("approved")}>Approve and send to patient</button>
            <button disabled={busy} className="danger" onClick={() => decide("rejected")}>Reject</button>
          </div>
        )}
      </div>
    </div>
  );
}