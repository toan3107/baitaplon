import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Camera, LogOut, RefreshCw, Save, Upload, Users } from "lucide-react";
import "./styles.css";

const API_BASE = "/api";

function App() {
  const fileRef = useRef(null);
  const [token, setToken] = useState(localStorage.getItem("admin_token") || "");
  const [login, setLogin] = useState({ email: "admin@example.com", password: "admin123456" });
  const [persons, setPersons] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [logs, setLogs] = useState([]);
  const [settings, setSettings] = useState({ face_match_threshold: 0.78 });
  const [selectedPersonId, setSelectedPersonId] = useState("");
  const [personForm, setPersonForm] = useState({
    code: "",
    full_name: "",
    role: "member",
    active: true,
    notes: "",
  });
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const selectedPerson = useMemo(
    () => persons.find((person) => person.id === selectedPersonId),
    [persons, selectedPersonId],
  );

  useEffect(() => {
    if (token) refreshAll();
  }, [token]);

  async function api(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers: {
        ...(options.headers || {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    });
    if (!response.ok) throw new Error(await response.text());
    if (response.status === 204) return null;
    return response.json();
  }

  async function doLogin(event) {
    event.preventDefault();
    setError("");
    try {
      const data = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(login),
      }).then(async (response) => {
        if (!response.ok) throw new Error(await response.text());
        return response.json();
      });
      localStorage.setItem("admin_token", data.access_token);
      setToken(data.access_token);
    } catch {
      setError("Đăng nhập thất bại. Kiểm tra email hoặc mật khẩu admin.");
    }
  }

  function logout() {
    localStorage.removeItem("admin_token");
    setToken("");
  }

  async function refreshAll() {
    setError("");
    try {
      const [personData, jobData, logData, settingData] = await Promise.all([
        api("/admin/persons"),
        api("/admin/jobs"),
        api("/admin/logs"),
        api("/admin/settings"),
      ]);
      setPersons(personData);
      setJobs(jobData);
      setLogs(logData);
      setSettings(settingData);
      if (!selectedPersonId && personData[0]) setSelectedPersonId(personData[0].id);
    } catch {
      setError("Không tải được dữ liệu admin. Kiểm tra backend hoặc token.");
    }
  }

  async function createPerson(event) {
    event.preventDefault();
    setMessage("");
    setError("");
    try {
      const created = await api("/admin/persons", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(personForm),
      });
      setMessage(`Đã tạo hồ sơ ${created.full_name}`);
      setPersonForm({ code: "", full_name: "", role: "member", active: true, notes: "" });
      setSelectedPersonId(created.id);
      await refreshAll();
    } catch {
      setError("Không tạo được người dùng. Mã định danh có thể đã tồn tại.");
    }
  }

  async function uploadImage(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || !selectedPersonId) return;
    setMessage("");
    setError("");
    const form = new FormData();
    form.append("file", file);
    try {
      const data = await api(`/admin/persons/${selectedPersonId}/images`, {
        method: "POST",
        body: form,
      });
      setMessage(`Đã upload ảnh, job ${data.job_id} đang chờ worker xử lý.`);
      await refreshAll();
    } catch {
      setError("Upload ảnh thất bại. Kiểm tra MinIO và định dạng file.");
    }
  }

  async function saveThreshold() {
    setMessage("");
    setError("");
    try {
      const data = await api("/admin/settings/threshold", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ threshold: Number(settings.face_match_threshold) }),
      });
      setSettings(data);
      setMessage("Đã cập nhật ngưỡng nhận diện.");
    } catch {
      setError("Không lưu được threshold.");
    }
  }

  if (!token) {
    return (
      <main className="login-screen">
        <form className="login-box" onSubmit={doLogin}>
          <Camera size={32} />
          <h1>Face Access Admin</h1>
          <label>
            Email
            <input value={login.email} onChange={(event) => setLogin({ ...login, email: event.target.value })} />
          </label>
          <label>
            Mật khẩu
            <input
              type="password"
              value={login.password}
              onChange={(event) => setLogin({ ...login, password: event.target.value })}
            />
          </label>
          <button type="submit">Đăng nhập</button>
          {error && <p className="error-text">{error}</p>}
        </form>
      </main>
    );
  }

  return (
    <main className="admin-shell">
      <aside className="sidebar">
        <div>
          <p className="eyebrow">Face Access</p>
          <h1>Admin</h1>
        </div>
        <button onClick={refreshAll}>
          <RefreshCw size={18} /> Làm mới
        </button>
        <a href="/">Màn hình camera</a>
        <button onClick={logout}>
          <LogOut size={18} /> Đăng xuất
        </button>
      </aside>

      <section className="content">
        <div className="summary">
          <article>
            <Users size={20} />
            <strong>{persons.length}</strong>
            <span>Người đã đăng ký</span>
          </article>
          <article>
            <Upload size={20} />
            <strong>{jobs.filter((job) => job.status !== "done").length}</strong>
            <span>Job chưa xong</span>
          </article>
          <article>
            <Camera size={20} />
            <strong>{logs.length}</strong>
            <span>Log gần nhất</span>
          </article>
        </div>

        {message && <div className="notice">{message}</div>}
        {error && <div className="notice error">{error}</div>}

        <section className="grid two">
          <form className="panel" onSubmit={createPerson}>
            <h2>Thêm người dùng</h2>
            <label>
              Mã định danh
              <input
                value={personForm.code}
                onChange={(event) => setPersonForm({ ...personForm, code: event.target.value })}
                required
              />
            </label>
            <label>
              Họ tên
              <input
                value={personForm.full_name}
                onChange={(event) => setPersonForm({ ...personForm, full_name: event.target.value })}
                required
              />
            </label>
            <label>
              Vai trò
              <input
                value={personForm.role}
                onChange={(event) => setPersonForm({ ...personForm, role: event.target.value })}
              />
            </label>
            <label>
              Ghi chú
              <textarea
                value={personForm.notes}
                onChange={(event) => setPersonForm({ ...personForm, notes: event.target.value })}
              />
            </label>
            <button type="submit">
              <Save size={18} /> Lưu hồ sơ
            </button>
          </form>

          <section className="panel">
            <h2>Ảnh mẫu khuôn mặt</h2>
            <label>
              Chọn người dùng
              <select value={selectedPersonId} onChange={(event) => setSelectedPersonId(event.target.value)}>
                <option value="">Chưa chọn</option>
                {persons.map((person) => (
                  <option value={person.id} key={person.id}>
                    {person.full_name} - {person.code}
                  </option>
                ))}
              </select>
            </label>
            <button disabled={!selectedPersonId} onClick={() => fileRef.current?.click()}>
              <Upload size={18} /> Upload ảnh mẫu
            </button>
            <input ref={fileRef} type="file" accept="image/*" hidden onChange={uploadImage} />
            <div className="image-list">
              {(selectedPerson?.images || []).map((image) => (
                <article key={image.id}>
                  <strong>{image.original_filename}</strong>
                  <span className={`state ${image.status}`}>{image.status}</span>
                </article>
              ))}
            </div>
          </section>
        </section>

        <section className="grid two">
          <section className="panel">
            <h2>Ngưỡng nhận diện</h2>
            <div className="threshold-row">
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={settings.face_match_threshold}
                onChange={(event) => setSettings({ face_match_threshold: event.target.value })}
              />
              <button onClick={saveThreshold}>
                <Save size={18} /> Lưu
              </button>
            </div>
          </section>

          <section className="panel">
            <h2>Job nền</h2>
            <div className="table">
              {jobs.slice(0, 8).map((job) => (
                <article key={job.id}>
                  <strong>{job.type}</strong>
                  <span className={`state ${job.status}`}>{job.status}</span>
                </article>
              ))}
            </div>
          </section>
        </section>

        <section className="panel">
          <h2>Log nhận diện</h2>
          <div className="log-list">
            {logs.slice(0, 12).map((log) => (
              <article key={log.id}>
                <strong>{log.person_name || "Unknown face"}</strong>
                <span>{log.result}</span>
                <span>{Math.round(log.confidence * 1000) / 10}%</span>
                <span>{new Date(log.created_at).toLocaleString("vi-VN")}</span>
              </article>
            ))}
          </div>
        </section>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);

