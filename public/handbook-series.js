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
    .hm-book-ribbon{display:inline-flex;align-items:center;gap:7px;padding:7px 13px;border-radius:999px;color:#fff0ad;font-size:11px;letter-spacing:.11em;font-weight:950;border:1px solid #f2d27a;background:linear-gradient(110deg,#231b08,#6d5013,#2a210d);box-shadow:0 0 12px #e1b84c66,inset 0 0 10px #f6d77722;text-shadow:0 0 8px #f4d26e;animation:hmBookShine 3s linear infinite}
    @keyframes hmBookShine{0%,100%{box-shadow:0 0 8px #e1b84c55,inset 0 0 8px #f6d77718}50%{box-shadow:0 0 20px #ffd76d99,inset 0 0 14px #f6d77733}}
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
      const shouldFree=g==="Pomology"&&n===1,declared=s.access_tier||s.tier||(s.is_free?"public":"premium");
      if(shouldFree&&declared!=="public"&&declared!=="free")errors.push("Pomology Set 1 must be Public/Free.");
      if(!shouldFree&&declared!=="premium"&&declared!=="prime")errors.push(g+" Set "+n+" must be Premium/Prime.");
      if(shouldFree)freeCount++;total+=60;
    }
    for(const x of EXPECTED)if(counts[x.group]!==x.count)errors.push(x.group+": expected "+x.count+" sets, found "+counts[x.group]+".");
    if(total!==1380)errors.push("Total must be 1,380 questions; current total is "+total+".");
    if(freeCount!==1)errors.push("Exactly one Free set is allowed: Pomology Set 1.");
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
    if(!confirm("Create/update all 23 sets and publish them? Pomology Set 1 will be Free; the other 22 sets will be Prime-only."))return;
    const btn=document.getElementById("hmImportButton"),status=document.getElementById("hmSeriesStatus"),bar=document.getElementById("hmImportProgress");
    btn.disabled=true;const all=validated.sets,created=[],failures=[];
    for(let i=0;i<all.length;i++){
      const s=all[i],g=groupFor(s),n=setNo(s),free=g==="Pomology"&&n===1;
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
    else{status.innerHTML="<b style='color:#9bea9a'>Published successfully.</b><br>23 sets · 1,380 questions · Pomology Set 1 Free · 22 Prime sets.";alert("Handbook of Horticulture: 23-set series published.");window.showTests("test_series");}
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
      const free=all.filter(t=>t.access_tier==="public"&&t.series_group==="Pomology"&&Number(t.set_number)===1);
      const groups=[["Basic Horticulture","General Horticulture"],["Pomology","Fruit Science"],["Olericulture","Vegetable Science"]];
      let out=free.map(renderTestCard).join("");
      for(const [name,cat] of groups){
        const rows=all.filter(t=>t.series_category===cat&&!(t.series_group==="Pomology"&&Number(t.set_number)===1)).sort((a,b)=>Number(a.series_order||999)-Number(b.series_order||999)||Number(a.set_number||999)-Number(b.set_number||999));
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
      const response=await fetch(API_BASE+"/api/admin/mock-tests/download",{
        method:"POST",cache:"no-store",
        headers:{"Content-Type":"application/json","X-Telegram-Init-Data":tg.initData||""},
        body:JSON.stringify({test_id:id,format:format})
      });
      if(!response.ok){
        let data={};try{data=await response.json()}catch(_){}
        throw new Error(data.message||data.detail||data.error||"Download failed (HTTP "+response.status+").");
      }
      const blob=await response.blob(),disposition=response.headers.get("Content-Disposition")||"";
      const match=disposition.match(/filename="?([^";]+)"?/i);
      const filename=match?match[1]:("Horticulture_Master_Test_Set."+(format==="word"?"docx":"pdf"));
      const url=URL.createObjectURL(blob),link=document.createElement("a");
      link.href=url;link.download=filename;document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),2000);
    }catch(e){alert(e.message||"Could not download the question set.");}
  };
})();