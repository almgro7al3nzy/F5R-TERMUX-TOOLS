const el = id => document.getElementById(id);
let lang = "ar";

const dict = {
  ar: {
    sub: "إدارة المشاريع والتشخيص المحلي",
    title: "مركز أدوات F5R",
    intro: "بيئة محلية لإدارة مشاريعك وفحص النظام بأمان.",
    projects: "المشاريع",
    python: "إصدار Python",
    os: "المنصة",
    diag: "تشخيص البيئة",
    events: "آخر الأحداث",
    errors: "سجل الأخطاء التلقائي",
    errorsHint: "تتم قراءة logs/error.log تلقائياً، مع إخفاء البيانات السرية.",
    noErrors: "لا توجد أخطاء مسجلة.",
    refresh: "تحديث",
    create: "＋ إنشاء مشروع",
    name: "اسم المشروع",
    empty: "لا توجد مشاريع بعد",
    done: "تم إنشاء المشروع"
  },
  en: {
    sub: "Local project management and diagnostics",
    title: "F5R Tools Center",
    intro: "A local workspace to manage projects and inspect your environment safely.",
    projects: "Projects",
    python: "Python version",
    os: "Platform",
    diag: "Environment diagnostics",
    events: "Recent events",
    errors: "Automatic error log",
    errorsHint: "Reads logs/error.log automatically and redacts common secrets.",
    noErrors: "No errors recorded.",
    refresh: "Refresh",
    create: "＋ Create project",
    name: "Project name",
    empty: "No projects yet",
    done: "Project created"
  }
};

const t = () => dict[lang];
const esc = value => String(value).replace(/[&<>"']/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

async function get(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) throw Error(payload.error || "Request failed");
  return payload;
}

function format(bytes) {
  const units = ["B", "KB", "MB", "GB", "TB"];
  let value = Number(bytes) || 0;
  let index = 0;
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024;
    index++;
  }
  return value.toFixed(1) + " " + units[index];
}

async function load() {
  try {
    const data = await Promise.all([
      get("/api/projects"),
      get("/api/diagnostics"),
      get("/api/events"),
      get("/api/errors")
    ]);
    const projects = data[0].projects || [];
    const diagnostics = data[1];
    const events = data[2].events || [];
    const errors = data[3];

    el("count").textContent = projects.length;
    el("python").textContent = diagnostics.python || "—";
    el("os").textContent = (diagnostics.system || "—") + " / " + (diagnostics.machine || "—");
    el("projects").innerHTML = projects.length
      ? projects.map(project => '<div class="item"><b>' + esc(project.name) +
        '</b><small>' + esc(project.path) + '</small></div>').join("")
      : '<div class="empty">' + t().empty + '</div>';

    const values = [
      [t().diag, diagnostics.implementation || "—"],
      ["Workspace", diagnostics.workspace || "—"],
      ["Free disk", format(diagnostics.disk_free_bytes)],
      ["Android", diagnostics.is_android ? "Yes" : "No"],
      ["Termux", diagnostics.is_termux ? "Yes" : "No"],
      ["Shared storage", diagnostics.shared_storage_available ? "Available" : "Not detected"],
      ["Mode", "READ ONLY"]
    ];
    el("diagnostics").innerHTML = values.map(item =>
      '<div class="diag"><small>' + esc(item[0]) + '</small><b>' +
      esc(item[1]) + '</b></div>'
    ).join("");

    el("events").innerHTML = events.map(event =>
      '<div class="item">' + esc(event.message) +
      '<small>' + esc(event.created_at) + '</small></div>'
    ).join("") || "—";

    el("errorCount").textContent = String(errors.count || 0);
    el("errorEvents").innerHTML = (errors.recent || []).map(error => {
      const diagnosis = error.diagnosis && error.diagnosis[lang]
        ? '<small>' + esc(error.diagnosis[lang]) + '</small>' : "";
      return '<div class="item"><b>' + esc(error.level) + '</b> ' +
        esc(error.message) + '<small>' + esc(error.timestamp) +
        '</small>' + diagnosis + '</div>';
    }).join("") || '<div class="empty">' + t().noErrors + '</div>';
  } catch (error) {
    el("feedback").textContent = error.message;
  }
}

function translate() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  el("subtitle").textContent = t().sub;
  el("title").textContent = t().title;
  el("intro").textContent = t().intro;
  el("pLabel").textContent = t().projects;
  el("pyLabel").textContent = t().python;
  el("osLabel").textContent = t().os;
  el("projectsTitle").textContent = t().projects;
  el("diagTitle").textContent = t().diag;
  el("eventsTitle").textContent = t().events;
  el("errorsTitle").textContent = t().errors;
  el("errorsHint").textContent = t().errorsHint;
  el("refresh").textContent = t().refresh;
  el("create").textContent = t().create;
  el("name").placeholder = t().name;
  el("lang").textContent = lang === "ar" ? "EN" : "عربي";
  load();
}

el("lang").onclick = () => {
  lang = lang === "ar" ? "en" : "ar";
  translate();
};
el("refresh").onclick = load;
el("form").onsubmit = async event => {
  event.preventDefault();
  try {
    await get("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: el("name").value })
    });
    el("name").value = "";
    el("feedback").textContent = t().done;
    load();
  } catch (error) {
    el("feedback").textContent = error.message;
  }
};

load();
