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
    if(match)items.push({label:(match[1]||match[2]).toUpperCase(),value:match[3].trim()});
    else if(!items.length)intro.push(line.trim());
    else if(line.trim()&&items.length)items[items.length-1].value+=" "+line.trim();
   });
   if(items.length>=2){
    const isSequence=/\\b(?:arrange|sequence|sequentially|order|steps|operations)\\b/i.test(raw);
    return promptHtml(intro.join(" ")) + items.map(function(item){
     const itemLabel=isSequence?E(item.label)+".":"STATEMENT "+E(item.label);
     return '<div class="hm-icar-statement"><b>'+itemLabel+'</b>'+E(item.value)+'</div>';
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
 navActive(1);
 setPage('<button class="back" onclick="showPYQ()">← Previous Year Questions</button>'+
  '<div class="sectionhead"><h2>♛ ICAR Ph.D. JRF/SRF</h2><span class="prime-tag">PRIME ONLY</span></div>'+
  '<p class="muted">Official question-paper content supplied to Horticulture Master. Choose a subject and year to configure a complete paper.</p>'+
  '<div class="hero"><div class="eyebrow">Horticulture Master Prime</div><h2>15 Papers · 1,800 Questions</h2><p>2020–2024 · 120 questions per paper · 120 minutes · +4 / −1</p></div>'+
  '<div id="icarPyqSubjects"><div class="panel">Loading ICAR papers…</div></div>');
 try{
  const catalog=await api("/api/icar-pyq/catalog");
  window.hmIcarPyqCatalog=catalog;
  const tests=catalog.tests||[];
  const subjects=["Vegetable Science","Fruit Science","Floriculture"];
  const el=document.getElementById("icarPyqSubjects");if(!el)return;
  el.innerHTML=subjects.map(subject=>{
   const papers=tests.filter(t=>t.subject===subject).sort((a,b)=>Number(a.year)-Number(b.year));
   return '<section class="panel" style="margin:12px 0;border-color:#d6ad4866">'+
    '<div class="testrow"><h3>'+E(subject)+'</h3><span class="prime-tag">♛ PRIME</span></div>'+
    '<div class="grid" style="grid-template-columns:repeat(2,minmax(0,1fr))">'+papers.map(t=>{
     window.hmIcarPyqTests[t.test_id]=t;
     return '<button class="panel" style="text-align:left;border:1px solid #d6ad4866;background:linear-gradient(145deg,#17281d,#101b16)" data-id="'+E(t.test_id)+'" onclick="configureIcarPyqTest(this.dataset.id)">'+
      '<div class="testrow"><b>'+E(t.year)+'</b><span style="color:#ffe49a">♛</span></div>'+
      '<div class="sub">120 Questions</div><div class="sub">120 Minutes</div><div class="sub">+4 / −1</div>'+
      '<div style="margin-top:8px;color:#ffe49a;font-weight:800">Open Paper →</div></button>';
    }).join("")+'</div></section>';
  }).join("");
 }catch(e){const el=document.getElementById("icarPyqSubjects");if(el)el.innerHTML='<div class="panel">Unable to load ICAR papers: '+E(e.message)+'</div>';}
};
window.configureIcarPyqTest=function(testId){
 const t=(window.hmIcarPyqTests||{})[testId];if(!t){alert("Paper details are unavailable. Reopen the ICAR folder.");return;}
 window.hmIcarPyqSelectedTestId=testId;
 setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. JRF/SRF</button>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ HORTICULTURE MASTER ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
  '<h2>'+E(t.title)+'</h2><p class="muted">120 original questions · Source Question IDs retained · +4 / −1 marking</p>'+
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
  window.hmCurrentBrand="ICAR Ph.D. JRF/SRF · HORTICULTURE MASTER";
  window.hmCurrentBackFn="showIcarPyqFolder()";window.hmCurrentBackLabel="ICAR Ph.D. JRF/SRF";
  attemptId=d.attempt_id;questions=d.questions||[];answers={};window.hmSubmittedAnswers={};window.hmFeedbackById={};window.hmPendingAnswerSaves=[];window.hmAttemptSubmitted=false;current=0;deadline=d.deadline;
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
 const opts=(q.options||[]).map((o,i)=>{
  let style="";
  if(fb&&fb.revealed&&fb.is_scored!==false&&Number.isInteger(fb.correct_index)&&fb.correct_index===i)style=' style="border-color:#91e5a3;background:#173b27;color:#fff"';
  else if(fb&&Number(chosen)===i)style=' style="border-color:#30343b;background:#111827;color:#fff"';
  return '<button class="option '+(String(chosen)===String(i)?"selected":"")+'"'+style+(chosen!==undefined?' disabled':'')+' onclick="chooseAnswer('+current+','+i+')">'+String.fromCharCode(65+i)+'. '+E(o)+'</button>';
 }).join("");
 let feedback="";
 if(fb){
  const unscored=fb.is_scored===false||fb.correct===null;
  feedback='<div class="panel" style="margin-top:12px;border-color:'+(unscored?'#62706b':(fb.correct?'#75d69b':'#e58f80'))+'"><b>'+(unscored?'Not scored':(fb.correct?'Right ✓':'Wrong ✕'))+'</b>'+(fb.revealed?((unscored?'':'<p><b>Correct answer:</b> '+E(fb.correct_answer||"Not available")+'</p>')+((fb.explanation||fb.source_answer_note)?'<p><b>Explanation:</b> '+E(fb.explanation||fb.source_answer_note)+'</p>':'')):'<p class="sub">Correct answer and explanation will appear in 5 seconds.</p>')+'<p class="sub"><b>Source:</b> '+E(fb.source_reference||source)+'</p></div>';
 }
 const stem=icarQuestionMarkup(q);
 setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. JRF/SRF</button>'+
  '<div class="testrow"><span class="pill">'+(practice?'PRACTICE MODE':'EXAM MODE')+'</span><b id="clock" style="color:var(--gold);font-size:19px">--:--</b></div>'+
  '<div class="hm-series-head"><span class="hm-book-ribbon">✦ ICAR PH.D. JRF/SRF ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
  '<div class="bar"><i style="width:'+((current+1)/questions.length*100)+'%"></i></div>'+
  '<div class="sub">QUESTION '+(current+1)+' OF '+questions.length+' · QUESTION ID '+E(sourceId)+'</div>'+stem+
  '<p class="sub"><b>Source:</b> '+E(source)+'</p>'+opts+feedback+
  '<div class="testrow" style="margin-top:18px"><button class="btn secondary" onclick="moveQuestion(-1)" '+(current===0?'disabled':'')+'>← Previous</button><button class="btn" onclick="moveQuestion(1)">'+(current===questions.length-1?'Review':'Next →')+'</button></div>'+
  '<div class="section"><div class="sectionhead"><h2>Question Palette</h2><span class="sub">'+Object.keys(answers).length+' answered</span></div><div class="palette">'+questions.map((x,i)=>'<button class="pal '+(answers[String(x.id??i)]!==undefined?'done ':'')+(i===current?'current':'')+'" onclick="current='+i+';renderQuestion()">'+(i+1)+'</button>').join("")+'</div></div>'+
  '<button class="btn" style="width:100%" onclick="submitTest(true)">Submit Test</button>');
};
const priorChoose=window.chooseAnswer;
window.chooseAnswer=async function(i,a){
 if(!String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__"))return priorChoose(i,a);
 const q=questions[i],key=String(q.id==null?i:q.id);
 window.hmSubmittedAnswers=window.hmSubmittedAnswers||{};
 if(window.hmSubmittedAnswers[key]||answers[key]!==undefined)return;
 window.hmSubmittedAnswers[key]=true;answers[key]=a;renderQuestion();
 try{
  const save=api("/api/mock/answer",{attempt_id:attemptId,question_id:key,answer:a});window.hmPendingAnswerSaves=window.hmPendingAnswerSaves||[];window.hmPendingAnswerSaves.push(save);const r=await save;
  window.hmFeedbackById=window.hmFeedbackById||{};
  window.hmFeedbackById[key]={correct:r.correct,is_scored:r.is_scored,revealed:false,source_reference:q.source_reference||""};
  renderQuestion();
  setTimeout(async function(){
   if(window.hmAttemptSubmitted)return;
   try{
    const detail=await api("/api/mock/feedback",{attempt_id:attemptId,question_id:key});
    window.hmFeedbackById[key]=Object.assign({},window.hmFeedbackById[key]||{},detail,{revealed:true});
    if(String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__")&&questions[current]&&String(questions[current].id==null?current:questions[current].id)===key)renderQuestion();
   }catch(e){if(e.message!=="feedback_not_ready")console.warn("Delayed PYQ feedback unavailable",e);}
  },5000);
 }catch(e){delete window.hmSubmittedAnswers[key];delete answers[key];renderQuestion();alert(e.message||"Could not save your answer.");}
};
const priorSubmit=window.submitTest;
window.submitTest=async function(confirmIt){
 if(!String(window.hmCurrentTestId||"").startsWith("icar_phd_jrf_srf__"))return priorSubmit(confirmIt);
 if(window.hmAttemptSubmitted)return;if(confirmIt&&!confirm("Submit this ICAR paper? The full answer key will be shown after submission."))return;
 window.hmAttemptSubmitted=true;clearInterval(timer);
 try{
  await Promise.all(window.hmPendingAnswerSaves||[]);
  const d=await api("/api/mock/submit",{attempt_id:attemptId}),r=d.result||{},review=r.answer_review||[];
  const cards=review.map((q,i)=>{
   const unscored=q.scoring_status==="unscored"||q.is_correct===null;
   const opts=(q.options||[]).map((o,j)=>{
    const right=!unscored&&Number.isInteger(q.correct_index)&&q.correct_index===j;
    const picked=Array.isArray(q.user_answer)?q.user_answer.includes(j):Number(q.user_answer)===j;
    const style=right?'background:#173b27;border:1px solid #78d99c;color:#fff':(!unscored&&picked?'background:#111827;border:1px solid #30343b;color:#fff':'');
    return '<div style="padding:7px 9px;border-radius:7px;margin:3px 0;'+style+'">'+String.fromCharCode(65+j)+'. '+E(o)+'</div>';
   }).join("");
   return '<div class="panel" style="margin:10px 0"><b>Q'+(i+1)+(unscored?' · Not scored':(q.is_correct?' · Correct ✓':(q.user_answer==null?' · Unattempted':' · Incorrect')))+'</b><div style="margin:8px 0">'+icarQuestionMarkup({question:q.question,format_family:q.format_family,list1:q.list1,list2:q.list2,matching_rows:q.matching_rows})+'</div>'+opts+'<p><b>'+(unscored?'Scoring status:':'Correct answer:')+'</b> '+E(q.correct_answer||"Not available")+'</p>'+((q.explanation||q.source_answer_note)?'<p><b>Explanation:</b> '+E(q.explanation||q.source_answer_note)+'</p>':'')+'<p class="sub"><b>Source:</b> '+E(q.source_reference||"Horticulture Master")+'</p>'+(q.source_answer_note?'<p class="sub">'+E(q.source_answer_note)+'</p>':'')+'</div>';
  }).join("");
  setPage('<button class="back" onclick="showIcarPyqFolder()">← ICAR Ph.D. JRF/SRF</button><div class="hm-series-head"><span class="hm-book-ribbon">✦ ICAR PH.D. JRF/SRF ✦</span><span class="prime-tag">♛ PRIME</span></div>'+
   '<div class="hero"><div class="eyebrow">Test Completed</div><h1>Your Result is Ready</h1><div style="font-size:38px;color:var(--gold);font-weight:900;margin:15px 0">'+Number(r.percentage||0).toFixed(1)+'%</div><p>Score '+E(r.score)+' / '+E(r.maximum)+'</p></div>'+
   '<div class="stats"><div class="stat"><b>'+E(r.correct)+'</b><span>Correct</span></div><div class="stat"><b>'+E(r.incorrect)+'</b><span>Incorrect</span></div><div class="stat"><b>'+E(r.unattempted)+'</b><span>Unattempted</span></div><div class="stat"><b>'+E(r.unscored||0)+'</b><span>Not scored</span></div></div>'+
   '<div class="section"><h2>Answer Key & Review</h2>'+cards+'</div><button class="btn" style="width:100%;margin-top:18px" onclick="showIcarPyqFolder()">Back to ICAR Papers</button>');
 }catch(e){alert(e.message||"Could not submit this ICAR paper.");}
};
})();
