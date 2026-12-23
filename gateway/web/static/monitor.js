// Trang Giám sát (T10): hỏi /api/state mỗi 2 s, vẽ lại banner, thiết bị, sự kiện, camera.
"use strict";

const POLL_MS = 2000;
const ACTIVITY = { walk: "Đi lại", sit: "Ngồi", lie: "Nằm", fall: "Ngã", stand: "Đứng", unknown: "–" };
const EVENT_LABEL = { sos: "SOS", fall: "Ngã", alert: "Cảnh báo", info: "Đã xác nhận", error: "Lỗi", web: "Lệnh web" };

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const on = (v) => v === true || v === 1 || v === "1" || v === "true";

function ago(sec) {
  if (sec == null) return "chưa có dữ liệu";
  if (sec < 60) return `${Math.round(sec)} giây trước`;
  if (sec < 3600) return `${Math.round(sec / 60)} phút trước`;
  return `${Math.round(sec / 3600)} giờ trước`;
}

function hhmmss(tsSec) {
  const d = new Date(tsSec * 1000);
  return d.toLocaleTimeString("vi-VN", { hour12: false });
}

function deviceRows(dev) {
  const v = dev.values || {};
  const rows = [];
  if (dev.id.startsWith("Wearable")) {
    const fall = on(v.fall);
    rows.push(["Hoạt động", ACTIVITY[v.activity] || v.activity || "–", fall]);
    rows.push(["Pin", v.battery != null ? `${v.battery}%` : "–", v.battery != null && v.battery < 20]);
    if (v.fall_conf != null) rows.push(["Độ tin cậy ngã", Number(v.fall_conf).toFixed(2), fall]);
    rows.push(["Nút SOS", on(v.sos) ? "ĐANG BẤM" : "Không", on(v.sos)]);
  } else if (dev.id.startsWith("Room")) {
    rows.push(["Còi", on(v.buzzer) ? "ĐANG KÊU" : "Tắt", on(v.buzzer)]);
    rows.push(["Nút \"Tôi ổn\"", on(v.ok_pressed) ? "Vừa bấm" : "–", false]);
  } else if (dev.id.startsWith("Camera")) {
    rows.push(["Trạng thái", on(v.cam_fall) ? "PHÁT HIỆN NGÃ" : (v.person ? "Có người" : "Không thấy người"), on(v.cam_fall)]);
    if (v.cam_lying_sec) rows.push(["Nằm bất động", `${v.cam_lying_sec} s`, v.cam_lying_sec >= 30]);
    if (v.infer_ms) rows.push(["Thời gian xử lý", `${v.infer_ms} ms/khung`, false]);
  } else {
    for (const [k, val] of Object.entries(v)) rows.push([k, String(val), false]);
  }
  return rows;
}

function renderDevices(list) {
  $("devices").innerHTML = list.map((dev) => {
    const rows = deviceRows(dev).map(([k, val, bad]) =>
      `<dt>${esc(k)}</dt><dd class="${bad ? "bad" : ""}">${esc(val)}</dd>`).join("");
    const pill = dev.online
      ? `<span class="pill on">Kết nối · ${ago(dev.age_sec)}</span>`
      : `<span class="pill off">Mất kết nối · ${ago(dev.age_sec)}</span>`;
    let actions = "";
    if (dev.commands.includes("setBuzzer")) {
      actions = `<div class="actions">
        <button class="btn btn-red" data-dev="${dev.id}" data-m="setBuzzer" data-p="true">Bật còi</button>
        <button class="btn btn-gray" data-dev="${dev.id}" data-m="setBuzzer" data-p="false">Tắt còi</button></div>`;
    }
    return `<div class="dev"><div class="dev-head"><span class="dev-name">${esc(dev.label)}</span>${pill}</div>
      <dl class="kv">${rows}</dl>${actions}</div>`;
  }).join("");
}

