const $ = (id) => document.getElementById(id);
let currentAnalysis = null;
let authMode = "login";
let currentUser = null;
let toastTimer;

function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("show"), 2400);
}
function escapeHtml(value="") {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function showView(name) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  $(name + "View").classList.add("active");
  document.body.classList.toggle("workspace-active", name === "workspace");
  window.scrollTo({top:0, behavior:"smooth"});
}
function savedKey(){ return "briefready_saved_" + (currentUser?.email || "guest"); }
function readSaved(){ try{return JSON.parse(localStorage.getItem(savedKey()) || "[]")}catch{return []} }
function updateSavedCount(){ $("savedCount").textContent = readSaved().length; }

function openWorkspace(tab="new") {
  if (!currentUser) { authMode="login"; updateAuthMode(); showView("auth"); return; }
  showView("workspace");
  switchTab(tab);
  $("userName").textContent = currentUser.name || currentUser.email.split("@")[0];
  $("userEmail").textContent = currentUser.email;
  $("userAvatar").textContent = (currentUser.name || currentUser.email)[0].toUpperCase();
  updateSavedCount();
}
function switchTab(tab) {
  $("newTab").classList.toggle("hidden", tab !== "new");
  $("savedTab").classList.toggle("hidden", tab !== "saved");
  document.querySelectorAll(".side-link").forEach(b=>b.classList.toggle("active",b.dataset.tab===tab));
  $("workspaceHeading").textContent = tab === "saved" ? "Your saved briefs." : "Start with the request.";
  $("workspaceSub").textContent = tab === "saved" ? "Pick up where you left off." : "Paste the client's message exactly as you received it.";
  if(tab==="saved") renderSaved();
}
function updateAuthMode(){
  const signup = authMode === "signup";
  $("authTitle").textContent = signup ? "Create your workspace." : "Welcome back.";
  $("authSubtitle").textContent = signup ? "Create a demo account to get started." : "Log in to continue to your workspace.";
  $("nameLabel").classList.toggle("hidden", !signup);
  $("authName").required = signup;
  $("authSubmit").textContent = signup ? "Create account" : "Log in";
  $("authSwitchText").textContent = signup ? "Already have an account?" : "New to BriefReady?";
  $("authSwitch").textContent = signup ? "Log in" : "Create an account";
}
function getUsers(){try{return JSON.parse(localStorage.getItem("briefready_demo_users")||"{}")}catch{return {}}}

document.querySelectorAll("[data-view='home']").forEach(el=>el.addEventListener("click",e=>{e.preventDefault();showView("home")}));
["navStart","heroStart","bottomStart","savedNewBtn"].forEach(id=>$(id).addEventListener("click",()=>openWorkspace("new")));
$("navLogin").addEventListener("click",()=>{authMode="login";updateAuthMode();showView("auth")});
$("mobileMenu").addEventListener("click",()=>{authMode="login";updateAuthMode();showView("auth")});
document.querySelectorAll(".back-home").forEach(b=>b.addEventListener("click",()=>showView("home")));
$("authSwitch").addEventListener("click",()=>{authMode=authMode==="login"?"signup":"login";updateAuthMode()});

$("authForm").addEventListener("submit",e=>{
  e.preventDefault();
  const email=$("authEmail").value.trim().toLowerCase(), password=$("authPassword").value;
  const users=getUsers();
  if(authMode==="signup"){
    if(users[email]){toast("An account with this email already exists.");return;}
    users[email]={password,name:$("authName").value.trim()};
    localStorage.setItem("briefready_demo_users",JSON.stringify(users));
    currentUser={email,name:users[email].name};
    toast("Demo account created.");
  }else{
    if(!users[email] || users[email].password!==password){toast("Demo login not found. Create an account first.");return;}
    currentUser={email,name:users[email].name};
    toast("Welcome back.");
  }
  sessionStorage.setItem("briefready_demo_session",JSON.stringify(currentUser));
  openWorkspace("new");
});
$("logoutBtn").addEventListener("click",()=>{currentUser=null;sessionStorage.removeItem("briefready_demo_session");showView("home");toast("Logged out.")});

