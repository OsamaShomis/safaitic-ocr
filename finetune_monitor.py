"""
Live Monitoring Web Server for YOLOv8 Safaitic Fine-Tuning.
Runs on http://localhost:8092
Auto-refreshes every 1 second (1000ms).
Displays:
- Live KPI metrics (Epoch, mAP50, Box/Class Loss, Learning Rate, Time)
- Auto-updating curves (results.png)
- Auto-updating stone predictions (val_batch0_pred.jpg vs labels)
- Live training console output
"""
import os, sys, json, csv, time, re
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

PORT = 8092
BASE_DIR = Path(r"E:\مشاريع\image_prosccing_pro\safaitic_ocr")
RUN_DIR_P1 = BASE_DIR / "runs" / "detect" / "safaitic_finetune"
LOG_FILE_P1 = BASE_DIR / "runs" / "finetune_training.log"
RUN_DIR_P4 = BASE_DIR / "runs" / "detect" / "safaitic_tightbox_phase4"
LOG_FILE_P4 = BASE_DIR / "runs" / "tightbox_training_phase4.log"
RUN_DIR_HYBRID = BASE_DIR / "runs" / "detect" / "safaitic_hybrid_run"
LOG_FILE_HYBRID = BASE_DIR / "runs" / "hybrid_training.log"
RUN_DIR_P2 = BASE_DIR / "runs" / "detect" / "safaitic_finetune_phase2"
LOG_FILE_P2 = BASE_DIR / "runs" / "finetune_training_phase2.log"

def get_active_paths():
    # If hybrid log exists or run dir exists
    if LOG_FILE_HYBRID.exists() or RUN_DIR_HYBRID.exists():
        return RUN_DIR_HYBRID, LOG_FILE_HYBRID, 40, "التدريب الهجين (Hybrid Model)"
    if LOG_FILE_P2.exists() or RUN_DIR_P2.exists():
        return RUN_DIR_P2, LOG_FILE_P2, 60, "المرحلة 2 (Phase 2 Fine-Tuning)"
    return RUN_DIR_P1, LOG_FILE_P1, 70, "المرحلة 1 (Phase 1)"


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>🚀 مراقبة تدريب الـ Fine-Tuning المباشر | Safaitic OCR</title>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg-dark: #0b0f14;
    --bg-card: #121820;
    --border: #1f2a37;
    --accent: #00e5ff;
    --accent-glow: rgba(0, 229, 255, 0.25);
    --green: #10b981;
    --amber: #f59e0b;
    --red: #ef4444;
    --text-main: #f3f4f6;
    --text-muted: #9ca3af;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: radial-gradient(circle at top left, #16202c 0%, #0b0f14 45%, #05070a 100%);
    color: var(--text-main);
    font-family: 'Tajawal', sans-serif;
    min-height: 100vh;
    padding: 20px;
  }
  .container { max-width: 1440px; margin: 0 auto; }
  
  /* Header */
  header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 24px;
    margin-bottom: 20px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.4);
  }
  .header-title { display: flex; align-items: center; gap: 12px; }
  .pulse-dot {
    width: 12px; height: 12px; border-radius: 50%;
    background: var(--green);
    box-shadow: 0 0 10px var(--green);
    animation: pulse 1.5s infinite;
  }
  @keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.5; transform: scale(1.2); } }
  h1 { font-size: 22px; font-weight: 800; color: #fff; }
  .header-status { display: flex; align-items: center; gap: 16px; }
  .badge {
    background: rgba(0, 229, 255, 0.1);
    color: var(--accent);
    border: 1px solid var(--accent);
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 13px;
    font-weight: 700;
  }
  .refresh-indicator {
    font-size: 12px;
    color: var(--text-muted);
    font-family: 'JetBrains Mono', monospace;
  }

  /* Progress Bar */
  .progress-section {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 20px;
  }
  .prog-meta {
    display: flex;
    justify-content: space-between;
    font-weight: 700;
    margin-bottom: 8px;
    font-size: 15px;
  }
  .prog-track {
    height: 14px;
    background: #1f2937;
    border-radius: 7px;
    overflow: hidden;
    position: relative;
  }
  .prog-fill {
    height: 100%;
    background: linear-gradient(90deg, #00e5ff, #10b981);
    width: 0%;
    transition: width 0.4s ease;
    box-shadow: 0 0 12px var(--accent-glow);
  }

  /* KPI Grid */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
  }
  .kpi-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px;
    text-align: center;
    transition: transform .2s, border-color .2s;
  }
  .kpi-card:hover { transform: translateY(-2px); border-color: var(--accent); }
  .kpi-label { font-size: 13px; color: var(--text-muted); margin-bottom: 6px; }
  .kpi-val { font-size: 26px; font-weight: 800; font-family: 'JetBrains Mono', monospace; }
  .val-accent { color: var(--accent); }
  .val-green { color: var(--green); }
  .val-amber { color: var(--amber); }

  /* Tabs */
  .tabs {
    display: flex;
    gap: 8px;
    margin-bottom: 16px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 8px;
  }
  .tab-btn {
    background: transparent;
    border: 1px solid transparent;
    color: var(--text-muted);
    font-family: inherit;
    font-size: 14px;
    font-weight: 700;
    padding: 8px 18px;
    border-radius: 8px;
    cursor: pointer;
    transition: all .2s;
  }
  .tab-btn:hover { color: #fff; background: rgba(255,255,255,0.05); }
  .tab-btn.active {
    background: rgba(0, 229, 255, 0.15);
    border-color: var(--accent);
    color: var(--accent);
  }

  /* Content Cards */
  .view-content { display: none; }
  .view-content.active { display: block; }
  .card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 18px;
    margin-bottom: 20px;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 14px;
    font-weight: 700;
    font-size: 16px;
  }
  .img-container {
    background: #000;
    border-radius: 8px;
    overflow: hidden;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 380px;
    border: 1px solid #1f2937;
  }
  .img-container img {
    max-width: 100%;
    height: auto;
    display: block;
    border-radius: 6px;
  }
  .split-images {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
  }
  @media (max-width: 900px) { .split-images { grid-template-columns: 1fr; } }

  /* Console */
  .terminal-box {
    background: #05070a;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 14px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    line-height: 1.6;
    height: 380px;
    overflow-y: auto;
    direction: ltr;
    text-align: left;
    color: #38bdf8;
    white-space: pre-wrap;
  }
