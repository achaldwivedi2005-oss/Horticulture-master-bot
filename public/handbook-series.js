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
    .hm-book-ribbon{position:relative;isolation:isolate;overflow:hidden;display:inline-flex;align-items:center;gap:10px;padding:4px 2px;border-radius:8px;color:#e8cc86;font-size:11px;letter-spacing:.11em;font-weight:950;border:0;background:transparent;box-shadow:none;text-shadow:0 0 5px #c79f5155;animation:none}.hm-book-ribbon:before{content:"";display:inline-block;position:relative;z-index:1;width:38px;height:46px;flex:0 0 38px;background:url("./handbook-master-logo-v37.png?v=37.0") center/contain no-repeat;filter:drop-shadow(0 0 3px #d2ad6255);animation:hmEmblemPulse 4.8s ease-in-out infinite}.hm-book-ribbon:after{content:"";position:absolute;z-index:2;inset:0;transform:translateX(-120%);background:linear-gradient(105deg,transparent 38%,#fff2c477 49%,transparent 60%);animation:hmBookSweep 4.6s ease-in-out infinite;pointer-events:none}@keyframes hmBookSweep{0%,68%,100%{opacity:0;transform:translateX(-120%)}75%{opacity:.55}94%{opacity:0;transform:translateX(120%)}}@keyframes hmEmblemPulse{0%,68%,100%{filter:drop-shadow(0 0 2px #cba65b66)}82%{filter:drop-shadow(0 0 6px #e6c77a)}}
    
    .hm-series-head{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin:12px 0}
    .hm-tier-free{color:#b7f7cc;border:1px solid #63cc89;background:#12351f}
    .hm-tier-prime{color:#ffe49b;border:1px solid #d4aa49;background:#3a2c0d}
    .hm-import-meter{height:8px;background:#ffffff18;border-radius:30px;overflow:hidden;margin:10px 0}
    .hm-import-meter>i{display:block;height:100%;width:0;background:linear-gradient(90deg,#72c991,#f3d16f);transition:width .2s}
    .hm-series-card{border-color:#9f7a304d}
    .bhjs-folder{position:relative;overflow:hidden;border:1px solid #d4b257aa;background:linear-gradient(135deg,#102c1d 0%,#182d21 52%,#35280e 100%);box-shadow:0 0 0 1px #e3c46a22,0 12px 30px #0007;margin:14px 0 20px}
    .hm-book-subgroups{display:grid;gap:12px;margin-top:12px}
    .hm-book-subgroup{border:1px solid #c5a65c55;border-radius:12px;padding:10px;background:#071b1275}
    .hm-book-subgroup-title{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:2px 0 8px;color:#ffe7a4;font-weight:900}
    .hm-book-subgroup-title small{color:#b5cdbb;font-size:10px;white-space:nowrap}
    .hm-book-folder details>summary{cursor:pointer;padding:10px 12px;border:1px solid #d4b25766;border-radius:10px;background:#ffffff08;color:#f6e4b2;font-weight:900}
    .hm-book-folder details[open]>summary{margin-bottom:12px;border-color:#d4b257aa}
    .bhjs-ribbon{position:relative;display:flex;align-items:center;gap:10px;overflow:hidden;color:#ffe7a4;font-weight:950;letter-spacing:.08em;font-size:12px;text-shadow:0 0 10px #f4d37a88;padding:8px 0}
    .bhjs-ribbon:before{content:"🌿";font-size:23px;filter:drop-shadow(0 0 6px #a8e97899)}
    .bhjs-ribbon:after{content:"";position:absolute;inset:0;transform:translateX(-120%);background:linear-gradient(105deg,transparent 35%,#fff8d088 49%,transparent 62%);animation:bhjsSweep 4s ease-in-out infinite;pointer-events:none}
    @keyframes bhjsSweep{0%,66%,100%{opacity:0;transform:translateX(-120%)}74%{opacity:.8}94%{opacity:0;transform:translateX(120%)}}
    .bhjs-folder-meta{display:flex;flex-wrap:wrap;gap:7px;margin:8px 0 12px}
    .bhjs-set-row{display:flex;flex-direction:column;gap:7px;border:1px solid #c5a65c44;border-radius:12px;padding:11px;margin:9px 0;background:#071b1275}
    .bhjs-set-row small{display:block;color:#b5cdbb;line-height:1.45}
    .bhjs-draft-chip{display:inline-flex;border:1px solid #e5bb5d88;border-radius:999px;padding:4px 9px;color:#ffe5a1;background:#3b2d12;font-size:10px;font-weight:900;letter-spacing:.05em}
    .bhjs-supplement-note{color:#ffd997;font-size:11px;line-height:1.45;border-left:3px solid #d5aa54;padding:7px 9px;background:#d5aa5410;border-radius:7px}
    .hm-master-test-folder{position:relative;isolation:isolate;overflow:hidden;margin:14px 0 10px;padding:12px;border:1px solid #e5c46d;border-radius:14px;background:linear-gradient(125deg,#30240b,#102a1c 48%,#35290f);box-shadow:0 0 0 1px #f5d47a22,0 0 16px #d8b65a55,0 10px 26px #0008}
    .hm-master-test-folder:before{content:"";position:absolute;inset:-30% -70%;z-index:-1;pointer-events:none;background:linear-gradient(105deg,transparent 42%,#fff5c455 50%,transparent 58%);transform:translateX(-60%);animation:hmMasterShine 5.2s ease-in-out infinite}
    @keyframes hmMasterShine{0%,62%,100%{transform:translateX(-60%);opacity:0}72%{opacity:.75}94%{transform:translateX(60%);opacity:0}}
    .hm-master-title{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;color:#ffe7a4;font-weight:950;letter-spacing:.1em;text-shadow:0 0 9px #e5c46d99}
    .hm-master-title small{font-size:10px;letter-spacing:.04em;color:#f2d88c}
    .hm-master-test-folder details>summary{cursor:pointer;margin-top:10px;padding:11px 12px;border:1px solid #f1d27b88;border-radius:10px;background:linear-gradient(110deg,#3b2c10,#183322);color:#ffedbd;font-weight:900;box-shadow:0 0 10px #e6c46d22}
    .hm-olericulture-inner{margin-top:10px;padding:10px;border:1px solid #a7d98b55;border-radius:12px;background:#06170f88}
    .hm-olericulture-heading{display:flex;align-items:center;justify-content:space-between;gap:8px;color:#c7f0a8;font-weight:900}
  `;
  if (!document.getElementById("hmHandbookStyles")) { const st=document.createElement("style");st.id="hmHandbookStyles";st.textContent=BADGE_CSS;document.head.appendChild(st); }
  const safe=(v)=>typeof esc==="function"?esc(String(v??"")):String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const isJitendraSeries=(t)=>!!(t&&(t.series_code==="BASIC_HORTICULTURE_JITENDRA_SINGH_2026"||
    (String(t.book_author||"").toLowerCase().includes("jitendra singh")&&String(t.book_title||t.book_tag||"").toLowerCase().includes("basic horticulture"))));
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
      if(!shouldFree&&declared!=="premium"&&declared!=="prime")errors.push(g+" Set "+n+" must be Premium.");
      if(shouldFree)freeCount++;total+=60;
    }
    for(const x of EXPECTED)if(counts[x.group]!==x.count)errors.push(x.group+": expected "+x.count+" sets, found "+counts[x.group]+".");
    if(total!==1380)errors.push("Total must be 1,380 questions; current total is "+total+".");
    if(freeCount!==2)errors.push("Exactly two Free sets are required: General Horticulture Set 1 and Pomology Set 1.");
    return{errors,sets,stats:{sets:sets.length,questions:total,free:freeCount}};
  }
  let validatedOlericulture=null;
  function addOlericultureAdminImportPanel(){
    if(!isAdmin||document.getElementById("hmOlericultureImport"))return;
    const anchor=document.getElementById("testadminlist");if(!anchor)return;
    anchor.insertAdjacentHTML("beforebegin",
      '<div class="panel hm-master-test-folder" id="hmOlericultureImport">'+
      '<div class="hm-master-title"><span>✦ OLERICULTURE MASTER TEST SERIES ✦</span><small>9 SETS · 675 QUESTIONS</small></div>'+
      '<h3 style="margin-top:12px">Import Olericulture Series</h3>'+
      '<p class="muted">Select the master TXT/JSON package. Validation checks 9 sets, 75 questions each, IDs, options, answers, explanations, references, matching lists and sequence items.</p>'+
      '<input id="hmOlericultureFile" class="field" type="file" accept=".txt,.json,application/json,text/plain">'+
      '<button class="btn secondary" style="width:100%;margin-top:8px" onclick="hmValidateOlericultureFile()">Validate master package</button>'+
      '<button class="btn" id="hmOlericultureImportButton" style="width:100%;margin-top:8px" disabled onclick="hmImportOlericultureSeries()">Import & publish 9 sets</button>'+
      '<div class="hm-import-meter"><i id="hmOlericultureProgress"></i></div>'+
      '<div id="hmOlericultureStatus" class="muted" aria-live="polite">No Olericulture file selected.</div></div>');
  }
  window.hmValidateOlericultureFile=async function(){
    const el=document.getElementById("hmOlericultureFile"),status=document.getElementById("hmOlericultureStatus"),btn=document.getElementById("hmOlericultureImportButton");
    validatedOlericulture=null;if(btn)btn.disabled=true;
    if(!el?.files?.[0]){status.textContent="Select the master Olericulture TXT/JSON file first.";return;}
    try{
      const root=JSON.parse(await el.files[0].text()),errors=[],sets=Array.isArray(root.sets)?root.sets:[];
      if(root.series_code!=="OLERICULTURE_VSC_2026")errors.push("Unexpected series_code; expected OLERICULTURE_VSC_2026.");
      if(sets.length!==9)errors.push("Expected exactly 9 sets; found "+sets.length+".");
      const ids=new Set(),stems=new Set();let total=0;
      for(let i=0;i<sets.length;i++){
        const s=sets[i],n=Number(s.set_number||i+1),qs=Array.isArray(s.questions)?s.questions:[];
        if(n!==i+1)errors.push("Set order mismatch at position "+(i+1)+".");
        if(qs.length!==75)errors.push("Set "+n+" must contain 75 questions; found "+qs.length+".");
        for(let j=0;j<qs.length;j++){
          const q=qs[j],label="Set "+n+" Q"+(j+1),qid=String(q.question_id||q.id||"").trim();
          if(!String(q.question||q.text||"").trim())errors.push(label+": question text missing.");
          if(!qid||ids.has(qid))errors.push(label+": missing or duplicate question ID.");else ids.add(qid);
          if(!Array.isArray(q.options)||q.options.length!==4||q.options.some(x=>!String(x||"").trim()))errors.push(label+": requires four non-empty options.");
          if(!Number.isInteger(q.correct)||q.correct<0||q.correct>3)errors.push(label+": invalid zero-based answer index.");
          if(!String(q.explanation||"").trim())errors.push(label+": explanation missing.");
          if(!String(q.book_reference||q.page_reference||q.source_reference||q.source_url||"").trim())errors.push(label+": reference missing.");
          const stem=String(q.question||q.text||"").toLowerCase().replace(/[^a-z0-9]+/g," ").trim();
          if(stem&&stems.has(stem))errors.push(label+": duplicate question stem.");else if(stem)stems.add(stem);
          const family=String(q.format_family||"").toLowerCase();
          if(family==="matching"&&(!Array.isArray(q.list1)||q.list1.length!==4||!Array.isArray(q.list2)||q.list2.length!==4))errors.push(label+": matching requires four entries in List I and List II.");
          if(family==="sequence"&&(!Array.isArray(q.sequence_items)||q.sequence_items.length!==4))errors.push(label+": sequence requires four structured items.");
        }
        total+=qs.length;
      }
      if(total!==675)errors.push("Expected 675 total questions; found "+total+".");
      if(errors.length){status.innerHTML="<b style='color:#ffb6a9'>Validation failed ("+errors.length+"):</b><br>"+errors.slice(0,30).map(safe).join("<br>")+(errors.length>30?"<br>…and "+(errors.length-30)+" more.":"");return;}
      validatedOlericulture={root:root,sets:sets};
      status.innerHTML="<b style='color:#9bea9a'>Validation passed.</b><br>9 sets · 675 questions · "+ids.size+" unique IDs · "+safe(el.files[0].name);
      if(btn)btn.disabled=false;
    }catch(e){status.textContent="Could not read master package: "+e.message;}
  };
  window.hmImportOlericultureSeries=async function(){
    if(!validatedOlericulture){alert("Validate the Olericulture master package first.");return;}
    if(!isAdmin){alert("Admin access required.");return;}
    if(!confirm("Import and publish all 9 Olericulture sets (675 questions) as Premium under Handbook → Basic Horticulture → Master Test Series? Timer default will be OFF."))return;
    const btn=document.getElementById("hmOlericultureImportButton"),status=document.getElementById("hmOlericultureStatus"),bar=document.getElementById("hmOlericultureProgress");
    const root=validatedOlericulture.root,sets=validatedOlericulture.sets,savedIds=[];btn.disabled=true;let failure=null;
    for(let i=0;i<sets.length;i++){
      const s=sets[i],n=Number(s.set_number||i+1),questions=s.questions.map(function(source,index){
        const q=Object.assign({},source),qid=String(q.question_id||q.id||("OLR-VSC-S"+String(n).padStart(2,"0")+"-Q"+String(index+1).padStart(3,"0")));
        q.id=qid;q.question_id=qid;q.order_index=Number(q.order_index||index+1);
        if(String(q.format_family||"").toLowerCase()==="matching"){q.list1_title=q.list1_title||"List I";q.list2_title=q.list2_title||"List II";}
        if(String(q.format_family||"").toLowerCase()==="sequence"&&Array.isArray(q.sequence_items))q.sequence_direction=q.sequence_direction||"as stated in the question";
        return q;
      });
      const testId="olericulture_vsc_2026_set_"+String(n).padStart(2,"0");
      const payload={test_id:testId,title:s.title,questions,test_type:"test_series",series_category:"Vegetable Science",
        access_tier:"premium",strict_question_count:75,duration_minutes:0,marking:s.marking||{correct:4,incorrect:1},
        book_tag:root.book_title||"Olericulture · Vegetable Science & Breeding",book_author:"Multiple source books",
        chapter_tag:s.coverage||"",source_tag:"Olericulture Master Test Series · 2026",
        series_name:root.series_name||"OLERICULTURE · VEGETABLE SCIENCE & BREEDING",series_code:"OLERICULTURE_VSC_2026",
        series_group:"Olericulture",series_order:1000+n,set_number:n,difficulty_label:s.difficulty_label||"ICAR JRF / SRF / NET",
        series_badge:"MASTER TEST SERIES · OLERICULTURE",brand_tag:"MASTER TEST SERIES · OLERICULTURE",
        is_olericulture_series:true,is_handbook_series:false,source_mode:"Olericulture multi-source question series"};
      status.textContent="Saving "+(i+1)+"/9: Olericulture Set "+String(n).padStart(2,"0")+"…";
      try{const saved=await api("/api/admin/mock-tests",payload);if(Number(saved.questions)!==75)throw new Error("Server saved "+saved.questions+" questions; expected 75.");savedIds.push(testId);}
      catch(e){failure="Set "+n+": "+e.message;break;}
      if(bar)bar.style.width=((i+1)/18*100)+"%";
    }
    if(!failure)for(let i=0;i<savedIds.length;i++){
      try{await api("/api/admin/mock-tests/publish",{test_id:savedIds[i],status:"published"});}
      catch(e){failure="Publish Set "+(i+1)+": "+e.message;break;}
      if(bar)bar.style.width=((9+i+1)/18*100)+"%";
    }
    if(failure){status.innerHTML="<b style='color:#ffb6a9'>Import stopped:</b><br>"+safe(failure)+"<br>Check saved sets in Test Series Admin before retrying.";btn.disabled=false;return;}
    status.innerHTML="<b style='color:#9bea9a'>Published successfully.</b><br>9 Olericulture sets · 675 questions · Premium · timer default OFF.";
    window.showTests("test_series");
  };
  function addAdminImportPanel(){
    if(!isAdmin)return;
    if(document.getElementById("hmHandbookImport")){addOlericultureAdminImportPanel();return;}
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
    addOlericultureAdminImportPanel();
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
    if(!confirm("Create/update all 23 sets and publish them? General Horticulture Set 1 and Pomology Set 1 will be Free; the other 21 sets will be Premium-only."))return;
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
    else{status.innerHTML="<b style='color:#9bea9a'>Published successfully.</b><br>23 sets · 1,380 questions · General Horticulture Set 1 + Pomology Set 1 Free · 21 Premium sets.";alert("Handbook of Horticulture: 23-set series published.");window.showTests("test_series");}
  };
  function addMetadataButtons(){
    const root=document.getElementById("testadminlist");if(!root)return;
    const seen=new Set();
    root.querySelectorAll("button[data-test]").forEach(button=>{
      const id=button.dataset.test;if(!id||seen.has(id))return;seen.add(id);
      const row=button.closest(".hm-test-admin-card,.testrow");if(!row||row.querySelector(".hm-metadata-button"))return;
      const b=document.createElement("button");b.className="btn secondary hm-metadata-button";b.textContent="Series metadata";
      b.dataset.test=id;b.addEventListener("click",()=>window.hmEditSeriesMetadata(id));
      const actions=row.querySelector(".hm-test-admin-actions");(actions||row).appendChild(b);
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
  // Source reference fields are now part of the Question ID-aware modal editor in public/index.html.
  const oldCard=window.renderTestCard;
  if(typeof oldCard==="function")window.renderTestCard=function(t,serialNumber){
    const jitendra=isJitendraSeries(t);
    let html=oldCard(t,serialNumber),book=!!t.is_handbook_series||String(t.series_badge||"").toUpperCase().includes("HANDBOOK")||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE")||jitendra;
    if(!book)return html;
    window.hmHandbookTests=window.hmHandbookTests||{};window.hmHandbookTests[t.id]=t;
    const tier=t.access_tier==="premium"?"PREMIUM":"FREE";
    const ribbon=jitendra?"BASIC HORTICULTURE BY JITENDRA SINGH":BRAND;
    const badge='<div class="hm-series-head"><span class="hm-book-ribbon">✦ '+ribbon+' ✦</span><span class="pill '+(tier==="FREE"?"hm-tier-free":"hm-tier-prime")+'">'+tier+'</span>'+(t.difficulty_label?'<span class="pill">'+safe(t.difficulty_label)+'</span>':"")+'</div>';
    return html.replace('<div class="testrow">',badge+'<div class="testrow">').replace('<div class="panel ','<div class="panel hm-series-card ');
  };
  document.addEventListener("click",function(event){
    const button=event.target.closest(".hm-handbook-admin-tools button[data-a]");
    if(!button||!isAdmin||!window.hmContextAdmin)return;
    event.preventDefault();event.stopPropagation();
    const id=button.dataset.id,action=button.dataset.a;
    if(action==="edit"&&window.hmContextAdmin.editTestDetails){
      window.hmContextAdmin.editTestDetails((window.hmHandbookTests||{})[id]||{id:id,title:"Test Series",test_type:"test_series",series_category:"General Horticulture"});
    }else if(action==="upload")window.hmContextAdmin.openTestImport(id).catch(e=>alert(e.message||e));
    else if(action==="word"||action==="pdf")window.hmContextAdmin.download({test_id:id},action,true).catch(e=>alert(e.message||e));
    else if(action==="paper")window.hmContextAdmin.download({test_id:id},"pdf",false).catch(e=>alert(e.message||e));
    else if(action==="solutions")window.hmContextAdmin.download({test_id:id},"pdf",true).catch(e=>alert(e.message||e));
  },true);
  const oldShowTests=window.showTests;
  function renderJitendraFolder(rows){
    const ordered=rows.slice().sort((a,b)=>Number(a.set_number||999)-Number(b.set_number||999));
    const cards=ordered.map(function(t,index){
      const id=String(t.id||"");
      const serial=Number((window.hmSeriesDisplayNumbers||{})[id]||index+1);
      const serialLabel=String(serial).padStart(2,"0")+". ";
      const coverage=Number(t.set_number)===8&&/scan|missing/i.test(String(t.coverage||""))?"":String(t.coverage||"");
      const printedCoverage=Number(t.set_number)===8&&/scan|missing/i.test(String(t.printed_page_coverage||""))?"":String(t.printed_page_coverage||"Printed page coverage not recorded");
      return '<div class="bhjs-set-row"><b><span class="hm-list-number">'+serialLabel+'</span>'+safe(t.title||("Set "+String(t.set_number).padStart(2,"0")) )+'</b>'+
        '<small>'+safe(printedCoverage)+' · '+Number(t.questions_count||75)+' questions · Timer OFF by default · Custom timer available</small>'+
        '<small>'+safe(t.difficulty_label||"CUET / ICAR JRF / SRF / NET")+'</small>'+
        (t.heading?'<small>'+safe(t.heading)+'</small>':"")+
        (t.subheading?'<small>'+safe(t.subheading)+'</small>':"")+
        (t.section_layout?'<small>'+safe(t.section_layout).replace(/\\r?\\n/g," · ")+'</small>':"")+
        (coverage?'<small>'+safe(coverage)+'</small>':"")+
        '<button class="btn" style="width:100%;margin-top:4px" onclick="configureHandbookTest(this.dataset.id)" data-id="'+safe(id)+'">Open Set '+String(t.set_number).padStart(2,"0")+' →</button>'+
        (isAdmin?'<div class="hm-handbook-admin-tools" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="edit">Edit Details</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="upload">Upload / Manual</button>'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="word">Word</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="pdf">PDF</button>'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="paper">Question Paper</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="solutions">Solutions</button></div>':'')+'</div>';
    }).join("");
    return '<div class="hm-folder-divider"></div><section class="panel bhjs-folder hm-top-level-folder"><div class="bhjs-ribbon">🍃 BASIC HORTICULTURE BY JITENDRA SINGH</div>'+
      '<div class="bhjs-folder-meta"><span class="bhjs-draft-chip">PREMIUM · TEST SERIES</span><span class="pill">8 SETS · 600 QUESTIONS</span><span class="pill">75 QUESTIONS / SET</span></div>'+
      '<p class="muted">Basic Horticulture — Jitendra Singh · CUET / ICAR JRF / SRF / NET</p>'+
      '<details><summary>📁 Basic Horticulture by Jitendra Singh · View all 8 sets</summary>'+cards+'</details></section>';
  }
  function renderOlericultureMasterFolder(rows){
    const ordered=(rows||[]).slice().sort((a,b)=>Number(a.set_number||999)-Number(b.set_number||999));
    if(!ordered.length)return "";
    const total=ordered.reduce((sum,t)=>sum+Number(t.questions_count||t.question_count||75),0);
    const cards=ordered.map(function(t,index){
      const id=String(t.id||"");
      const serial=Number((window.hmSeriesDisplayNumbers||{})[id]||index+1);
      const serialLabel=String(serial).padStart(2,"0")+". ";
      return '<div class="bhjs-set-row">'+
        '<b><span class="hm-list-number">'+serialLabel+'</span>'+safe(t.title||("Olericulture · Set "+String(t.set_number).padStart(2,"0")))+'</b>'+
        '<small>'+Number(t.questions_count||t.question_count||75)+' questions · Timer OFF by default · Custom timer available</small>'+
        '<small>'+safe(t.difficulty_label||"ICAR JRF / SRF / CSIR-UGC NET")+' · '+safe(t.exam_level||"CUET / ICAR JRF / SRF / NET")+'</small>'+
        (t.heading?'<small>'+safe(t.heading)+'</small>':"")+
        (t.subheading?'<small>'+safe(t.subheading)+'</small>':"")+
        (t.section_layout?'<small>'+safe(t.section_layout).replace(/\\r?\\n/g," · ")+'</small>':"")+
        (t.coverage?'<small>'+safe(t.coverage)+'</small>':"")+
        '<button class="btn" style="width:100%;margin-top:4px" data-id="'+safe(id)+'" onclick="configureHandbookTest(this.dataset.id)">Open Set '+String(t.set_number).padStart(2,"0")+' →</button>'+
        (isAdmin?'<div class="hm-handbook-admin-tools" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="edit">Edit Details</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="upload">Upload / Manual</button>'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="word">Word</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="pdf">PDF</button>'+
          '<button class="btn secondary" data-id="'+safe(id)+'" data-a="paper">Question Paper</button><button class="btn secondary" data-id="'+safe(id)+'" data-a="solutions">Solutions</button></div>':'')+'</div>';
    }).join("");
    return '<div class="hm-folder-divider"></div><section class="panel bhjs-folder hm-top-level-folder hm-master-test-folder">'+
      '<div class="bhjs-ribbon">🍃 MASTER TEST SERIES</div>'+
      '<div class="bhjs-folder-meta"><span class="bhjs-draft-chip">PREMIUM · TEST SERIES</span><span class="pill">'+ordered.length+' SETS · '+total.toLocaleString("en-IN")+' QUESTIONS</span><span class="pill">75 QUESTIONS / SET</span></div>'+
      '<p class="muted" style="margin:7px 0">Advanced Olericulture · Vegetable Science & Breeding · ICAR JRF / SRF / NET</p>'+
      '<details><summary>🍃 Master Test Series · View all '+ordered.length+' sets</summary>'+
        '<div class="hm-olericulture-inner"><div class="hm-olericulture-heading"><span>🍃 OLERICULTURE SERIES</span><small>'+ordered.length+' SETS</small></div>'+
          '<p class="muted" style="margin:6px 0 10px">Vegetable Science & Breeding · CUET / ICAR JRF / SRF / CSIR-UGC NET</p>'+cards+
        '</div></details></section>';
  }
  function renderHandbookFolder(rows){
    const ordered=rows.slice().sort((a,b)=>Number(a.series_order||999)-Number(b.series_order||999)||Number(a.set_number||999)-Number(b.set_number||999));
    const groups=[["Basic Horticulture","General Horticulture"],["Pomology","Fruit Science"],["Olericulture","Vegetable Science"]];
    const used=new Set();
    const sections=groups.map(function(pair){
      const name=pair[0],category=pair[1];
      const items=ordered.filter(function(t){return !used.has(String(t.id))&&(t.series_group===name||t.series_category===category);});
      if(!items.length)return "";
      items.forEach(function(t){used.add(String(t.id));});
      return '<div class="hm-book-subgroup"><div class="hm-book-subgroup-title"><b>'+safe(name)+'</b><small>'+items.length+' SETS</small></div>'+items.map(function(t){return renderTestCard(t,Number((window.hmSeriesDisplayNumbers||{})[String(t.id)]||0));}).join("")+'</div>';
    }).join("");
    const other=ordered.filter(function(t){return !used.has(String(t.id));});
    const otherHtml=other.length?'<div class="hm-book-subgroup"><div class="hm-book-subgroup-title"><b>Other Handbook Sets</b><small>'+other.length+' SETS</small></div>'+other.map(renderTestCard).join("")+'</div>':"";
    const questionCount=ordered.reduce(function(total,t){return total+Number(t.questions_count||t.question_count||60);},0);
    return '<section class="panel bhjs-folder hm-book-folder"><div class="bhjs-ribbon">HANDBOOK OF HORTICULTURE</div>'+
      '<div class="bhjs-folder-meta"><span class="bhjs-draft-chip">TEST SERIES</span><span class="pill">'+ordered.length+' SETS · '+questionCount.toLocaleString("en-IN")+' QUESTIONS</span><span class="pill">ICAR JRF / SRF / NET</span></div>'+
      '<p class="muted">Handbook of Horticulture · Basic Horticulture, Pomology and Olericulture</p>'+
      '<details><summary>📁 Handbook of Horticulture · View all '+ordered.length+' sets</summary><div class="hm-book-subgroups">'+sections+otherHtml+'</div></details></section>';
  }
  window.showTests=function(kind="full_mock"){
    if(kind!=="test_series")return oldShowTests(kind);
    navActive(1);
    setPage('<button class="back" onclick="home()">← Home</button><div class="hero-actions"><button class="btn secondary" onclick="showTests(\'all\')">All</button><button class="btn secondary" onclick="showTests(\'full_mock\')">Mock Tests</button><button class="btn" onclick="showTests(\'test_series\')">Test Series</button><button class="btn secondary" onclick="showPYQ()">PYQ</button></div><div class="sectionhead"><h2>📚 Horticulture Test Series</h2><span class="pill">ICAR JRF / SRF / NET</span></div><div id="testlist"><div class="panel">Loading test series…</div></div>'+(isAdmin?'<div class="panel"><b>Admin controls</b><button class="btn" style="width:100%;margin-top:8px" onclick="adminPanel()">Manage and upload series</button><button class="btn secondary" style="width:100%;margin-top:8px" onclick="manageSeriesLocks()">Category access locks</button></div>':""));
    api("/api/test-series").then(d=>{
      const el=document.getElementById("testlist");if(!el)return;
      const source=d.tests||[];
      const isMaster=function(t){return !!(t.is_olericulture_series||t.series_code==="OLERICULTURE_VSC_2026"||String(t.series_badge||"").toUpperCase().includes("MASTER TEST SERIES")||String(t.brand_tag||"").toUpperCase().includes("MASTER TEST SERIES"));};
      const jitendra=source.filter(isJitendraSeries).sort(function(a,b){return Number(a.set_number||999)-Number(b.set_number||999);});
      const olericulture=source.filter(isMaster).sort(function(a,b){return Number(a.set_number||999)-Number(b.set_number||999);});
      const all=source.filter(t=>(t.is_handbook_series||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE"))&&!isMaster(t));
      const handbookRank=function(t){return t.series_group==="Basic Horticulture"?0:(t.series_group==="Pomology"||t.series_category==="Fruit Science"?1:(t.series_group==="Olericulture"||t.series_category==="Vegetable Science"?2:3));};
      const handbookOrdered=all.slice().sort(function(a,b){return handbookRank(a)-handbookRank(b)||Number(a.set_number||999)-Number(b.set_number||999)||Number(a.series_order||999)-Number(b.series_order||999);});
      const basicOrdered=jitendra.slice();
      const masterOrdered=olericulture.slice();
      window.hmSeriesDisplayNumbers=Object.create(null);
      handbookOrdered.forEach(function(t,index){window.hmSeriesDisplayNumbers[String(t.id)]=index+1;});
      basicOrdered.forEach(function(t,index){window.hmSeriesDisplayNumbers[String(t.id)]=24+index;});
      masterOrdered.forEach(function(t,index){window.hmSeriesDisplayNumbers[String(t.id)]=index+1;});
      const legacy=source.filter(t=>!(t.is_handbook_series||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE"))&&!isJitendraSeries(t)&&!olericulture.includes(t));
      window.hmHandbookTests=Object.fromEntries(all.concat(jitendra,olericulture).map(t=>[t.id,t]));
      let out=all.length?renderHandbookFolder(all):"";
      if(jitendra.length)out+=renderJitendraFolder(jitendra);
      if(olericulture.length)out+=renderOlericultureMasterFolder(olericulture);
      if(!out)out='<div class="panel"><b>No published Test Series are available yet.</b></div>';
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
const isJitendra=function(t){return !!(t&&(t.series_code==="BASIC_HORTICULTURE_JITENDRA_SINGH_2026"||(String(t.book_author||"").toLowerCase().includes("jitendra singh")&&String(t.book_title||t.book_tag||"").toLowerCase().includes("basic horticulture"))));};
const isOlericulture=function(t){return !!(t&&(t.is_olericulture_series||t.series_code==="OLERICULTURE_VSC_2026"));};
const isBook=function(t){return !!(t&&(t.is_handbook_series||String(t.series_badge||"").toUpperCase().includes("HANDBOOK")||String(t.title||"").toUpperCase().includes("HANDBOOK OF HORTICULTURE")||isJitendra(t)));};
const seriesRibbon=function(t){return isJitendra(t)?"BASIC HORTICULTURE BY JITENDRA SINGH":(isOlericulture(t)?"OLERICULTURE · MASTER TEST SERIES":"HANDBOOK OF HORTICULTURE");};
function hmReferenceHtml(q){
 const row=q||{};
 const sourceType=String(row.source_type||row.source_mode||"").toLowerCase();
 const sourceBlob=[row.book_title,row.book_tag,row.book_author,row.book_reference,row.page_reference].filter(Boolean).join(" ");
 const isJitendraReference=/jitendra\s+singh/i.test(sourceBlob)||/basic\s+horticulture\s*[—–-]\s*jitendra/i.test(sourceBlob);
 const bookTitle=isJitendraReference?"Basic Horticulture — Jitendra Singh":String(row.book_title||row.book_tag||"ICAR, Handbook of Horticulture, Volume I");
 const referenceLabel=isJitendraReference?"Basic Horticulture Reference:":"Handbook Reference:";
 const official=sourceType==="official_statistics"||!!(row.source_title&&row.source_date);
 if(official){
  let html='<p class="hm-reference-line"><b>Official source:</b> '+E(row.source_title||"Government publication")+'</p>';
  if(row.source_date)html+='<p class="hm-reference-line"><b>Publication date:</b> '+E(row.source_date)+'</p>';
  if(row.page_reference)html+='<p class="hm-reference-line"><b>Source locator:</b> '+E(row.page_reference)+'</p>';
  const url=row.source_reference||row.source_url||"";
  if(url)html+='<p class="hm-reference-line"><a target="_blank" rel="noopener" href="'+E(url)+'">Open official source</a></p>';
  return html;
 }
 const pages=[],seen=new Set();
 const addToken=function(value){
  const token=String(value==null?"":value).trim().replace(/[–—−]/g,"-").replace(/\s*-\s*/g,"-");
  if(!token)return;
  if(/^\d+(?:-\d+)?$/.test(token)&&!seen.has(token)){seen.add(token);pages.push(token);}
 };
 const addReferenceValue=function(value){
  if(Array.isArray(value)){value.forEach(addReferenceValue);return;}
  if(typeof value==="number"&&Number.isInteger(value)){addToken(value);return;}
  const raw=String(value==null?"":value).trim();
  if(!raw)return;
  const directList=raw.replace(/[–—−]/g,"-").match(/^\d+(?:\s*-\s*\d+)?(?:\s*[,;/]\s*\d+(?:\s*-\s*\d+)?)*$/);
  if(directList){raw.split(/[,;/]/).forEach(addToken);return;}
  const re=/(?:printed\s*)?(?:pages?(?:\s*\(s\))?|p{1,2}\.?)\s*(?:no\.?\s*)?(\d+(?:\s*[-–—]\s*\d+)?(?:\s*[,;/]\s*\d+(?:\s*[-–—]\s*\d+)?)*)/gi;
  for(const match of raw.matchAll(re))String(match[1]||"").split(/[,;/]/).forEach(addToken);
 };
 addReferenceValue(row.reference_pages);
 addReferenceValue(row.page_reference);
 addReferenceValue(row.book_reference);
 if(pages.length){
  const label=pages.length===1?"printed page":"printed pages";
  return '<p class="hm-reference-line"><b>'+referenceLabel+'</b> '+E(bookTitle)+' · '+label+' '+E(pages.join(", "))+'.</p>';
 }
 const locator=String(row.page_reference||"").trim();
 const fallback=String(row.book_reference||row.book_title||row.book_tag||"").trim();
 const detail=locator&&!/no\s+printed\s+page\s+number/i.test(locator)?locator:fallback;
 return '<p class="hm-reference-line"><b>'+referenceLabel+'</b> '+E(bookTitle)+(detail?' · '+E(detail):' · Printed page number not recorded.')+'</p>';
}
const priorCard=window.renderTestCard;
if(typeof priorCard==="function")window.renderTestCard=function(t){
 let h=priorCard(t);if(!isBook(t))return h;
 window.hmHandbookTests=window.hmHandbookTests||{};window.hmHandbookTests[t.id]=t;
 // Admins may preview Premium sets without being granted Prime membership.
 if(isAdmin&&t.access_tier==="premium"&&t.status!=="upcoming"){
  const locked='<button class="btn secondary" style="width:100%;margin-top:14px" onclick="primeInterest()">👑 Unlock Membership</button>';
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
 const t=(window.hmHandbookTests||{})[id];if(!t){alert("This Test Series set is not loaded. Refresh Test Series.");return;}
 const m=t.marking||{},count=Number(t.questions_count||t.question_count||75),ribbon=seriesRibbon(t);
 const presets='<option value="4,1">+4 / −1 · ICAR default</option><option value="1,0.25">+1 / −0.25</option><option value="1,0">+1 / 0</option><option value="custom">Custom marking</option>';
 setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button>'+
 '<div class="hm-series-head"><span class="hm-book-ribbon">'+(/MASTER TEST SERIES/i.test(ribbon)?"🍃 ":"✦ ")+E(ribbon)+(/MASTER TEST SERIES/i.test(ribbon)?"":" ✦")+'</span><span class="pill">'+E(t.series_group||"Horticulture")+' · SET '+E(t.set_number)+'</span></div>'+
 '<h2>'+E(t.title)+'</h2><p class="muted">Choose Exam/Practice mode, question count, timer, marking and shuffle settings.</p>'+
 '<div class="panel"><h3>Test mode</h3><label class="testrow hm-mode-label-active practice"><span><b>Practice Mode</b><small class="muted">Correct answer turns green; a wrong selection turns red with instant explanation and reference.</small></span><input type="radio" name="hm_mode" value="practice" checked onchange="updateHandbookModeNote()"></label>'+
 '<label class="testrow exam"><span><b>Exam Mode</b><small class="muted">Answers stay hidden while attempting. The full answer key and references appear after submission.</small></span><input type="radio" name="hm_mode" value="exam" onchange="updateHandbookModeNote()"></label><div id="hmModeNote" class="hm-mode-note practice" role="status" aria-live="polite">PRACTICE MODE selected — answers are shown after each response.</div></div>'+
 '<div class="panel"><h3>Number of questions</h3><select id="hmQuestionCount" class="field"><option value="all">All '+count+' questions</option><option value="30">30 questions · Random selection</option><option value="50">50 questions · Random selection</option></select>'+
 '<h3 style="margin-top:14px">Custom timer (minutes)</h3><input id="hmDuration" class="field" type="number" min="0" max="600" value="0"><small class="muted">Default: OFF · Enter minutes only when you want a timer.</small>'+
 '<h3 style="margin-top:14px">Marking scheme</h3><select id="hmMarkPreset" class="field" onchange="document.getElementById(&quot;hmCustomMarks&quot;).style.display=this.value===&quot;custom&quot;?&quot;grid&quot;:&quot;none&quot;">'+presets+'</select>'+
 '<div id="hmCustomMarks" class="formgrid" style="display:none;margin-top:10px"><label>Correct answer marks<input id="hmCorrectMarks" class="field" type="number" min="0" max="100" step="0.25" value="'+Number(m.correct==null?4:m.correct)+'"></label><label>Incorrect answer penalty<input id="hmWrongMarks" class="field" type="number" min="0" max="100" step="0.25" value="'+Number(m.incorrect==null?1:m.incorrect)+'"></label></div></div>'+
 '<div class="panel"><h3>Shuffle settings</h3><label class="testrow"><span><b>Shuffle questions</b><small class="muted">Randomise the order of selected questions.</small></span><input id="hmShuffleQuestions" type="checkbox"></label><label class="testrow"><span><b>Shuffle options</b><small class="muted">Randomise options while preserving the correct answer mapping.</small></span><input id="hmShuffleOptions" type="checkbox"></label></div>'+
 '<button class="btn" style="width:100%;margin-top:14px" onclick="startHandbookTest()">Start Test →</button>');
 window.hmSelectedTestId=id;
 window.updateHandbookModeNote();
};
window.updateHandbookModeNote=function(){
 const selected=(document.querySelector('input[name="hm_mode"]:checked')||{}).value||"practice";
 const note=document.getElementById("hmModeNote");
 document.querySelectorAll('input[name="hm_mode"]').forEach(function(input){const label=input.closest("label");if(label){label.classList.toggle("hm-mode-label-active",!!input.checked);label.classList.toggle("practice",!!input.checked&&input.value==="practice");label.classList.toggle("exam",!!input.checked&&input.value==="exam");}});if(note){note.textContent=selected==="practice"?"PRACTICE MODE selected — after each answer you will immediately see the correct option, explanation and reference.":"EXAM MODE selected — no answers are revealed while attempting; the full answer key, explanations and references appear only after all selected questions are submitted.";note.classList.toggle("practice",selected==="practice");note.classList.toggle("exam",selected==="exam");}
};
window.startHandbookTest=async function(){
 const id=window.hmSelectedTestId,t=(window.hmHandbookTests||{})[id];if(!t){alert("Select a Test Series set first.");return;}
 const mode=(document.querySelector('input[name="hm_mode"]:checked')||{}).value||"practice";
 const countChoice=document.getElementById("hmQuestionCount").value||"all";
 const count=countChoice==="all"?Number(t.questions_count||t.question_count||75):Number(countChoice);
 const rawDuration=document.getElementById("hmDuration").value;
 const duration=rawDuration===""?0:Number(rawDuration);
 const preset=document.getElementById("hmMarkPreset").value||"4,1";let positive=4,penalty=1;
 if(preset==="custom"){positive=Number(document.getElementById("hmCorrectMarks").value);penalty=Number(document.getElementById("hmWrongMarks").value);}
 else{const a=preset.split(",");positive=Number(a[0]);penalty=Number(a[1]);}
 const shuffleQuestions=!!document.getElementById("hmShuffleQuestions").checked,shuffleOptions=!!document.getElementById("hmShuffleOptions").checked;
 if(!Number.isInteger(count)||count<1||count>Number(t.questions_count||t.question_count||75)){alert("Choose a valid question count.");return;}
 if(!Number.isInteger(duration)||duration<0||duration>600){alert("Enter a time limit from 0 to 600 minutes (0 = Timer OFF).");return;}
 if(!Number.isFinite(positive)||!Number.isFinite(penalty)||positive<0||penalty<0||positive>100||penalty>100){alert("Enter valid marking values from 0 to 100.");return;}
 try{
  const d=await api("/api/mock/start",{test_id:id,mode:mode,question_count:count,duration_minutes:duration,marking:{correct:positive,incorrect:penalty},shuffle_questions:shuffleQuestions,shuffle_options:shuffleOptions});
  window.hmCurrentMode=mode;window.hmCurrentTestId=id;window.hmFeedbackById={};window.hmTimerDurationSeconds=duration*60;
  window.hmCurrentTestTitle=t.title||"Horticulture Test Series";window.hmCurrentSeriesRibbon=seriesRibbon(t);
  attemptId=d.attempt_id;questions=d.questions||[];answers={};current=0;deadline=Number(d.deadline||0);
  if(!questions.length){alert("No questions were returned for this set.");return;}
  renderQuestion();clearInterval(timer);if(deadline>0){timer=setInterval(updateTimer,1000);updateTimer();}
 }catch(e){if(e.message==="prime_membership_required")showPrimePlans();else alert(e.message||"Could not start this test.");}
};
function seriesCorrectIndexes(fb,options){
 if(!fb)return [];
 if(Array.isArray(fb.correct_indexes))return fb.correct_indexes.map(Number).filter(Number.isInteger);
 if(Number.isInteger(fb.correct_index))return [fb.correct_index];
 const raw=String(fb.correct_answer||fb.correct_option||"").trim();
 if(/^[A-D](?:\\s*[,/;]\\s*[A-D])*$/.test(raw.toUpperCase()))return raw.toUpperCase().match(/[A-D]/g).map(function(letter){return letter.charCodeAt(0)-65;});
 const normalized=raw.replace(/\\s+/g," ").trim().toLowerCase();
 const matched=(options||[]).map(function(option,index){return String(option||"").replace(/\\s+/g," ").trim().toLowerCase()===normalized?index:-1;}).filter(function(index){return index>=0;});
 return matched;
}
const priorRender=window.renderQuestion;
window.renderQuestion=function(){
 if(!window.hmCurrentMode)return priorRender();
 const q=questions[current];if(!q)return;
 const key=String(q.id==null?current:q.id),chosen=answers[key],practice=window.hmCurrentMode==="practice",fb=(window.hmFeedbackById||{})[key],pending=!!((window.hmAnswerPending||{})[key]);
 const correct=seriesCorrectIndexes(fb,q.options||[]);
 const selected=Array.isArray(chosen)?chosen.map(Number):(chosen===undefined?[]:[Number(chosen)]);
 const stem=typeof questionContentMarkup==="function"?questionContentMarkup(q):'<div class="qtext">'+E(q.question||q.text||"")+'</div>';
 const opts=(q.options||[]).map(function(o,i){
  let st="";
  if(fb&&correct.indexOf(i)>=0)st=' style="border-color:#58cf8c;background:#123c2a;color:#d9ffe9;box-shadow:inset 0 0 0 1px #58cf8c55"';
  else if(fb&&selected.indexOf(i)>=0)st=' style="border-color:#ef8c83;background:#3d2021;color:#ffe3e0;box-shadow:inset 0 0 0 1px #ef8c8355"';
  else if(!fb&&selected.indexOf(i)>=0)st=' style="border-color:#d9b965;background:#302a1b;color:#fff0bb"';
  const disabled=practice&&(!!fb||pending);
  return '<button class="option '+(selected.indexOf(i)>=0?"selected":"")+'"'+st+(disabled?' disabled':'')+' onclick="chooseAnswer('+current+','+i+')">'+String.fromCharCode(65+i)+'. '+E(o)+'</button>';
 }).join("");
 let feedback="";
 if(practice&&pending)feedback='<div class="panel hm-answer-feedback" style="margin-top:12px"><b>Checking answer…</b><p class="muted">Your response is being checked.</p></div>';
 else if(practice&&fb)feedback='<div class="panel hm-answer-feedback '+(fb.correct?'is-correct':'is-wrong')+'" style="margin-top:12px;border-color:'+(fb.correct?'#58cf8c':'#ef8c83')+'"><b>'+(fb.correct?'Correct answer ✓':'Incorrect answer')+'</b><p>Correct option: '+E(fb.correct_answer||correct.map(function(index){return q.options[index]||"";}).join(", ")||"")+'</p>'+
  (fb.explanation?'<p><b>Explanation:</b> '+E(fb.explanation)+'</p>':'')+hmReferenceHtml(fb)+'</div>';
 setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button><div class="hm-test-toolbar"><div class="hm-test-identity"><span class="hm-test-eyebrow">'+(practice?'PRACTICE MODE':'EXAM MODE')+' · TEST SERIES</span><strong title="'+E(window.hmCurrentTestTitle||"HORTICULTURE TEST SERIES")+'">'+E(window.hmCurrentTestTitle||"HORTICULTURE TEST SERIES")+'</strong><small>QUESTION '+(current+1)+' OF '+questions.length+'</small></div><div class="hm-test-clock-card" id="hmTimerCard"><div class="hm-timer-ring" id="hmTimerRing"></div><div class="hm-test-clock-copy"><span>TIME LEFT</span><b id="clock">--:--</b></div></div></div><div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div>'+
  '<div class="sub">QUESTION '+(current+1)+' OF '+questions.length+'</div>'+stem+opts+feedback+
  '<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?'disabled':'')+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?'Review':'Next →')+'</button></div>'+
  '<div class="section"><div class="sectionhead"><h2>Question palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map(function(x,i){const k=String(x.id==null?i:x.id);return '<button class="pal '+(answers[k]!==undefined?'done ':'')+(i===current?'current':'')+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>';}).join("")+'</div></div>'+
  '<button class="btn" style="width:100%" onclick="submitTest(true)">Submit test</button>');
};
const priorChoose=window.chooseAnswer;
window.chooseAnswer=async function(i,a){
 if(!window.hmCurrentMode)return priorChoose(i,a);
 const q=questions[i],key=String(q.id==null?i:q.id),practice=window.hmCurrentMode==="practice";if(practice&&answers[key]!==undefined)return;
 answers[key]=a;window.hmAnswerPending=window.hmAnswerPending||{};if(practice)window.hmAnswerPending[key]=true;renderQuestion();
 try{const r=await api("/api/mock/answer",{attempt_id:attemptId,question_id:key,answer:a});if(practice){window.hmFeedbackById=window.hmFeedbackById||{};window.hmFeedbackById[key]=r;}}
 catch(e){delete answers[key];alert(e.message||"Could not save the answer.");}
 finally{if(window.hmAnswerPending)delete window.hmAnswerPending[key];renderQuestion();}
};
const priorSubmit=window.submitTest;
window.submitTest=async function(confirmIt){
 if(!window.hmCurrentMode)return priorSubmit(confirmIt);if(confirmIt&&!confirm("Submit this test? The full answer key and explanations will appear after submission."))return;
 clearInterval(timer);
 try{
  const d=await api("/api/mock/submit",{attempt_id:attemptId}),r=d.result||{},review=Array.isArray(d.answer_review)?d.answer_review:(Array.isArray(r.answer_review)?r.answer_review:[]);
  const reviewHtml=review.map(function(q,i){
   const selected=Array.isArray(q.user_answer)?q.user_answer:(q.user_answer==null?[]:[q.user_answer]);
   const correct=seriesCorrectIndexes(q,q.options||[]);
   const opts=(q.options||[]).map(function(o,j){const style=correct.indexOf(j)>=0?'background:#123c2a;border:1px solid #58cf8c;color:#d9ffe9':(selected.includes(j)?'background:#3d2021;border:1px solid #ef8c83;color:#ffe3e0':'');return '<div style="padding:5px 8px;border-radius:7px;'+style+'">'+String.fromCharCode(65+j)+'. '+E(o)+'</div>';}).join("");
   return '<div class="panel" style="margin:10px 0"><b>Q'+(i+1)+(q.is_correct?' · Correct ✓':(q.user_answer==null?' · Unattempted':' · Review'))+'</b>'+questionContentMarkup(q)+opts+
    '<p><b>Correct answer:</b> '+E(q.correct_answer||"")+'</p>'+(q.explanation?'<p><b>Explanation:</b> '+E(q.explanation)+'</p>':'')+
    hmReferenceHtml(q)+'</div>';
  }).join("");
  const mode=window.hmCurrentMode;
  setPage('<button class="back" onclick="showTests(&quot;test_series&quot;)">← Test Series</button><div class="hm-series-head"><span class="hm-book-ribbon">✦ '+E(window.hmCurrentSeriesRibbon||"HANDBOOK OF HORTICULTURE")+' ✦</span><span class="pill">'+(mode==="practice"?"PRACTICE MODE":"EXAM MODE")+'</span></div>'+
   '<div class="hero"><div class="eyebrow">Test completed</div><h1>Your result is ready</h1><div style="font-size:38px;color:var(--gold);font-weight:900;margin:15px 0">'+Number(r.percentage||0).toFixed(1)+'%</div><p>Score '+E(r.score)+' / '+E(r.maximum)+'</p></div>'+
   '<div class="stats"><div class="stat"><b>'+E(r.correct)+'</b><span>Correct</span></div><div class="stat"><b>'+E(r.incorrect)+'</b><span>Incorrect</span></div><div class="stat"><b>'+E(r.unattempted)+'</b><span>Unattempted</span></div></div>'+
   '<div class="section"><h2>Answer key & explanations</h2>'+reviewHtml+'</div><button class="btn" style="width:100%;margin-top:18px" onclick="showTests(&quot;test_series&quot;)">Back to Test Series</button>');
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
  const clock=document.getElementById("clock"),ring=document.getElementById("hmTimerRing"),card=document.getElementById("hmTimerCard");
  if(!deadline||Number(deadline)<=0){if(clock)clock.textContent="Timer OFF";if(card)card.classList.add("timer-off");return;}
  const seconds=Math.max(0,Number(deadline)-Math.floor(Date.now()/1000)),total=Math.max(1,Number(window.hmTimerDurationSeconds)||seconds||1);
  const progress=Math.max(0,Math.min(100,seconds/total*100));
  if(clock)clock.textContent=formatClock(seconds);if(ring)ring.style.setProperty("--hm-progress",progress.toFixed(2)+"%");
  if(card){card.classList.remove("timer-off");card.classList.toggle("urgent",seconds<=300);card.classList.toggle("warning",seconds<=900&&seconds>300);}
  if(seconds<=0){clearInterval(timer);if(typeof window.submitTest==="function")window.submitTest(false);}
 };
 const previousRender=window.renderQuestion;
 window.renderQuestion=function(){
  if(typeof previousRender==="function")previousRender();if(!window.hmCurrentMode)return;
  const clock=document.getElementById("clock");
  if(clock){const toolbar=clock.closest(".testrow")||clock.parentElement,mode=window.hmCurrentMode==="practice"?"PRACTICE MODE":"EXAM MODE";toolbar.className="hm-test-toolbar";
   toolbar.innerHTML='<div class="hm-test-state"><span class="hm-test-state-dot"></span><div>'+mode+'<small>'+E(window.hmCurrentSeriesRibbon||"TEST SERIES")+'</small></div></div><div class="hm-countdown" id="hmTimerCard"><div class="hm-timer-ring" id="hmTimerRing"></div><div class="hm-timer-copy"><span>TIME REMAINING</span><b id="clock">--:--</b></div></div>';}
  window.updateTimer();
 };
})();
