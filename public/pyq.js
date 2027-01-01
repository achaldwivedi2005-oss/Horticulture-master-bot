(function(){
  "use strict";
  var session = null;
  var clockHandle = null;
  var currentSourceKind = "pyq";

  function topicYear(topic){var match=String(topic||"").match(/\b20\d{2}\b/);return match?Number(match[0]):0;}
  function topicShift(topic){return String(topic||"").indexOf("Shift 1")>=0?1:(String(topic||"").indexOf("Shift 2")>=0?2:0);}
  function stopClock(){if(clockHandle){clearInterval(clockHandle);clockHandle=null;}}
  function multi(q){return Array.isArray(q.correct)&&q.correct.length>1;}
  function correctIndexes(q){return Array.isArray(q.correct)?q.correct.map(Number):[Number(q.correct)];}
  function selectedIndexes(answer){return Array.isArray(answer)?answer.map(Number):(answer===undefined||answer===null?[]:[Number(answer)]);}
  function sameSet(a,b){var x=a.slice().sort(function(m,n){return m-n;}),y=b.slice().sort(function(m,n){return m-n;});return x.length===y.length&&x.every(function(v,i){return v===y[i];});}
  function isRight(q,answer){return sameSet(correctIndexes(q),selectedIndexes(answer));}
  function answerText(q,answer){return selectedIndexes(answer).map(function(i){return cleanQuestionText((q.options||[])[i]||"");}).filter(Boolean).join(" · ")||"Not attempted";}
  function correctText(q){return correctIndexes(q).map(function(i){return cleanQuestionText((q.options||[])[i]||"");}).filter(Boolean).join(" · ");}
  function isSelected(answer,index){return selectedIndexes(answer).indexOf(index)>=0;}
  function showError(id,message){var element=document.getElementById(id);if(element)element.textContent=message;}
  function pyqSettingsPage(topic,total,kind){
    currentSourceKind=kind==="mini"?"mini":"pyq";
    var isMini=currentSourceKind==="mini";
    var label=isMini?topic:String(topic||"").replace("ICAR JRF PYQ · ","").replace("PYQ · ","");
    var backButton=isMini?'<button class="back" onclick="showPractice()">← Mini Quizzes</button>':'<button class="back" onclick="showPYQ()">← PYQ Folders</button>';
    var countOptions='<option value="all">Full paper · '+total+'</option>';
    [30,60,90,120].forEach(function(n){if(n<total)countOptions+='<option value="'+n+'">'+n+' questions</option>';});
    countOptions+='<option value="custom">Custom count</option>';
    setPage(backButton+'<div class="sectionhead"><div><div class="pyq-folder-kicker">'+(isMini?'Mini Quiz · Test setup':'PYQ · Test setup')+'</div><h2 style="margin:4px 0">'+esc(label)+'</h2></div><span class="pill">'+total+' Questions</span></div>'+
      '<div class="panel"><b>Choose test mode</b><div class="pyq-mode-choice"><button id="pyqPracticeBtn" class="active" onclick="setPYQMode(\'practice\')">📘 Practice Mode</button><button id="pyqExamBtn" onclick="setPYQMode(\'exam\')">📝 Exam Mode</button></div>'+
      '<input id="pyqModeValue" type="hidden" value="practice"><div class="pyq-settings-grid">'+
      '<div class="pyq-setting"><label>Question count</label><select id="pyqCount" class="field">'+countOptions+'</select></div>'+
      '<div class="pyq-setting"><label>Timer</label><select id="pyqTimerSelect" class="field"><option value="0">OFF · No timer</option><option value="30">30 minutes</option><option value="60">60 minutes</option><option value="90">90 minutes</option><option value="120" '+(String(topic).indexOf("ICAR JRF PYQ · ")===0?'selected':"") +'>120 minutes</option><option value="custom">Custom minutes</option></select></div>'+
      '<div class="pyq-setting"><label>Custom question count</label><input id="pyqCustomCount" class="field" type="number" min="1" max="'+total+'" placeholder="1–'+total+'"></div>'+
      '<div class="pyq-setting"><label>Custom timer (minutes)</label><input id="pyqCustomTimer" class="field" type="number" min="1" max="600" placeholder="1–600"></div>'+
      '<div class="pyq-setting"><label>Correct answer marks</label><input id="pyqCorrectMarks" class="field" type="number" step="0.25" value="4"></div>'+
      '<div class="pyq-setting"><label>Wrong answer marks</label><input id="pyqWrongMarks" class="field" type="number" step="0.25" value="-1"></div></div>'+
      '<label class="pyq-check"><input id="pyqShuffleQuestions" type="checkbox"> Shuffle questions</label>'+
      '<label class="pyq-check"><input id="pyqShuffleOptions" type="checkbox"> Shuffle options</label>'+
      '<p class="pyq-source-note">Practice Mode shows the answer after you respond. Exam Mode keeps answers hidden until submission and then opens a complete answer review. Multi-correct questions require every correct choice.</p>'+
      '<button class="btn" style="width:100%;margin-top:8px" onclick="startPYQFromSetup()">Start test →</button><div id="pyqSetupError" class="pyq-source-note"></div>'+
      '<input id="pyqTopicValue" type="hidden" value="'+esc(topic)+'"><input id="pyqTotalValue" type="hidden" value="'+total+'"><input id="pyqSourceKind" type="hidden" value="'+currentSourceKind+'"></div>');
    document.getElementById("pyqCount").addEventListener("change",function(){document.getElementById("pyqCustomCount").disabled=this.value!=="custom";});
    document.getElementById("pyqTimerSelect").addEventListener("change",function(){document.getElementById("pyqCustomTimer").disabled=this.value!=="custom";});
    document.getElementById("pyqCustomCount").disabled=true;
    document.getElementById("pyqCustomTimer").disabled=true;
  }

  window.showPYQ = function(){
    stopClock();session=null;
    setPage('<button class="back" onclick="showPractice()">← Practice Hub</button><div class="sectionhead"><div><div class="pyq-folder-kicker">Golden archive · ICAR JRF</div><h2 style="margin:4px 0">Previous Year Questions</h2></div><span class="pill">2019–2026</span></div><p class="muted">Choose a year folder, then select Practice or Exam Mode with your own timer, marking and shuffle settings.</p>'+
      (isAdmin?'<button class="btn secondary" style="width:100%;margin:8px 0 14px" onclick="practiceAdminPanel()">⚙ Manage folders · Public / Premium</button>':'')+
      '<div id="pyqFolders"><div class="panel">Loading ICAR papers…</div></div>');
    api("/api/practice/topics").then(function(data){
      var box=document.getElementById("pyqFolders");if(!box)return;
      var items=(data.topics||[]).filter(function(item){var topic=String(item.topic||"");return topic.indexOf("ICAR JRF PYQ · ")===0||topic.indexOf("PYQ · ")===0;});
      items.sort(function(a,b){return topicYear(b.topic)-topicYear(a.topic)||topicShift(a.topic)-topicShift(b.topic);});
      if(!items.length){box.innerHTML='<div class="panel"><b>PYQ library is being prepared.</b><p class="muted">The ICAR papers will appear here after the first database import.</p></div>';return;}
      box.innerHTML=items.map(function(item){
        var locked=!!item.is_locked&&!isAdmin,year=topicYear(item.topic),shiftNote="";
        if(item.topic.indexOf("2023 · Shift 2")>=0)shiftNote='<div class="pyq-folder-note">Curated as Shift 2 from the second uploaded 2023 PDF. Its cover also prints “Shift FIRST”; this folder label is not independently verified.</div>';
        var access=item.access_tier==="public"?"PUBLIC ACCESS":"PREMIUM ACCESS";
        var action=locked?'<button class="btn secondary" style="width:100%;margin-top:12px" onclick="showPrimePlans()">👑 Unlock Membership</button>':'<button class="btn" style="width:100%;margin-top:12px" data-topic="'+esc(item.topic)+'" data-count="'+Number(item.count||0)+'" onclick="configurePYQTest(this.dataset.topic,Number(this.dataset.count))">Open folder →</button>';
        var adminControls=isAdmin?'<div class="hm-pyq-admin-controls" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px">'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.openPracticeImport(this.dataset.topic)">Upload / Manual</button>'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.renamePracticeFolder(this.dataset.topic)">Edit Folder Name</button>'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.download({topic:this.dataset.topic},\'word\',true)">Word</button>'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.download({topic:this.dataset.topic},\'pdf\',true)">PDF</button>'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.download({topic:this.dataset.topic},\'word\',false)">Question Paper</button>'+
          '<button class="btn secondary" data-topic="'+esc(item.topic)+'" onclick="window.hmContextAdmin.download({topic:this.dataset.topic},\'pdf\',true)">Solution PDF</button></div>':"";
        return '<article class="panel pyq-folder prime-row"><div class="pyq-meta"><span class="pyq-folder-kicker">ICAR PG · '+year+'</span><span class="pill">'+access+'</span></div><div class="pyq-folder-title" style="margin-top:9px;font-size:16px">'+esc(item.topic.replace("ICAR JRF PYQ · ",""))+'</div><p class="muted" style="margin:6px 0 0">'+Number(item.count||0)+' Questions · Answer key linked</p>'+shiftNote+action+adminControls+'</article>';
      }).join("");
    }).catch(function(error){var box=document.getElementById("pyqFolders");if(box)box.innerHTML='<div class="panel">'+esc(error.message||"Unable to load PYQ folders.")+'</div>';});
  };

  window.configurePYQTest=function(topic,total){if(!topic||!total)return;pyqSettingsPage(topic,Math.max(1,Number(total)||1),"pyq");};
  window.configureMiniQuizTest=function(topic,total){if(!topic||!total)return;pyqSettingsPage(topic,Math.max(1,Number(total)||1),"mini");};
  window.setPYQMode=function(mode){
    var value=mode==="exam"?"exam":"practice";
    var input=document.getElementById("pyqModeValue");if(input)input.value=value;
    var practiceButton=document.getElementById("pyqPracticeBtn"),examButton=document.getElementById("pyqExamBtn");
    if(practiceButton)practiceButton.classList.toggle("active",value==="practice");
    if(examButton)examButton.classList.toggle("active",value==="exam");
  };

  window.startPYQFromSetup=async function(){
    showError("pyqSetupError","");
    var topic=document.getElementById("pyqTopicValue")?.value||"",total=Number(document.getElementById("pyqTotalValue")?.value||0);
    var countChoice=document.getElementById("pyqCount")?.value||"all";
    var count=countChoice==="custom"?Number(document.getElementById("pyqCustomCount")?.value||0):(countChoice==="all"?total:Number(countChoice));
    if(!Number.isInteger(count)||count<1||count>total){showError("pyqSetupError","Enter a valid question count from 1 to "+total+".");return;}
    var timerChoice=document.getElementById("pyqTimerSelect")?.value||"0";
    var minutes=timerChoice==="custom"?Number(document.getElementById("pyqCustomTimer")?.value||0):Number(timerChoice);
    if(!Number.isInteger(minutes)||minutes<0||minutes>600){showError("pyqSetupError","Timer must be between 0 and 600 minutes.");return;}
    var correctMarks=Number(document.getElementById("pyqCorrectMarks")?.value),wrongMarks=Number(document.getElementById("pyqWrongMarks")?.value);
    if(!Number.isFinite(correctMarks)||!Number.isFinite(wrongMarks)){showError("pyqSetupError","Enter valid marking values.");return;}
    var settings={mode:document.getElementById("pyqModeValue")?.value||"practice",count:count,timerMinutes:minutes,correctMarks:correctMarks,wrongMarks:wrongMarks,shuffleQuestions:!!document.getElementById("pyqShuffleQuestions")?.checked,shuffleOptions:!!document.getElementById("pyqShuffleOptions")?.checked};
    try{
      var response=await api("/api/practice/questions?topic="+encodeURIComponent(topic)+"&limit="+count+"&shuffle="+(settings.shuffleQuestions?"1":"0"));
      var questions=response.questions||[];
      if(!questions.length){showError("pyqSetupError","No questions are available in this folder.");return;}
      if(settings.shuffleOptions){
        questions.forEach(function(question){
          var original=question.options||[],order=original.map(function(_,index){return index;});
          for(var i=order.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var temp=order[i];order[i]=order[j];order[j]=temp;}
          var oldCorrect=correctIndexes(question),remap={};
          order.forEach(function(oldIndex,newIndex){remap[oldIndex]=newIndex;});
          question.options=order.map(function(oldIndex){return original[oldIndex];});
          question.correct=Array.isArray(question.correct)?oldCorrect.map(function(oldIndex){return remap[oldIndex];}):remap[Number(question.correct)];
        });
      }
      session={topic:topic,sourceKind:document.getElementById("pyqSourceKind")?.value||currentSourceKind,settings:settings,questions:questions,index:0,answers:{},graded:{},submitted:false,deadline:minutes?Math.floor(Date.now()/1000)+minutes*60:0};
      renderQuestion();
      startClock();
    }catch(error){showError("pyqSetupError",error.message||"Unable to start this PYQ paper.");}
  };

  function formatPYQClock(seconds){
    var hours=Math.floor(seconds/3600),minutes=Math.floor((seconds%3600)/60),secs=seconds%60;
    return hours>0?String(hours).padStart(2,"0")+":"+String(minutes).padStart(2,"0")+":"+String(secs).padStart(2,"0"):String(Math.floor(seconds/60)).padStart(2,"0")+":"+String(secs).padStart(2,"0");
  }
  function updatePYQClock(){
    if(!session)return;
    var clock=document.getElementById("pyqClock"),ring=document.getElementById("pyqTimerRing"),card=document.getElementById("pyqTimerCard");
    if(!session.deadline){if(clock)clock.textContent="Timer OFF";if(card)card.classList.add("timer-off");if(ring)ring.style.setProperty("--hm-progress","0%");return;}
    var left=Math.max(0,session.deadline-Math.floor(Date.now()/1000));
    var total=Math.max(1,Number(session.settings.timerMinutes||0)*60),progress=Math.max(0,Math.min(100,left/total*100));
    if(clock)clock.textContent=formatPYQClock(left);
    if(ring)ring.style.setProperty("--hm-progress",progress.toFixed(2)+"%");
    if(card){card.classList.remove("timer-off");card.classList.toggle("warning",left<=900&&left>300);card.classList.toggle("urgent",left<=300);}
  }
  function startClock(){
    stopClock();updatePYQClock();if(!session||!session.deadline)return;
    clockHandle=setInterval(function(){
      if(!session||session.submitted){stopClock();return;}
      updatePYQClock();
      var left=Math.max(0,session.deadline-Math.floor(Date.now()/1000));
      if(left<=0){stopClock();finishSession(false,true);}
    },500);
  }

  window.selectPYQOption=function(optionIndex){
    if(!session||session.submitted)return;
    var q=session.questions[session.index],key=String(session.index);
    if(session.settings.mode==="practice"&&session.graded[key])return;
    if(multi(q)){
      var chosen=selectedIndexes(session.answers[key]),position=chosen.indexOf(optionIndex);
      if(position>=0)chosen.splice(position,1);else chosen.push(optionIndex);
      session.answers[key]=chosen;
      renderQuestion();return;
    }
    session.answers[key]=optionIndex;
    if(session.settings.mode==="practice")session.graded[key]=true;
    renderQuestion();
  };
  window.gradePYQPractice=function(){
    if(!session||session.settings.mode!=="practice")return;
    session.graded[String(session.index)]=true;renderQuestion();
  };
  window.movePYQQuestion=function(delta){
    if(!session||session.submitted)return;
    var next=session.index+delta;
    if(next<0)return;
    if(next>=session.questions.length){if(session.settings.mode==="practice")finishSession(false,false);return;}
    session.index=next;renderQuestion();
  };
  window.goPYQQuestion=function(index){
    if(!session||session.submitted||index<0||index>=session.questions.length)return;
    session.index=index;renderQuestion();
  };
  var hmPyqSelectedIds = new Set();
  function activePYQQuestion(){return session&&session.questions&&session.questions[session.index]?session.questions[session.index]:null;}
  function pyqQuestionId(q){return String(q&&(q.question_id||q.id||q.source_question_id)||"");}
  function pyqAdminTools(q){
    if(!isAdmin||!q||!pyqQuestionId(q))return "";
    var id=pyqQuestionId(q),topic=session.topic;
    return '<div class="panel hm-pyq-inline-admin" style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:10px 0;padding:10px">'+
      '<div style="grid-column:1/-1;font-size:11px;font-weight:800">ADMIN · QUESTION ID: '+esc(id)+'</div>'+
      '<button class="btn" onclick="window.hmPyqAdminEdit(\'edit\')">Edit</button><button class="btn secondary" onclick="window.hmPyqAdminEdit(\'replace\')">Replace</button>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminRemove()">Remove</button><button class="btn secondary" onclick="window.hmPyqAdminTag()">Question Tag</button>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminDownload(\'word\',true)">This Q · Word</button><button class="btn secondary" onclick="window.hmPyqAdminDownload(\'pdf\',true)">This Q · PDF</button>'+
      '<button class="btn secondary" style="grid-column:1/-1" onclick="window.hmContextAdmin.openPracticeImport(\''+esc(topic)+'\')">Upload Word / PDF or Manual Questions</button>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminDownload(\'word\',true)">Folder · Word</button><button class="btn secondary" onclick="window.hmPyqAdminDownload(\'pdf\',true)">Folder · PDF</button>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminDownload(\'word\',false)">Paper · Word (No Answers)</button><button class="btn secondary" onclick="window.hmPyqAdminDownload(\'pdf\',false)">Paper · PDF (No Answers)</button>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminDownload(\'word\',true)">Solutions · Word</button><button class="btn secondary" onclick="window.hmPyqAdminDownload(\'pdf\',true)">Solutions · PDF</button>'+
      '<label class="sub" style="grid-column:1/-1;display:flex;align-items:center;gap:8px"><input type="checkbox" id="hmPyqSelectQuestion"> Select current question</label>'+
      '<button class="btn secondary" onclick="window.hmPyqAdminSelected(\'word\')">Selected · Word</button><button class="btn secondary" onclick="window.hmPyqAdminSelected(\'pdf\')">Selected · PDF</button></div>';
  }
  window.hmPyqAdminEdit=function(mode){
    if(!isAdmin)return;
    var q=activePYQQuestion();if(!q)return;
    var id=pyqQuestionId(q);if(!id){alert("Question ID is not available.");return;}
    var replacing=mode==="replace",opts=q.options||[],correct=Array.isArray(q.correct)?q.correct.map(function(v){return String.fromCharCode(65+Number(v));}).join(","):String.fromCharCode(65+Number(q.correct||0));
    window.hmPyqEditMode=replacing?"replace":"edit";
    var html='<div id="hmPyqEditModal" class="hm-edit-overlay"><div class="hm-edit-modal"><div class="testrow"><h3>'+(replacing?'Replace Question':'Edit Question')+'</h3><button class="btn secondary" onclick="document.getElementById(\'hmPyqEditModal\').remove()">Close</button></div>'+
      '<p class="muted">Question ID: '+esc(id)+' · ID will be preserved.</p><label class="sub">Question</label><textarea id="hmPyqEditQuestion" class="field" rows="5">'+esc(replacing?'':(q.question||q.text||''))+'</textarea>'+
      '<label class="sub">Options · one per line</label><textarea id="hmPyqEditOptions" class="field" rows="5">'+esc(replacing?'':opts.join("\n"))+'</textarea>'+
      '<label class="sub">Correct answer · A or A,C for multiple correct</label><input id="hmPyqEditCorrect" class="field" value="'+esc(replacing?'A':correct)+'">'+
      '<label class="sub">Explanation</label><textarea id="hmPyqEditExplanation" class="field" rows="4">'+esc(replacing?'':(q.explanation||''))+'</textarea>'+
      '<label class="sub">Reference</label><textarea id="hmPyqEditReference" class="field" rows="2">'+esc(replacing?'':(q.reference||q.book_reference||q.page_reference||''))+'</textarea>'+
      '<label class="sub">Question tag</label><input id="hmPyqEditTag" class="field" value="'+esc(replacing?'':(q.tag||''))+'">'+
      '<button class="btn" style="width:100%;margin-top:12px" onclick="window.hmPyqAdminSave()">Save Question</button><div id="hmPyqEditStatus" class="hm-inline-status"></div></div></div>';
    var old=document.getElementById("hmPyqEditModal");if(old)old.remove();document.getElementById("app").insertAdjacentHTML("beforeend",html);
  };
  window.hmPyqAdminSave=async function(){
    if(!isAdmin)return;
    var q=activePYQQuestion();if(!q)return;var id=pyqQuestionId(q),status=document.getElementById("hmPyqEditStatus");
    var question=document.getElementById("hmPyqEditQuestion").value.trim(),options=document.getElementById("hmPyqEditOptions").value.split(/\r?\n/).map(function(v){return v.trim();}).filter(Boolean);
    var labels=document.getElementById("hmPyqEditCorrect").value.toUpperCase().split(/[\s,;/]+/).filter(Boolean);
    var correct=labels.map(function(v){return /^[A-Z]$/.test(v)?v.charCodeAt(0)-65:/^\d+$/.test(v)?Number(v)-1:-1;});
    if(!question||options.length<2||!correct.length||correct.some(function(v){return v<0||v>=options.length;})||new Set(correct).size!==correct.length){status.textContent="Enter a question, at least two options and valid answer letters.";return;}
    status.textContent="Saving…";
    try{
      var saved=await api("/api/admin/practice-questions/manage",{action:window.hmPyqEditMode==="replace"?"replace":"edit",question_id:id,question:question,options:options,correct:correct.length===1?correct[0]:correct,explanation:document.getElementById("hmPyqEditExplanation").value.trim(),reference:document.getElementById("hmPyqEditReference").value.trim(),tag:document.getElementById("hmPyqEditTag").value.trim()});
      if(window.hmPyqEditMode==="replace"&&saved.question_id){q.id=saved.question_id;q.question_id=saved.question_id;}
      window.hmPyqEditMode=null;
      q.question=question;q.options=options;q.correct=correct.length===1?correct[0]:correct;q.explanation=document.getElementById("hmPyqEditExplanation").value.trim();q.reference=document.getElementById("hmPyqEditReference").value.trim();q.tag=document.getElementById("hmPyqEditTag").value.trim();
      document.getElementById("hmPyqEditModal")?.remove();renderQuestion();
    }catch(e){status.textContent="Save failed: "+(e.message||e);}
  };
  window.hmPyqAdminTag=async function(){
    if(!isAdmin)return;var q=activePYQQuestion();if(!q)return;var id=pyqQuestionId(q),value=prompt("Question tag",q.tag||"");if(value===null)return;
    try{await api("/api/admin/practice-questions/manage",{action:"tag",question_id:id,tag:value.trim()});q.tag=value.trim();renderQuestion();}catch(e){alert(e.message||e);}
  };
  window.hmPyqAdminRemove=async function(){
    if(!isAdmin)return;var q=activePYQQuestion();if(!q)return;var id=pyqQuestionId(q);if(!confirm("Remove this question from its saved Mini Quiz / PYQ folder?"))return;
    try{await api("/api/admin/practice-questions/manage",{action:"delete",question_id:id});session.questions.splice(session.index,1);session.index=Math.min(session.index,Math.max(0,session.questions.length-1));if(session.questions.length)renderQuestion();else{stopClock();if(session.sourceKind==="mini")showPractice();else showPYQ();}}catch(e){alert(e.message||e);}
  };
  window.hmPyqAdminDownload=function(format,includeAnswers){
    if(!isAdmin)return;var q=activePYQQuestion();if(!q||!window.hmContextAdmin)return;
    var id=pyqQuestionId(q),topic=session.topic;
    window.hmContextAdmin.download({topic:topic},format,includeAnswers,id?[id]:undefined).catch(function(e){alert(e.message||e);});
  };
  window.hmPyqAdminSelected=function(format){
    if(!isAdmin||!window.hmContextAdmin)return;if(!hmPyqSelectedIds.size){alert("Select one or more questions while moving through this folder.");return;}
    window.hmContextAdmin.download({topic:session.topic},format,true,Array.from(hmPyqSelectedIds)).catch(function(e){alert(e.message||e);});
  };
  document.addEventListener("change",function(event){
    if(!event.target||event.target.id!=="hmPyqSelectQuestion")return;
    var q=activePYQQuestion(),id=pyqQuestionId(q);if(!id)return;
    if(event.target.checked)hmPyqSelectedIds.add(id);else hmPyqSelectedIds.delete(id);
  });
  function renderQuestion(){
    if(!session)return;
    var index=session.index,q=session.questions[index],mode=session.settings.mode,exam=mode==="exam",key=String(index),answer=session.answers[key],graded=!!session.graded[key],isMulti=multi(q);
    var options=(q.options||[]).map(function(option,optionIndex){
      var classes="option",selected=isSelected(answer,optionIndex),disabled=!exam&&graded;
      if(exam){if(selected)classes+=" selected";}
      else if(graded){if(correctIndexes(q).indexOf(optionIndex)>=0)classes+=" pyq-option-correct";else if(selected)classes+=" pyq-option-wrong";}
      else if(selected)classes+=" selected";
      return '<button class="'+classes+'" '+(disabled?'disabled':"")+' onclick="selectPYQOption('+optionIndex+')">'+window.questionOptionMarkup(option,optionIndex)+'</button>';
    }).join("");
    var feedback="";
    if(!exam&&graded){
      var right=isRight(q,answer);
      feedback='<div class="panel hm-answer-feedback '+(right?'is-correct':'is-wrong')+'" style="margin-top:12px"><b style="color:'+(right?'#8ee0b0':'#f2aaa3')+'">'+(right?'Correct answer ✓':'Incorrect')+'</b><p class="pyq-answer-line"><b>Correct:</b> '+esc(correctText(q))+'</p>'+(q.explanation?'<p class="pyq-answer-line">'+esc(cleanQuestionText(q.explanation))+'</p>':'')+window.questionReferenceMarkup(q)+'</div>';
    }
    var title=session.topic,kind=session.sourceKind==="mini"?"MINI QUIZ":"PREVIOUS YEAR QUESTIONS";
    var clock=session.deadline?formatPYQClock(Math.max(0,session.deadline-Math.floor(Date.now()/1000))):"Timer OFF";
    var navigation=exam?
      '<div class="testrow" style="margin-top:14px"><button class="btn secondary" onclick="movePYQQuestion(-1)" '+(index===0?'disabled':"")+' >← Previous</button><button class="btn" onclick="movePYQQuestion(1)">'+(index===session.questions.length-1?'Last question':'Next →')+'</button></div><div class="section"><div class="sectionhead"><h2>Question palette</h2><span class="sub">'+Object.keys(session.answers).length+' answered</span></div><div class="palette">'+session.questions.map(function(_,position){return '<button class="pal '+(session.answers[String(position)]!==undefined?'done ':"")+(position===index?'current':"")+'" onclick="goPYQQuestion('+position+')">'+(position+1)+'</button>';}).join("")+'</div></div><button class="btn" style="width:100%" onclick="finishPYQSession(true,false)">Submit Exam</button>'
      :'<div class="testrow" style="margin-top:14px"><button class="btn secondary" onclick="movePYQQuestion(-1)" '+(index===0?'disabled':"")+' >← Previous</button><button class="btn" onclick="movePYQQuestion(1)">'+(index===session.questions.length-1?'Finish Practice':'Next →')+'</button></div>';
    if(!exam&&isMulti&&!graded)navigation='<button class="btn" style="width:100%;margin-top:14px" onclick="gradePYQPractice()" '+(selectedIndexes(answer).length?'':"disabled")+' >Check selected answers</button>'+navigation;
    setPage('<div class="hm-test-toolbar"><div class="hm-test-identity"><span class="hm-test-eyebrow">'+(exam?'EXAM MODE':'PRACTICE MODE')+' · '+kind+'</span><strong title="'+esc(title)+'">'+esc(title)+'</strong><small>QUESTION '+(index+1)+' OF '+session.questions.length+'</small></div><div class="hm-test-clock-card" id="pyqTimerCard"><div class="hm-timer-ring" id="pyqTimerRing"></div><div class="hm-test-clock-copy"><span>TIME LEFT</span><b id="pyqClock">'+clock+'</b></div></div></div><div class="bar"><i style="width:'+((index+1)/session.questions.length*100)+'%"></i></div><div class="panel"><div class="pyq-meta"><span class="sub">QUESTION '+(index+1)+' OF '+session.questions.length+'</span><span class="sub">'+(q.is_golden?'✨ GOLDEN QUESTION':(isMulti?'MULTI-CORRECT':'SINGLE CORRECT'))+'</span></div>'+pyqAdminTools(q)+questionContentMarkup(q)+options+feedback+navigation+'</div>');
    if(isAdmin){var select=document.getElementById("hmPyqSelectQuestion");if(select)select.checked=hmPyqSelectedIds.has(pyqQuestionId(q));}
    updatePYQClock();
  }

  window.finishPYQSession=function(confirmSubmit,timedOut){finishSession(!!confirmSubmit,!!timedOut);};
  function finishSession(confirmSubmit,timedOut){
    if(!session||session.submitted)return;
    if(confirmSubmit&&!confirm("Submit this "+(session.settings.mode==="exam"?"exam":"practice paper")+" now?"))return;
    if(session.settings.mode==="practice"&&!timedOut&&session.index<session.questions.length-1&&confirmSubmit===false)return;
    session.submitted=true;stopClock();
    var correct=0,wrong=0,unattempted=0;
    session.questions.forEach(function(q,index){
      var answer=session.answers[String(index)];
      if(answer===undefined||selectedIndexes(answer).length===0)unattempted++;
      else if(isRight(q,answer))correct++;
      else wrong++;
    });
    var score=correct*session.settings.correctMarks+wrong*session.settings.wrongMarks;
    var maximum=session.questions.length*session.settings.correctMarks;
    session.result={correct:correct,wrong:wrong,unattempted:unattempted,score:score,maximum:maximum,percentage:maximum?score/maximum*100:0,timedOut:timedOut};
    var finishedSession=session;api("/api/practice/attempt",{source_kind:session.sourceKind==="mini"?"mini":"pyq",mode:session.settings.mode,topic:session.topic,total:session.questions.length,correct:correct,incorrect:wrong,unanswered:unattempted,score:score,maximum:maximum,percentage:session.result.percentage}).then(function(){finishedSession.result.saved=true;if(session===finishedSession){var status=document.getElementById("pyqResultSaveStatus");if(status)status.textContent="✓ Attempt saved to My Statistics";}}).catch(function(error){finishedSession.result.saveError=error.message||"Unable to save this attempt.";if(session===finishedSession){var status=document.getElementById("pyqResultSaveStatus");if(status)status.textContent="Could not save this attempt to My Statistics. Please retry later.";}});
    renderResults();
  }
  function renderResults(){
    if(!session||!session.result)return;
    var r=session.result;
    var resultBack=session.sourceKind==="mini"?'<button class="back" onclick="showPractice()">← Mini Quizzes</button>':'<button class="back" onclick="showPYQ()">← PYQ Folders</button>';
    setPage(resultBack+'<div class="hero"><div class="eyebrow">'+(session.sourceKind==="mini"?'Mini Quiz':'PYQ')+' · Paper completed</div><h1>'+(r.timedOut?'Time is up':'Result & Analysis')+'</h1><div style="font-size:38px;color:var(--gold);font-weight:950;margin:12px 0">'+r.score.toFixed(2)+' / '+r.maximum.toFixed(2)+'</div><p>'+r.percentage.toFixed(1)+'% · '+esc(session.topic.replace("ICAR JRF PYQ · ",""))+'</p></div><div class="stats"><div class="stat"><b>'+r.correct+'</b><span>Correct</span></div><div class="stat"><b>'+r.wrong+'</b><span>Incorrect</span></div><div class="stat"><b>'+r.unattempted+'</b><span>Unattempted</span></div></div><div class="panel"><p id="pyqResultSaveStatus" class="muted">Saving attempt to My Statistics…</p><b>Marking scheme</b><p class="muted">Correct: +'+session.settings.correctMarks+' · Incorrect: '+session.settings.wrongMarks+' · Questions: '+session.questions.length+'</p><p class="pyq-source-note">The answer key is based on the uploaded paper answer key. Explanations appear where supplied or added by the admin.</p><button class="btn" style="width:100%" onclick="showPYQReview()">Review answers & explanations →</button><button class="btn secondary" style="width:100%;margin-top:8px" onclick="retakePYQTest()">Retake paper</button></div>');
  }
  window.retakePYQTest=function(){if(session)pyqSettingsPage(session.topic,session.questions.length,session.sourceKind);};
  window.showPYQReview=function(){
    if(!session||!session.submitted)return;
    var cards=session.questions.map(function(q,index){
      var answer=session.answers[String(index)],attempted=answer!==undefined&&selectedIndexes(answer).length>0,right=attempted&&isRight(q,answer),status=!attempted?"Skipped":(right?"Correct":"Incorrect"),color=!attempted?"#c0c8d4":(right?"#8ee0b0":"#f2aaa3");
      var optionLines=(q.options||[]).map(function(option,j){
        var correct=correctIndexes(q).indexOf(j)>=0,chosen=isSelected(answer,j);
        return '<div class="pyq-answer-line" style="color:'+(correct?'#8ee0b0':(chosen?'#f2aaa3':'#d3dce8'))+'">'+(correct?'✓ ':'')+(chosen&&!correct?'Your choice · ':"")+String.fromCharCode(65+j)+'. '+esc(cleanQuestionText(option))+'</div>';
      }).join("");
      return '<details class="pyq-review-item"><summary>Q'+(index+1)+' · <span style="color:'+color+'">'+status+'</span></summary>'+questionContentMarkup(q)+'<p class="pyq-answer-line"><b>Your answer:</b> '+esc(answerText(q,answer))+'</p><p class="pyq-answer-line"><b>Correct answer:</b> '+esc(correctText(q))+'</p>'+optionLines+(q.explanation?'<p class="pyq-answer-line"><b>Explanation:</b> '+esc(cleanQuestionText(q.explanation))+'</p>':"")+window.questionReferenceMarkup(q)+'</details>';
    }).join("");
    setPage('<button class="back" onclick="showPYQResults()">← Result</button><h2>Answer Review</h2><p class="muted">Correct answers are highlighted in green; incorrect selections are highlighted in red.</p>'+cards);
  };
  window.showPYQResults=function(){renderResults();};

  function cleanQuestionText(value){
    return String(value||"").replace(/\r\n?/g,"\n")
      .replace(/<?\s*PARSED\s+TEXT\s+FOR\s+PAGE\s*:?\s*\d+\s*(?:\/|OF)\s*\d+\s*>?/gi," ")
      .replace(/[ \t]+\n/g,"\n").replace(/\n[ \t]+/g,"\n")
      .replace(/[ \t]{2,}/g," ").replace(/\n{3,}/g,"\n\n").trim();
  }
  window.cleanQuestionText=cleanQuestionText;
  function readableQuestionText(value){
    var raw=cleanQuestionText(value);
    var labels=raw.match(/(?:^|\s)[A-D]\s*[.)]\s+/gi);
    if(labels&&labels.length>=2)raw=raw.replace(/[ \t]+([B-D])\s*[.)]\s+/gi,"\n$1. ");
    return raw.trim();
  }
  window.readableQuestionText=readableQuestionText;
  window.questionOptionMarkup=function(option,index){
    return '<span class="option-letter">'+String.fromCharCode(65+Number(index||0))+'.</span><span class="option-text">'+esc(cleanQuestionText(option))+'</span>';
  };
  window.questionReferenceMarkup=function(q){
    q=q||{};
    var raw=String(q.question||q.text||"");
    var pdf=raw.match(/PARSED\s+TEXT\s+FOR\s+PAGE\s*:?\s*(\d+)\s*(?:\/|OF)\s*(\d+)/i);
    var pieces=[],book=q.book_reference||q.book_title||q.book_tag||q.source_title||"";
    if(book)pieces.push("Source: "+String(book));
    var printed=q.page_reference||q.printed_page||q.printed_page_number||"";
    if(!printed&&Array.isArray(q.reference_pages)&&q.reference_pages.length)printed=q.reference_pages.join(", ");
    if(!printed&&q.page_number)printed=q.page_number;
    if(printed)pieces.push("Page reference: "+String(printed));
    if(pdf)pieces.push("PDF page: "+pdf[1]+" / "+pdf[2]);
    if(!pieces.length)return "";
    return '<div class="pyq-page-reference">📖 '+esc(pieces.join(" · "))+'</div>';
  };
  function parseMarkerItems(raw){
    raw=cleanQuestionText(raw);
    var regex=/(?:^|[\s,;])([A-D]|IV|III|II|I|IX|VIII|VII|VI|V|X|\d+)\s*[.)]\s*/gi;
    var found=[],match;
    while((match=regex.exec(raw))!==null)found.push({marker:match[1].toUpperCase(),start:match.index,end:regex.lastIndex});
    if(found.length<2)return [];
    return found.map(function(item,index){
      var end=index+1<found.length?found[index+1].start:raw.length;
      var value=raw.slice(item.end,end).trim().replace(/^[\s:–—-]+/,"").replace(/[.;,\s]+$/,"");
      return value?{marker:item.marker,text:value}:null;
    }).filter(Boolean);
  }
  window.parseMatchingItems=function(block){
    var raw=cleanQuestionText(block).replace(/List[\s-]*(?:II|I|1|2)(?:\s*\([^)]*\))?\s*:?/ig,"").trim();
    return parseMarkerItems(raw);
  };
  function listHeadings(raw){
    var re=/List\s*[-–—]?\s*(II|I|1|2)\s*(?:\(([^)]*)\))?\s*:?\s*/gi,m,items=[];
    while((m=re.exec(raw))!==null){
      var kind=/^(?:II|2)$/i.test(m[1])?2:1;
      items.push({kind:kind,index:m.index,end:re.lastIndex,label:(m[2]||"").trim()});
    }
    return items;
  }
  function parseInterleavedMatchingRows(raw){
    var rows=[],lines=cleanQuestionText(raw).split("\n");
    lines.forEach(function(line){
      var m=line.match(/^\s*([A-D])\s*[.)]\s*(.*?)\s+[-–—]\s+(IV|III|II|I|[1-9])\s*\.?\s*(.*?)\s*$/i);
      if(!m)return;
      var left=String(m[2]||"").trim().replace(/[.\s]+$/,""),right=String(m[4]||"").trim();
      if(left&&right)rows.push({left:left,right:right,left_marker:m[1].toUpperCase(),right_marker:m[3].toUpperCase()});
    });
    return rows;
  }
  window.matchingRowsForQuestion=function(q){
    q=q||{};
    var pairs=q.matching_rows||q.matching||q.pairs||[];
    if(Array.isArray(pairs)&&pairs.length)return pairs;
    var leftList=q.list1||q.list_i||q.listI||[],rightList=q.list2||q.list_ii||q.listII||[];
    if(Array.isArray(leftList)&&Array.isArray(rightList)&&leftList.length&&rightList.length){
      return leftList.map(function(value,index){return{left:value,right:rightList[index]||"",left_marker:String.fromCharCode(65+index),right_marker:String(index+1)};});
    }
    var raw=String(q.question||q.text||"").replace(/\r\n?/g,"\n"),headers=listHeadings(raw);
    if(headers.length>=2){
      var first=headers.findIndex(function(x){return x.kind===1;}),second=headers.findIndex(function(x){return x.kind===2;});
      if(first>=0&&second>=0&&headers[second].index>headers[first].index){
        var leftHeader=headers[first],rightHeader=headers[second];
        var leftItems=parseMarkerItems(raw.slice(leftHeader.end,rightHeader.index));
        var rightTail=raw.slice(rightHeader.end),stop=rightTail.search(/\n\s*(?:Choose|Select|Which|Match\s+the\s+correct)\b/i);
        var rightItems=parseMarkerItems(stop>=0?rightTail.slice(0,stop):rightTail);
        if(leftItems.length&&rightItems.length){
          return Array.from({length:Math.min(leftItems.length,rightItems.length)},function(_,index){
            return{left:leftItems[index].text,right:rightItems[index].text,left_marker:leftItems[index].marker,right_marker:rightItems[index].marker};
          });
        }
      }
    }
    var interleaved=parseInterleavedMatchingRows(raw);
    if(interleaved.length>=2)return interleaved;
    return [];
  };
  window.matchingTableMarkup=function(q){
    var rows=window.matchingRowsForQuestion(q);if(!rows.length)return "";
    var headers=listHeadings(String(q.question||q.text||""));
    var leftHeading=headers.find(function(x){return x.kind===1;}),rightHeading=headers.find(function(x){return x.kind===2;});
    var leftTitle=q.list1_title||(leftHeading&&leftHeading.label?"List I ("+leftHeading.label+")":"List I");
    var rightTitle=q.list2_title||(rightHeading&&rightHeading.label?"List II ("+rightHeading.label+")":"List II");
    return '<div class="matching-table"><div class="matching-head"><span>'+esc(leftTitle)+'</span><span>'+esc(rightTitle)+'</span></div>'+rows.map(function(row,index){
      return '<div class="matching-row"><div class="matching-cell"><strong>'+esc(row.left_marker||row.a_marker||String.fromCharCode(65+index))+'.</strong> '+esc(cleanQuestionText(row.left??row.list1??row.a??""))+'</div><div class="matching-cell"><strong>'+esc(row.right_marker||row.number||row.b_marker||String(index+1))+'.</strong> '+esc(cleanQuestionText(row.right??row.list2??row.b??""))+'</div></div>';
    }).join("")+'</div>';
  };
  window.questionContentMarkup=function(q){
    q=q||{};
    var original=String(q.question||q.text||"").replace(/\r\n?/g,"\n"),raw=cleanQuestionText(original),family=String(q.format_family||"").toLowerCase();
    if(family==="sequence"&&Array.isArray(q.sequence_items)&&q.sequence_items.length){
      var prompt=readableQuestionText(raw.split("\n")[0]||""),direction=String(q.sequence_direction||"as stated in the question");
      var rows=q.sequence_items.map(function(item,index){
        var label=String(item.label||String.fromCharCode(65+index)),value=cleanQuestionText(item.value||item.text||"");
        return '<div class="sequence-question-row"><b>'+esc(label)+'.</b><span>'+esc(value)+'</span></div>';
      }).join("");
      var table='<div class="sequence-question-table"><div class="sequence-question-head"><b>SEQUENCE ITEMS</b><small>Order: '+esc(direction)+'</small></div>'+rows+'</div>';
      return questionImageMarkup(q)+'<div class="qtext">'+esc(prompt).replace(/\n/g,"<br>")+'</div>'+table;
    }
    var matches=window.matchingRowsForQuestion(q),prompt=raw;
    if(matches.length){
      var headers=listHeadings(raw),leftHeader=headers.find(function(x){return x.kind===1;}),rightHeader=headers.find(function(x){return x.kind===2;});
      if(leftHeader&&rightHeader){
        var afterRight=raw.slice(rightHeader.end),chooseMatch=afterRight.match(/\n?\s*(?:Choose|Select|Which|Match\s+the\s+correct)\b[\s\S]*$/i);
        var suffix=chooseMatch?chooseMatch[0].trim():"";
        prompt=[raw.slice(0,leftHeader.index).trim(),suffix].filter(Boolean).join("\n");
      }else{
        prompt=raw.split("\n").filter(function(line){
          return !/List\s*[-–—]?\s*(?:I{1,2}|1|2)\s*(?:\([^)]*\))?\s*:/i.test(line)&&!parseInterleavedMatchingRows(line).length;
        }).join("\n").trim();
      }
    }
    prompt=readableQuestionText(prompt);
    return questionImageMarkup(q)+'<div class="qtext">'+esc(prompt).replace(/\n/g,"<br>")+'</div>'+(matches.length?window.matchingTableMarkup(q):"");
  };
})();
