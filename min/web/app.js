const BASE = ""; // same origin

async function createJob(payload) {
  const res = await fetch(`${BASE}/api/scan-jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`创建任务失败: ${res.status}`);
  return res.json();
}

async function getJob(id) {
  const res = await fetch(`${BASE}/api/scan-jobs/${id}`);
  if (!res.ok) throw new Error(`查询任务失败: ${res.status}`);
  return res.json();
}

async function listJobs(limit = 20) {
  const res = await fetch(`${BASE}/api/scan-jobs?limit=${limit}`);
  if (!res.ok) throw new Error(`获取任务列表失败: ${res.status}`);
  return res.json();
}

function renderJobs(jobs) {
  const tbody = document.getElementById("jobsTbody");
  tbody.innerHTML = "";
  for (const j of jobs) {
    const tr = document.createElement("tr");
    const statusClass = `status-${j.status}`;
    tr.innerHTML = `
      <td class="small">${j.id}</td>
      <td class="${statusClass}">${j.status}</td>
      <td class="small">${j.created_at || ""}</td>
      <td>${j.download_url ? `<a href="${j.download_url}" target="_blank">下载</a>` : "-"}</td>
    `;
    tbody.appendChild(tr);
  }
}

async function refreshJobs() {
  try {
    const jobs = await listJobs(20);
    renderJobs(jobs);
  } catch (e) {
    console.error(e);
  }
}

async function startScan() {
  const payload = {
    scanner_host: document.getElementById("scanner_host").value || undefined,
    dpi: parseInt(document.getElementById("dpi").value || "0") || undefined,
    mode: document.getElementById("mode").value || undefined,
    fmt: document.getElementById("fmt").value || undefined,
    filename: document.getElementById("filename").value || undefined,
  };
  const msgEl = document.getElementById("createMsg");
  msgEl.textContent = "正在创建任务...";
  try {
    const res = await createJob(payload);
    msgEl.textContent = `任务已创建: ${res.id}`;
    // poll status every 2s
    const id = res.id;
    const handle = setInterval(async () => {
      try {
        const j = await getJob(id);
        await refreshJobs();
        if (j.status === "SUCCEEDED" || j.status === "FAILED") {
          clearInterval(handle);
          msgEl.textContent = j.status === "SUCCEEDED" ? "扫描完成，可下载" : (j.error_message || "扫描失败");
        }
      } catch (e) {
        console.error(e);
      }
    }, 2000);
  } catch (e) {
    msgEl.textContent = e.message;
  }
}

document.getElementById("startBtn").addEventListener("click", startScan);

// initial load
refreshJobs();
setInterval(refreshJobs, 5000);