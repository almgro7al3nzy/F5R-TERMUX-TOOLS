const el = id => document.getElementById(id);
let lang = "ar";
let installPrompt = null;
const dict = {
 ar:{
  sub:"مركز إدارة وتشغيل محلي",title:"مركز عمليات F5R",intro:"بيئة موحدة لإدارة المشاريع والتحليل والتشخيص، مع معالجة محلية وتقليل الاعتماد على الخدمات الخارجية.",
  dashboard:"لوحة التحكم",council:"مجلس الذكاء الاصطناعي",social:"تحليلات التواصل",network:"الاتصال والبروكسي",diagnostics:"تشخيص النظام",logs:"السجلات والأخطاء",
  projects:"المشاريع",python:"إصدار Python",os:"المنصة",disk:"المساحة المتاحة",compute:"المعالجة المحلية",events:"آخر الأحداث",errors:"سجل الأخطاء التلقائي",
  refresh:"تحديث",create:"＋ إنشاء مشروع",name:"اسم المشروع",empty:"لا توجد مشاريع بعد",done:"تم إنشاء المشروع",errorsHint:"تُعرض رسائل الأخطاء بعد تنقية البيانات الحساسة.",
  projectsCaption:"مساحات العمل المحلية",pythonCaption:"بيئة التنفيذ الحالية",osCaption:"الجهاز الذي يعالج المهام",diskCaption:"مساحة تخزين حرة",
  computeIntro:"المعالجة والتحليلات الأساسية تعمل على الجهاز الذي يستضيف F5R، دون استهلاك أرصدة الذكاء الاصطناعي الخارجية.",
  host:"جهاز التنفيذ",mode:"وضع التشغيل",ai:"الخدمات الخارجية",localMode:"محلي / قراءة فقط",optional:"اختيارية",
  computeNote:"ملاحظة: تشغيل نماذج لغوية محلية أو رندر فيديو/صور متقدم يحتاج إلى محركات وموارد إضافية غير مثبتة تلقائياً.",
  networkTitle:"إدارة الاتصال وPsiphon",networkDesc:"استخدم بروكسي Psiphon المحلي لتوجيه اتصالات F5R الخارجية فقط. لا يغيّر التطبيق إعدادات البروكسي العامة في Windows.",
  psiphon:"حالة Psiphon",proxy:"عنوان البروكسي",scope:"نطاق التطبيق",onlyF5R:"F5R فقط",start:"▶ تشغيل Psiphon",test:"اختبار الاتصال",
  enable:"استخدام البروكسي",enableHint:"توجيه طلبات F5R عبر البروكسي النشط",auto:"تشغيل Psiphon تلقائياً",autoHint:"تشغيله عند بدء F5R في Windows إذا كان التوقيع صالحاً",
  manual:"بروكسي يدوي (اختياري)",save:"حفظ إعدادات الاتصال",active:"متصل",inactive:"غير نشط",running:"Psiphon يعمل",stopped:"Psiphon متوقف",
  noProxy:"لا يوجد بروكسي نشط",proxySaved:"تم حفظ إعدادات البروكسي",testOk:"نجح اختبار الاتصال عبر البروكسي",testFail:"فشل اختبار البروكسي",
  psiphonStarted:"تم إرسال طلب تشغيل Psiphon",psiphonAlready:"Psiphon يعمل بالفعل",windowsOnly:"تشغيل Psiphon لسطح المكتب متاح على Windows فقط",
  diag:"تشخيص النظام",eventsTitle:"آخر الأحداث",install:"ثبّت F5R كتطبيق على جهازك",installBtn:"تثبيت",local:"يعمل محلياً",runtime:"الخادم المحلي نشط",
  system:"النظام",machine:"المعمارية",android:"Android",termux:"Termux",diskFree:"المساحة الحرة",workspace:"مساحة العمل",pythonImpl:"تنفيذ Python",readOnly:"قراءة فقط",
  feedback:"حدث خطأ أثناء تحميل البيانات"
 },
 en:{
  sub:"Local management and operations center",title:"F5R Operations Center",intro:"A unified workspace for projects, analytics and diagnostics, with local processing and less reliance on external services.",
  dashboard:"Dashboard",council:"AI Council",social:"Social Insights",network:"Connectivity & Proxy",diagnostics:"System Diagnostics",logs:"Logs & Errors",
  projects:"Projects",python:"Python version",os:"Platform",disk:"Free storage",compute:"Local processing",events:"Recent events",errors:"Automatic error log",
  refresh:"Refresh",create:"＋ Create project",name:"Project name",empty:"No projects yet",done:"Project created",errorsHint:"Error messages are displayed after sensitive data is redacted.",
  projectsCaption:"Local workspaces",pythonCaption:"Current runtime",osCaption:"Task execution host",diskCaption:"Available disk space",
  computeIntro:"Core processing and analytics run on the device hosting F5R without consuming external AI credits.",
  host:"Execution host",mode:"Runtime mode",ai:"External services",localMode:"Local / read-only",optional:"Optional",
  computeNote:"Note: local language models or advanced video/image rendering require additional engines and resources that are not installed automatically.",
  networkTitle:"Connectivity & Psiphon",networkDesc:"Use the local Psiphon proxy for F5R outbound requests only. F5R does not change Windows global proxy settings.",
  psiphon:"Psiphon status",proxy:"Proxy address",scope:"Application scope",onlyF5R:"F5R only",start:"▶ Start Psiphon",test:"Test connection",
  enable:"Use proxy",enableHint:"Route F5R requests through the active proxy",auto:"Start Psiphon automatically",autoHint:"Start with F5R on Windows only when its signature is valid",
  manual:"Manual proxy (optional)",save:"Save connectivity settings",active:"Connected",inactive:"Inactive",running:"Psiphon running",stopped:"Psiphon stopped",
  noProxy:"No active proxy",proxySaved:"Proxy settings saved",testOk:"Proxy connection test succeeded",testFail:"Proxy test failed",
  psiphonStarted:"Psiphon launch requested",psiphonAlready:"Psiphon is already running",windowsOnly:"Desktop Psiphon launch is available on Windows only",
  diag:"System diagnostics",eventsTitle:"Recent events",install:"Install F5R as an app",installBtn:"Install",local:"Running locally",runtime:"Local server active",
  system:"System",machine:"Architecture",android:"Android",termux:"Termux",diskFree:"Free space",workspace:"Workspace",pythonImpl:"Python runtime",readOnly:"Read only",
  feedback:"An error occurred while loading data"
 }
};
const t=()=>dict[lang];
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(url,options){const r=await fetch(url,options);const d=await r.json();if(!r.ok)throw Error(d.error||"Request failed");return d}
function fmt(bytes){let n=Number(bytes)||0;const u=["B","KB","MB","GB","TB"];let i=0;while(n>=1024&&i<u.length-1){n/=1024;i++}return n.toFixed(1)+" "+u[i]}
function renderProxy(p){
 el("proxyEnabled").checked=!!p.enabled;el("autoPsiphon").checked=!!p.auto_start_psiphon;
 el("proxyUrl").value=p.manual_proxy_url||"";
 const active=!!p.proxy_active;const badge=el("psiphonState");
 badge.textContent=p.psiphon_running?t().running:(p.psiphon_available?t().stopped:t().inactive);
 badge.className="state-badge "+(active?"ok":p.psiphon_running?"":"bad");
 el("proxyAddress").textContent=p.proxy_url||t().noProxy;
 el("proxyScope").textContent=t().onlyF5R;
 el("startPsiphon").disabled=p.platform!=="Windows";
}
async function load(){
 try{
  const [projectsData,diag,eventsData,errors,proxy]=await Promise.all([
   api("/api/projects"),api("/api/diagnostics"),api("/api/events"),api("/api/errors"),api("/api/network/proxy")
  ]);
  const projects=projectsData.projects||[],events=eventsData.events||[];
  el("count").textContent=projects.length;el("python").textContent=diag.python||"—";
  el("os").textContent=(diag.system||"—")+" / "+(diag.machine||"—");el("disk").textContent=fmt(diag.disk_free_bytes);
  el("computeHost").textContent=(diag.system||"—")+" • "+(diag.machine||"—");
  el("computeMode").textContent=t().localMode;el("computeAi").textContent=t().optional;
  el("projects").innerHTML=projects.length?projects.map(p=>'<div class="item"><b>'+esc(p.name)+'</b><small>'+esc(p.path)+'</small></div>').join(""):'<div class="empty">'+t().empty+'</div>';
  const vals=[
   [t().system,diag.system||"—"],[t().machine,diag.machine||"—"],[t().pythonImpl,(diag.implementation||"—")+" "+(diag.python||"")],
   [t().workspace,diag.workspace||"—"],[t().diskFree,fmt(diag.disk_free_bytes)],[t().android,diag.is_android?"Yes":"No"],
   [t().termux,diag.is_termux?"Yes":"No"],[lang==="ar"?"أنوية المعالج":"CPU cores",diag.cpu_count||"—"],[lang==="ar"?"الذاكرة المتاحة":"Available RAM",fmt(diag.memory_available_bytes)],[lang==="ar"?"مضيف المعالجة":"Render host",diag.render_host||"local"],[t().readOnly,diag.read_only?"Yes":"No"]
  ];
  el("diagnostics").innerHTML=vals.map(x=>'<div class="diag"><small>'+esc(x[0])+'</small><b>'+esc(x[1])+'</b></div>').join("");
  el("events").innerHTML=events.map(e=>'<div class="item">'+esc(e.message)+'<small>'+esc(e.created_at)+'</small></div>').join("")||'<div class="empty">—</div>';
  el("errorCount").textContent=String(errors.count||0);
  el("errorEvents").innerHTML=(errors.recent||[]).map(e=>'<div class="item"><b>'+esc(e.level)+'</b> '+esc(e.message)+'<small>'+esc(e.timestamp)+'</small><small>'+esc(e.diagnosis?.[lang]||"")+'</small></div>').join("")||'<div class="empty">'+(lang==="ar"?"لا توجد أخطاء مسجلة.":"No errors recorded.")+'</div>';
  renderProxy(proxy);
  el("feedback").textContent="";
 }catch(e){el("feedback").textContent=e.message||t().feedback}
}
function translate(){
 document.documentElement.lang=lang;document.documentElement.dir=lang==="ar"?"rtl":"ltr";
 const map={subtitle:"sub",title:"title",intro:"intro",navDashboard:"dashboard",navCouncil:"council",navSocial:"social",navNetwork:"network",navDiagnostics:"diagnostics",navLogs:"logs",pLabel:"projects",pyLabel:"python",osLabel:"os",diskLabel:"disk",projectsTitle:"projects",computeTitle:"compute",computeIntro:"computeIntro",computeHostLabel:"host",computeModeLabel:"mode",computeAiLabel:"ai",computeNote:"computeNote",networkTitle:"networkTitle",networkDesc:"networkDesc",psiphonLabel:"psiphon",proxyLabel:"proxy",proxyScopeLabel:"scope",proxyScope:"onlyF5R",startPsiphon:"start",testProxy:"test",enableProxyLabel:"enable",enableProxyHint:"enableHint",autoPsiphonLabel:"auto",autoPsiphonHint:"autoHint",manualProxyLabel:"manual",saveProxy:"save",diagTitle:"diag",eventsTitle:"eventsTitle",errorsTitle:"errors",errorsHint:"errorsHint",localLabel:"local",runtimeStatus:"runtime",installText:"install",installApp:"installBtn"};
 for(const [id,key] of Object.entries(map)){const node=el(id);if(node)node.textContent=t()[key]}
 el("refresh").title=t().refresh;el("name").placeholder=t().name;el("create").textContent=t().create;el("lang").textContent=lang==="ar"?"EN":"عربي";load();
}
el("lang").onclick=()=>{lang=lang==="ar"?"en":"ar";translate()};
el("refresh").onclick=load;
el("form").onsubmit=async e=>{e.preventDefault();try{await api("/api/projects",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:el("name").value})});el("name").value="";el("feedback").textContent=t().done;load()}catch(err){el("feedback").textContent=err.message}};
el("saveProxy").onclick=async()=>{try{const p=await api("/api/network/proxy",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({enabled:el("proxyEnabled").checked,auto_start_psiphon:el("autoPsiphon").checked,proxy_url:el("proxyUrl").value})});renderProxy(p);el("proxyFeedback").textContent=t().proxySaved}catch(e){el("proxyFeedback").textContent=e.message}};
el("startPsiphon").onclick=async()=>{el("proxyFeedback").textContent="…";try{const d=await api("/api/network/proxy/start",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});renderProxy(d.status);el("proxyFeedback").textContent=d.result.message||t().psiphonStarted;setTimeout(load,1500)}catch(e){el("proxyFeedback").textContent=e.message}};
el("testProxy").onclick=async()=>{el("proxyFeedback").textContent="…";try{const d=await api("/api/network/proxy/test",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});el("proxyFeedback").textContent=d.ok?t().testOk:(d.message||t().testFail)}catch(e){el("proxyFeedback").textContent=e.message}};
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();installPrompt=e;el("installBanner").hidden=false});
el("installApp").onclick=async()=>{if(!installPrompt)return;installPrompt.prompt();await installPrompt.userChoice;installPrompt=null;el("installBanner").hidden=true};
el("dismissInstall").onclick=()=>el("installBanner").hidden=true;
if("serviceWorker" in navigator){window.addEventListener("load",()=>navigator.serviceWorker.register("/sw.js").catch(()=>{}))}
translate();
