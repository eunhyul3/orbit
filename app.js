import { SUPABASE_URL, SUPABASE_ANON_KEY } from "./config.js";

let supabase = null;
if (SUPABASE_URL && SUPABASE_ANON_KEY) {
  const { createClient } = await import("https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2/+esm");
  supabase = createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
}

const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const state = { articles: [], route: "home", country: "all", category: "all", archive: "all", archiveCountry: "all", user: null, authMode: "login", lastRoute: "home", page: 1, pageSize: 20, selectedDate: null, knownArticleIds: new Set(), calendarMonth: new Date().getFullYear()+"-"+String(new Date().getMonth()+1).padStart(2,"0") };
const local = {
  get(key, fallback) { try { return JSON.parse(localStorage.getItem("orbit:"+key)) ?? fallback; } catch { return fallback; } },
  set(key, value) { localStorage.setItem("orbit:"+key, JSON.stringify(value)); }
};
const escapeHTML = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const dateLabel = value => { const d = new Date(value); return Number.isNaN(+d) ? "최근 업데이트" : new Intl.DateTimeFormat("ko-KR",{year:"numeric",month:"2-digit",day:"2-digit"}).format(d); };
let toastTimer=null;
function toast(message){const el=$("#toast");el.textContent=message;el.classList.add("show");if(toastTimer)clearTimeout(toastTimer);toastTimer=setTimeout(()=>{el.classList.remove("show");toastTimer=null;},5000);}
function favorites(){return local.get("favorites",[]);}
function isSaved(id){return favorites().includes(id);}
function categoryOf(a){return a.category || "과학";}
function filteredArticles(){
  return state.articles.filter(a => (state.country==="all" || a.country===state.country) && (state.category==="all" || categoryOf(a)===state.category) && (!state.selectedDate || String(a.published_at||"").slice(0,10)===state.selectedDate)).sort((a,b)=>new Date(b.published_at)-new Date(a.published_at));
}
function renderCalendar(){
  const [year,month]=state.calendarMonth.split("-").map(Number);
  const first=new Date(year,month-1,1), offset=first.getDay(), days=new Date(year,month,0).getDate();
  const counts={};
  state.articles.forEach(a=>{const key=String(a.published_at||"").slice(0,10);if(key)counts[key]=(counts[key]||0)+1;});
  $("#calendar-month").textContent=new Intl.DateTimeFormat("ko-KR",{year:"numeric",month:"long"}).format(first);
  const cells=[];
  ["일","월","화","수","목","금","토"].forEach(d=>cells.push('<span class="calendar-weekday">'+d+'</span>'));
  for(let i=0;i<offset;i++)cells.push('<span class="calendar-empty"></span>');
  for(let day=1;day<=days;day++){
    const key=year+"-"+String(month).padStart(2,"0")+"-"+String(day).padStart(2,"0"), count=counts[key]||0;
    cells.push('<button class="calendar-day '+(state.selectedDate===key?"selected ":"")+(count?"has-articles":"")+'" data-date="'+key+'" '+(count?"":"disabled")+'><span>'+day+'</span>'+(count?'<i>'+count+'</i>':'')+'</button>');
  }
  $("#calendar-grid").innerHTML=cells.join("");
}
function articleRow(a){
  return `<article class="article-row" data-open="${escapeHTML(a.id)}">
    <div class="article-date">${escapeHTML(dateLabel(a.published_at))}</div>
    <div class="article-content"><h3>${escapeHTML(a.title)}</h3><p>${escapeHTML(a.summary || a.description || "원문 링크에서 자세한 내용을 확인할 수 있습니다.")}</p><div class="article-meta"><span class="tag">${escapeHTML(categoryOf(a))}</span><span>${escapeHTML(a.country_name || a.country || "GLOBAL")}</span><span>${escapeHTML(a.publisher ? a.source+" · "+a.publisher : a.source || "ORBIT SIGNAL")}</span></div></div>
    <div class="article-side"><button class="save-btn ${isSaved(a.id)?"saved":""}" data-save="${escapeHTML(a.id)}" aria-label="즐겨찾기">${isSaved(a.id)?"★":"☆"}</button><span>READ SIGNAL ↗</span></div>
  </article>`;
}
function featureCard(a, i){
  return `<article class="feature-card" data-open="${escapeHTML(a.id)}"><span class="card-kicker">SIGNAL 0${i+1} / ${escapeHTML((a.country||"GLOBAL").toUpperCase())}</span><h3>${escapeHTML(a.title)}</h3><p>${escapeHTML(a.summary || a.description || "새롭게 도착한 과학 뉴스입니다. 원문에서 더 자세한 내용을 확인하세요.")}</p><div class="card-foot"><span>${escapeHTML(categoryOf(a))} · ${escapeHTML(a.publisher ? a.source+" · "+a.publisher : a.source||"ORBIT")}</span><span>EXPLORE ↗</span></div></article>`;
}
function renderHome(){
  const mainArticles=state.articles.filter(a=>["KR","US"].includes(a.country));
  const ranked=[...mainArticles].sort((a,b)=>(b.score||0)-(a.score||0));
  $("#featured-grid").innerHTML=ranked.length?ranked.slice(0,3).map(featureCard).join(""):`<div class="empty-state">한국·미국 과학 기사를 수집하고 있습니다.</div>`;
  $("#latest-list").innerHTML=mainArticles.slice(0,8).map(articleRow).join("") || `<div class="empty-state">한국·미국 기사를 수신 중입니다.</div>`;
  const prefs=local.get("interests",[]);
  $$("#home-interest-options input").forEach(x=>x.checked=prefs.includes(x.value));
  const selected=prefs.length?mainArticles.filter(a=>prefs.includes(categoryOf(a))).slice(0,5):[];
  $("#interest-feed").innerHTML=selected.map(articleRow).join("") || `<div class="empty-state">관심 분야를 선택하고 저장하면 관련 기사가 여기에 모입니다.</div>`;
}
function renderToday(){
  const items=filteredArticles(), pages=Math.max(1,Math.ceil(items.length/state.pageSize));
  state.page=Math.min(state.page,pages);
  const start=(state.page-1)*state.pageSize, visible=items.slice(start,start+state.pageSize);
  $("#today-list").innerHTML=visible.map(articleRow).join("") || '<div class="empty-state">조건에 맞는 기사가 없습니다. 다른 분야나 국가를 선택해 보세요.</div>';
  $("#article-count").textContent=items.length+" ARTICLES · 4-MONTH ARCHIVE / MAX 300";
  $("#list-range").textContent=items.length?String(start+1).padStart(2,"0")+" — "+String(Math.min(start+state.pageSize,items.length)).padStart(2,"0")+" / "+items.length:"NO SIGNALS";
  $("#pagination").innerHTML=pages>1?Array.from({length:pages},(_,i)=>'<button class="page-number '+(state.page===i+1?"active":"")+'" data-pg="'+(i+1)+'">'+(i+1)+'</button>').join(""):"";
  renderCalendar();
}
function renderArchive(){
  const items=state.articles.filter(a=>(state.archive==="all" || categoryOf(a)===state.archive) && (state.archiveCountry==="all" || a.country===state.archiveCountry)).sort((a,b)=>new Date(b.published_at)-new Date(a.published_at));
  $("#archive-title").textContent=(state.archive==="all"?"전체 탐사 기록":`${state.archive} 탐사 기록`)+" · "+items.length+"건";
  $("#archive-country-filters").querySelectorAll("[data-archive-country]").forEach(x=>x.classList.toggle("active",x.dataset.archiveCountry===state.archiveCountry));
  $("#archive-list").innerHTML=items.map(articleRow).join("") || `<div class="empty-state">선택한 국가·분야의 기사가 아직 없습니다. 다른 국가를 선택하거나 다음 자동 수집을 기다려 주세요.</div>`;
}
function renderFavorites(){
  const ids=favorites(); const items=state.articles.filter(a=>ids.includes(a.id));
  $("#favorites-list").innerHTML=items.map(articleRow).join("") || `<div class="empty-state">아직 즐겨찾기한 기사가 없습니다.<br><br>기사 옆 ☆ 버튼을 눌러 나만의 탐사 목록을 만들어 보세요.</div>`;
}
function renderProfile(){
  $("#profile-name").textContent=local.get("nickname",state.user?.user_metadata?.display_name || state.user?.email?.split("@")[0] || "방문자");
  $("#nickname-input").value=local.get("nickname",state.user?.user_metadata?.display_name || "");
  $("#profile-email").textContent=state.user?.email || "로그인이 필요합니다.";
  $("#profile-avatar").textContent=(state.user?.email?.[0]||"O").toUpperCase();
  $("#header-user").textContent=state.user?.email?.split("@")[0] || "내 정보";
  $("#logout-button").classList.toggle("hidden",!state.user);
  $("#donation-number").textContent="735702-01-563277";
  $("#notification-toggle").classList.toggle("on",local.get("notifications",false));
  $("#notification-toggle").setAttribute("aria-pressed",String(local.get("notifications",false)));
  $("#digest-toggle").classList.toggle("on",local.get("digest",true));
  $("#digest-toggle").setAttribute("aria-pressed",String(local.get("digest",true)));
}
function route(name, options={}){
  if(name!=="article") state.lastRoute=name;
  state.route=name;
  $$(".page").forEach(p=>p.classList.toggle("active",p.dataset.page===name));
  $$("[data-route]").forEach(a=>a.classList.toggle("active",a.dataset.route===name));
  if(name==="home")renderHome(); if(name==="today"){state.page=1;renderToday();} if(name==="archive")renderArchive(); if(name==="favorites")renderFavorites(); if(name==="profile")renderProfile();
  if(options.scroll!==false) window.scrollTo({top:0,behavior:"smooth"});
}
function openArticle(id){
  const a=state.articles.find(x=>x.id===id); if(!a)return;
  $("#article-detail").innerHTML=`<div class="article-detail"><div class="detail-kicker">${escapeHTML(categoryOf(a).toUpperCase())} / ${escapeHTML(a.country_name||a.country||"GLOBAL")} / ${escapeHTML(a.source||"ORBIT")}</div><h1 class="detail-title">${escapeHTML(a.title)}</h1><div class="article-meta"><span>${escapeHTML(dateLabel(a.published_at))}</span><span>·</span><span>${escapeHTML(a.publisher ? a.source+" · "+a.publisher : a.source||"ORBIT SIGNAL")}</span></div><p class="detail-summary">${escapeHTML(a.summary||a.description||"기사 요약이 아직 준비되지 않았습니다. 원문을 확인해 주세요.")}</p><div class="detail-body">${escapeHTML(a.analysis||"ORBIT는 기사 제목과 공개된 설명을 바탕으로 핵심 내용을 정리합니다. 더 자세한 내용과 정확한 맥락은 원문을 통해 확인할 수 있습니다.")}</div><div class="detail-actions"><button class="button button-outline" data-save="${escapeHTML(a.id)}">${isSaved(a.id)?"★ 즐겨찾기 해제":"☆ 즐겨찾기 추가"}</button><a class="button button-primary" href="${escapeHTML(a.url||"#")}" target="_blank" rel="noopener noreferrer">원문 기사 보기 ↗</a></div><p class="form-message">이 페이지는 기사 요약과 분석을 제공하며, 보도 내용의 전문은 원문 발행처에서 확인할 수 있습니다.</p></div>`;
  route("article");
  trackView(a.id);
}
async function trackView(id){
  if(!supabase)return;
  try{await supabase.from("article_views").insert({article_id:id});}catch(e){console.warn("view tracking:",e.message);}
}
function toggleFavorite(id){
  let ids=favorites();
  if(ids.includes(id))ids=ids.filter(x=>x!==id);else ids=[...ids,id];
  local.set("favorites",ids);
  if(supabase && state.user){
    const op=ids.includes(id)?supabase.from("bookmarks").upsert({user_id:state.user.id,article_id:id}):supabase.from("bookmarks").delete().eq("user_id",state.user.id).eq("article_id",id);
    op.then(({error})=>{if(error)console.warn(error.message);});
  }
  renderHome();renderToday();renderArchive();renderFavorites();
  const current=state.articles.find(a=>a.id===id);
  if(state.route==="article" && current)openArticle(id);
  toast(ids.includes(id)?"즐겨찾기에 저장했습니다.":"즐겨찾기에서 삭제했습니다.");
}
async function loadUser(){
  if(!supabase)return;
  const {data}=await supabase.auth.getSession();state.user=data.session?.user||null;
  if(state.user){
    const {data:rows}=await supabase.from("bookmarks").select("article_id").eq("user_id",state.user.id);
    if(rows?.length){local.set("favorites",[...new Set([...favorites(),...rows.map(r=>r.article_id)])]);}
    const {data:p}=await supabase.from("profiles").select("interests").eq("id",state.user.id).maybeSingle();
    if(p?.interests)local.set("interests",p.interests);
  }
  renderProfile();renderHome();
  supabase.auth.onAuthStateChange((_event,session)=>{state.user=session?.user||null;renderProfile();});
}
async function authSubmit(e){
  e.preventDefault();const email=$("#auth-email").value.trim(),password=$("#auth-password").value;
  const msg=$("#auth-message"),btn=$("#auth-submit");btn.disabled=true;btn.textContent="처리 중…";
  if(!supabase){msg.textContent="실제 회원가입을 사용하려면 config.js에 Supabase URL과 anon key를 먼저 설정해야 합니다. 현재 즐겨찾기와 설정은 이 기기에 저장됩니다.";btn.disabled=false;btn.innerHTML=state.authMode==="login"?"로그인하기 →":"가입하기 →";return;}
  let result=state.authMode==="signup"?await supabase.auth.signUp({email,password,options:{data:{display_name:email.split("@")[0]}}}):await supabase.auth.signInWithPassword({email,password});
  btn.disabled=false;btn.innerHTML=state.authMode==="login"?"로그인하기 →":"가입하기 →";
  if(result.error){msg.textContent=result.error.message;return;}
  state.user=result.data.user;renderProfile();msg.textContent=state.authMode==="signup"?"가입 요청이 완료되었습니다. 이메일 인증이 필요할 수 있습니다.":"로그인되었습니다.";toast(msg.textContent);
}
async function saveInterests(){
  const values=$$("#home-interest-options input:checked").map(x=>x.value);local.set("interests",values);
  renderHome();
  if(supabase&&state.user){const {error}=await supabase.from("profiles").upsert({id:state.user.id,interests:values});if(error)toast("저장 실패: "+error.message);else toast("관심 분야를 계정에 저장했습니다.");}
  else toast("관심 분야를 이 기기에 저장했습니다.");
}
async function toggleNotifications(){
  const enabled=!local.get("notifications",false);
  if(enabled && !("Notification" in window)){toast("이 브라우저는 알림을 지원하지 않습니다.");return;}
  if(enabled && Notification.permission!=="granted"){const permission=await Notification.requestPermission();if(permission!=="granted"){toast("브라우저 알림 권한이 허용되지 않았습니다.");return;}}
  local.set("notifications",enabled);renderProfile();
  if(enabled){state.knownArticleIds=new Set(state.articles.map(a=>a.id));toast("이 페이지가 열려 있는 동안 새 기사를 확인합니다.");}
  else toast("브라우저 알림을 껐습니다.");
}
function search(q){
  const results=state.articles.filter(a=>(a.title+" "+(a.summary||"")+" "+categoryOf(a)+" "+(a.source||"")).toLowerCase().includes(q.toLowerCase())).slice(0,8);
  $("#search-results").innerHTML=results.map(a=>`<div class="search-result" data-open="${escapeHTML(a.id)}"><b>${escapeHTML(a.title)}</b><small>${escapeHTML(categoryOf(a))} · ${escapeHTML(a.source||"ORBIT")}</small></div>`).join("")||`<div class="empty-state">검색 결과가 없습니다.</div>`;
}
async function loadArticles(){
  try{const res=await fetch("./news.json?ts="+Date.now());if(!res.ok)throw new Error("news.json을 읽을 수 없습니다.");const data=await res.json();state.articles=Array.isArray(data)?data:[];}
  catch(e){console.error(e);state.articles=[];}
  state.knownArticleIds=new Set(state.articles.map(a=>a.id));
  $("#today-date").textContent=new Intl.DateTimeFormat("ko-KR",{dateStyle:"full"}).format(new Date());
  renderHome();renderToday();renderArchive();renderFavorites();
  startNotificationPolling();
}

