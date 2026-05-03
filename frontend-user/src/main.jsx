import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { Camera, ImageUp, Play, Square, ShieldCheck, ShieldX } from "lucide-react";
import "./styles.css";

const API_BASE = "/api";

function ResultBadge({ result }) {
  if (!result) return <span className="badge neutral">Waiting</span>;
  if (result.result === "authorized") {
    return (
      <span className="badge success">
        <ShieldCheck size={16} /> Authorized
      </span>
    );
  }
  return (
    <span className="badge danger">
      <ShieldX size={16} /> Unknown
    </span>
  );
}

function App() {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const fileRef = useRef(null);
  const timerRef = useRef(null);
  const [streaming, setStreaming] = useState(false);
  const [autoScan, setAutoScan] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!autoScan) {
      clearInterval(timerRef.current);
      return;
    }
    timerRef.current = setInterval(() => captureFrame(), 2200);
    return () => clearInterval(timerRef.current);
  }, [autoScan]);

  async function startCamera() {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      videoRef.current.srcObject = stream;
      setStreaming(true);
    } catch {
      setError("Không mở được camera. Hãy kiểm tra quyền truy cập camera của trình duyệt.");
    }
  }

  function stopCamera() {
    const stream = videoRef.current?.srcObject;
    stream?.getTracks().forEach((track) => track.stop());
    videoRef.current.srcObject = null;
    setStreaming(false);
    setAutoScan(false);
  }

  async function sendBlob(blob, name = "frame.jpg") {
    setBusy(true);
    setError("");
    const form = new FormData();
    form.append("file", blob, name);
    form.append("camera_id", "front-door-camera");
    try {
      const response = await fetch(`${API_BASE}/recognition/frame`, {
        method: "POST",
        body: form,
      });
      if (!response.ok) throw new Error(await response.text());
      const data = await response.json();
      setResult(data);
      setEvents((old) => [data, ...old].slice(0, 8));
    } catch (err) {
      setError("Nhận diện thất bại. Kiểm tra backend, Qdrant và ảnh đầu vào.");
    } finally {
      setBusy(false);
    }
  }

  function captureFrame() {
    if (!streaming || busy || !videoRef.current) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth || 960;
    canvas.height = video.videoHeight || 540;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
    canvas.toBlob((blob) => blob && sendBlob(blob), "image/jpeg", 0.9);
  }

  function uploadFile(event) {
    const file = event.target.files?.[0];
    if (file) sendBlob(file, file.name);
    event.target.value = "";
  }

  const confidence = result ? Math.round((result.confidence || 0) * 1000) / 10 : 0;

  return (
    <main className="shell">
      <section className="topbar">
        <div>
          <p className="eyebrow">Face Access Control</p>
          <h1>Điểm kiểm soát cửa vào</h1>
        </div>
        <a className="admin-link" href="/admin/">Admin</a>
      </section>

      <section className="workspace">
        <div className="video-panel">
          <video ref={videoRef} autoPlay playsInline muted />
          {!streaming && <div className="empty-video">Camera chưa bật</div>}
          <canvas ref={canvasRef} hidden />
        </div>

        <aside className="side-panel">
          <div className="status-row">
            <ResultBadge result={result} />
            <span className="confidence">{confidence}%</span>
          </div>

          <div className="identity">
            <span>Danh tính</span>
            <strong>{result?.person?.name || "Chưa xác định"}</strong>
          </div>

          <div className="controls">
            {!streaming ? (
              <button onClick={startCamera}>
                <Camera size={18} /> Bật camera
              </button>
            ) : (
              <button onClick={stopCamera}>
                <Square size={18} /> Tắt camera
              </button>
            )}
            <button onClick={captureFrame} disabled={!streaming || busy}>
              <Play size={18} /> Quét một lần
            </button>
            <button onClick={() => setAutoScan((value) => !value)} disabled={!streaming}>
              {autoScan ? <Square size={18} /> : <Play size={18} />}
              {autoScan ? "Dừng tự động" : "Quét tự động"}
            </button>
            <button onClick={() => fileRef.current?.click()}>
              <ImageUp size={18} /> Upload ảnh
            </button>
            <input ref={fileRef} type="file" accept="image/*" onChange={uploadFile} hidden />
          </div>

          {busy && <div className="notice">Đang xử lý ảnh...</div>}
          {error && <div className="notice error">{error}</div>}
        </aside>
      </section>

      <section className="events">
        <div className="section-title">
          <h2>Sự kiện gần nhất</h2>
          <span>{events.length} bản ghi</span>
        </div>
        <div className="event-grid">
          {events.map((item, index) => (
            <article className="event-card" key={`${item.created_at}-${index}`}>
              <ResultBadge result={item} />
              <strong>{item.person?.name || "Unknown face"}</strong>
              <span>{Math.round((item.confidence || 0) * 1000) / 10}%</span>
              {item.snapshot_url && <img src={item.snapshot_url} alt="snapshot" />}
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);

