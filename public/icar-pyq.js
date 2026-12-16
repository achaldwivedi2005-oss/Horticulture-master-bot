/* ICAR Ph.D. JRF/SRF Previous Year Question Papers — GitHub static bank */
(function(){
"use strict";
const E=function(v){return typeof esc==="function"?esc(String(v==null?"":v)):String(v==null?"":v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));};
const icarQuestionStyles=document.createElement("style");
icarQuestionStyles.id="hmIcarQuestionStyles";
icarQuestionStyles.textContent=[
 ".hm-icar-match{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:10px;margin:14px 0}",
 ".hm-icar-match-col{min-width:0;border:1px solid #d6ad4870;border-radius:13px;overflow:hidden;background:linear-gradient(145deg,#182c20,#101c16)}",
 ".hm-icar-match-title{padding:10px 11px;background:#263c2b;color:#ffe49a;font-weight:900;font-size:13px;border-bottom:1px solid #d6ad4844}",
 ".hm-icar-match-row{display:grid;grid-template-columns:25px minmax(0,1fr);gap:6px;padding:10px 9px;border-bottom:1px solid #ffffff18;font-size:13px;line-height:1.45;overflow-wrap:anywhere}",
 ".hm-icar-match-row:last-child{border-bottom:0}.hm-icar-match-label{color:#f4d78a;font-weight:900}",
 ".hm-icar-statement{margin:10px 0;padding:12px;border:1px solid #547b5f;border-left:4px solid #d7b45b;border-radius:12px;background:#12271b;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere}",
 ".hm-icar-statement b{display:block;color:#ffe49a;font-size:11px;letter-spacing:.08em;margin-bottom:5px}",
 ".hm-icar-question-prompt{font-size:14px;line-height:1.5;color:#e6f0e8;margin:10px 0}",
 ".option.hm-icar-feedback-option{position:relative;transition:background .22s ease,border-color .22s ease,box-shadow .22s ease,color .22s ease;transform-origin:center}",
 ".option.hm-icar-feedback-correct{border:1.5px solid #4ade80!important;background:linear-gradient(135deg,#123b27,#1d613b)!important;color:#f2fff5!important;box-shadow:0 0 0 1px #4ade8040,0 0 17px #22c55e30;animation:hm-icar-correct-pulse .52s cubic-bezier(.2,.75,.3,1) both}",
 ".option.hm-icar-feedback-wrong{border:1.5px solid #fb7185!important;background:linear-gradient(135deg,#451b24,#762b36)!important;color:#fff3f4!important;box-shadow:0 0 0 1px #fb718540,0 0 17px #ef444430;animation:hm-icar-wrong-shake .42s ease both}",
 ".option.hm-icar-feedback-neutral{border:1.5px solid #64748b!important;background:linear-gradient(135deg,#202938,#303b4a)!important;color:#f1f5f9!important}",
 ".hm-icar-feedback-panel{margin-top:12px;padding:13px;border:1px solid #526579;border-radius:14px;background:#111d18;line-height:1.5}",
 ".hm-icar-feedback-panel.is-correct{border-color:#4ade80;background:linear-gradient(135deg,#102f20,#14271c);box-shadow:0 0 14px #22c55e18}",
 ".hm-icar-feedback-panel.is-wrong{border-color:#fb7185;background:linear-gradient(135deg,#351820,#24151b);box-shadow:0 0 14px #ef444418}",
 ".hm-icar-feedback-panel.is-unscored{border-color:#94a3b8;background:#202938}",
 ".hm-icar-feedback-title{display:flex;align-items:center;gap:8px;font-weight:900;margin-bottom:7px}",
 ".hm-icar-feedback-panel.is-correct .hm-icar-feedback-title{color:#86efac}",
 ".hm-icar-feedback-panel.is-wrong .hm-icar-feedback-title{color:#fda4af}",
 ".hm-icar-feedback-panel.is-unscored .hm-icar-feedback-title{color:#cbd5e1}",
 ".hm-icar-review-option{padding:9px 11px;border:1px solid #3d4a57;border-radius:10px;margin:7px 0;background:#19212d;color:#e8edf4;line-height:1.45;transition:background .2s,border-color .2s}",
 ".hm-icar-review-option.is-correct{border:1.5px solid #4ade80;background:linear-gradient(135deg,#123b27,#1d613b);color:#f2fff5;box-shadow:0 0 12px #22c55e25}",
 ".hm-icar-review-option.is-wrong{border:1.5px solid #fb7185;background:linear-gradient(135deg,#451b24,#762b36);color:#fff3f4;box-shadow:0 0 12px #ef444425}",
 ".hm-icar-review-option.is-unscored{border-color:#64748b;background:#202938;color:#e2e8f0}",
 ".hm-icar-review-status{display:inline-flex;align-items:center;gap:6px;padding:4px 9px;border-radius:99px;font-size:12px;font-weight:900;border:1px solid #526579;background:#202938;color:#cbd5e1}",
 ".hm-icar-review-status.is-correct{border-color:#4ade80;background:#123b27;color:#86efac}",
 ".hm-icar-review-status.is-wrong{border-color:#fb7185;background:#451b24;color:#fda4af}",
 "@keyframes hm-icar-correct-pulse{0%{transform:scale(.985);box-shadow:0 0 0 0 #4ade8000}55%{transform:scale(1.012);box-shadow:0 0 0 5px #4ade8025,0 0 22px #22c55e55}100%{transform:scale(1);box-shadow:0 0 0 1px #4ade8040,0 0 17px #22c55e30}}",
 "@keyframes hm-icar-wrong-shake{0%,100%{transform:translateX(0)}20%,60%{transform:translateX(-3px)}40%,80%{transform:translateX(3px)}}",
 "@media(prefers-reduced-motion:reduce){.option.hm-icar-feedback-correct,.option.hm-icar-feedback-wrong{animation:none!important;transition:none!important}}",
 "@media(max-width:360px){.hm-icar-match{gap:6px}.hm-icar-match-row{grid-template-columns:21px minmax(0,1fr);padding:8px 6px;font-size:12px}.hm-icar-match-title{padding:8px 7px;font-size:12px}}"
].join("");
if(!document.getElementById(icarQuestionStyles.id))document.head.appendChild(icarQuestionStyles);
function icarStripQuestionPrompt(value){
 return String(value||"").replace(/\r/g,"").replace(/(?:\n|\s)*(?:In light of the above statements?|In the light of the above statements?|Choose the correct answer|Choose the most appropriate answer|In light of the following statements?).*$/is,"").trim();
}
function icarQuestionMarkup(q){
 q=q||{};
 const raw=String(q.question||q.text||"").replace(/\r/g,"").trim();
 const family=String(q.format_family||"").toLowerCase();
 const promptHtml=function(value){return value?'<div class="hm-icar-question-prompt">'+E(value)+'</div>':"";};
 if(family==="matching"||((q.list1||[]).length&&(q.list2||[]).length)){
  const clean=function(rows,allowed){
   const byLabel={};
   (Array.isArray(rows)?rows:[]).forEach(function(row){
    if(!row)return;
    const label=String(row.label||row.key||"").trim().toUpperCase();
    const text=String(row.text||row.value||"").replace(/\s+/g," ").trim();
    if(!allowed.includes(label)||!text)return;
    byLabel[label]={label:label,text:text};
   });
   return allowed.filter(function(label){return !!byLabel[label];}).map(function(label){return byLabel[label];});
  };
  const left=clean(q.list1,["A","B","C","D","E","F"]);
  const right=clean(q.list2,["I","II","III","IV","V","VI"]);
  const prompt=raw.replace(/(?:^|\n)\s*(?:List\s*[- ]?I\b|\(?A\)?[.)]\s).*/is,"").trim();
  const col=function(title,rows){
   return '<div class="hm-icar-match-col"><div class="hm-icar-match-title">'+E(title)+'</div>'+
    rows.map(function(row){return '<div class="hm-icar-match-row"><span class="hm-icar-match-label">'+E(row.label)+'.</span><span>'+E(row.text)+'</span></div>';}).join("")+'</div>';
  };
  if(left.length&&right.length){
   return promptHtml(prompt||"Match the items in List I with the corresponding items in List II.")+
    '<div class="hm-icar-match">'+col(q.list1_title||"List I",left)+col(q.list2_title||"List II",right)+'</div>';
  }
 }
 if(family==="assertion_reason"){
  const aRe=/Assertion\s*(?:\(\s*A\s*\)|A)\s*[:.)]?\s*/i;
  const rRe=/Reason\s*(?:\(\s*R\s*\)|R)\s*[:.)]?\s*/i;
  const a=raw.match(aRe);
  const r=a?new RegExp(rRe.source,"i").exec(raw.slice(a.index+a[0].length)):null;
  if(a&&r){
   const aStart=a.index+a[0].length,rStart=aStart+r.index,rEnd=rStart+r[0].length;
   const intro=raw.slice(0,a.index).replace(/labelled as reason\s*\(?R\)?/ig,"").replace(/^Reason\s*R\s*/i,"").trim();
   const assertion=icarStripQuestionPrompt(raw.slice(aStart,rStart));
   const reason=icarStripQuestionPrompt(raw.slice(rEnd));
   return promptHtml(intro)+
    '<div class="hm-icar-statement"><b>ASSERTION (A)</b>'+E(assertion)+'</div>'+
    '<div class="hm-icar-statement"><b>REASON (R)</b>'+E(reason)+'</div>';
  }
 }
 if(family==="statement_pair"||family==="statement_combination"){
  const statementRe=/Statement\s*\(?([IVX]+|[A-Z])\)?\s*[:.)]\s*/gi;
  const statements=[];let m;const matches=[];
  while((m=statementRe.exec(raw))!==null)matches.push({index:m.index,end:statementRe.lastIndex,label:m[1].toUpperCase()});
  if(matches.length>=2){
   const intro=raw.slice(0,matches[0].index).trim();
   matches.forEach(function(item,i){
    const end=i+1<matches.length?matches[i+1].index:raw.length;
    const value=icarStripQuestionPrompt(raw.slice(item.end,end));
    if(value)statements.push({label:item.label,value:value});
   });
   if(statements.length){
    return promptHtml(intro)+statements.map(function(item){
     return '<div class="hm-icar-statement"><b>STATEMENT '+E(item.label)+'</b>'+E(item.value)+'</div>';
    }).join("");
   }
  }
  if(family==="statement_combination"){
   const lines=raw.split("\n"),items=[],intro=[];
   lines.forEach(function(line){
    const match=line.match(/^\s*(?:\(([A-D])\)|([A-D])[.)])\s*(.+)$/);
    if(match)items.push({label:(match[1]||match[2]).toUpperCase(),value:icarStripQuestionPrompt(match[3].trim())});
    else if(!items.length)intro.push(line.trim());
    else if(line.trim()&&items.length)items[items.length-1].value+=" "+line.trim();
   });
   if(items.length>=2){
    return promptHtml(icarStripQuestionPrompt(intro.join(" "))) + items.map(function(item){
     return '<div class="hm-icar-statement"><b>STATEMENT '+E(item.label)+'</b>'+E(icarStripQuestionPrompt(item.value))+'</div>';
    }).join("");
   }
  }
 }
 return '<div class="qtext" style="white-space:pre-line">'+E(raw)+'</div>';
}

