import { useEffect, useState } from "react";
import { getMe, getToken, clearToken } from "./api";
import Login from "./Login";
import PatientDashboard from "./PatientDashboard";
import "./index.css";
import DoctorDashboard from "./DoctorDashboard";
export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(!!getToken());

  async function loadUser() {
    try {
      setUser(await getMe());
    } catch {
      clearToken();
      setUser(null);
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => { if (getToken()) loadUser(); }, []);

  function logout() {
    clearToken();
    setUser(null);
  }

  if (checking) return <p>Loading...</p>;
  if (!user) return <Login onLoggedIn={loadUser} />;

  return (
    <div className={user.role === "doctor" ? "container wide" : "container"}>
      <header>
        <b>Clinic AI</b>
        <span>{user.email} ({user.role}) <button onClick={logout}>Log out</button></span>
      </header>
      {user.role === "patient" ? (
        <PatientDashboard />
      ) : (
        <DoctorDashboard />
      )}
    </div>
  );
}