$("requestInput").addEventListener("input",()=>{$("charCount").textContent=$("requestInput").value.length.toLocaleString()+" / 12,000"});
$("sampleBtn").addEventListener("click",()=>{
  $("requestInput").value="Build a modern website quickly for my clothing business. I want customers to see my products.";
  $("requestInput").dispatchEvent(new Event("input"));
  toast("Sample request added.");
});
$("analyzeBtn").addEventListener("click", async ()=>{
  const request_text=$("requestInput").value.trim();
  if(request_text.length<15){toast("Please enter a little more detail (at least 15 characters).");return;}
  const btn=$("analyzeBtn");btn.disabled=true;btn.innerHTML='<span class="spinner"></span> Analyzing...';
  try{
    const response=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request_text})});
    if(!response.ok){const err=await response.json().catch(()=>({}));throw new Error(err.detail||"Analysis failed");}
    currentAnalysis=await response.json();
    renderAnalysis(currentAnalysis);
    $("results").classList.remove("hidden");
    $("results").scrollIntoView({behavior:"smooth",block:"start"});
    toast(currentAnalysis.mode==="ai"?"AI analysis complete. Review the draft.":"Demo analysis complete. Connect an API key for real AI.");
  }catch(err){toast(err.message||"Could not analyze request. Is the backend running?");}
  finally{btn.disabled=false;btn.innerHTML="<span>✦</span> Analyze request";}
});
$("newAnalysisBtn").addEventListener("click",()=>{$("requestInput").value="";$("requestInput").dispatchEvent(new Event("input"));$("results").classList.add("hidden");currentAnalysis=null;window.scrollTo({top:0,behavior:"smooth"})});