</style>
</head>
<body>

<div class="container">

  <!-- Header -->
  <header>
    <div class="header-title">
      <div class="pulse-dot" id="live-dot"></div>
      <h1>مراقبة الـ Fine-Tuning المباشر | Safaitic YOLOv8</h1>
      <span class="badge" id="gpu-badge">GPU: Quadro P2000</span>
    </div>
    <div class="header-status">
      <span class="refresh-indicator" id="refresh-timer">⏱️ تحديث كل: 1s</span>
      <span class="badge" id="train-status">في الانتظار...</span>
    </div>
  </header>

  <!-- Progress -->
  <div class="progress-section">
    <div class="prog-meta">
      <span id="epoch-progress">الدورة: 0 / 70</span>
      <span id="pct-progress">0%</span>
    </div>
    <div class="prog-track">
      <div class="prog-fill" id="prog-bar"></div>
    </div>
  </div>

  <!-- KPI Cards -->
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">🎯 دقة كشف الحروف (mAP50)</div>
      <div class="kpi-val val-green" id="kpi-map50">0.0%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">📐 الدقة الشاملة (mAP50-95)</div>
      <div class="kpi-val val-accent" id="kpi-map95">0.0%</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">📉 خسارة الصندوق (Box Loss)</div>
      <div class="kpi-val val-amber" id="kpi-box-loss">—</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">🏷️ خسارة التصنيف (Cls Loss)</div>
      <div class="kpi-val val-amber" id="kpi-cls-loss">—</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">⚡ معدل التعلم (LR)</div>
      <div class="kpi-val" id="kpi-lr">0.001</div>
    </div>
  </div>

  <!-- Tabs Navigation -->
  <div class="tabs">
    <button class="tab-btn active" onclick="switchTab('tab-curves')">📊 منحنيات التدريب (Live Curves)</button>
    <button class="tab-btn" onclick="switchTab('tab-pred')">🪨 تنبؤات الحجر المباشرة (Predictions)</button>
    <button class="tab-btn" onclick="switchTab('tab-logs')">📟 سجل التدريب الحي (Terminal Logs)</button>
  </div>

  <!-- View 1: Curves -->
  <div id="tab-curves" class="view-content active">
    <div class="card">
      <div class="card-header">
        <span>📈 منحنيات الدقة والخسارة لحظة بلحظة (results.png)</span>
        <span style="font-size:12px; color:var(--text-muted);">تتحدث تلقائياً كل ثانية</span>
      </div>
      <div class="img-container">
        <img id="img-results" src="/live/results.png" alt="في انتظار توليد أول دورة...">
      </div>
    </div>
  </div>

  <!-- View 2: Live Predictions on Stone -->
  <div id="tab-pred" class="view-content">
    <div class="card">
      <div class="card-header">
        <span>🪨 مقارنة: التنبؤ المباشر للموديل (يمين) مقابل التسميات الأصلية (يسار)</span>
        <span style="font-size:12px; color:var(--text-muted);">شاهد تطور دقة الصناديق على الصخرة</span>
      </div>
      <div class="split-images">
        <div class="img-container">
          <img id="img-pred" src="/live/val_pred.jpg" alt="تنبؤات الموديل (تظهر بعد أول فحص دورة)...">
        </div>
        <div class="img-container">
          <img id="img-labels" src="/live/val_labels.jpg" alt="العنونة الأصلية...">
        </div>
      </div>
    </div>
  </div>

  <!-- View 3: Terminal Logs -->
  <div id="tab-logs" class="view-content">
    <div class="card">
      <div class="card-header">
        <span>📟 مخرجات التدريب اللحظية (Console Stream)</span>
        <span style="font-size:12px; color:var(--text-muted);" id="log-time">—</span>
      </div>
      <div class="terminal-box" id="terminal-log">جاري بدء جلسة التدريب...</div>
    </div>
  </div>

