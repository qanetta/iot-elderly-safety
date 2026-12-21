#pragma once
// Trang web của trạm báo động. Một file HTML nhúng, tự hỏi /api/state mỗi 2 s.
// Không dùng CDN: phải chạy được khi không có Internet.

static const char WEB_PAGE[] PROGMEM = R"HTML(<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Trạm báo động R01</title>
<style>
  :root { --ok:#1e8e3e; --warn:#d93025; --muted:#5f6368; --bg:#f6f7f9; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:#202124; }
  main { max-width:520px; margin:0 auto; padding:16px; }
  h1 { font-size:20px; margin:4px 0 12px; }
  .card { background:#fff; border-radius:12px; padding:16px; margin-bottom:12px; box-shadow:0 1px 3px rgba(0,0,0,.08); }
  .status { font-size:22px; font-weight:700; text-align:center; padding:20px 12px; border-radius:12px; color:#fff; }
  .status.on { background:var(--warn); }
  .status.off { background:var(--ok); }
  .status small { display:block; font-size:14px; font-weight:400; margin-top:4px; opacity:.9; }
  .btns { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
  button { font-size:17px; font-weight:600; padding:16px 8px; border:0; border-radius:10px; cursor:pointer; }
  #btnOk { background:var(--ok); color:#fff; }
  #btnOff { background:#e8eaed; color:#202124; }
  button:disabled { opacity:.5; }
  dl { display:grid; grid-template-columns:auto 1fr; gap:6px 12px; margin:0; font-size:14px; }
  dt { color:var(--muted); }
  dd { margin:0; }
  ul { list-style:none; padding:0; margin:0; font-size:14px; }
  li { padding:8px 0; border-bottom:1px solid #eee; display:flex; justify-content:space-between; gap:8px; }
  li:last-child { border-bottom:0; }
  .ago { color:var(--muted); white-space:nowrap; }
  .good { color:var(--ok); font-weight:600; }
  .bad { color:var(--warn); font-weight:600; }
  #msg { min-height:20px; font-size:14px; color:var(--muted); text-align:center; margin-top:8px; }
  h2 { font-size:15px; margin:0 0 10px; }
</style>
</head>
<body>
<main>
  <h1>Trạm báo động <span id="node">R01</span></h1>

  <div class="card">
    <div id="status" class="status off">Đang tải…</div>
    <div class="btns" style="margin-top:12px">
      <button id="btnOk">Tôi ổn</button>
      <button id="btnOff">Tắt còi</button>
    </div>
    <div id="msg"></div>
  </div>

  <div class="card">
    <h2>Lịch sử</h2>
    <ul id="events"><li>Chưa có sự kiện</li></ul>
  </div>

  <div class="card">
    <h2>Kết nối</h2>
    <dl>
      <dt>Bridge (ESP-NOW)</dt><dd id="link">–</dd>
      <dt>Wi-Fi</dt><dd id="wifi">–</dd>
      <dt>Đèn</dt><dd id="light">–</dd>
      <dt>Hoạt động</dt><dd id="uptime">–</dd>
    </dl>
  </div>
</main>
<script>
const TEXT = {
  boot: "Trạm khởi động",
  ok_button: "Nhấn nút “Tôi ổn” trên trạm",
  ok_web: "Bấm “Tôi ổn” trên web",
  buzzer_off_web: "Tắt còi trên web",
  buzzer_on_cmd: "Lệnh bật còi (từ Gateway)",
  buzzer_off_cmd: "Lệnh tắt còi (từ Gateway)",
  light_on_cmd: "Lệnh bật đèn",
  light_off_cmd: "Lệnh tắt đèn",
};
const $ = (id) => document.getElementById(id);

function ago(sec) {
  if (sec < 60) return sec + " giây trước";
  if (sec < 3600) return Math.floor(sec / 60) + " phút trước";
  return Math.floor(sec / 3600) + " giờ " + Math.floor((sec % 3600) / 60) + " phút trước";
}
function duration(sec) {
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60);
  return (h ? h + " giờ " : "") + m + " phút";
}

function render(s) {
  $("node").textContent = s.node;
  const st = $("status");
  if (s.buzzer) {
    st.className = "status on";
    st.innerHTML = "CÒI ĐANG BẬT<small>Có cảnh báo. Bấm “Tôi ổn” nếu ông/bà không sao.</small>";
  } else {
    st.className = "status off";
    st.innerHTML = "Bình thường<small>Còi đang tắt</small>";
  }
  $("btnOff").disabled = !s.buzzer;

  const l = s.espnow;
  if (l.last_ok_s_ago < 0) {
    $("link").innerHTML = '<span class="bad">Chưa liên lạc được</span>';
  } else if (l.last_ok_s_ago <= 25) {
    $("link").innerHTML = '<span class="good">Tốt</span> · ' + ago(l.last_ok_s_ago);
  } else {
    $("link").innerHTML = '<span class="bad">Mất liên lạc</span> · ' + ago(l.last_ok_s_ago);
  }
  $("link").innerHTML += " · gửi lỗi " + l.fail + "/" + (l.ok + l.fail);

  const w = s.wifi;
  $("wifi").textContent = (w.mode === "ap" ? "Trạm tự phát “" : "Nối “") + w.ssid + "” · kênh " + w.channel +
    " · " + w.ip + (w.mode === "sta" ? " · " + w.rssi + " dBm" : "");
  $("light").textContent = s.light ? "Bật" : "Tắt";
  $("uptime").textContent = duration(s.uptime_s) + (s.quiet ? " · chế độ im lặng (chỉ LED)" : "");

  const ul = $("events");
  ul.innerHTML = "";
  if (!s.events.length) ul.innerHTML = "<li>Chưa có sự kiện</li>";
  for (const e of s.events) {
    const li = document.createElement("li");
    const t = document.createElement("span");
    t.textContent = TEXT[e.code] || e.code;
    const a = document.createElement("span");
    a.className = "ago";
    a.textContent = ago(e.ago_s);
    li.append(t, a);
    ul.append(li);
  }
}

async function refresh() {
  try {
    const r = await fetch("/api/state", { cache: "no-store" });
    render(await r.json());
  } catch (e) {
    $("msg").textContent = "Không kết nối được trạm, đang thử lại…";
  }
}

async function post(url, okText) {
  $("msg").textContent = "Đang gửi…";
  try {
    const r = await fetch(url, { method: "POST" });
    $("msg").textContent = r.ok ? okText : "Lỗi " + r.status;
  } catch (e) {
    $("msg").textContent = "Không gửi được, kiểm tra Wi-Fi";
  }
  refresh();
}

$("btnOk").onclick = () => post("/api/ok", "Đã báo “Tôi ổn”");
$("btnOff").onclick = () => post("/api/buzzer_off", "Đã tắt còi");
refresh();
setInterval(refresh, 2000);
</script>
</body>
</html>
)HTML";