function renderItems(target,items,type){
  const el=$(target);el.innerHTML="";
  if(!items?.length){el.innerHTML='<p class="empty-state">No items identified in this category.</p>';return;}
  items.forEach(item=>{
    const div=document.createElement("div");div.className="analysis-item";
    const title=item.item||"Unspecified item";
    div.innerHTML=`<b>${escapeHtml(title)}</b>${item.evidence?`<span class="evidence">Original phrase: “${escapeHtml(item.evidence)}”</span>`:""}${item.reason?`<p>${escapeHtml(item.reason)}</p>`:""}${item.question?`<p>Clarify: ${escapeHtml(item.question)}</p>`:""}`;
    el.appendChild(div);
  });
}
function renderAnalysis(data){
  $("analysisNotice").textContent=data.notice||"Review the analysis before sharing it.";
  $("originalText").textContent=data.original_request||$("requestInput").value;
  renderItems("confirmedList",data.confirmed,"confirmed");
  renderItems("unclearList",data.unclear,"unclear");
  renderItems("missingList",data.missing,"missing");
  $("confirmedCount").textContent=(data.confirmed||[]).length;
  $("unclearCount").textContent=(data.unclear||[]).length;
  $("missingCount").textContent=(data.missing||[]).length;
  $("briefEditor").value=data.brief||"";
  const checklist=$("checklistList");checklist.innerHTML="";
  (data.checklist||[]).forEach((item,i)=>{
    const label=document.createElement("label");label.className="check-row";
    const input=document.createElement("input");input.type="checkbox";input.checked=false;
    const text=document.createElement("span");text.textContent=item.task||"Review item";
    const status=document.createElement("span");status.className="status-tag "+(item.status==="confirmed"?"tag-confirmed":"tag-pending");status.textContent=item.status==="confirmed"?"Confirmed":"Pending";
    label.append(input,text,status);checklist.append(label);
  });
  const q=$("questionsList");q.innerHTML="";
  (data.questions||[]).forEach(item=>{
    const row=document.createElement("div");row.className="question-row";
    const p=(item.priority||"Medium").toLowerCase();
    row.innerHTML=`<span class="priority priority-${["high","medium","low"].includes(p)?p:"medium"}">${escapeHtml(item.priority||"Medium")}</span><p>${escapeHtml(item.question||"")}</p>`;
    q.append(row);
  });
}
function getCopyText(kind){
  if(!currentAnalysis)return "";
  if(kind==="original")return currentAnalysis.original_request||"";
  if(kind==="brief")return $("briefEditor").value;
  if(kind==="checklist")return [...$("checklistList").querySelectorAll(".check-row")].map(row=>(row.querySelector("input").checked?"[x] ":"[ ] ")+row.querySelector("span").textContent).join("\n");
  if(kind==="questions")return [...$("questionsList").querySelectorAll(".question-row")].map((row,i)=>`${i+1}. [${row.querySelector(".priority").textContent}] ${row.querySelector("p").textContent}`).join("\n");
  return "";
}
async function copyText(text){
  try{await navigator.clipboard.writeText(text);toast("Copied to clipboard.");}
  catch{const ta=document.createElement("textarea");ta.value=text;document.body.append(ta);ta.select();document.execCommand("copy");ta.remove();toast("Copied to clipboard.");}
}
document.querySelectorAll("[data-copy]").forEach(b=>b.addEventListener("click",()=>copyText(getCopyText(b.dataset.copy))));
$("saveBtn").addEventListener("click",()=>{
  if(!currentAnalysis)return;
  const list=readSaved();
  list.unshift({id:Date.now(),date:new Date().toLocaleString(),original:currentAnalysis.original_request,brief:$("briefEditor").value,analysis:currentAnalysis});
  localStorage.setItem(savedKey(),JSON.stringify(list.slice(0,30)));
  updateSavedCount();$("saveStatus").textContent="Saved in this browser.";
  toast("Brief saved in this browser.");
});
function renderSaved(){
  const list=readSaved();const root=$("savedList");root.innerHTML="";
  if(!list.length){root.innerHTML='<div class="output-card"><h3>No saved briefs yet</h3><p class="empty-state">Analyze a project request and save its brief to see it here.</p></div>';return;}
  list.forEach(item=>{
    const card=document.createElement("article");card.className="saved-card";
    const title=(item.original||"Project brief").slice(0,75)+(item.original?.length>75?"…":"");
    card.innerHTML=`<h3>${escapeHtml(title)}</h3><p>Saved ${escapeHtml(item.date||"")}</p><button data-open="${item.id}">Open brief →</button><button data-delete="${item.id}">Delete</button>`;
    root.append(card);
  });
  root.querySelectorAll("[data-open]").forEach(b=>b.addEventListener("click",()=>{
    const item=list.find(x=>String(x.id)===b.dataset.open);if(!item)return;
    currentAnalysis=item.analysis;renderAnalysis(currentAnalysis);$("briefEditor").value=item.brief;switchTab("new");$("results").classList.remove("hidden");window.scrollTo({top:0,behavior:"smooth"});
  }));
  root.querySelectorAll("[data-delete]").forEach(b=>b.addEventListener("click",()=>{
    const updated=readSaved().filter(x=>String(x.id)!==b.dataset.delete);localStorage.setItem(savedKey(),JSON.stringify(updated));updateSavedCount();renderSaved();toast("Saved brief deleted.");
  }));
}
document.querySelectorAll(".side-link").forEach(b=>b.addEventListener("click",()=>switchTab(b.dataset.tab)));

try{
  const session=JSON.parse(sessionStorage.getItem("briefready_demo_session")||"null");
  if(session){currentUser=session;updateSavedCount();}
}catch{}
// ========================================
// Optional AI Assistant
// ========================================

let assistantHistory = [];
let pendingAssistantSuggestion = null;

