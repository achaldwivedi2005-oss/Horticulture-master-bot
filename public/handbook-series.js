/* Handbook of Horticulture 23-set Test Series UI + strict bulk importer. */
(function () {
  "use strict";
  const EXPECTED = [
    { group: "Basic Horticulture", category: "General Horticulture", count: 6 },
    { group: "Pomology", category: "Fruit Science", count: 9 },
    { group: "Olericulture", category: "Vegetable Science", count: 8 }
  ];
  const FAMILY_COUNTS = {statement_combination:30,case_based:9,integrated_analysis:9,assertion_reason:5,matching:3,sequence:1,direct:3};
  const BRAND = "HANDBOOK OF HORTICULTURE";
  const BADGE_CSS = `
    .hm-book-ribbon{position:relative;isolation:isolate;overflow:hidden;display:inline-flex;align-items:center;gap:10px;padding:4px 2px;border-radius:8px;color:#e8cc86;font-size:11px;letter-spacing:.11em;font-weight:950;border:0;background:transparent;box-shadow:none;text-shadow:0 0 5px #c79f5155;animation:none}.hm-book-ribbon:before{content:"";display:inline-block;position:relative;z-index:1;width:38px;height:46px;flex:0 0 38px;background:url("data:image/webp;base64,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") center/contain no-repeat;filter:drop-shadow(0 0 3px #d2ad6255);animation:hmEmblemPulse 4.8s ease-in-out infinite}.hm-book-ribbon:after{content:"";position:absolute;z-index:2;inset:0;transform:translateX(-120%);background:linear-gradient(105deg,transparent 38%,#fff2c477 49%,transparent 60%);animation:hmBookSweep 4.6s ease-in-out infinite;pointer-events:none}@keyframes hmBookSweep{0%,68%,100%{opacity:0;transform:translateX(-120%)}75%{opacity:.55}94%{opacity:0;transform:translateX(120%)}}@keyframes hmEmblemPulse{0%,68%,100%{filter:drop-shadow(0 0 2px #cba65b66)}82%{filter:drop-shadow(0 0 6px #e6c77a)}}
    
    .hm-series-head{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin:12px 0}
    .hm-tier-free{color:#b7f7cc;border:1px solid #63cc89;background:#12351f}
    .hm-tier-prime{color:#ffe49b;border:1px solid #d4aa49;background:#3a2c0d}
    .hm-import-meter{height:8px;background:#ffffff18;border-radius:30px;overflow:hidden;margin:10px 0}
    .hm-import-meter>i{display:block;height:100%;width:0;background:linear-gradient(90deg,#72c991,#f3d16f);transition:width .2s}
    .hm-series-card{border-color:#9f7a304d}
  `;
  if (!document.getElementById("hmHandbookStyles")) { const st=document.createElement("style");st.id="hmHandbookStyles";st.textContent=BADGE_CSS;document.head.appendChild(st); }
  const safe=(v)=>typeof esc==="function"?esc(String(v??"")):String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const groupOf=(s)=>String(s.series_group||s.subject||s.group||"").toLowerCase();
  function groupFor(s){const n=groupOf(s);if(n.includes("pomo")||n.includes("fruit"))return"Pomology";if(n.includes("oleri")||n.includes("vegetable"))return"Olericulture";if(n.includes("basic")||n.includes("general"))return"Basic Horticulture";return"";}
  function categoryFor(g){return g==="Pomology"?"Fruit Science":g==="Olericulture"?"Vegetable Science":"General Horticulture";}
  function setNo(s){return Number(s.set_number||s.set||0);}
  function difficultyFor(g,n){if(g==="Pomology"||g==="Olericulture")return["","Hard","Harder","Very Hard","Very Hard+","Advanced JRF","Advanced JRF+","SRF Level","Expert SRF"][n]||"Expert SRF";return["","Hard","Hard","Very Hard","Very Hard","Advanced JRF","Advanced SRF"][n]||"Advanced JRF";}
  function validateSeries(root){
    const sets=Array.isArray(root)?root:root.sets,errors=[];
    if(!Array.isArray(sets)||sets.length!==23)return{errors:["JSON must contain exactly 23 sets (6 Basic Horticulture, 9 Pomology, 8 Olericulture)."],sets:[]};
    const seen=new Set(),ids=new Set(),counts={"Basic Horticulture":0,"Pomology":0,"Olericulture":0};let total=0,freeCount=0;
    for(let i=0;i<sets.length;i++){
      const s=sets[i]||{},g=groupFor(s),n=setNo(s),key=g+"#"+n;
      if(!g){errors.push("Set "+(i+1)+": subject must be Basic Horticulture, Pomology or Olericulture.");continue;}
      counts[g]++;if(n<1||n>(g==="Basic Horticulture"?6:(g==="Pomology"?9:8)))errors.push(g+" set "+n+": invalid set number.");
      if(seen.has(key))errors.push(g+" set "+n+": duplicate set number.");seen.add(key);
      const qs=s.questions;if(!Array.isArray(qs)||qs.length!==60){errors.push(g+" set "+n+": expected 60 questions; found "+(Array.isArray(qs)?qs.length:0)+".");continue;}
      const fam={};
      for(let j=0;j<qs.length;j++){
        const q=qs[j]||{},label=g+" Set "+n+" Q"+(j+1);
        if(!String(q.question||q.text||"").trim())errors.push(label+": question text is missing.");
        if(!Array.isArray(q.options)||q.options.length!==4)errors.push(label+": exactly four options are required.");
        if(!Number.isInteger(q.correct)||q.correct<0||q.correct>3)errors.push(label+": correct must be option index 0–3.");
        if(!String(q.explanation||"").trim())errors.push(label+": detailed explanation is required.");
        const f=String(q.format_family||"");fam[f]=(fam[f]||0)+1;
        if(q.question_id){if(ids.has(q.question_id))errors.push(label+": duplicate question_id "+q.question_id);ids.add(q.question_id);}
        const stat=q.source_type==="official_statistics"||q.source_mode==="official_statistics";
        if(g!=="Basic Horticulture"||!stat){
          if(!String(q.book_reference||q.book_tag||"").trim())errors.push(label+": Handbook book_reference is required.");
          if(!String(q.page_reference||"").trim()&&!(Array.isArray(q.reference_pages)&&q.reference_pages.length))errors.push(label+": printed page reference is required.");
        }else if(!String(q.source_reference||q.source_url||"").trim()||!String(q.source_date||"").trim()){
          errors.push(label+": official-statistics questions need source_reference/source_url and source_date.");
        }
      }
      for(const [f,nq] of Object.entries(FAMILY_COUNTS))if((fam[f]||0)!==nq)errors.push(g+" set "+n+": "+f+" should have "+nq+" questions, found "+(fam[f]||0)+".");
      if(Object.keys(fam).some(f=>!(f in FAMILY_COUNTS)))errors.push(g+" set "+n+": unsupported format_family found.");
      const shouldFree=(g==="Basic Horticulture"&&n===1)||(g==="Pomology"&&n===1),declared=s.access_tier||s.tier||(s.is_free?"public":"premium");
      if(shouldFree&&declared!=="public"&&declared!=="free")errors.push(g+" Set "+n+" must be Public/Free.");
      if(!shouldFree&&declared!=="premium"&&declared!=="prime")errors.push(g+" Set "+n+" must be Premium/Prime.");
      if(shouldFree)freeCount++;total+=60;
    }
    for(const x of EXPECTED)if(counts[x.group]!==x.count)errors.push(x.group+": expected "+x.count+" sets, found "+counts[x.group]+".");
    if(total!==1380)errors.push("Total must be 1,380 questions; current total is "+total+".");
    if(freeCount!==2)errors.push("Exactly two Free sets are required: General Horticulture Set 1 and Pomology Set 1.");
    return{errors,sets,stats:{sets:sets.length,questions:total,free:freeCount}};
  }
  function addAdminImportPanel(){
    if(!isAdmin||document.getElementById("hmHandbookImport"))return;
    const anchor=document.getElementById("testadminlist");if(!anchor)return;
    anchor.insertAdjacentHTML("beforebegin",`
      <div class="panel" id="hmHandbookImport" style="border:1px solid #c49b43">
        <div class="hm-series-head"><span class="hm-book-ribbon">✦ ${BRAND} ✦</span><span class="pill">23 SETS · 1,380 QUESTIONS</span></div>
        <h3>Bulk import complete JRF/SRF series</h3>
        <p class="muted">Upload the final JSON. The importer checks all 23 sets, 60 questions per set, the required question-format mix, references and exactly one Free set before publishing.</p>
        <input id="hmSeriesJson" class="field" type="file" accept=".json,application/json">
        <button class="btn secondary" style="width:100%;margin-top:8px" onclick="hmValidateHandbookFile()">Validate JSON</button>
        <button class="btn" id="hmImportButton" style="width:100%;margin-top:8px" disabled onclick="hmImportHandbookSeries()">Import & publish 23 sets</button>
        <div class="hm-import-meter"><i id="hmImportProgress"></i></div>
        <div id="hmSeriesStatus" class="muted" aria-live="polite">No file selected.</div>
      </div>`);
    addMetadataButtons();
  }
  let validated=null;
  window.hmValidateHandbookFile=async function(){
    const el=document.getElementById("hmSeriesJson"),status=document.getElementById("hmSeriesStatus"),btn=document.getElementById("hmImportButton");
    validated=null;if(btn)btn.disabled=true;if(!el?.files?.[0]){status.textContent="Select the completed 23-set JSON first.";return;}
    try{const root=JSON.parse(await el.files[0].text()),r=validateSeries(root);
      if(r.errors.length){status.innerHTML="<b>Validation failed ("+r.errors.length+"):</b><br>"+r.errors.slice(0,30).map(safe).join("<br>")+(r.errors.length>30?"<br>…and "+(r.errors.length-30)+" more.":"");return;}
      validated={sets:r.sets,stats:r.stats};status.innerHTML="<b style='color:#9bea9a'>Validation passed.</b><br>23 sets · 1,380 questions · one Free set · "+safe(el.files[0].name);if(btn)btn.disabled=false;
    }catch(e){status.textContent="Could not read JSON: "+e.message;}
  };
  window.hmImportHandbookSeries=async function(){
    if(!validated){alert("Validate the JSON before importing.");return;}if(!isAdmin){alert("Admin access required.");return;}
    if(!confirm("Create/update all 23 sets and publish them? General Horticulture Set 1 and Pomology Set 1 will be Free; the other 21 sets will be Prime-only."))return;
    const btn=document.getElementById("hmImportButton"),status=document.getElementById("hmSeriesStatus"),bar=document.getElementById("hmImportProgress");
    btn.disabled=true;const all=validated.sets,created=[],failures=[];
    for(let i=0;i<all.length;i++){
      const s=all[i],g=groupFor(s),n=setNo(s),free=(g==="Basic Horticulture"&&n===1)||(g==="Pomology"&&n===1);
      const order=g==="Pomology"?n:g==="Basic Horticulture"?8+n:16+n;
      const title=BRAND+" · "+g+" · Set "+String(n).padStart(2,"0");
      status.textContent="Saving "+(i+1)+"/23: "+g+" Set "+n+"…";
      try{
        const payload={test_id:"hm_handbook_2026_"+g.toLowerCase().replace(/[^a-z]+/g,"_")+"_set_"+String(n).padStart(2,"0"),
          title,questions:s.questions,test_type:"test_series",series_category:categoryFor(g),access_tier:free?"public":"premium",
          strict_question_count:60,duration_minutes:Number(s.duration_minutes||120),marking:s.marking||{correct:4,incorrect:1},
          book_tag:s.book_title||"ICAR, Handbook of Horticulture, Volume I",book_author:s.book_author||"ICAR",
          book_edition:s.book_edition||"",chapter_tag:s.coverage||s.chapter_tag||"",source_tag:s.source_tag||"Horticulture Master · JRF/SRF",
          series_name:BRAND,series_code:"HANDBOOK_HORTICULTURE_2026",series_group:g,series_order:order,set_number:n,
          difficulty_label:s.difficulty_label||difficultyFor(g,n),series_badge:BRAND,brand_tag:BRAND,is_handbook_series:true,
          source_mode:g==="Basic Horticulture"?"Handbook + current official statistics":"Handbook of Horticulture"};
        const saved=await api("/api/admin/mock-tests",payload);if(Number(saved.questions)!==60)throw new Error("Server saved "+saved.questions+" questions; expected 60.");
        created.push(saved.test_id);if(bar)bar.style.width=((i+1)/46*100)+"%";
      }catch(e){failures.push(g+" Set "+n+": "+e.message);break;}
    }
    if(!failures.length){
      status.textContent="All 23 sets saved. Publishing…";
      for(let i=0;i<created.length;i++){
        try{await api("/api/admin/mock-tests/publish",{test_id:created[i],status:"published"});}
        catch(e){failures.push("Publish "+(i+1)+": "+e.message);}
        if(bar)bar.style.width=((23+i+1)/46*100)+"%";
      }
    }
    if(failures.length){status.innerHTML="<b style='color:#ffb6a9'>Import stopped:</b><br>"+failures.map(safe).join("<br>")+"<br>Saved sets may remain in Draft/previous status. Fix the JSON and retry.";btn.disabled=false;}
    else{status.innerHTML="<b style='color:#9bea9a'>Published successfully.</b><br>23 sets · 1,380 questions · General Horticulture Set 1 + Pomology Set 1 Free · 21 Prime sets.";alert("Handbook of Horticulture: 23-set series published.");window.showTests("test_series");}
  };
  function addMetadataButtons(){
    const root=document.getElementById("testadminlist");if(!root)return;
    const seen=new Set();
    root.querySelectorAll("button[data-test]").forEach(button=>{
      const id=button.dataset.test;if(!id||seen.has(id))return;seen.add(id);
      const row=button.closest(".testrow");if(!row||row.querySelector(".hm-metadata-button"))return;
      const b=document.createElement("button");b.className="btn secondary hm-metadata-button";b.textContent="Series metadata";
      b.dataset.test=id;b.addEventListener("click",()=>window.hmEditSeriesMetadata(id));row.appendChild(b);
    });
  }
  window.hmEditSeriesMetadata=async function(id){
    try{
      const data=await api("/api/admin/mock-tests"),t=(data.tests||[]).find(x=>x.id===id);if(!t)return;
      const group=prompt("Subject group: Basic Horticulture / Pomology / Olericulture",t.series_group||"Pomology");if(group===null)return;
      const order=prompt("Display order (number)",String(t.series_order||1));if(order===null)return;
      const n=prompt("Set number",String(t.set_number||1));if(n===null)return;
      const difficulty=prompt("Difficulty label",t.difficulty_label||"Hard");if(difficulty===null)return;
      const tier=prompt("Access tier: public or premium",t.access_tier||"premium");if(tier===null)return;
      const g=group.trim(),cat=categoryFor(g);if(!["Basic Horticulture","Pomology","Olericulture"].includes(g)||!["public","premium"].includes(tier)||!Number.isFinite(Number(order))||!Number.isFinite(Number(n))){alert("Invalid metadata values.");return;}
      await api("/api/admin/mock-tests/update",{test_id:id,title:t.title,duration_minutes:t.duration_minutes||120,test_type:"test_series",series_category:cat,access_tier:tier,marking:t.marking||{correct:4,incorrect:1},questions:t.questions||[],series_name:BRAND,series_code:"HANDBOOK_HORTICULTURE_2026",series_group:g,series_order:Number(order),set_number:Number(n),difficulty_label:difficulty,series_badge:BRAND,brand_tag:BRAND,is_handbook_series:true});
      alert("Series metadata updated.");adminPanel();
    }catch(e){alert(e.message);}
  };
  const oldAdmin=window.adminPanel;
  if(typeof oldAdmin==="function")window.adminPanel=function(){oldAdmin();setTimeout(addAdminImportPanel,0);setTimeout(addAdminImportPanel,250);setTimeout(addMetadataButtons,800);};
  const oldEditQuestion=window.editTestQuestion;
  if(typeof oldEditQuestion==="function")window.editTestQuestion=function(index){
    oldEditQuestion(index);
    const s=window.hmEditingTest,q=s?.questions?.[Number(index)];if(!q)return;
    const book=prompt("Book reference",q.book_reference||q.book_tag||"ICAR, Handbook of Horticulture, Volume I");if(book===null)return;
    const page=prompt("Printed page reference",q.page_reference||"");if(page===null)return;
    const sourceTitle=prompt("Official statistics source title (leave blank for Handbook question)",q.source_title||"");if(sourceTitle===null)return;
    const sourceDate=prompt("Official release/publication date",q.source_date||"");if(sourceDate===null)return;
    const source=prompt("Official statistics/source URL or reference",q.source_reference||"");if(source===null)return;
    q.book_reference=book;q.page_reference=page;
    if(sourceTitle)q.source_title=sourceTitle;else delete q.source_title;
    if(sourceDate)q.source_date=sourceDate;else delete q.source_date;
    if(source)q.source_reference=source;else delete q.source_reference;
    editTestQuestionsRender();
  };
  const oldCard=window.renderTestCard;
  if(typeof oldCard==="function")window.renderTestCard=function(t){
    let html=oldCard(t),book=!!t.is_handbook_series||String(t.series_badge||"").toUpperCase().includes("HANDBOOK")||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE");
    if(!book)return html;const tier=t.access_tier==="premium"?"PRIME":"FREE";
    const badge='<div class="hm-series-head"><span class="hm-book-ribbon">✦ '+BRAND+' ✦</span><span class="pill '+(tier==="FREE"?"hm-tier-free":"hm-tier-prime")+'">'+tier+'</span>'+(t.difficulty_label?'<span class="pill">'+safe(t.difficulty_label)+'</span>':"")+'</div>';
    return html.replace('<div class="testrow">',badge+'<div class="testrow">').replace('<div class="panel ','<div class="panel hm-series-card ');
  };
  const oldShowTests=window.showTests;
  window.showTests=function(kind="full_mock"){
    if(kind!=="test_series")return oldShowTests(kind);
    navActive(1);
    setPage('<button class="back" onclick="home()">← Home</button><div class="hero-actions"><button class="btn secondary" onclick="showTests(\'full_mock\')">Full Mock Tests</button><button class="btn" onclick="showTests(\'test_series\')">Test Series</button></div><div class="sectionhead"><h2>📚 Handbook of Horticulture · Test Series</h2><span class="pill">ICAR JRF / SRF</span></div><div class="hm-series-head"><span class="hm-book-ribbon">✦ '+BRAND+' ✦</span><span class="pill">23 SETS · 1,380 QUESTIONS</span></div><p class="muted">Progressive difficulty · 60 questions in every set · Explanations with printed source references.</p><div id="testlist"><div class="panel">Loading test series…</div></div>'+(isAdmin?'<div class="panel"><b>Admin controls</b><button class="btn" style="width:100%;margin-top:8px" onclick="adminPanel()">Manage and upload series</button><button class="btn secondary" style="width:100%;margin-top:8px" onclick="manageSeriesLocks()">Category access locks</button></div>':""));
    api("/api/test-series").then(d=>{
      const el=document.getElementById("testlist");if(!el)return;
      const source=d.tests||[];
      const all=source.filter(t=>t.is_handbook_series||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE"));
      const legacy=source.filter(t=>!(t.is_handbook_series||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE")));
      window.hmHandbookTests=Object.fromEntries(all.map(t=>[t.id,t]));
      const isFreeSet=t=>t.access_tier==="public"&&((t.series_group==="Basic Horticulture"&&Number(t.set_number)===1)||(t.series_group==="Pomology"&&Number(t.set_number)===1));
      const free=all.filter(isFreeSet);
      const groups=[["Basic Horticulture","General Horticulture"],["Pomology","Fruit Science"],["Olericulture","Vegetable Science"]];
      let out=free.map(renderTestCard).join("");
      for(const [name,cat] of groups){
        const rows=all.filter(t=>t.series_category===cat&&!isFreeSet(t)).sort((a,b)=>Number(a.series_order||999)-Number(b.series_order||999)||Number(a.set_number||999)-Number(b.set_number||999));
        if(rows.length)out+='<h3 class="sectionhead">'+name+'</h3>'+rows.map(renderTestCard).join("");
      }
      if(!out)out='<div class="panel"><b>No published Handbook sets yet.</b><p class="muted">The series will appear here after the admin imports the validated 23-set JSON.</p></div>';
      if(legacy.length){
        const legacyGroups=[["Fruit Science","Fruit Science"],["Vegetable Science","Vegetable Science"],["General Horticulture","General Horticulture"]];
        let legacyHtml='<h3 class="sectionhead">Other Published Test Series</h3>';
        for(const [label,cat] of legacyGroups){
          const rows=legacy.filter(t=>t.series_category===cat);
          if(rows.length)legacyHtml+='<h3>'+safe(label)+'</h3>'+rows.map(renderTestCard).join("");
        }
        const uncategorised=legacy.filter(t=>!["Fruit Science","Vegetable Science","General Horticulture"].includes(t.series_category||""));
        if(uncategorised.length)legacyHtml+='<h3>Other categories</h3>'+uncategorised.map(renderTestCard).join("");
        out+=legacyHtml;
      }
      el.innerHTML=out;
    }).catch(e=>{const el=document.getElementById("testlist");if(el)el.textContent=e.message;});
  };
  window.exportTestSet=async function(id,format){
    try{
      const d=await api("/api/admin/question-export",{test_id:id,format:format,targets:["private"]});
      alert("Sent "+d.questions+" questions as "+String(format).toUpperCase()+" to your Telegram private chat.");
    }catch(e){alert(e.message||"Could not export the question set.");}
  };
})();
/* Handbook modes and admin question additions/images/tags. */
(function(){
"use strict";
const E=function(v){return typeof esc==="function"?esc(String(v==null?"":v)):String(v==null?"":v).replace(/[&<>"']/g,function(c){return({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]);});};
const isBook=function(t){return !!(t&&(t.is_handbook_series||String(t.series_badge||"").toUpperCase().includes("HANDBOOK")||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE")));};
function hmReferenceHtml(q){
 const sourceType=String(q&& (q.source_type||q.source_mode)||"").toLowerCase();
 const official=sourceType==="official_statistics"||!!(q&&q.source_title&&q.source_date);
 if(official){
  let html='<p><b>Official source:</b> '+E(q.source_title||"Government publication")+'</p>';
  if(q.source_date)html+='<p><b>Publication date:</b> '+E(q.source_date)+'</p>';
  if(q.page_reference)html+='<p><b>Source locator:</b> '+E(q.page_reference)+'</p>';
  const url=q.source_reference||q.source_url||"";
  if(url)html+='<p><a target="_blank" rel="noopener" href="'+E(url)+'">Open official source</a></p>';
  return html;
 }
 let pages=Array.isArray(q&&q.reference_pages)?q.reference_pages.map(Number).filter(n=>Number.isInteger(n)&&n>0):[];
 if(!pages.length){
  const raw=String(q&&(q.page_reference||q.book_reference)||"");
  const found=[...raw.matchAll(/(?:printed\s*)?p{1,2}\.??\s*(\d+)/gi)].map(m=>Number(m[1])).filter(n=>Number.isInteger(n)&&n>0);
  pages=[...new Set(found)];
 }
 if(pages.length){
  const label=pages.length===1?"printed page":"printed pages";
  return '<p class="hm-reference-line"><b>Reference:</b> Handbook of Horticulture, Volume I · '+label+' '+E(pages.join(", "))+'.</p>';
 }
 const fallback=String(q&&(q.book_reference||q.page_reference||q.book_tag||q.book_title)||"").trim();
 return fallback?'<p class="hm-reference-line"><b>Reference:</b> '+E(fallback)+'</p>':'<p class="hm-reference-line"><b>Reference:</b> Printed page number not recorded.</p>';
}
const priorCard=window.renderTestCard;
if(typeof priorCard==="function")window.renderTestCard=function(t){
 let h=priorCard(t);if(!isBook(t))return h;
 window.hmHandbookTests=window.hmHandbookTests||{};window.hmHandbookTests[t.id]=t;
 // Admins may preview Prime sets without being granted Prime membership.
 if(isAdmin&&t.access_tier==="premium"&&t.status!=="upcoming"){
  const locked='<button class="btn secondary" style="width:100%;margin-top:14px" onclick="primeInterest()">⭐ Unlock with Prime</button>';
  const preview='<button class="btn" style="width:100%;margin-top:14px" onclick="configureHandbookTest(this.dataset.id)" data-id="'+E(t.id)+'">Preview as Admin →</button>';
  h=h.replace(locked,preview);
 }
 return h.replace('onclick="startTest(this.dataset.id)"','onclick="configureHandbookTest(this.dataset.id)"');
};
const priorShow=window.showTests;
if(typeof priorShow==="function")window.showTests=function(kind){
 window.hmCurrentMode=null;window.hmCurrentTestId=null;window.hmFeedbackById={};
 return priorShow(kind||"full_mock");
};
window.configureHandbookTest=function(id){
 const t=(window.hmHandbookTests||{})[id];if(!t){alert("This Handbook set is not loaded. Refresh Test Series.");return;}
 const m=t.marking||{};
 setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button>'+
 '<div class="hm-series-head"><span class="hm-book-ribbon">✦ HANDBOOK OF HORTICULTURE ✦</span><span class="pill">'+E(t.series_group)+' · SET '+E(t.set_number)+'</span></div>'+
 '<h2>'+E(t.title)+'</h2><p class="muted">Choose a mode, question count, time limit and marking scheme.</p>'+
 '<div class="panel"><h3>Test mode</h3><label class="testrow"><span><b>Exam Mode</b><small class="muted">No answers appear while attempting. The full answer key and references appear only after all selected questions are submitted.</small></span><input type="radio" name="hm_mode" value="exam" checked onchange="updateHandbookModeNote()"></label>'+
 '<label class="testrow"><span><b>Practice Mode</b><small class="muted">The correct answer, explanation and reference appear immediately after each response.</small></span><input type="radio" name="hm_mode" value="practice" onchange="updateHandbookModeNote()"></label><div id="hmModeNote" class="hm-mode-note" role="status" aria-live="polite">EXAM MODE selected — the complete answer key is revealed only after all selected questions are submitted.</div></div>'+
 '<div class="panel"><h3>Number of questions</h3><select id="hmQuestionCount" class="field"><option value="60">All 60 questions</option><option value="30">30 questions · Random selection</option></select>'+
 '<h3 style="margin-top:14px">Time limit (minutes)</h3><input id="hmDuration" class="field" type="number" min="1" max="600" value="'+Number(t.duration_minutes||120)+'">'+
 '<h3 style="margin-top:14px">Marking scheme</h3><select id="hmMarkPreset" class="field" onchange="document.getElementById(&quot;hmCustomMarks&quot;).style.display=this.value===&quot;custom&quot;?&quot;grid&quot;:&quot;none&quot;">'+
 '<option value="4,1">+4 / −1 · ICAR default</option><option value="1,0.25">+1 / −0.25</option><option value="1,0">+1 / 0</option><option value="custom">Custom marking</option></select>'+
 '<div id="hmCustomMarks" class="formgrid" style="display:none;margin-top:10px"><label>Correct answer marks<input id="hmCorrectMarks" class="field" type="number" step="0.25" value="'+Number(m.correct==null?4:m.correct)+'"></label><label>Incorrect answer penalty<input id="hmWrongMarks" class="field" type="number" step="0.25" value="'+Number(m.incorrect==null?1:m.incorrect)+'"></label></div></div>'+
 '<button class="btn" style="width:100%;margin-top:14px" onclick="startHandbookTest()">Start Test →</button>');
 window.hmSelectedTestId=id;
 window.updateHandbookModeNote();
};
window.updateHandbookModeNote=function(){
 const selected=(document.querySelector('input[name="hm_mode"]:checked')||{}).value||"exam";
 const note=document.getElementById("hmModeNote");
 if(note){note.textContent=selected==="practice"?"PRACTICE MODE selected — after each answer you will immediately see the correct option, explanation and reference.":"EXAM MODE selected — no answers are revealed while attempting; the full answer key, explanations and references appear only after all selected questions are submitted.";note.classList.toggle("practice",selected==="practice");}
};
window.startHandbookTest=async function(){
 const id=window.hmSelectedTestId,t=(window.hmHandbookTests||{})[id];if(!t){alert("Select a Handbook set first.");return;}
 const mode=(document.querySelector('input[name="hm_mode"]:checked')||{}).value||"exam";
 const count=Number(document.getElementById("hmQuestionCount").value||60),duration=Number(document.getElementById("hmDuration").value||t.duration_minutes||120);
 const preset=document.getElementById("hmMarkPreset").value||"4,1";let positive=4,penalty=1;
 if(preset==="custom"){positive=Number(document.getElementById("hmCorrectMarks").value);penalty=Number(document.getElementById("hmWrongMarks").value);}
 else{const a=preset.split(",");positive=Number(a[0]);penalty=Number(a[1]);}
 if(!Number.isInteger(duration)||duration<1||duration>600){alert("Enter a time limit from 1 to 600 minutes.");return;}
 if(!Number.isFinite(positive)||!Number.isFinite(penalty)||positive<0||penalty<0||positive>100||penalty>100){alert("Enter valid marking values from 0 to 100.");return;}
 try{
  const d=await api("/api/mock/start",{test_id:id,mode:mode,question_count:count,duration_minutes:duration,marking:{correct:positive,incorrect:penalty}});
  window.hmCurrentMode=mode;window.hmCurrentTestId=id;window.hmFeedbackById={};window.hmTimerDurationSeconds=duration*60;
  attemptId=d.attempt_id;questions=d.questions||[];answers={};current=0;deadline=d.deadline;
  if(!questions.length){alert("No questions were returned for this set.");return;}
  renderQuestion();clearInterval(timer);timer=setInterval(updateTimer,1000);updateTimer();
 }catch(e){if(e.message==="prime_membership_required")showPrimePlans();else alert(e.message||"Could not start this test.");}
};
const priorRender=window.renderQuestion;
window.renderQuestion=function(){
 if(!window.hmCurrentMode)return priorRender();
 const q=questions[current];if(!q)return;
 const key=String(q.id==null?current:q.id),chosen=answers[key],practice=window.hmCurrentMode==="practice",fb=(window.hmFeedbackById||{})[key];
 const stem=typeof questionContentMarkup==="function"?questionContentMarkup(q):'<div class="qtext">'+E(q.question||q.text||"")+'</div>';
 const opts=(q.options||[]).map(function(o,i){
  let st="";if(fb&&Number(fb.correct_index)===i)st=' style="border-color:#91e5a3;background:#173b27"';else if(fb&&Number(chosen)===i)st=' style="border-color:#e58f80;background:#3a201e"';
  return '<button class="option '+(String(chosen)===String(i)?"selected":"")+'"'+st+(practice&&chosen!==undefined?' disabled':'')+' onclick="chooseAnswer('+current+','+i+')">'+String.fromCharCode(65+i)+'. '+E(o)+'</button>';
 }).join("");
 let feedback="";
 if(practice&&fb)feedback='<div class="panel" style="margin-top:12px;border-color:'+(fb.correct?'#75d69b':'#e58f80')+'"><b>'+(fb.correct?'Correct answer ✓':'Incorrect answer')+'</b><p>Correct option: '+E(fb.correct_answer||"")+'</p>'+
  (fb.explanation?'<p><b>Explanation:</b> '+E(fb.explanation)+'</p>':'')+hmReferenceHtml(fb)+'</div>';
 setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button><div class="testrow"><span class="pill">'+(practice?'PRACTICE MODE':'EXAM MODE')+'</span><b id="clock" style="color:var(--gold);font-size:19px">--:--</b></div>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ HANDBOOK OF HORTICULTURE ✦</span></div><div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div>'+
  '<div class="sub">QUESTION '+(current+1)+' OF '+questions.length+'</div>'+stem+opts+feedback+
  '<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?'disabled':'')+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?'Review':'Next →')+'</button></div>'+
  '<div class="section"><div class="sectionhead"><h2>Question palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map(function(x,i){const k=String(x.id==null?i:x.id);return '<button class="pal '+(answers[k]!==undefined?'done ':'')+(i===current?'current':'')+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>';}).join("")+'</div></div>'+
  '<button class="btn" style="width:100%" onclick="submitTest(true)">Submit test</button>');
};
const priorChoose=window.chooseAnswer;
window.chooseAnswer=async function(i,a){
 if(!window.hmCurrentMode)return priorChoose(i,a);
 const q=questions[i],key=String(q.id==null?i:q.id),practice=window.hmCurrentMode==="practice";if(practice&&answers[key]!==undefined)return;
 answers[key]=a;
 try{const r=await api("/api/mock/answer",{attempt_id:attemptId,question_id:key,answer:a});if(practice){window.hmFeedbackById=window.hmFeedbackById||{};window.hmFeedbackById[key]=r;}}
 catch(e){alert(e.message||"Could not save the answer.");}renderQuestion();
};
const priorSubmit=window.submitTest;
window.submitTest=async function(confirmIt){
 if(!window.hmCurrentMode)return priorSubmit(confirmIt);if(confirmIt&&!confirm("Submit this test? The full answer key and explanations will appear after submission."))return;
 clearInterval(timer);
 try{
  const d=await api("/api/mock/submit",{attempt_id:attemptId}),r=d.result||{},review=Array.isArray(r.answer_review)?r.answer_review:[];
  const reviewHtml=review.map(function(q,i){
   const opts=(q.options||[]).map(function(o,j){return '<div style="padding:5px 8px;border-radius:7px;'+(Number(q.correct_index)===j?'background:#173b27;border:1px solid #78d99c':'')+'">'+String.fromCharCode(65+j)+'. '+E(o)+'</div>';}).join("");
   return '<div class="panel" style="margin:10px 0"><b>Q'+(i+1)+(q.is_correct?' · Correct ✓':(q.user_answer==null?' · Unattempted':' · Review'))+'</b>'+(q.question?'<p>'+E(q.question)+'</p>':'')+opts+
    '<p><b>Correct answer:</b> '+E(q.correct_answer||"")+'</p>'+(q.explanation?'<p><b>Explanation:</b> '+E(q.explanation)+'</p>':'')+
    hmReferenceHtml(q)+'</div>';
  }).join("");
  const mode=window.hmCurrentMode;
  setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button><div class="hm-series-head"><span class="hm-book-ribbon">✦ HANDBOOK OF HORTICULTURE ✦</span><span class="pill">'+(mode==="practice"?"PRACTICE MODE":"EXAM MODE")+'</span></div>'+
   '<div class="hero"><div class="eyebrow">Test completed</div><h1>Your result is ready</h1><div style="font-size:38px;color:var(--gold);font-weight:900;margin:15px 0">'+Number(r.percentage||0).toFixed(1)+'%</div><p>Score '+E(r.score)+' / '+E(r.maximum)+'</p></div>'+
   '<div class="stats"><div class="stat"><b>'+E(r.correct)+'</b><span>Correct</span></div><div class="stat"><b>'+E(r.incorrect)+'</b><span>Incorrect</span></div><div class="stat"><b>'+E(r.unattempted)+'</b><span>Unattempted</span></div></div>'+
   '<div class="section"><h2>Answer key & explanations</h2>'+reviewHtml+'</div><button class="btn" style="width:100%;margin-top:18px" onclick="showTests(&quot;test_series&quot;)">Back to Handbook sets</button>');
 }catch(e){alert(e.message||"Could not submit this test.");}
};
function hmEditBookQuestion(q,isNew){
 const ask=(label,value)=>prompt(label,value==null?"":String(value));
 const stem=ask("Question text",q.question||"");if(stem===null)return false;
 const raw=ask("Exactly four options (one per line)",(q.options||[]).join("\n"));if(raw===null)return false;
 const answer=ask("Correct option letter (A, B, C or D)",Number.isInteger(q.correct)?String.fromCharCode(65+q.correct):"A");if(answer===null)return false;
 const explanation=ask("Explanation",q.explanation||"");if(explanation===null)return false;
 const questionId=ask("Question / source ID",q.source_question_id||q.question_id||q.id||"");if(questionId===null)return false;
 const refType=ask("Reference type: handbook or official_statistics",q.source_type||q.source_mode||(q.source_title?"official_statistics":"handbook"));if(refType===null)return false;
 const book=ask("Book title / tag",q.book_tag||q.book_title||"ICAR, Handbook of Horticulture, Volume I");if(book===null)return false;
 const author=ask("Book author",q.book_author||"");if(author===null)return false;
 const edition=ask("Book edition",q.book_edition||"");if(edition===null)return false;
 const bookReference=ask("Full book reference",q.book_reference||"");if(bookReference===null)return false;
 const page=ask("Printed page reference",q.page_reference||"");if(page===null)return false;
 const pagesText=ask("Printed page numbers (comma-separated)",(q.reference_pages||[]).join(", "));if(pagesText===null)return false;
 const sourceTitle=ask("Official source title",q.source_title||"");if(sourceTitle===null)return false;
 const sourceDate=ask("Official publication / release date",q.source_date||"");if(sourceDate===null)return false;
 const sourceReference=ask("Official source URL / reference (HTTPS)",q.source_reference||q.source_url||"");if(sourceReference===null)return false;
 const topic=ask("Topic tag",q.topic||((window.hmEditingTest&&window.hmEditingTest.test&&window.hmEditingTest.test.title)||"Horticulture"));if(topic===null)return false;
 const chapter=ask("Chapter / coverage tag",q.chapter_tag||"");if(chapter===null)return false;
 const tag=ask("Question tag",q.tag||"HANDBOOK OF HORTICULTURE");if(tag===null)return false;
 const family=ask("Question format family",q.format_family||"direct");if(family===null)return false;
 const level=ask("Exam level",q.exam_level||"ICAR JRF/SRF");if(level===null)return false;
 const sourceTag=ask("Source tag",q.source_tag||"HANDBOOK OF HORTICULTURE");if(sourceTag===null)return false;
 const oldPhoto=q.photo||"",photoDefault=oldPhoto.startsWith("data:image/")?"[uploaded image retained]":oldPhoto;
 const photo=ask("Optional image HTTPS URL or Telegram photo file ID; keep uploaded image marker to retain",photoDefault);if(photo===null)return false;
 const options=raw.split("\n").map(x=>x.trim()).filter(Boolean),correct=answer.trim().toUpperCase().charCodeAt(0)-65;
 const pages=pagesText.split(",").map(x=>Number(x.trim())).filter(x=>Number.isInteger(x)&&x>0);
 if(!stem.trim()||options.length!==4||correct<0||correct>3||!explanation.trim()){alert("A Handbook question needs question text, exactly four options, one correct answer and an explanation.");return false;}
 if(refType.trim()==="official_statistics"){if(!sourceTitle.trim()||!sourceDate.trim()||!sourceReference.trim()){alert("Official-statistics questions need a source title, publication date and official URL/reference.");return false;}}
 else if(!book.trim()||(!page.trim()&&!pages.length)){alert("Handbook questions need a book title and a printed-page reference or page number.");return false;}
 if(sourceReference.trim()&&!/^https:\/\//i.test(sourceReference.trim())){alert("Enter a valid HTTPS source URL or leave it blank.");return false;}
 if(photo.trim().startsWith("http://")){alert("Use an HTTPS image URL.");return false;}
 const set=window.hmEditingTest;
 if(questionId.trim()&&set&&Array.isArray(set.questions)&&set.questions.some(x=>x!==q&&String(x.question_id||x.source_question_id||x.id||"")===questionId.trim())){alert("That question ID is already used in this set.");return false;}
 q.question=stem.trim();q.options=options;q.correct=correct;q.explanation=explanation.trim();
 q.id=q.id||questionId.trim()||("hm_admin_"+Date.now()+"_"+((set&&set.questions&&set.questions.length)||0));
 q.question_id=questionId.trim()||q.id;q.source_question_id=questionId.trim()||q.id;
 q.book_tag=book.trim();q.book_title=book.trim();q.book_author=author.trim();q.book_edition=edition.trim();
 q.book_reference=bookReference.trim();q.page_reference=page.trim();q.reference_pages=pages;
 q.source_title=sourceTitle.trim();q.source_date=sourceDate.trim();q.source_reference=sourceReference.trim();q.source_url=sourceReference.trim();
 q.source_type=refType.trim();q.source_mode=refType.trim();q.topic=topic.trim();q.chapter_tag=chapter.trim();
 q.tag=tag.trim()||"HANDBOOK OF HORTICULTURE";q.format_family=family.trim();q.exam_level=level.trim();q.source_tag=sourceTag.trim();
 q.series_badge="HANDBOOK OF HORTICULTURE";q.brand_tag="HANDBOOK OF HORTICULTURE";
 if(photo.trim()==="[uploaded image retained]"){}else if(photo.trim())q.photo=photo.trim();else{delete q.photo;delete q.photo_url;}
 if(isNew){q.order_index=(set&&set.questions?set.questions.length:0)+1;set.questions.push(q);}
 return true;
}
window.editTestQuestion=function(index){const s=window.hmEditingTest;if(!s)return;const q=s.questions[Number(index)];if(q&&hmEditBookQuestion(q,false))window.editTestQuestionsRender();};
window.hmAddHandbookQuestion=function(){
 const s=window.hmEditingTest;if(!s||!Array.isArray(s.questions))return;
 const q={id:"hm_admin_"+Date.now()+"_"+(s.questions.length+1),question:"",options:[],correct:0,explanation:"",book_tag:"ICAR, Handbook of Horticulture, Volume I",book_reference:"",page_reference:"",reference_pages:[],tag:"HANDBOOK OF HORTICULTURE",brand_tag:"HANDBOOK OF HORTICULTURE",series_badge:"HANDBOOK OF HORTICULTURE"};
 if(hmEditBookQuestion(q,true))window.editTestQuestionsRender();
};
const priorEditor=window.editTestQuestionsRender;
window.editTestQuestionsRender=function(){
 priorEditor();const app=document.getElementById("app");if(!app)return;
 const save=app.querySelector('button[onclick="saveTestQuestionChanges()"]');
 if(save&&!app.querySelector("#hmAddHandbookQuestion"))save.insertAdjacentHTML("beforebegin",'<button id="hmAddHandbookQuestion" class="btn secondary" style="width:100%;margin:10px 0" onclick="hmAddHandbookQuestion()">＋ Add question</button>');
 const s=window.hmEditingTest;if(!s)return;
 const panels=Array.from(app.querySelectorAll(".panel")).filter(function(p){return !!p.querySelector('button[onclick*="editTestQuestion"]');});
 panels.forEach(function(p,i){if(p.querySelector("input[data-hm-image]"))return;const q=s.questions[i]||{},wrap=document.createElement("div");wrap.style.margin="8px 0";const src=q.photo_url||q.photo||"";
  wrap.innerHTML='<p class="muted"><b>Question tag:</b> '+E(q.tag||q.brand_tag||"HANDBOOK OF HORTICULTURE")+'</p>'+hmReferenceHtml(q)+'<label class="sub">Question image · optional<input data-hm-image type="file" accept="image/*" class="field" onchange="hmSetBookImage('+i+',this)"></label>'+(src?'<img src="'+E(src)+'" alt="Question image" style="display:block;max-width:100%;max-height:180px;object-fit:contain;border-radius:8px;margin:6px 0">':'<p class="muted">No image attached.</p>');
  const btn=p.querySelector('button[onclick*="editTestQuestion"]');if(btn)p.insertBefore(wrap,btn);
 });
};
window.hmSetBookImage=function(i,input){
 const f=input&&input.files&&input.files[0],s=window.hmEditingTest,q=s&&s.questions[Number(i)];if(!f||!q)return;
 if(!f.type||!f.type.startsWith("image/")){alert("Choose an image file.");return;}
 if(f.size>5*1024*1024){alert("Choose an image up to 5 MB. It will be compressed before saving.");input.value="";return;}
 const reader=new FileReader();
 reader.onload=function(ev){const img=new Image();img.onload=function(){
  const ratio=Math.min(1,1200/Math.max(img.width,img.height)),canvas=document.createElement("canvas");
  canvas.width=Math.max(1,Math.round(img.width*ratio));canvas.height=Math.max(1,Math.round(img.height*ratio));
  canvas.getContext("2d").drawImage(img,0,0,canvas.width,canvas.height);
  let encoded=canvas.toDataURL("image/jpeg",0.76);
  if(encoded.length>5.8*1024*1024)encoded=canvas.toDataURL("image/jpeg",0.62);
  if(encoded.length>6.2*1024*1024){alert("Image is too large after compression. Choose a smaller image.");return;}
  q.photo=encoded;delete q.photo_url;window.editTestQuestionsRender();
 };img.onerror=function(){alert("Unable to read image.");};img.src=ev.target.result;};
 reader.onerror=function(){alert("Unable to load image.");};reader.readAsDataURL(f);
};
})();

(function(){
 "use strict";
 const style=document.createElement("style");style.id="hmStableTimerStyles";
 style.textContent=[
 ".hm-mode-note{margin-top:10px;padding:11px 13px;border:1px solid #d5b45b66;border-radius:12px;background:linear-gradient(120deg,#342b12,#15261a);color:#ffe7a0;font-size:12px;line-height:1.5}",
 ".hm-mode-note.practice{border-color:#64d69b77;background:linear-gradient(120deg,#123b2a,#14261b);color:#baf4cd}",
 ".hm-reference-line{padding:9px 11px;border-left:3px solid #d6b55d;background:#d6b55d10;border-radius:7px;line-height:1.5;overflow-wrap:anywhere}",
 ".hm-test-toolbar{position:relative;top:auto;z-index:1;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 13px;margin:7px 0 16px;border:1px solid #d6b55d75;border-radius:17px;background:linear-gradient(115deg,rgba(29,48,31,.97),rgba(50,38,15,.97));box-shadow:0 9px 24px #0007,inset 0 0 14px #f6d77712;backdrop-filter:blur(15px)}",
 ".hm-test-state{display:flex;align-items:center;gap:9px;min-width:0;color:#ffedb1;font-size:11px;font-weight:950;letter-spacing:.09em}",
 ".hm-test-state-dot{width:9px;height:9px;flex:0 0 9px;border-radius:50%;background:#a8f078;box-shadow:0 0 11px #a8f078aa}",
 ".hm-test-state small{display:block;margin-top:3px;color:#aac1ae;font-size:9px;font-weight:700;letter-spacing:.13em}",
 ".hm-countdown{display:flex;align-items:center;gap:9px;flex:0 0 auto;padding:4px 5px 4px 9px;border-radius:13px;background:#06150d99;border:1px solid #ffffff18}",
 ".hm-timer-ring{width:43px;height:43px;flex:0 0 43px;border-radius:50%;display:grid;place-items:center;background:conic-gradient(#9bea78 var(--hm-progress,100%),#ffffff1d 0);transition:background .9s linear;box-shadow:0 0 12px #8eea6a27}",
 ".hm-timer-ring:before{content:'';width:33px;height:33px;border-radius:50%;background:#10251b;border:1px solid #ffffff20;grid-area:1/1}",
 ".hm-timer-ring:after{content:'';width:7px;height:7px;border-radius:50%;background:#f5d47a;grid-area:1/1;z-index:1;box-shadow:0 0 7px #f5d47a}",
 ".hm-timer-copy{display:flex;flex-direction:column;align-items:flex-end;min-width:110px}",
 ".hm-timer-copy span{font-size:8px;color:#a9c2af;font-weight:900;letter-spacing:.17em}",
 ".hm-timer-copy b{display:block;min-width:110px;text-align:right;color:#ffe49a;font-size:20px;line-height:1.25;font-variant-numeric:tabular-nums;font-feature-settings:'tnum';letter-spacing:.035em}",
 ".hm-countdown.warning{border-color:#d5a34d99}.hm-countdown.warning .hm-timer-ring{background:conic-gradient(#f0c76a var(--hm-progress,100%),#ffffff1d 0)}",
 ".hm-countdown.urgent{border-color:#f08b7c;background:#3a1918}.hm-countdown.urgent .hm-timer-ring{background:conic-gradient(#ff9788 var(--hm-progress,100%),#ffffff1d 0)}",
 ".hm-countdown.urgent .hm-timer-copy b{color:#ffb2a8}.hm-countdown.urgent .hm-timer-ring:after{background:#ff9c90;box-shadow:0 0 9px #ff8a7c}",
 "@media(max-width:380px){.hm-test-toolbar{padding:8px 9px;gap:7px}.hm-timer-copy{min-width:94px}.hm-timer-copy b{min-width:94px;font-size:18px}.hm-timer-ring{width:39px;height:39px;flex-basis:39px}.hm-timer-ring:before{width:30px;height:30px}}"
 ].join("");
 if(!document.getElementById(style.id))document.head.appendChild(style);
 const previousUpdate=window.updateTimer;
 function formatClock(seconds){const hours=Math.floor(seconds/3600),minutes=Math.floor((seconds%3600)/60),secs=seconds%60;return hours>0?String(hours).padStart(2,"0")+":"+String(minutes).padStart(2,"0")+":"+String(secs).padStart(2,"0"):String(Math.floor(seconds/60)).padStart(2,"0")+":"+String(secs).padStart(2,"0");}
 window.updateTimer=function(){
  if(!window.hmCurrentMode){if(typeof previousUpdate==="function")return previousUpdate();return;}
  const seconds=Math.max(0,Number(deadline||0)-Math.floor(Date.now()/1000)),total=Math.max(1,Number(window.hmTimerDurationSeconds)||seconds||1);
  const progress=Math.max(0,Math.min(100,seconds/total*100)),clock=document.getElementById("clock"),ring=document.getElementById("hmTimerRing"),card=document.getElementById("hmTimerCard");
  if(clock)clock.textContent=formatClock(seconds);if(ring)ring.style.setProperty("--hm-progress",progress.toFixed(2)+"%");
  if(card){card.classList.toggle("urgent",seconds<=300);card.classList.toggle("warning",seconds<=900&&seconds>300);}
  if(seconds<=0){clearInterval(timer);if(typeof window.submitTest==="function")window.submitTest(false);}
 };
 const previousRender=window.renderQuestion;
 window.renderQuestion=function(){
  if(typeof previousRender==="function")previousRender();if(!window.hmCurrentMode)return;
  const clock=document.getElementById("clock");
  if(clock){const toolbar=clock.closest(".testrow")||clock.parentElement,mode=window.hmCurrentMode==="practice"?"PRACTICE MODE":"EXAM MODE";toolbar.className="hm-test-toolbar";
   toolbar.innerHTML='<div class="hm-test-state"><span class="hm-test-state-dot"></span><div>'+mode+'<small>HANDBOOK OF HORTICULTURE</small></div></div><div class="hm-countdown" id="hmTimerCard"><div class="hm-timer-ring" id="hmTimerRing"></div><div class="hm-timer-copy"><span>TIME REMAINING</span><b id="clock">--:--</b></div></div>';}
  window.updateTimer();
 };
})();