</div>

<script>
let currentTab = 'tab-curves';
function switchTab(tabId) {
  currentTab = tabId;
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.view-content').forEach(v => v.classList.remove('active'));
  event.target.classList.add('active');
  document.getElementById(tabId).classList.add('active');
}

async function updateDashboard() {
  try {
    const res = await fetch('/api/status?t=' + Date.now());
    const data = await res.json();

    // 1. Status & Header
    const statusEl = document.getElementById('train-status');
    statusEl.textContent = data.status_text;
    statusEl.style.borderColor = data.is_running ? '#10b981' : '#f59e0b';
    statusEl.style.color = data.is_running ? '#10b981' : '#f59e0b';

    // 2. Progress
    const curEpoch = data.current_epoch || 0;
    const totalEpochs = data.total_epochs || 70;
    const pct = totalEpochs ? Math.round((curEpoch / totalEpochs) * 100) : 0;
    document.getElementById('epoch-progress').textContent = `الدورة: ${curEpoch} / ${totalEpochs}`;
    document.getElementById('pct-progress').textContent = `${pct}%`;
    document.getElementById('prog-bar').style.width = `${pct}%`;

    // 3. KPIs
    document.getElementById('kpi-map50').textContent = data.map50 ? (data.map50 * 100).toFixed(1) + '%' : '0.0%';
    document.getElementById('kpi-map95').textContent = data.map95 ? (data.map95 * 100).toFixed(1) + '%' : '0.0%';
    document.getElementById('kpi-box-loss').textContent = data.box_loss ? data.box_loss.toFixed(4) : '—';
    document.getElementById('kpi-cls-loss').textContent = data.cls_loss ? data.cls_loss.toFixed(4) : '—';
    document.getElementById('kpi-lr').textContent = data.lr ? data.lr.toFixed(6) : '0.001';

    // 4. Live Images (bust cache every second)
    const t = Date.now();
    if (currentTab === 'tab-curves') {
      const imgRes = document.getElementById('img-results');
      imgRes.src = '/live/results.png?t=' + t;
    } else if (currentTab === 'tab-pred') {
      document.getElementById('img-pred').src = '/live/val_pred.jpg?t=' + t;
      document.getElementById('img-labels').src = '/live/val_labels.jpg?t=' + t;
    }

    // 5. Console logs
    if (data.logs) {
      const term = document.getElementById('terminal-log');
      term.textContent = data.logs;
      term.scrollTop = term.scrollHeight;
      document.getElementById('log-time').textContent = 'آخر تحديث: ' + new Date().toLocaleTimeString();
    }

  } catch(e) {
    console.error("Dashboard poll error:", e);
  }
}