function renderBanner(state) {
  const banner = $("banner"), title = $("banner-title"), sub = $("banner-sub"), ack = $("btn-ack");
  const alerts = state.alerts || [];
  const wear = (state.devices || []).find((d) => d.id.startsWith("Wearable"));
  const offline = (state.devices || []).filter((d) => !d.online);
  if (alerts.length) {
    const a = alerts.reduce((x, y) => (y.stage > x.stage ? y : x));
    const label = (state.devices.find((d) => d.id === a.device) || {}).label || a.device;
    banner.className = "banner danger";
    const what = a.reason === "sos" ? "ÔNG/BÀ BẤM SOS" : "PHÁT HIỆN NGÃ";
    title.textContent = a.stage >= 2 ? `${what} – MỨC 2, CẦN GỌI NGAY` : a.stage === 1 ? `${what} – MỨC 1, CHƯA XÁC NHẬN ỔN` : what;
    sub.textContent = `${label} · ${Math.round(a.elapsed_sec)} giây trước · độ tin cậy ${Number(a.confidence).toFixed(2)}`;
    ack.hidden = false;
  } else if (wear && on((wear.values || {}).sos) && wear.online) {
    banner.className = "banner danger";
    title.textContent = "ÔNG/BÀ ĐANG BẤM SOS";
    sub.textContent = "Nút SOS trên thiết bị đeo đang được bấm";
    ack.hidden = false;
  } else if (offline.length) {
    banner.className = "banner warn";
    title.textContent = "Mất kết nối thiết bị";
    sub.textContent = offline.map((d) => d.label).join(", ") + ` không gửi dữ liệu quá ${state.online_sec} giây`;
    ack.hidden = true;
  } else {
    banner.className = "banner ok";
    title.textContent = "Bình thường";
    sub.textContent = wear ? `Hoạt động: ${ACTIVITY[wear.values.activity] || "–"} · pin ${wear.values.battery ?? "–"}%` : "";
    ack.hidden = true;
  }
}

let labels = {};
function eventText(e) {
  const d = e.data || {}, who = labels[d.device] || d.device || "";
  if (e.event_type === "fall") return `${who} phát hiện ngã · độ tin cậy ${Number(d.confidence || 0).toFixed(2)}`;
  if (e.event_type === "sos") return `${who} bấm nút SOS`;
  if (e.event_type === "alert") return `${who} chưa xác nhận ổn → cảnh báo mức ${d.stage}`;
  if (e.event_type === "info" && d.device) return `${who} đã xác nhận ổn, đóng cảnh báo`;
  return e.message;
}

function renderEvents(events) {
  if (!events.length) { $("events").innerHTML = `<li class="muted">Chưa có sự kiện</li>`; return; }
  $("events").innerHTML = events.map((e) =>
    `<li><time>${hhmmss(e.created_at)}</time><span class="tag ${esc(e.event_type)}">${esc(EVENT_LABEL[e.event_type] || e.event_type)}</span>
     <span>${esc(eventText(e))}</span></li>`).join("");
}

let camLive = false;
function renderCamera(cam) {
  const img = $("cam-img"), off = $("cam-off");
  if (cam.live && !camLive) { img.src = "/video?t=" + Date.now(); }
  if (!cam.live && camLive) { img.removeAttribute("src"); }
  camLive = cam.live;
  img.hidden = !cam.live;
  off.hidden = cam.live;
}

async function refresh() {
  try {
    const res = await fetch("/api/state", { cache: "no-store" });
    const state = await res.json();
    labels = Object.fromEntries((state.devices || []).map((d) => [d.id, d.label]));
    renderBanner(state);
    renderDevices(state.devices || []);
    renderEvents(state.events || []);
    renderCamera(state.camera || {});
    $("footer").textContent = "Gateway · web local, không cần Internet · cập nhật " + new Date().toLocaleTimeString("vi-VN", { hour12: false });
  } catch (e) {
    $("banner").className = "banner warn";
    $("banner-title").textContent = "Không kết nối được Gateway";
    $("banner-sub").textContent = "Kiểm tra chương trình main.py còn chạy không";
  }
}

async function post(url, body) {
  const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  return res.json().catch(() => ({ ok: false }));
}

document.addEventListener("click", async (ev) => {
  const b = ev.target.closest("button");
  if (!b) return;
  if (b.id === "btn-ack") {
    b.disabled = true;
    await post("/api/ack");
    b.disabled = false;
  } else if (b.dataset.m) {
    b.disabled = true;
    const r = await post("/api/command", { device: b.dataset.dev, method: b.dataset.m, params: b.dataset.p === "true" });
    b.disabled = false;
    if (!r.ok) alert("Trạm không phản hồi lệnh" + (r.error ? ` (${r.error})` : ""));
  }
  refresh();
});

setInterval(() => { $("clock").textContent = new Date().toLocaleString("vi-VN", { hour12: false }); }, 1000);
refresh();
setInterval(refresh, POLL_MS);