function addAssistantMessage(message, sender = "bot") {
  const box = $("assistantMessages");
  const div = document.createElement("div");

  div.className = "assistant-message " +
    (sender === "user" ? "assistant-user" : "assistant-bot");

  div.textContent = message;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function showAssistantSuggestion(suggestion) {
  pendingAssistantSuggestion = suggestion;

  const box = $("assistantMessages");
  const card = document.createElement("div");
  card.className = "assistant-suggestion";

  const heading = document.createElement("strong");
  heading.textContent =
    "Suggested change: " + suggestion.target_section;

  const reason = document.createElement("p");
  reason.textContent = suggestion.rationale || "Proposed improvement.";

  const content = document.createElement("div");
  content.className = "assistant-suggestion-content";

  content.textContent =
    typeof suggestion.proposed_content === "string"
      ? suggestion.proposed_content
      : JSON.stringify(suggestion.proposed_content, null, 2);

  const actions = document.createElement("div");
  actions.className = "assistant-suggestion-actions";

  const apply = document.createElement("button");
  apply.type = "button";
  apply.className = "assistant-action";
  apply.textContent = "Apply suggestion";

  const reject = document.createElement("button");
  reject.type = "button";
  reject.className = "assistant-action assistant-reject";
  reject.textContent = "Reject";

  apply.addEventListener("click", () => {
    applyAssistantSuggestion();
    card.remove();
  });

  reject.addEventListener("click", () => {
    pendingAssistantSuggestion = null;
    card.remove();
    addAssistantMessage("Suggestion rejected. Your current content was not changed.");
  });

  actions.append(apply, reject);
  card.append(heading, reason, content, actions);
  box.appendChild(card);
  box.scrollTop = box.scrollHeight;
}

function renderAssistantChecklist(items) {
  const checklist = $("checklistList");
  checklist.innerHTML = "";

  items.forEach(item => {
    const label = document.createElement("label");
    label.className = "check-row";

    const input = document.createElement("input");
    input.type = "checkbox";
    input.checked = false;

    const text = document.createElement("span");
    text.textContent = item.task || "Review item";

    const status = document.createElement("span");
    status.className = "status-tag " +
      (item.status === "confirmed" ? "tag-confirmed" : "tag-pending");
    status.textContent =
      item.status === "confirmed" ? "Confirmed" : "Pending";

    label.append(input, text, status);
    checklist.appendChild(label);
  });
}

function renderAssistantQuestions(items) {
  const questions = $("questionsList");
  questions.innerHTML = "";

  items.forEach(item => {
    const row = document.createElement("div");
    row.className = "question-row";

    const priority = document.createElement("span");
    const level = (item.priority || "Medium").toLowerCase();

    priority.className = "priority priority-" +
      (["high", "medium", "low"].includes(level) ? level : "medium");

    priority.textContent = item.priority || "Medium";

    const question = document.createElement("p");
    question.textContent = item.question || "";

    row.append(priority, question);
    questions.appendChild(row);
  });
}

function applyAssistantSuggestion() {
  const suggestion = pendingAssistantSuggestion;
  if (!suggestion || !currentAnalysis) return;

  const target = suggestion.target_section;
  const content = suggestion.proposed_content;

  if (target === "brief" && typeof content === "string") {
    $("briefEditor").value = content;
    currentAnalysis.brief = content;
  } else if (target === "checklist" && Array.isArray(content)) {
    currentAnalysis.checklist = content;
    renderAssistantChecklist(content);
  } else if (target === "questions" && Array.isArray(content)) {
    currentAnalysis.questions = content;
    renderAssistantQuestions(content);
  } else {
    toast("This suggestion has an unsupported format.");
    return;
  }

  pendingAssistantSuggestion = null;
  toast("Suggestion applied.");
  addAssistantMessage("The approved suggestion has been applied.");
}

$("assistantToggle").addEventListener("click", () => {
  $("assistantPanel").classList.toggle("hidden");
});

$("assistantClose").addEventListener("click", () => {
  $("assistantPanel").classList.add("hidden");
});

$("assistantForm").addEventListener("submit", async event => {
  event.preventDefault();

  const message = $("assistantInput").value.trim();

  if (!message) return;

  if (!currentAnalysis) {
    addAssistantMessage("Please analyze a project request first. Then I can help review its results.");
    $("assistantInput").value = "";
    return;
  }

  const sendButton = $("assistantSend");
  sendButton.disabled = true;
  sendButton.textContent = "Sending...";

  addAssistantMessage(message, "user");
  assistantHistory.push({ role: "user", content: message });

  $("assistantInput").value = "";

  try {
    const response = await fetch("/api/assistant/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: message,
        request_text: currentAnalysis.original_request || "",
        analysis: currentAnalysis,
        current_brief: $("briefEditor").value,
        history: assistantHistory.slice(-10)
      })
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.detail || "Assistant request failed.");
    }

    const data = await response.json();

    addAssistantMessage(data.reply || "I couldn't generate a response.");
    assistantHistory.push({
      role: "assistant",
      content: data.reply || ""
    });

    if (data.suggestion) {
      showAssistantSuggestion(data.suggestion);
    }

  } catch (error) {
    addAssistantMessage(
      error.message || "Could not contact the assistant. Please try again."
    );
  } finally {
    sendButton.disabled = false;
    sendButton.textContent = "Send";
  }
});