// Poll every 1000ms (1 second)
setInterval(updateDashboard, 1000);
updateDashboard();
</script>

</body>
</html>
"""

def parse_results_csv():
    csv_file = get_active_paths()[0] / "results.csv"
    if not csv_file.exists():
        return {}
    
    rows = []
    try:
        with open(csv_file, "r", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            header = [c.strip() for c in next(reader, [])]
            for r in reader:
                if r:
                    rows.append({header[i]: float(r[i].strip()) if r[i].strip().replace('.','',1).replace('-','',1).isdigit() else r[i].strip() 
                                for i in range(min(len(header), len(r)))})
    except Exception:
        pass
    
    if not rows:
        return {}
    
    last = rows[-1]
    return {
        "current_epoch": int(last.get("epoch", len(rows))),
        "box_loss": float(last.get("train/box_loss", 0.0)),
        "cls_loss": float(last.get("train/cls_loss", 0.0)),
        "map50": float(last.get("metrics/mAP50(B)", 0.0)),
        "map95": float(last.get("metrics/mAP50-95(B)", 0.0)),
        "lr": float(last.get("lr/pg0", 0.001)),
        "rows_count": len(rows)
    }

class MonitorHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        # 1. Main Dashboard HTML
        if self.path == "/" or self.path.startswith("/?"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_TEMPLATE.encode("utf-8"))
            return

        # 2. Status JSON API
        if self.path.startswith("/api/status"):
            csv_data = parse_results_csv()
            is_running = active_log.exists() and (time.time() - active_log.stat().st_mtime < 20)
            
            logs_text = "في انتظار بدء التدريب..."
            if active_log.exists():
                try:
                    lines = active_log.read_text()(encoding="utf-8", errors="ignore").splitlines()
                    logs_text = "\\n".join(lines[-35:])
                except Exception:
                    pass

            status_text = "🟢 التدريب نشط ويعالج الصور..." if is_running else ("✅ اكتمل التدريب بنجاح!" if (RUN_DIR / "weights" / "best.pt").exists() else "🟡 في الانتظار...")
            
            resp = {
                "is_running": is_running,
                "status_text": status_text,
                "total_epochs": 70,
                "current_epoch": csv_data.get("current_epoch", 0),
                "box_loss": csv_data.get("box_loss", 0.0),
                "cls_loss": csv_data.get("cls_loss", 0.0),
                "map50": csv_data.get("map50", 0.0),
                "map95": csv_data.get("map95", 0.0),
                "lr": csv_data.get("lr", 0.001),
                "logs": logs_text
            }
            body = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(body)
            return

        # 3. Live Images
        if self.path.startswith("/live/"):
            img_type = self.path.split("/live/")[1].split("?")[0]
            target_img = None

            if img_type == "results.png":
                active_run, _, _, _ = get_active_paths()
                target_img = active_run / "results.png"
            elif img_type == "val_pred.jpg":
                active_run, _, _, _ = get_active_paths()
                target_img = active_run / "val_batch0_pred.jpg"
            elif img_type == "val_labels.jpg":
                active_run, _, _, _ = get_active_paths()
                target_img = active_run / "val_batch0_labels.jpg"

            if target_img and target_img.exists():
                data = target_img.read_bytes()
                mime = "image/png" if target_img.suffix.lower() == ".png" else "image/jpeg"
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
                self.end_headers()
                self.wfile.write(data)
                return
            else:
                self.send_response(404)
                self.end_headers()
                return

        self.send_response(404)
        self.end_headers()

def run_server():
    server = HTTPServer(("0.0.0.0", PORT), MonitorHandler)
    print(f"==================================================")
    print(f"  Safaitic Fine-Tuning Live Monitor")
    print(f"  http://localhost:{PORT}")
    print(f"==================================================")
    server.serve_forever()

if __name__ == "__main__":
    run_server()
