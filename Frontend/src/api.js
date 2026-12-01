const API_URL = "http://127.0.0.1:8000";
// Where FastAPI lives. If it moves later, we change this one line.

export const getToken = () => localStorage.getItem("token");
export const setToken = (t) => localStorage.setItem("token", t);
export const clearToken = () => localStorage.removeItem("token");
// localStorage is a small storage area inside the browser that survives page refreshes.
// Saving the token means you stay logged in after a refresh.
// (Trade-off: real production apps often use safer cookie-based storage.)

function errorText(detail) {
  // FastAPI errors come as a string (e.g. "Not allowed") or, for validation
  // errors (422), a list of objects. This turns both into readable text.
  if (Array.isArray(detail)) return detail.map((d) => d.msg).join(", ");
  return detail || "Something went wrong";
}

async function request(path, options = {}) {
  // One helper that every call goes through. "async/await" means:
  // "send the request, wait for the reply, then continue".
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  // Attach the wristband (JWT) to every request automatically.

  const res = await fetch(API_URL + path, { ...options, headers });
  // fetch sends the HTTP request and waits for the response.

  if (!res.ok) {
    // res.ok is false for 4xx and 5xx codes (401, 403, 404, 422, 500...).
    const body = await res.json().catch(() => ({}));
    const err = new Error(errorText(body.detail));
    err.status = res.status;      // keep the code so callers can react to 401
    throw err;
  }
  return res.json();              // turn the JSON reply into a JavaScript object
}

const jsonPost = (path, data) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),   // JavaScript object -> JSON text
  });

export async function login(email, password) {
  // Our login endpoint expects a FORM (username + password), not JSON.
  const form = new URLSearchParams();
  form.append("username", email);       // the form field is called "username"
  form.append("password", password);
  return request("/auth/login", { method: "POST", body: form });
}

export const register = (data) => jsonPost("/auth/register", data);
export const getMe = () => request("/me");
export const getMyPatient = () => request("/me/patient");
export const getVitals = (id) => request(`/patients/${id}/vitals`);
export const addVital = (id, data) => jsonPost(`/patients/${id}/vitals`, data);
export const sendSymptoms = (id, text) => jsonPost(`/patients/${id}/symptoms`, { text });
export const getCarePlans = (id) => request(`/patients/${id}/care-plans`);

export const getQueue = (status) => request(`/doctor/care-plans?status=${status}`);

export const reviewPlan = (id, data) =>
  request(`/care-plans/${id}/review`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });