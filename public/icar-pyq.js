/* ICAR Ph.D. SRF Previous Year Question Papers — Supabase-backed bank */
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
 "@media(max-width:360px){.hm-icar-match{gap:6px}.hm-icar-match-row{grid-template-columns:21px minmax(0,1fr);padding:8px 6px;font-size:12px}.hm-icar-match-title{padding:8px 7px;font-size:12px}}",
 ".hm-icar-mode-select{display:grid;grid-template-columns:1fr 1fr;gap:9px;margin:10px 0}",
 ".hm-icar-mode-btn{border:1px solid #64748b;border-radius:13px;padding:12px 8px;background:#1a2430;color:#f1f5f9;font-weight:950;transition:transform .18s,box-shadow .18s,border-color .18s}",
 ".hm-icar-mode-btn.exam.active{border-color:#fb7185;background:linear-gradient(135deg,#7f1d1d,#b91c1c);color:#fff;box-shadow:0 0 0 1px #fb718555,0 0 18px #ef444455}",
 ".hm-icar-mode-btn.practice.active{border-color:#4ade80;background:linear-gradient(135deg,#14532d,#15803d);color:#f0fdf4;box-shadow:0 0 0 1px #4ade8055,0 0 18px #22c55e44}",
 ".pyq-mode-choice button#pyqExamBtn.active{border-color:#fb7185!important;background:linear-gradient(135deg,#7f1d1d,#b91c1c)!important;color:#fff!important;box-shadow:0 0 0 1px #fb718555,0 0 18px #ef444455!important;text-shadow:none!important}",
 ".pyq-mode-choice button#pyqPracticeBtn.active{border-color:#4ade80!important;background:linear-gradient(135deg,#14532d,#15803d)!important;color:#f0fdf4!important;box-shadow:0 0 0 1px #4ade8055,0 0 18px #22c55e44!important;text-shadow:none!important}",
 ".hm-pyq-gold-folder,.hm-icar-gold-card{position:relative;isolation:isolate;overflow:hidden;transition:transform .2s,border-color .2s,box-shadow .2s}",
 ".hm-pyq-gold-folder:after,.hm-icar-gold-card:after{content:'';position:absolute;z-index:0;inset:-20% -60%;pointer-events:none;background:linear-gradient(105deg,transparent 42%,#fff0bb08 47%,#fff2c966 50%,#fff0bb08 53%,transparent 58%);transform:translateX(-90%);animation:hmIcarGoldShine 5.5s ease-in-out infinite}",
 ".hm-pyq-gold-folder>*,.hm-icar-gold-card>*{position:relative;z-index:1}",
 ".hm-pyq-gold-folder:not(:disabled):hover,.hm-icar-gold-card:hover{transform:translateY(-2px);border-color:#ffe49a!important;box-shadow:0 10px 28px #0007,0 0 18px #eacb6b22!important}",
 "@keyframes hmIcarGoldShine{0%,58%{transform:translateX(-90%);opacity:0}65%{opacity:1}88%,100%{transform:translateX(90%);opacity:0}}",
 "@media(prefers-reduced-motion:reduce){.hm-pyq-gold-folder:after,.hm-icar-gold-card:after{animation:none!important}.hm-pyq-gold-folder,.hm-icar-gold-card{transition:none!important}}"
].join("");
if(!document.getElementById(icarQuestionStyles.id))document.head.appendChild(icarQuestionStyles);
function icarStripQuestionPrompt(value){
 return String(value||"").replace(/\r/g,"").replace(/(?:\n|\s)*(?:In light of the above statements?|In the light of the above statements?|Choose the correct answer|Choose the most appropriate answer|In light of the following statements?).*$/is,"").trim();
}
function icarQuestionMarkup(q){
 q=q||{};
 const family=String(q.format_family||"").toLowerCase();
 const sourceRaw=String(q.question||q.text||"").replace(/\r/g,"").trim();
 const raw=family==="matching"?sourceRaw:sourceRaw.replace(/\s+/g," ").trim();
 const promptHtml=function(value){
  const clean=String(value||"").replace(/\s+/g," ").trim();
  return clean?'<div class="hm-icar-question-prompt">'+E(clean)+'</div>':"";
 };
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
 if(family==="statement_pair"||family==="statement_combination"||family==="direct"){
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
  if(family==="statement_combination"||family==="direct"){
   const lines=raw.split("\n"),items=[],intro=[];
   lines.forEach(function(line){
    const markerRe=/(?:^|\s)(?:\(([A-F])\)|([A-F])[.)])\s*/g,found=[];
    let marker;
    while((marker=markerRe.exec(line))!==null){
     const label=(marker[1]||marker[2]).toUpperCase();
     const markerText=marker[1]?"("+label+")":label+".";
     found.push({label:label,start:marker.index+marker[0].lastIndexOf(markerText),end:markerRe.lastIndex});
    }
    if(found.length){
     const prefix=line.slice(0,found[0].start).trim();
     if(prefix){if(items.length)items[items.length-1].value+=" "+prefix;else intro.push(prefix);}
     found.forEach(function(item,i){
      const end=i+1<found.length?found[i+1].start:line.length;
      const value=icarStripQuestionPrompt(line.slice(item.end,end).trim());
      if(value)items.push({label:item.label,value:value});
     });
    }else if(!items.length)intro.push(line.trim());
    else if(line.trim())items[items.length-1].value+=" "+line.trim();
   });
   if(items.length>=2){
    return promptHtml(icarStripQuestionPrompt(intro.join(" "))) + items.map(function(item){
     return '<div class="hm-icar-statement"><b>'+E(item.label)+'.</b>'+E(icarStripQuestionPrompt(item.value))+'</div>';
    }).join("");
   }
  } }
 return '<div class="qtext" style="white-space:pre-line">'+E(raw)+'</div>';
}

