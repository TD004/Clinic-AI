import { useState } from "react";
import { login, register, setToken, clearToken, getMe } from "./api";

export default function Login({ onLoggedIn }) {
  const [role, setRole] = useState("patient");
  // Which kind of user is logging in: "patient" or "doctor".

  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({
    email: "", password: "", name: "", sex: "male", date_of_birth: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const update = (field) => (e) => setForm({ ...form, [field]: e.target.value });

  function chooseRole(r) {
    setRole(r);
    setError("");
    if (r === "doctor") setMode("login");
    // Doctors cannot self-register (accounts are created by an admin script),
    // so we force the plain login form when "Doctor" is chosen.
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      if (mode === "register") {
        await register({
          name: form.name, sex: form.sex, date_of_birth: form.date_of_birth,
          email: form.email, password: form.password,
        });
      }
      const data = await login(form.email, form.password);
      setToken(data.access_token);        // needed so getMe() can send the token

      const me = await getMe();           // ask the server what this account REALLY is
      if (me.role !== role) {
        clearToken();                     // wrong door: throw the token away
        setError(
          role === "doctor"
            ? "This account is not a doctor account. Choose Patient to log in."
            : "This is a doctor account. Choose Doctor to log in."
        );
        return;                           // stop here, don't enter the app
      }
      onLoggedIn();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card narrow">
      <h1>Clinic AI</h1>

      <div className="role-toggle">
        <button type="button" className={role === "patient" ? "" : "ghost"}
                onClick={() => chooseRole("patient")}>
          I am a Patient
        </button>
        <button type="button" className={role === "doctor" ? "" : "ghost"}
                onClick={() => chooseRole("doctor")}>
          I am a Doctor
        </button>
      </div>
      {/* type="button" stops these buttons from submitting the form. */}

      <h2>
        {role === "doctor"
          ? "Doctor log in"
          : mode === "login" ? "Patient log in" : "Create patient account"}
      </h2>

      <form onSubmit={submit}>
        {role === "patient" && mode === "register" && (
          <>
            <label>Full name</label>
            <input value={form.name} onChange={update("name")} required />

            <label>Sex</label>
            <select value={form.sex} onChange={update("sex")}>
              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>

            <label>Date of birth</label>
            <input type="date" value={form.date_of_birth} onChange={update("date_of_birth")} required />
          </>
        )}

        <label>Email</label>
        <input type="email" value={form.email} onChange={update("email")} required />

        <label>Password (min 8 characters)</label>
        <input type="password" value={form.password} onChange={update("password")} required minLength={8} />

        {error && <p className="error">{error}</p>}

        <button disabled={busy}>
          {busy ? "Please wait..." : mode === "login" ? "Log in" : "Register"}
        </button>
      </form>

      {role === "patient" && (
        <p className="link" onClick={() => setMode(mode === "login" ? "register" : "login")}>
          {mode === "login" ? "New patient? Create an account" : "Already registered? Log in"}
        </p>
      )}
      {role === "doctor" && (
        <p className="small">Doctor accounts are created by the clinic administrator.</p>
      )}
    </div>
  );
}