async function pollForNewArticles(){
  if(!local.get("notifications",false) || !("Notification" in window) || Notification.permission!=="granted")return;
  try{
    const res=await fetch("./news.json?ts="+Date.now(),{cache:"no-store"});
    if(!res.ok)return;
    const data=await res.json();if(!Array.isArray(data))return;
    const fresh=data.filter(a=>a.id&&!state.knownArticleIds.has(a.id));
    state.knownArticleIds=new Set(data.map(a=>a.id));
    if(fresh.length){
      state.articles=data;
      renderHome();renderToday();renderArchive();renderFavorites();
      const majorOnly=local.get("digest",true);
      fresh.filter(a=>!majorOnly||(Number(a.score)||0)>=2).slice(0,3).forEach(a=>{
        const n=new Notification("ORBIT · "+a.title,{body:(a.summary||a.description||"새 과학 기사가 도착했습니다.").slice(0,120),tag:"orbit-"+a.id});
        n.onclick=()=>{window.focus();openArticle(a.id);n.close();};
      });
    }
  }catch(e){console.warn("notification polling:",e);}
}
function startNotificationPolling(){
  if(window.orbitNotificationTimer)clearInterval(window.orbitNotificationTimer);
  window.orbitNotificationTimer=setInterval(pollForNewArticles,5*60*1000);
}
document.addEventListener("click",e=>{
  const routeLink=e.target.closest("[data-route]");if(routeLink){e.preventDefault();location.hash=routeLink.dataset.route;route(routeLink.dataset.route);return;}
  const info=e.target.closest("[data-info]");if(info){e.preventDefault();const messages={notice:"ORBIT 공지사항: 현재 등록된 새 공지가 없습니다.",guide:"앱 사용법: 오늘의 뉴스에서 국가·분야를 고르고, 달력 날짜를 누르면 해당 날짜의 기사를 볼 수 있습니다. 별표를 누르면 즐겨찾기에 저장됩니다.",terms:"이용 안내: ORBIT는 공개된 기사 제목·요약과 원문 링크를 제공합니다. 기사 저작권은 각 발행처에 있습니다.",contact:"문의 기능은 운영자 연락처 설정 후 사용할 수 있습니다."};toast(messages[info.dataset.info]||"안내 정보를 준비 중입니다.");return;}
  const save=e.target.closest("[data-save]");if(save){e.stopPropagation();toggleFavorite(save.dataset.save);return;}
  const open=e.target.closest("[data-open]");if(open){openArticle(open.dataset.open);return;}
  const archive=e.target.closest("[data-archive]");if(archive){state.archive=archive.dataset.archive;renderArchive();return;}
  const archiveCountry=e.target.closest("[data-archive-country]");if(archiveCountry){state.archiveCountry=archiveCountry.dataset.archiveCountry;renderArchive();return;}
  const japan=e.target.closest("[data-japan-open]");if(japan){e.preventDefault();state.country="JP";state.category="all";state.selectedDate=null;route("today");$$("[data-country]").forEach(x=>x.classList.toggle("active",x.dataset.country==="JP"));renderToday();return;}
  const page=e.target.closest("[data-pg]");if(page){state.page=Number(page.dataset.pg);renderToday();return;}
  const day=e.target.closest("[data-date]");if(day){state.selectedDate=state.selectedDate===day.dataset.date?null:day.dataset.date;state.page=1;renderToday();return;}
  const country=e.target.closest("[data-country]");if(country){state.country=country.dataset.country;state.page=1;$$("[data-country]").forEach(x=>x.classList.toggle("active",x===country));renderToday();return;}
  const category=e.target.closest("[data-category]");if(category){state.category=category.dataset.category;state.page=1;$$("[data-category]").forEach(x=>x.classList.toggle("active",x===category));renderToday();return;}
});
$("#auth-form").addEventListener("submit",authSubmit);
$$("[data-auth]").forEach(b=>b.addEventListener("click",()=>{state.authMode=b.dataset.auth;$$("[data-auth]").forEach(x=>x.classList.toggle("active",x===b));$("#auth-submit").textContent=state.authMode==="login"?"로그인하기 →":"가입하기 →";$("#auth-password").autocomplete=state.authMode==="login"?"current-password":"new-password";}));
$("#save-interests").addEventListener("click",saveInterests);
$("#save-nickname").addEventListener("click",()=>{const name=$("#nickname-input").value.trim();if(!name){toast("닉네임을 입력해 주세요.");return;}local.set("nickname",name);renderProfile();toast("닉네임을 저장했습니다.");});
$("#calendar-prev").addEventListener("click",()=>{const d=new Date(state.calendarMonth+"-01T00:00:00");d.setMonth(d.getMonth()-1);state.calendarMonth=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0");renderCalendar();});
$("#calendar-next").addEventListener("click",()=>{const d=new Date(state.calendarMonth+"-01T00:00:00");d.setMonth(d.getMonth()+1);state.calendarMonth=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0");renderCalendar();});
$("#calendar-reset").addEventListener("click",()=>{state.selectedDate=null;state.page=1;renderToday();});
$("#check-update").addEventListener("click",()=>{$("#update-message").textContent="현재 사이트 버전: ORBIT 1.1 · 최신 배포 여부는 GitHub 저장소에서 확인할 수 있습니다.";toast("버전 정보를 확인했습니다.");});
$("#notification-toggle").addEventListener("click",toggleNotifications);
$("#digest-toggle").addEventListener("click",()=>{local.set("digest",!local.get("digest",true));renderProfile();toast(local.get("digest",true)?"주요 이슈 알림만 받습니다.":"새 기사 알림을 모두 받습니다.");});
$("#logout-button").addEventListener("click",async()=>{if(supabase)await supabase.auth.signOut();state.user=null;renderProfile();toast("로그아웃했습니다.");});
$("#copy-donation").addEventListener("click",async()=>{try{await navigator.clipboard.writeText("735702-01-563277");toast("후원 계좌번호를 복사했습니다.");}catch{toast("계좌번호: 735702-01-563277");}});
$("#profile-open").addEventListener("click",()=>{location.hash="profile";route("profile");});
$("#search-open").addEventListener("click",()=>{$("#search-overlay").classList.remove("hidden");$("#search-input").focus();});
$("#search-close").addEventListener("click",()=>$("#search-overlay").classList.add("hidden"));
$("#search-input").addEventListener("input",e=>search(e.target.value));
$("#article-back").addEventListener("click",()=>route(state.lastRoute||"today"));
$("#menu-toggle").addEventListener("click",()=>{location.hash="today";route("today");});
window.addEventListener("hashchange",()=>{const name=location.hash.replace("#","")||"home";if(["home","today","archive","favorites","profile"].includes(name))route(name);});
$("#year").textContent=new Date().getFullYear();
await loadArticles();await loadUser();
const initial=location.hash.replace("#","");if(["home","today","archive","favorites","profile"].includes(initial))route(initial);else route("home");