const backToFolder=function(){window.hmCurrentMode=null;window.hmCurrentTestId=null;showIcarPyqFolder();};
window.hmIcarPyqCatalog=null;
window.hmIcarPyqTests={};
window.showPYQ=function(){
 window.hmCurrentMode=null;window.hmCurrentTestId=null;window.hmCurrentBrand=null;window.hmFeedbackById={};
 navActive(1);
 const gold='text-align:left;display:block;min-height:154px;padding:17px;border:1px solid #e7c66d;background:linear-gradient(145deg,#403318 0%,#263323 54%,#111c16 100%);box-shadow:inset 0 1px 0 #fff3c455,0 9px 24px #0006;border-radius:17px;color:#fff4d3;width:100%;';
 const card=function(title,sub,foot,action,disabled){
  return '<button class="panel hm-pyq-gold-folder" '+(disabled?'disabled':'onclick="'+action+'"')+' style="'+gold+(disabled?'opacity:.82;cursor:default;':'')+'">'+
   '<div class="testrow"><span style="font-size:21px;color:#ffe49a;font-weight:950">♛</span><span class="prime-tag">'+(disabled?'COMING SOON':'PREMIUM')+'</span></div>'+
   '<h2 style="margin:10px 0 5px;color:#ffe49a;font-size:19px">'+E(title)+'</h2>'+
   '<div style="color:#f5e8c4;font-size:12px;font-weight:700">'+E(sub)+'</div>'+
   '<div style="margin-top:13px;padding-top:10px;border-top:1px solid #d6ad4866;color:#ffe49a;font-weight:900">'+E(foot)+'</div></button>';
 };
 setPage('<button class="back" onclick="showPractice()">← Practice Hub</button>'+
  '<div class="sectionhead"><h2>📜 Previous Year Questions</h2><span class="pill">Horticulture Master</span></div>'+
  '<p class="muted">Choose your exam folder.</p>'+
  '<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:12px">'+
   card('ICAR Ph.D. (SRF)','Subject-wise previous year papers','15 Papers · 3 Subjects · 2020–2024','showIcarPyqFolder()',false)+
   card('ICAR PG (JRF)','Year-wise previous year questions','2020–2026 · Latest papers first','showIcarPgPYQ()',false)+
   card('CUET PG','Previous year question papers','Coming Soon','showCuetPgPYQ()',true)+
  '</div>');
};
window.showIcarPgPYQ=async function(){
 navActive(1);
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button>'+
  '<div class="sectionhead"><h2 style="color:#ffe49a">♛ ICAR PG (JRF)</h2><span class="prime-tag">PREMIUM</span></div>'+
  '<p class="muted">Previous year question papers · 2026 to 2020 · Latest year first.</p>'+
  '<div class="hero" style="border:1px solid #d6ad48;background:linear-gradient(145deg,#403318,#1b2b20)"><div class="eyebrow">ICAR PG · JRF</div><h2>2026 – 2020</h2><p>Year-wise question sets · Select a year to practise or attempt in exam mode.</p></div>'+
  '<div id="icarPgJrfFolders"><div class="panel">Loading ICAR PG papers…</div></div>');
 try{
  const data=await api("/api/practice/topics");
  const all=data.topics||[];
  const items=all.filter(function(item){
   const topic=String(item.topic||"");
   const match=topic.match(/\b(20\d{2})\b/);
   const year=match?Number(match[1]):0;
   return topic.indexOf("ICAR JRF PYQ · ")===0&&year>=2020&&year<=2026;
  });
  items.sort(function(a,b){
   const getYear=function(x){const m=String(x.topic||"").match(/\b(20\d{2})\b/);return m?Number(m[1]):0;};
   const getShift=function(x){const m=String(x.topic||"").match(/Shift\s*(\d+)/i);return m?Number(m[1]):0;};
   return getYear(b)-getYear(a)||getShift(a)-getShift(b)||String(a.topic).localeCompare(String(b.topic));
  });
  const box=document.getElementById("icarPgJrfFolders");if(!box)return;
  const cardStyle='text-align:left;min-width:0;padding:15px;border:1px solid #d6ad48;background:linear-gradient(145deg,#403318 0%,#263323 56%,#111c16 100%);box-shadow:inset 0 1px 0 #fff3c433,0 7px 18px #0005;border-radius:15px;color:#f8f1df;';
  if(!items.length){
   box.innerHTML='<div class="panel"><b>ICAR PG papers are not available right now.</b><p class="muted">The folder will show the 2020–2026 question sets as soon as the question library is available.</p></div>';
   return;
  }
  box.innerHTML='<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:10px">'+items.map(function(item){
   const topic=String(item.topic||"");
   const year=(topic.match(/\b20\d{2}\b/)||[])[0]||"Year";
   const shift=(topic.match(/Shift\s*\d+/i)||[])[0]||"";
   const title='ICAR PG · '+year+(shift?' · '+shift:'');
   const locked=!!item.is_locked&&!isAdmin;
   const action=locked?'showPrimePlans()':'configurePYQTest(this.dataset.topic,Number(this.dataset.count))';
   const adminDownloads=isAdmin?'<div class="hm-icar-jrf-admin-downloads" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:9px">'+
    '<button type="button" class="btn secondary" data-a="word">Word</button><button type="button" class="btn secondary" data-a="pdf">PDF</button>'+
    '<button type="button" class="btn secondary" data-a="paperword">Question Paper</button><button type="button" class="btn secondary" data-a="paperpdf">Paper PDF</button>'+
    '<button type="button" class="btn secondary" data-a="solutionword">Solutions Word</button><button type="button" class="btn secondary" data-a="solutionpdf">Solutions PDF</button></div>':'';
   return '<article role="button" tabindex="0" class="panel hm-icar-gold-card" style="'+cardStyle+'" data-topic="'+E(topic)+'" data-count="'+Number(item.count||0)+'" onclick="if(!event.target.closest(\'.hm-icar-jrf-admin-downloads\')){'+action+'}" onkeydown="if(event.key===\'Enter\'){'+action+'}">'+
    '<div class="testrow"><b style="color:#ffe49a;font-size:16px">'+E(title)+'</b><span style="color:#ffe49a">♛</span></div>'+
    '<div class="sub" style="margin-top:9px;color:#e6d6ad;font-weight:850">'+(shift?E(shift):'FULL YEAR PAPER')+'</div>'+
    '<div class="sub" style="color:#d6c9a8">'+Number(item.count||0)+' Questions · Answer key linked</div>'+
    '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #d6ad4855;color:#ffe49a;font-weight:900">'+(locked?'Unlock Membership →':'Open Paper →')+'</div>'+adminDownloads+'</article>';
  }).join("")+'</div>';
  if(isAdmin){
   const root=box.querySelector(".grid");
   if(root)root.addEventListener("click",function(ev){
    const button=ev.target.closest(".hm-icar-jrf-admin-downloads button[data-a]");if(!button)return;
    ev.stopPropagation();const card=button.closest(".hm-icar-gold-card"),topic=card&&card.dataset.topic;if(!topic||!window.hmContextAdmin)return;
    const action=button.dataset.a,fmt=action.endsWith("word")||action==="word"?"word":"pdf",includeAnswers=!(action==="paperword"||action==="paperpdf");
    window.hmContextAdmin.download({topic:topic,title:card.querySelector("b")?.textContent||"ICAR PG PYQ"},fmt,includeAnswers).catch(function(error){alert(error.message||error);});
   });
  }
 }catch(e){
  const box=document.getElementById("icarPgJrfFolders");
  if(box)box.innerHTML='<div class="panel">Unable to load ICAR PG papers: '+E(e.message)+'</div>';
 }
};
window.showCuetPgPYQ=function(){
 navActive(1);
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button>'+
  '<div class="sectionhead"><h2 style="color:#ffe49a">♛ CUET PG</h2><span class="prime-tag">COMING SOON</span></div>'+
  '<div class="panel" style="margin-top:12px;border:1px solid #d6ad48;background:linear-gradient(145deg,#403318,#1b2b20);padding:22px;text-align:center"><div style="font-size:32px;color:#ffe49a">♛</div><h2 style="color:#ffe49a">CUET PG Question Papers</h2><p class="muted">Previous year papers and practice sets will be added here soon.</p><span class="prime-tag">COMING SOON</span></div>');
};
window.showOtherPYQ=function(){window.showCuetPgPYQ();};
window.showIcarPyqFolder=async function(){
 window.hmCurrentMode=null;window.hmCurrentTestId=null;window.hmCurrentBrand=null;window.hmFeedbackById={};
 window.hmIcarPyqCurrentFolder="srf";
 navActive(1);
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button>'+
  '<div class="sectionhead"><h2 style="color:#ffe49a">♛ ICAR Ph.D. (SRF)</h2><span class="prime-tag">PREMIUM ONLY</span></div>'+
  '<p class="muted">Subject-wise SRF previous year papers. Every paper card displays its subject and year.</p>'+
  '<div class="hero" style="border:1px solid #d6ad48;background:linear-gradient(145deg,#403318,#1b2b20)"><div class="eyebrow">HORTICULTURE MASTER PREMIUM</div><h2>15 Papers · 1,800 Questions</h2><p>2020–2024 · Fruit Science · Vegetable Science · Floriculture</p></div>'+
  '<div id="icarPyqFolderContent"><div class="panel">Loading SRF papers…</div></div>');
 try{
  const catalog=await api("/api/icar-pyq/catalog");
  window.hmIcarPyqCatalog=catalog;
  const tests=(catalog.tests||[]).slice().sort(function(a,b){
   return String(a.subject||"").localeCompare(String(b.subject||""))||Number(a.year)-Number(b.year);
  });
  tests.forEach(function(t){window.hmIcarPyqTests[t.test_id]=t;});
  const box=document.getElementById("icarPyqFolderContent");if(!box)return;
  const cardStyle='text-align:left;min-width:0;padding:15px;border:1px solid #d6ad48;background:linear-gradient(145deg,#403318 0%,#263323 56%,#111c16 100%);box-shadow:inset 0 1px 0 #fff3c433,0 7px 18px #0005;border-radius:15px;color:#f8f1df;';
  box.innerHTML='<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:10px">'+tests.map(function(t){
   const subject=String(t.subject||"Horticulture").trim();
   const year=String(t.year||"Year not listed").trim();
   const title='ICAR Ph.D. SRF · '+subject+' · '+year;
   const adminDownloads=isAdmin?'<div class="hm-icar-admin-downloads" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:9px">'+
    '<button type="button" class="btn secondary" onclick="event.stopPropagation();editTest(this.closest(\'[data-id]\').dataset.id)">Edit Details</button><button type="button" class="btn secondary" onclick="event.stopPropagation();editTestQuestions(this.closest(\'[data-id]\').dataset.id)">Edit Questions</button><button type="button" class="btn secondary" onclick="event.stopPropagation();hmDeleteIcarPyqPaper(this.parentElement.parentElement.dataset.id)">Delete Paper</button>'+
    '<button type="button" class="btn secondary" data-a="word">Word</button><button type="button" class="btn secondary" data-a="pdf">PDF</button>'+
    '<button type="button" class="btn secondary" data-a="paperword">Question Paper</button><button type="button" class="btn secondary" data-a="paperpdf">Paper PDF</button>'+
    '<button type="button" class="btn secondary" data-a="solutionword">Solutions Word</button><button type="button" class="btn secondary" data-a="solutionpdf">Solutions PDF</button></div>':'';
   return '<article role="button" tabindex="0" class="panel hm-icar-gold-card" style="'+cardStyle+'" data-id="'+E(t.test_id)+'" onclick="if(!event.target.closest(\'.hm-icar-admin-downloads\'))configureIcarPyqTest(this.dataset.id)" onkeydown="if(event.key===\'Enter\')configureIcarPyqTest(this.dataset.id)">'+
    '<div class="testrow"><b style="color:#ffe49a;font-size:14px;line-height:1.35">'+E(title)+'</b><span style="color:#ffe49a">♛</span></div>'+
    '<div class="sub" style="margin-top:9px;color:#e6d6ad;font-weight:850">'+E(subject)+' · '+E(year)+'</div>'+
    '<div class="sub" style="color:#d6c9a8">'+E(t.question_count||120)+' Questions · Timer OFF by default</div>'+
    '<div class="sub" style="color:#d6c9a8">+4 / −1 · SRF paper</div>'+
    '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #d6ad4855;color:#ffe49a;font-weight:900">Open Paper →</div>'+adminDownloads+'</article>';
  }).join("")+'</div>';
  if(isAdmin){
   const root=box.querySelector(".grid");
   if(root)root.addEventListener("click",function(ev){
    const button=ev.target.closest(".hm-icar-admin-downloads button[data-a]");if(!button)return;
    ev.stopPropagation();
    const card=button.closest(".hm-icar-gold-card"),id=card&&card.dataset.id;if(!id||!window.hmContextAdmin)return;
    const action=button.dataset.a;
    const fmt=action.endsWith("word")||action==="word"?"word":"pdf";
    const includeAnswers=!(action==="paperword"||action==="paperpdf");
    window.hmContextAdmin.download({test_id:id,title:card.querySelector("b")?.textContent||"ICAR PYQ"},fmt,includeAnswers).catch(function(error){alert(error.message||error);});
   });
  }
 }catch(e){
  const box=document.getElementById("icarPyqFolderContent");
  if(box)box.innerHTML='<div class="panel">Unable to load SRF papers: '+E(e.message)+'</div>';
 }
};
window.openIcarPyqExamFolder=async function(kind){
 window.hmIcarPyqCurrentFolder="srf";
 window.showIcarPyqFolder();
};
window.setIcarTestMode=function(mode){
 const value=mode==="practice"?"practice":"exam";
 const hidden=document.getElementById("icarMode");if(hidden)hidden.value=value;
 const examButton=document.getElementById("icarExamModeBtn"),practiceButton=document.getElementById("icarPracticeModeBtn");
 if(examButton)examButton.classList.toggle("active",value==="exam");
 if(practiceButton)practiceButton.classList.toggle("active",value==="practice");
};
window.configureIcarPyqTest=function(testId){
 const t=(window.hmIcarPyqTests||{})[testId];if(!t){alert("Paper details are unavailable. Reopen the SRF folder.");return;}
 window.hmIcarPyqSelectedTestId=testId;
 window.hmIcarPyqCurrentFolder="srf";
 const subject=String(t.subject||"Horticulture");
 const year=String(t.year||"");
 const displayTitle="ICAR Ph.D. SRF · "+subject+" · "+year;
 window.hmCurrentTestTitle=displayTitle;
 setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. SRF</button>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ HORTICULTURE MASTER ✦</span><span class="prime-tag">♛ PREMIUM</span></div>'+
  '<h2>'+E(displayTitle)+'</h2><p class="muted">120 original questions · Source Question IDs retained · +4 / −1 marking</p>'+
  '<div class="panel"><h3>Choose Test Mode</h3>'+
   '<div class="hm-icar-mode-select"><button type="button" id="icarExamModeBtn" class="hm-icar-mode-btn exam active" onclick="setIcarTestMode(\'exam\')">📝 EXAM MODE</button><button type="button" id="icarPracticeModeBtn" class="hm-icar-mode-btn practice" onclick="setIcarTestMode(\'practice\')">📘 PRACTICE MODE</button></div>'+
   '<input id="icarMode" type="hidden" value="exam">'+
   '<p class="muted" style="font-size:11px">Exam Mode hides answers until submission. Practice Mode shows feedback after each answer.</p></div>'+
  '<div class="panel"><h3>Number of Questions</h3><select id="icarCount" class="field"><option value="120">Full Paper · 120 Questions</option><option value="60">60 Questions · Random Selection</option><option value="30">30 Questions · Random Selection</option></select>'+
   '<h3 style="margin-top:14px">Time Limit (minutes, optional)</h3><input id="icarDuration" class="field" type="number" min="0" max="600" value="0" placeholder="0 = OFF · 1–600 minutes">'+
   '<h3 style="margin-top:14px">Marking Scheme</h3><select id="icarMarking" class="field"><option value="4,1">+4 / −1 · ICAR Pattern</option><option value="1,0.25">+1 / −0.25</option><option value="1,0">+1 / 0</option></select></div>'+
  '<div class="panel"><b>♛ Membership Access</b><p class="muted">This complete SRF paper is available to Horticulture Master Members.</p></div>'+
  '<button class="btn" style="width:100%" onclick="startIcarPyqTest()">Start Test →</button>');
};
window.startIcarPyqTest=async function(){
 const id=window.hmIcarPyqSelectedTestId,t=(window.hmIcarPyqTests||{})[id];if(!t){alert("Select an ICAR paper first.");return;}
 const mode=(document.getElementById("icarMode")||{}).value||"exam";
 const durationField=document.getElementById("icarDuration")?.value;
  const count=Number(document.getElementById("icarCount")?.value||120),duration=Number(durationField==null||durationField===""?0:durationField);
 const marks=(document.getElementById("icarMarking")?.value||"4,1").split(",");
 const positive=Number(marks[0]),negative=Number(marks[1]);
 if(!Number.isInteger(duration)||duration<0||duration>600){alert("Timer can be OFF (0) or set from 1 to 600 minutes.");return;}
 try{
  const d=await api("/api/mock/start",{test_id:id,mode:mode,question_count:count,duration_minutes:duration,marking:{correct:positive,incorrect:negative},shuffle_questions:count<120});
  window.hmCurrentMode=mode;window.hmCurrentTestId=id;window.hmFeedbackById={};window.hmTimerDurationSeconds=duration*60;
  window.hmCurrentTestTitle="ICAR Ph.D. SRF · "+String(t.subject||"")+" · "+String(t.year||"");
  window.hmCurrentBrand="ICAR Ph.D. SRF · "+String(t.subject||"")+" · "+String(t.year||"")+" · HORTICULTURE MASTER";
  window.hmCurrentBackFn="showIcarPyqFolder()";window.hmCurrentBackLabel="ICAR Ph.D. SRF";
  attemptId=d.attempt_id;questions=d.questions||[];answers={};current=0;deadline=Number(d.deadline||0);
  if(!questions.length){alert("No questions were returned for this paper.");return;}
  renderQuestion();clearInterval(timer);if(deadline>0){timer=setInterval(updateTimer,1000);}updateTimer();
 }catch(e){if(e.message==="prime_membership_required"||e.message==="premium_required")showPrimePlans();else alert(e.message||"Could not start this ICAR paper.");}
};
window.hmIcarSelectedQuestionIds=window.hmIcarSelectedQuestionIds||new Set();
window.hmIcarAdminDownload=function(format,includeAnswers,one){
 if(!isAdmin||!window.hmContextAdmin)return;
 const id=String(window.hmCurrentTestId||""),q=questions[current]||{};
 const qid=String(q.question_id||q.id||q.source_question_id||"");
 const ids=one&&qid?[qid]:undefined;
 window.hmContextAdmin.download({test_id:id,title:window.hmCurrentTestTitle||"ICAR Ph.D. PYQ"},format,includeAnswers,ids).catch(function(error){alert(error.message||error);});
};
window.hmIcarAdminSelectedDownload=function(format){
 if(!isAdmin||!window.hmContextAdmin)return;
 if(!window.hmIcarSelectedQuestionIds.size){alert("Select questions while navigating the paper.");return;}
 window.hmContextAdmin.download({test_id:String(window.hmCurrentTestId||""),title:window.hmCurrentTestTitle||"ICAR Ph.D. PYQ"},format,true,Array.from(window.hmIcarSelectedQuestionIds)).catch(function(error){alert(error.message||error);});
};
document.addEventListener("change",function(event){
 if(!event.target||event.target.id!=="hmIcarSelectQuestion")return;
 const q=questions[current]||{},qid=String(q.question_id||q.id||q.source_question_id||"");
 if(!qid)return;
 if(event.target.checked)window.hmIcarSelectedQuestionIds.add(qid);else window.hmIcarSelectedQuestionIds.delete(qid);
});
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
   ((fb.explanation||fb.source_answer_note)?'<p><b>Explanation:</b> '+E(fb.explanation||fb.source_answer_note)+'</p>':'')+
   '<p class="sub"><b>Source:</b> '+E(fb.source_reference||source)+'</p></div>';
 }
 const stem=icarQuestionMarkup(q);
 const qid=String(q.question_id||q.id||q.source_question_id||"");
 const adminTools=isAdmin?'<div class="panel hm-icar-inline-admin" style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:10px 0;padding:10px">'+
  '<div style="grid-column:1/-1;font-size:11px;font-weight:850">ADMIN · SUPABASE ICAR PAPER</div>'+
  '<button class="btn secondary" onclick="editTestQuestions(window.hmCurrentTestId)">Edit Paper Questions</button><button class="btn secondary" onclick="editTest(window.hmCurrentTestId)">Edit Paper Details</button><button class="btn secondary" onclick="hmDeleteIcarPyqPaper(window.hmCurrentTestId)">Delete Paper</button>'+
  '<button class="btn secondary" onclick="hmIcarAdminDownload(\'word\',true,true)">This Q · Word</button><button class="btn secondary" onclick="hmIcarAdminDownload(\'pdf\',true,true)">This Q · PDF</button>'+
  '<button class="btn secondary" onclick="hmIcarAdminDownload(\'word\',true,false)">Full Paper · Word</button><button class="btn secondary" onclick="hmIcarAdminDownload(\'pdf\',true,false)">Full Paper · PDF</button>'+
  '<button class="btn secondary" onclick="hmIcarAdminDownload(\'word\',false,false)">Question Paper</button><button class="btn secondary" onclick="hmIcarAdminDownload(\'pdf\',false,false)">Paper PDF</button>'+
  '<button class="btn secondary" onclick="hmIcarAdminDownload(\'word\',true,false)">Solutions Word</button><button class="btn secondary" onclick="hmIcarAdminDownload(\'pdf\',true,false)">Solutions PDF</button>'+
  '<label class="sub" style="grid-column:1/-1;display:flex;gap:8px;align-items:center"><input id="hmIcarSelectQuestion" type="checkbox"> Select current question for download</label>'+
  '<button class="btn secondary" onclick="hmIcarAdminSelectedDownload(\'word\')">Selected · Word</button><button class="btn secondary" onclick="hmIcarAdminSelectedDownload(\'pdf\')">Selected · PDF</button>'+
  '<div class="muted" style="grid-column:1/-1">Edits are saved in Supabase and apply to future attempts. Running attempts keep their original question snapshot.</div></div>':'';
 const secondsLeft=deadline>0?Math.max(0,Number(deadline)-Math.floor(Date.now()/1000)):0;
 const clockText=deadline>0?formatHMClock(secondsLeft):"Timer OFF";
 const paperTitle=window.hmCurrentTestTitle||"ICAR Ph.D. SRF";
 setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. SRF</button>'+
  '<div class="hm-test-toolbar" id="hmTestToolbar"><div class="hm-test-identity"><span class="hm-test-eyebrow">'+(practice?'PRACTICE MODE':'EXAM MODE')+'</span><strong>'+E(paperTitle)+'</strong><small>QUESTION '+(current+1)+' OF '+questions.length+'</small></div><div class="hm-test-clock-card" id="hmTimerCard"><div class="hm-timer-ring" id="hmTimerRing"></div><div class="hm-test-clock-copy"><span>TIME LEFT</span><b id="clock">'+E(clockText)+'</b></div></div></div>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ '+E(paperTitle)+' ✦</span><span class="prime-tag">♛ PREMIUM</span></div>'+
  '<div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div>'+
  '<div class="sub">QUESTION '+(current+1)+' OF '+questions.length+' · QUESTION ID '+E(sourceId)+'</div>'+adminTools+stem+opts+feedback+
  '<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?'disabled':'')+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?'Review':'Next →')+'</button></div>'+
  '<div class="section"><div class="sectionhead"><h2>Question Palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map((x,i)=>'<button class="pal '+(answers[String(x.id??i)]!==undefined?'done ':'')+(i===current?'current':'')+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>').join("")+'</div></div>'+
  '<button class="btn" style="width:100%" onclick="submitTest(true)">Submit Test</button>');
 if(isAdmin){const select=document.getElementById("hmIcarSelectQuestion");if(select)select.checked=window.hmIcarSelectedQuestionIds.has(qid);}
 updateTimer();
};
window.hmDeleteIcarPyqPaper=async function(testId){
 if(!isAdmin)return;
 if(!await hmConfirmDelete("ICAR Ph.D. question paper"))return;
 try{
  await api("/api/admin/question-set/delete",{kind:"test",id:String(testId||"")});
  alert("ICAR Ph.D. paper deleted from Supabase.");
  window.hmIcarPyqTests=window.hmIcarPyqTests||{};
  delete window.hmIcarPyqTests[String(testId||"")];
  showIcarPyqFolder();
 }catch(error){alert(error.message||"Could not delete the ICAR Ph.D. paper.");}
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
   return '<div class="panel" style="margin:10px 0"><b>Q'+(i+1)+'</b> <span class="hm-icar-review-status'+statusClass+'">'+statusText+'</span><div style="margin:8px 0">'+icarQuestionMarkup({question:q.question,format_family:q.format_family,list1:q.list1,list2:q.list2,matching_rows:q.matching_rows})+'</div>'+opts+'<p><b>'+(unscored?'Scoring status:':'Correct answer:')+'</b> '+E(q.correct_answer||"Not available")+'</p>'+((q.explanation||q.source_answer_note)?'<p><b>Explanation:</b> '+E(q.explanation||q.source_answer_note)+'</p>':'')+'<p class="sub"><b>Source:</b> '+E(q.source_reference||"Horticulture Master")+'</p></div>';


  }).join("");
  const resultTitle=window.hmCurrentTestTitle||"ICAR Ph.D. SRF";
  setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. SRF</button><div class="hm-series-head"><span class="hm-book-ribbon">✦ '+E(resultTitle)+' ✦</span><span class="prime-tag">♛ PREMIUM</span></div>'+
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