const backToFolder=function(){window.hmCurrentMode=null;window.hmCurrentTestId=null;showIcarPyqFolder();};
window.hmIcarPyqCatalog=null;
window.hmIcarPyqTests={};
window.showPYQ=function(){
 window.hmCurrentMode=null;window.hmCurrentTestId=null;window.hmCurrentBrand=null;window.hmFeedbackById={};
 navActive(1);
 setPage('<button class="back" onclick="showPractice()">← Practice Hub</button>'+
  '<div class="sectionhead"><h2>📜 Previous Year Questions</h2><span class="pill">Horticulture Master</span></div>'+
  '<div class="panel" style="border:1px solid #d6ad48;background:linear-gradient(145deg,#2c2615,#13251b);cursor:pointer" onclick="showIcarPyqFolder()">'+
   '<div class="testrow"><b style="color:#ffe49a">♛ ICAR Ph.D. JRF/SRF</b><span class="prime-tag">PRIME</span></div>'+
   '<h2 style="margin:8px 0">ICAR Ph.D. Previous Year Papers</h2>'+
   '<p class="muted">Vegetable Science · Fruit Science · Floriculture</p>'+
   '<p class="muted">2020–2024 · 15 papers · 1,800 questions</p><button class="btn" style="width:100%">Open Prime Folder →</button></div>'+
  '<div class="panel" style="margin-top:12px;cursor:pointer" onclick="showIcarPgPYQ()">'+
   '<b>📘 ICAR PG</b><p class="muted">Existing ICAR PG question collection</p><button class="btn secondary" style="width:100%">Open ICAR PG →</button></div>'+
  '<div class="panel" style="margin-top:12px;cursor:pointer" onclick="showOtherPYQ()"><b>📚 Other Previous Year Questions</b><p class="muted">ASRB NET and other existing question collections</p><button class="btn secondary" style="width:100%">Open other PYQs →</button></div>');
};
window.showIcarPgPYQ=function(){
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button><h2>📘 ICAR PG</h2>'+
  '<p class="muted">Existing ICAR PG question collection. This folder is kept separate from ICAR Ph.D. JRF/SRF.</p>'+
  '<select id="pyqexam" class="field"><option value="">All exams</option><option>ICAR JRF</option><option>ICAR SRF</option><option>ASRB NET</option></select>'+
  '<select id="pyqyear" class="field"><option value="">All years</option>'+Array.from({length:15},(_,i)=>'<option>'+(2026-i)+'</option>').join("")+'</select>'+
  '<button class="btn" style="width:100%" onclick="loadPYQ()">Find questions</button>');
};
window.showOtherPYQ=function(){window.showIcarPgPYQ();};
window.showIcarPyqFolder=async function(){
 window.hmCurrentMode=null;window.hmCurrentTestId=null;window.hmCurrentBrand=null;window.hmFeedbackById={};
 window.hmIcarPyqCurrentFolder="";
 navActive(1);
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button>'+
  '<div class="sectionhead"><h2>♛ ICAR Ph.D. Previous Year Papers</h2><span class="prime-tag">PRIME ONLY</span></div>'+
  '<p class="muted">Select your exam folder. Both folders use the available JRF/SRF source-paper collection.</p>'+
  '<div class="hero"><div class="eyebrow">Horticulture Master Prime</div><h2>15 Papers · 1,800 Questions</h2><p>2020–2024 · 3 Subjects · 120 Questions per Paper · 120 Minutes</p></div>'+
  '<div id="icarPyqFolderContent"><div class="panel">Loading ICAR papers…</div></div>');
 try{
  const catalog=await api("/api/icar-pyq/catalog");
  window.hmIcarPyqCatalog=catalog;
  const tests=catalog.tests||[];
  const el=document.getElementById("icarPyqFolderContent");if(!el)return;
  const folderStyle='text-align:left;min-height:148px;padding:17px;border:1px solid #e7c66d;background:linear-gradient(145deg,#3b3018 0%,#1b2b20 58%,#101b16 100%);box-shadow:inset 0 1px 0 #fff3c455,0 8px 22px #0005;border-radius:17px;color:#fff4d3;';
  const folderCard=function(kind,title,subtitle){
   const count=tests.length;
   return '<button class="panel" style="'+folderStyle+'" onclick="openIcarPyqExamFolder(\''+kind+'\')">'+
    '<div class="testrow"><span style="font-size:21px;color:#ffe49a;font-weight:950">♛</span><span class="prime-tag">PRIME</span></div>'+
    '<h2 style="margin:10px 0 5px;color:#ffe49a;font-size:20px">'+E(title)+'</h2>'+
    '<div style="color:#f5e8c4;font-size:12px;font-weight:700">'+E(subtitle)+'</div>'+
    '<div style="margin-top:13px;padding-top:10px;border-top:1px solid #d6ad4866;color:#ffe49a;font-weight:900">'+E(count)+' Papers · 2020–2024 →</div></button>';
  };
  el.innerHTML='<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:12px">'+
   folderCard("jrf","ICAR JRF","Previous Year Question Papers")+
   folderCard("srf","ICAR SRF","Subject-wise Previous Year Papers")+
   '</div><div class="panel" style="margin-top:12px;border:1px solid #d6ad4866;background:linear-gradient(145deg,#1a2a1e,#111b16);color:#d8e5d8;font-size:12px;line-height:1.55"><b style="color:#ffe49a">Paper source note</b><br>Available source catalog identifies these papers jointly as ICAR Ph.D. JRF/SRF. The two folders organise the same verified source-paper collection for easier access; they do not represent two separately documented question sets.</div>';
 }catch(e){const el=document.getElementById("icarPyqFolderContent");if(el)el.innerHTML='<div class="panel">Unable to load ICAR papers: '+E(e.message)+'</div>';}
};
window.openIcarPyqExamFolder=async function(kind){
 const exam=String(kind||"jrf").toLowerCase()==="srf"?"SRF":"JRF";
 let catalog=window.hmIcarPyqCatalog;
 try{
  if(!catalog||!Array.isArray(catalog.tests)){
   catalog=await api("/api/icar-pyq/catalog");
   window.hmIcarPyqCatalog=catalog;
  }
  const tests=(catalog.tests||[]).slice().sort(function(a,b){
   if(exam==="SRF"){
    const subjectOrder=String(a.subject||"").localeCompare(String(b.subject||""));
    return subjectOrder||Number(a.year)-Number(b.year);
   }
   return Number(a.year)-Number(b.year)||String(a.subject||"").localeCompare(String(b.subject||""));
  });
  window.hmIcarPyqCurrentFolder=exam.toLowerCase();
  tests.forEach(function(t){window.hmIcarPyqTests[t.test_id]=t;});
  const cards=tests.map(function(t){
   const subject=String(t.subject||"Horticulture").trim();
   const year=String(t.year||"Year not listed").trim();
   const heading=exam==="SRF"?"ICAR SRF · "+subject+" · "+year:"ICAR JRF · "+year;
   return '<button class="panel" style="text-align:left;min-width:0;padding:14px;border:1px solid #d6ad48;background:linear-gradient(145deg,#352b18 0%,#1b2d21 60%,#111c16 100%);box-shadow:inset 0 1px 0 #fff3c433,0 6px 16px #0004;border-radius:15px;color:#f8f1df" data-id="'+E(t.test_id)+'" onclick="configureIcarPyqTest(this.dataset.id)">'+
    '<div class="testrow"><b style="color:#ffe49a;font-size:14px;line-height:1.35">'+E(heading)+'</b><span style="color:#ffe49a">♛</span></div>'+
    '<div class="sub" style="margin-top:8px;color:#e6d6ad;font-weight:800">'+E(subject)+'</div>'+
    '<div class="sub" style="color:#d6c9a8">'+E(t.question_count||120)+' Questions · '+E(t.duration_minutes||120)+' Minutes</div>'+
    '<div class="sub" style="color:#d6c9a8">+4 / −1 · Previous Year Paper</div>'+
    '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #d6ad4855;color:#ffe49a;font-weight:900">Open Paper →</div></button>';
  }).join("");
  setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR JRF / SRF Folders</button>'+
   '<div class="sectionhead"><h2 style="color:#ffe49a">♛ ICAR '+exam+'</h2><span class="prime-tag">PRIME ONLY</span></div>'+
   '<p class="muted">'+(exam==="SRF"?"Subject-wise papers with year clearly shown on every card.":"All available JRF/SRF source papers organised by year.")+'</p>'+
   '<div class="hero" style="border:1px solid #d6ad48;background:linear-gradient(145deg,#3b3018,#18271c)"><div class="eyebrow">ICAR '+exam+' · PREVIOUS YEARS</div><h2>'+tests.length+' Papers</h2><p>2020–2024 · 120 Questions · 120 Minutes per full paper</p></div>'+
   (cards?'<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px">'+cards+'</div>':'<div class="panel">No papers are listed in this folder yet.</div>')+
   '<div class="panel" style="margin-top:12px;border:1px solid #d6ad4866;background:#16251b;font-size:12px;color:#d8e5d8">Source records are labelled ICAR Ph.D. JRF/SRF. These cards keep the original paper content and IDs unchanged.</div>');
 }catch(e){setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR JRF / SRF Folders</button><div class="panel">Unable to load papers: '+E(e.message)+'</div>');}
};
window.configureIcarPyqTest=function(testId){
 const t=(window.hmIcarPyqTests||{})[testId];if(!t){alert("Paper details are unavailable. Reopen the ICAR folder.");return;}
 window.hmIcarPyqSelectedTestId=testId;
 const exam=String(window.hmIcarPyqCurrentFolder||"jrf").toUpperCase()==="SRF"?"SRF":"JRF";
 const subject=String(t.subject||"Horticulture");
 const year=String(t.year||"");
 const displayTitle=exam==="SRF"?"ICAR SRF · "+subject+" · "+year:"ICAR JRF · "+year+" · "+subject;
 setPage('<button class="back" onclick="openIcarPyqExamFolder(window.hmIcarPyqCurrentFolder)">← ICAR '+exam+'</button>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ HORTICULTURE MASTER ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
  '<h2>'+E(displayTitle)+'</h2><p class="muted">120 original questions · Source Question IDs retained · +4 / −1 marking</p>'+
  '<div class="panel"><h3>Choose Test Mode</h3>'+
   '<label class="testrow"><span><b>Exam Mode</b><small class="muted">No answers are shown while attempting. Answer key and review appear after submission.</small></span><input type="radio" name="icarMode" value="exam" checked></label>'+
   '<label class="testrow"><span><b>Practice Mode</b><small class="muted">See the answer and source reference immediately after each response.</small></span><input type="radio" name="icarMode" value="practice"></label></div>'+
  '<div class="panel"><h3>Number of Questions</h3><select id="icarCount" class="field"><option value="120">Full Paper · 120 Questions</option><option value="60">60 Questions · Random Selection</option><option value="30">30 Questions · Random Selection</option></select>'+
   '<h3 style="margin-top:14px">Time Limit (minutes)</h3><input id="icarDuration" class="field" type="number" min="1" max="600" value="120">'+
   '<h3 style="margin-top:14px">Marking Scheme</h3><select id="icarMarking" class="field"><option value="4,1">+4 / −1 · ICAR Pattern</option><option value="1,0.25">+1 / −0.25</option><option value="1,0">+1 / 0</option></select></div>'+
  '<div class="panel"><b>♛ Prime Member Access</b><p class="muted">This complete paper is available to Horticulture Master Prime Members.</p></div>'+
  '<button class="btn" style="width:100%" onclick="startIcarPyqTest()">Start Test →</button>');
};
window.startIcarPyqTest=async function(){
 const id=window.hmIcarPyqSelectedTestId,t=(window.hmIcarPyqTests||{})[id];if(!t){alert("Select an ICAR paper first.");return;}
 const mode=(document.querySelector('input[name="icarMode"]:checked')||{}).value||"exam";
 const count=Number(document.getElementById("icarCount")?.value||120),duration=Number(document.getElementById("icarDuration")?.value||120);
 const marks=(document.getElementById("icarMarking")?.value||"4,1").split(",");
 const positive=Number(marks[0]),negative=Number(marks[1]);
 if(!Number.isInteger(duration)||duration<1||duration>600){alert("Enter a time limit from 1 to 600 minutes.");return;}
 try{
  const d=await api("/api/mock/start",{test_id:id,mode:mode,question_count:count,duration_minutes:duration,marking:{correct:positive,incorrect:negative},shuffle_questions:count<120});
  window.hmCurrentMode=mode;window.hmCurrentTestId=id;window.hmFeedbackById={};window.hmTimerDurationSeconds=duration*60;
  const activeExam=String(window.hmIcarPyqCurrentFolder||"jrf").toUpperCase()==="SRF"?"SRF":"JRF";
  window.hmCurrentBrand="ICAR Ph.D. "+activeExam+" · "+String(t.subject||"")+" · "+String(t.year||"")+" · HORTICULTURE MASTER";
  window.hmCurrentBackFn="openIcarPyqExamFolder(window.hmIcarPyqCurrentFolder)";window.hmCurrentBackLabel="ICAR "+activeExam;
  attemptId=d.attempt_id;questions=d.questions||[];answers={};current=0;deadline=d.deadline;
  if(!questions.length){alert("No questions were returned for this paper.");return;}
  renderQuestion();clearInterval(timer);timer=setInterval(updateTimer,1000);updateTimer();
 }catch(e){if(e.message==="prime_membership_required"||e.message==="premium_required")showPrimePlans();else alert(e.message||"Could not start this ICAR paper.");}
};
const priorRender=window.renderQuestion;
window.renderQuestion=function(){
 if(!String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__"))return priorRender();
 const q=questions[current];if(!q)return;
 const key=String(q.id==null?current:q.id),chosen=answers[key],practice=window.hmCurrentMode==="practice",fb=(window.hmFeedbackById||{})[key];
 const sourceId=q.source_question_id||q.id||"",source=q.source_reference||("Horticulture Master, Question ID: "+sourceId);
 const scoredFeedback=!!(fb&&fb.is_scored!==false&&fb.correct!==null&&Number.isInteger(fb.correct_index));
 const unscoredFeedback=!!(fb&&(fb.is_scored===false||fb.correct===null));
 const opts=(q.options||[]).map((o,i)=>{
  const isCorrect=!!(scoredFeedback&&fb.correct_index===i);
  const isWrong=!!(scoredFeedback&&fb.correct===false&&Number(chosen)===i&&!isCorrect);
  const isNeutral=!!(unscoredFeedback&&Number(chosen)===i);
  const feedbackClass=isCorrect?" hm-icar-feedback-correct":(isWrong?" hm-icar-feedback-wrong":(isNeutral?" hm-icar-feedback-neutral":""));
  const classes="option"+(String(chosen)===String(i)?" selected":"")+(fb?" hm-icar-feedback-option":"")+feedbackClass;
  return '<button class="'+classes+'"'+(practice&&chosen!==undefined?' disabled':'')+' onclick="chooseAnswer('+current+','+i+')">'+String.fromCharCode(65+i)+'. '+E(o)+'</button>';
 }).join("");
 let feedback="";
 if(practice&&fb){
  const state=unscoredFeedback?"is-unscored":(fb.correct?"is-correct":"is-wrong");
  const title=unscoredFeedback?"Not scored":(fb.correct?"Correct answer ✓":"Incorrect answer");
  const correctOption=Number.isInteger(fb.correct_index)&&q.options&&q.options[fb.correct_index]!==undefined?E(q.options[fb.correct_index]):"";
  feedback='<div class="hm-icar-feedback-panel '+state+'"><div class="hm-icar-feedback-title">'+title+'</div>'+
   (unscoredFeedback?'':('<p><b>Correct option:</b> '+E(fb.correct_answer||"")+(correctOption?' — '+correctOption:'')+'</p>'))+
   (fb.explanation?'<p><b>Explanation:</b> '+E(fb.explanation)+'</p>':'')+
   '<p class="sub"><b>Source:</b> '+E(fb.source_reference||source)+'</p>'+(fb.source_answer_note?'<p class="sub">'+E(fb.source_answer_note)+'</p>':'')+'</div>';
 }
 const stem=icarQuestionMarkup(q);
 const secondsLeft=deadline>0?Math.max(0,Number(deadline)-Math.floor(Date.now()/1000)):0;
 const clockText=deadline>0?formatHMClock(secondsLeft):"Timer OFF";
 setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. JRF/SRF</button>'+
  '<div class="hm-test-toolbar" id="hmTestToolbar"><div class="hm-test-identity"><span class="hm-test-eyebrow">'+(practice?'PRACTICE MODE':'EXAM MODE')+'</span><strong>ICAR Ph.D. JRF/SRF</strong><small>QUESTION '+(current+1)+' OF '+questions.length+'</small></div><div class="hm-test-clock-card" id="hmTimerCard"><div class="hm-timer-ring" id="hmTimerRing"></div><div class="hm-test-clock-copy"><span>TIME LEFT</span><b id="clock">'+E(clockText)+'</b></div></div></div>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ ICAR PH.D. JRF/SRF ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
  '<div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div>'+
  '<div class="sub">QUESTION '+(current+1)+' OF '+questions.length+' · QUESTION ID '+E(sourceId)+'</div>'+stem+opts+feedback+
  '<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?'disabled':'')+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?'Review':'Next →')+'</button></div>'+
  '<div class="section"><div class="sectionhead"><h2>Question Palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map((x,i)=>'<button class="pal '+(answers[String(x.id??i)]!==undefined?'done ':'')+(i===current?'current':'')+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>').join("")+'</div></div>'+
  '<button class="btn" style="width:100%" onclick="submitTest(true)">Submit Test</button>');
 updateTimer();
};
const priorChoose=window.chooseAnswer;
window.chooseAnswer=async function(i,a){
 if(!String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__"))return priorChoose(i,a);
 const q=questions[i],key=String(q.id==null?i:q.id),practice=window.hmCurrentMode==="practice";
 if(practice&&answers[key]!==undefined)return;
 answers[key]=a;
 try{const r=await api("/api/mock/answer",{attempt_id:attemptId,question_id:key,answer:a});if(practice){window.hmFeedbackById=window.hmFeedbackById||{};window.hmFeedbackById[key]=r;}}
 catch(e){alert(e.message||"Could not save your answer.");}
 renderQuestion();
};
const priorSubmit=window.submitTest;
window.submitTest=async function(confirmIt){
 if(!String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__"))return priorSubmit(confirmIt);
 if(window.hmTestSubmitting)return;
 if(confirmIt&&!confirm("Submit this ICAR paper? The full answer key will be shown after submission."))return;
 window.hmTestSubmitting=true;
 clearInterval(timer);
 try{
  const d=await api("/api/mock/submit",{attempt_id:attemptId}),r=d.result||{},review=r.answer_review||[];
  const cards=review.map((q,i)=>{
   const unscored=q.scoring_status==="unscored"||q.is_correct===null;
   const opts=(q.options||[]).map((o,j)=>{
    const right=!unscored&&Number.isInteger(q.correct_index)&&q.correct_index===j;
    const picked=q.user_answer!==null&&q.user_answer!==undefined&&(Array.isArray(q.user_answer)?q.user_answer.includes(j):Number(q.user_answer)===j);
    const wrong=!unscored&&q.is_correct===false&&picked&&!right;
    const state=unscored?(picked?" is-unscored":""):(right?" is-correct":(wrong?" is-wrong":""));
    return '<div class="hm-icar-review-option'+state+'">'+String.fromCharCode(65+j)+'. '+E(o)+'</div>';
   }).join("");
   const unanswered=q.user_answer===null||q.user_answer===undefined;
   const statusClass=unscored||unanswered?"":(q.is_correct?" is-correct":" is-wrong");
   const statusText=unscored?"Not scored":(unanswered?"Unattempted":(q.is_correct?"Correct ✓":"Incorrect ✕"));
   return '<div class="panel" style="margin:10px 0"><b>Q'+(i+1)+'</b> <span class="hm-icar-review-status'+statusClass+'">'+statusText+'</span><div style="margin:8px 0">'+icarQuestionMarkup({question:q.question,format_family:q.format_family,list1:q.list1,list2:q.list2,matching_rows:q.matching_rows})+'</div>'+opts+'<p><b>'+(unscored?'Scoring status:':'Correct answer:')+'</b> '+E(q.correct_answer||"Not available")+'</p>'+(q.explanation?'<p><b>Explanation:</b> '+E(q.explanation)+'</p>':'')+'<p class="sub"><b>Source:</b> '+E(q.source_reference||"Horticulture Master")+'</p>'+(q.source_answer_note?'<p class="sub">'+E(q.source_answer_note)+'</p>':'')+'</div>';


  }).join("");
  setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. JRF/SRF</button><div class="hm-series-head"><span class="hm-book-ribbon">✦ ICAR PH.D. JRF/SRF ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
   '<div class="hero"><div class="eyebrow">Test Completed</div><h1>Your Result is Ready</h1><div style="font-size:38px;color:var(--gold);font-weight:900;margin:15px 0">'+Number(r.percentage||0).toFixed(1)+'%</div><p>Score '+E(r.score)+' / '+E(r.maximum)+'</p></div>'+
   '<div class="stats"><div class="stat"><b>'+E(r.correct)+'</b><span>Correct</span></div><div class="stat"><b>'+E(r.incorrect)+'</b><span>Incorrect</span></div><div class="stat"><b>'+E(r.unattempted)+'</b><span>Unattempted</span></div><div class="stat"><b>'+E(r.unscored||0)+'</b><span>Not scored</span></div></div>'+
   '<div class="section"><h2>Answer Key & Review</h2>'+cards+'</div><button class="btn" style="width:100%;margin-top:18px" onclick="showIcarPyqFolder()">Back to ICAR Papers</button>');
 }catch(e){
  window.hmTestSubmitting=false;
  if(deadline>Math.floor(Date.now()/1000)){clearInterval(timer);timer=setInterval(updateTimer,1000);updateTimer();}
  alert(e.message||"Could not submit this ICAR paper.");
 }
};
})();
