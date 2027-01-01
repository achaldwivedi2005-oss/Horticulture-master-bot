/* Horticulture Master · Contextual Quiz Admin
 * Existing V43 layout is preserved. Controls are injected only for authenticated admins.
 */
(function () {
  "use strict";
  var selected = new Set();
  var observer = null;
  var practiceToolbarId = "hm-context-practice-tools";
  var testToolbarId = "hm-context-test-tools";

  function isAdminUser() {
    try { return typeof isAdmin !== "undefined" && !!isAdmin; } catch (_) { return false; }
  }
  function escText(value) {
    try { return typeof esc === "function" ? esc(String(value == null ? "" : value)) : String(value == null ? "" : value).replace(/[&<>"]/g, function (c) { return ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"})[c]; }); }
    catch (_) { return String(value == null ? "" : value); }
  }
  function callApi(path, body) {
    if (typeof api !== "function") return Promise.reject(new Error("API helper is not available."));
    return api(path, body);
  }
  function currentPracticeQuestion() {
    try { return practiceQs && practiceQs[practiceIndex] ? practiceQs[practiceIndex] : null; } catch (_) { return null; }
  }
  function questionId(q) {
    return String(q && (q.question_id || q.id || q.qid || q.source_question_id) || "");
  }
  function topicName() {
    try {
      var q = currentPracticeQuestion();
      return String((q && q.topic) || practiceTopic || window.hmPracticeActiveTopic || "");
    } catch (_) { return ""; }
  }
  function activeTestId() {
    return String(window.hmActiveTestId || window.hmCurrentTestId || "");
  }
  function downloadName(value) {
    return String(value || "Horticulture_Master_Questions").replace(/[^a-z0-9_-]+/gi, "_").replace(/^_+|_+$/g, "") || "Horticulture_Master_Questions";
  }
  function toBase64(file) {
    return file.arrayBuffer().then(function (buffer) {
      var bytes = new Uint8Array(buffer), binary = "";
      for (var i = 0; i < bytes.length; i += 0x8000) {
        binary += String.fromCharCode.apply(null, bytes.subarray(i, Math.min(i + 0x8000, bytes.length)));
      }
      return btoa(binary);
    });
  }
  function tgHeaders() {
    var init = "";
    try { init = typeof tg !== "undefined" && tg ? (tg.initData || "") : ""; } catch (_) {}
    return { "Content-Type": "application/json", "Cache-Control": "no-cache", "X-Telegram-Init-Data": init };
  }
  async function downloadFile(payload, format, includeAnswers, ids) {
    if (!isAdminUser()) throw new Error("Admin access required.");
    var body = Object.assign({}, payload, {
      format: format,
      download_only: true,
      include_answers: includeAnswers !== false,
      include_explanations: includeAnswers !== false
    });
    if (Array.isArray(ids) && ids.length) body.question_ids = ids;
    var response = await fetch((typeof API_BASE !== "undefined" ? API_BASE : "") + "/api/admin/question-export", {
      method: "POST", cache: "no-store", headers: tgHeaders(), body: JSON.stringify(body)
    });
    if (!response.ok) {
      var data = {};
      try { data = await response.json(); } catch (_) {}
      throw new Error(data.message || data.error || "File download failed.");
    }
    var blob = await response.blob();
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = downloadName(payload.title || payload.test_id || payload.topic || "Horticulture_Master") + (format === "word" ? ".docx" : ".pdf");
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1500);
  }
  function notifyError(error) { alert(error && error.message ? error.message : String(error || "Something went wrong.")); }

  function modal(title, content) {
    var old = document.getElementById("hmContextAdminModal");
    if (old) old.remove();
    var wrap = document.createElement("div");
    wrap.id = "hmContextAdminModal";
    wrap.className = "hm-edit-overlay";
    wrap.innerHTML = '<div class="hm-edit-modal" style="width:min(650px,100%);max-height:88vh;overflow:auto"><div class="testrow"><h3>' + escText(title) + '</h3><button class="btn secondary" type="button" id="hmContextClose">Close</button></div>' + content + '</div>';
    document.getElementById("app").appendChild(wrap);
    document.getElementById("hmContextClose").addEventListener("click", function () { wrap.remove(); });
    return wrap;
  }

  function editPracticeQuestion(mode) {
    if (!isAdminUser()) return;
    var q = currentPracticeQuestion();
    if (!q) return;
    var id = questionId(q);
    if (!id) { alert("Question ID not available. Refresh this quiz first."); return; }
    var options = Array.isArray(q.options) ? q.options : [];
    var correct = Array.isArray(q.correct) ? q.correct.map(function (x) { return Number.isInteger(x) ? String.fromCharCode(65 + x) : String(x); }).join(",") : (Number.isInteger(q.correct) ? String.fromCharCode(65 + q.correct) : "A");
    var isReplace = mode === "replace";
    var html = '<p class="muted">Question ID: ' + escText(id) + ' · Edit preserves this Question ID. Replace assigns a new Question ID.</p>' +
      '<label class="sub">Question</label><textarea id="hmCtxQText" class="field" rows="5">' + escText(isReplace ? "" : (q.question || q.text || "")) + '</textarea>' +
      '<label class="sub">Options · one per line</label><textarea id="hmCtxQOptions" class="field" rows="5">' + escText(isReplace ? "" : options.join("\n")) + '</textarea>' +
      '<label class="sub">Correct answer · A or A,C for multiple correct</label><input id="hmCtxQCorrect" class="field" value="' + escText(isReplace ? "A" : correct) + '">' +
      '<label class="sub">Explanation</label><textarea id="hmCtxQExplanation" class="field" rows="4">' + escText(isReplace ? "" : (q.explanation || "")) + '</textarea>' +
      '<label class="sub">Reference</label><textarea id="hmCtxQReference" class="field" rows="2">' + escText(isReplace ? "" : (q.reference || q.book_reference || q.page_reference || "")) + '</textarea>' +
      '<label class="sub">Question tag</label><input id="hmCtxQTag" class="field" maxlength="100" value="' + escText(isReplace ? "" : (q.tag || q.admin_tag || "")) + '" placeholder="Important / Conceptual / Numerical / PYQ">' +
      '<button id="hmCtxQSave" class="btn" style="width:100%;margin-top:12px">' + (isReplace ? "Replace this question" : "Save correction") + '</button><div id="hmCtxQStatus" class="hm-inline-status"></div>';
    var box = modal(isReplace ? "Replace Question" : "Edit Question", html);
    box.querySelector("#hmCtxQSave").addEventListener("click", async function () {
      var question = box.querySelector("#hmCtxQText").value.trim();
      var opts = box.querySelector("#hmCtxQOptions").value.split(/\r?\n/).map(function (x) { return x.trim(); }).filter(Boolean);
      var labels = box.querySelector("#hmCtxQCorrect").value.toUpperCase().split(/[\s,;/]+/).filter(Boolean);
      var answers = labels.map(function (x) { return /^[A-Z]$/.test(x) ? x.charCodeAt(0) - 65 : (/^\d+$/.test(x) ? Number(x) - 1 : -1); });
      var answer = answers.length === 1 ? answers[0] : answers;
      var status = box.querySelector("#hmCtxQStatus");
      if (!question || opts.length < 2 || !answers.length || answers.some(function (x) { return x < 0 || x >= opts.length; }) || new Set(answers).size !== answers.length) {
        status.textContent = "Enter the question, at least two options and valid answer letters (A or A,C)."; return;
      }
      status.textContent = "Saving…";
      try {
        var saved = await callApi("/api/admin/practice-questions/manage", {
          action: isReplace ? "replace" : "edit", question_id: id, question_type: q.question_type || "mcq",
          question: question, options: opts, correct: answer,
          explanation: box.querySelector("#hmCtxQExplanation").value.trim(),
          reference: box.querySelector("#hmCtxQReference").value.trim(),
          tag: box.querySelector("#hmCtxQTag").value.trim()
        });
        if (isReplace && saved.question_id) { q.id = saved.question_id; q.question_id = saved.question_id; }
        q.question = question; q.text = question; q.options = opts; q.correct = answer;
        q.explanation = box.querySelector("#hmCtxQExplanation").value.trim();
        q.reference = box.querySelector("#hmCtxQReference").value.trim();
        q.tag = box.querySelector("#hmCtxQTag").value.trim();
        box.remove();
        if (typeof renderPractice === "function") renderPractice();
      } catch (e) { status.textContent = "Save failed: " + e.message; }
    });
  }

  async function removePracticeQuestion() {
    if (!isAdminUser()) return;
    var q = currentPracticeQuestion(), id = questionId(q);
    if (!id || !confirm("Remove this question from its Mini Quiz / PYQ question bank? This affects this question-bank record.")) return;
    try {
      await callApi("/api/admin/practice-questions/manage", { action: "delete", question_id: id });
      if (Array.isArray(practiceQs)) practiceQs.splice(practiceIndex, 1);
      practiceIndex = Math.min(practiceIndex, Math.max(0, practiceQs.length - 1));
      if (practiceQs.length) renderPractice();
      else { alert("No questions remain in this folder."); if (typeof showPractice === "function") showPractice(); }
    } catch (e) { notifyError(e); }
  }

  function addPracticeToolbar() {
    if (!isAdminUser()) return;
    var q = currentPracticeQuestion(), id = questionId(q);
    var anchor = document.querySelector("#app .qtext");
    if (!anchor || !q || !id) return;
    if (document.getElementById(practiceToolbarId)) return;
    var bar = document.createElement("div");
    bar.id = practiceToolbarId;
    bar.className = "panel hm-inline-question-actions";
    bar.style.cssText = "display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:10px 0;padding:10px";
    bar.innerHTML = '<div style="grid-column:1/-1;font-size:11px;font-weight:800">ADMIN · QUESTION ' + (Number(window.practiceIndex || 0) + 1) + '</div>' +
      '<button class="btn" data-act="edit">Edit</button><button class="btn secondary" data-act="replace">Replace</button>' +
      '<button class="btn secondary" data-act="remove">Remove</button><button class="btn secondary" data-act="tag">Question Tag</button>' +
      '<button class="btn secondary" data-act="word">Download this Q · Word</button><button class="btn secondary" data-act="pdf">Download this Q · PDF</button>' +
      '<button class="btn secondary" data-act="upload" style="grid-column:1/-1">Upload Word / PDF or Manual Questions</button>' +
      '<button class="btn secondary" data-act="folderword">Folder · Word</button><button class="btn secondary" data-act="folderpdf">Folder · PDF</button>' +
      '<button class="btn secondary" data-act="paperword">Paper · Word (No Answers)</button><button class="btn secondary" data-act="paperpdf">Paper · PDF (No Answers)</button>' +
      '<button class="btn secondary" data-act="solutionword">Solutions · Word</button><button class="btn secondary" data-act="solutionpdf">Solutions · PDF</button>' +
      '<label class="sub" style="grid-column:1/-1;display:flex;align-items:center;gap:8px"><input type="checkbox" id="hmCtxPracticeSelect"> Select current question for download</label>' +
      '<button class="btn secondary" data-act="selectedword">Selected · Word</button><button class="btn secondary" data-act="selectedpdf">Selected · PDF</button>';
    bar.addEventListener("click", function (ev) {
      var act = ev.target && ev.target.dataset ? ev.target.dataset.act : "";
      if (act === "edit" || act === "replace") editPracticeQuestion(act);
      else if (act === "remove") removePracticeQuestion();
      else if (act === "tag") tagPracticeQuestion();
      else if (act === "upload") openPracticeImport(topicName());
      else if (act === "word" || act === "pdf") downloadFile({topic:topicName()}, act === "word" ? "word" : "pdf", true, [id]).catch(notifyError);
      else if (act === "folderword" || act === "folderpdf") downloadFile({topic:topicName()}, act === "folderword" ? "word" : "pdf", true).catch(notifyError);
      else if (act === "paperword" || act === "paperpdf") downloadFile({topic:topicName()}, act === "paperword" ? "word" : "pdf", false).catch(notifyError);
      else if (act === "solutionword" || act === "solutionpdf") downloadFile({topic:topicName()}, act === "solutionword" ? "word" : "pdf", true).catch(notifyError);
      else if (act === "selectedword" || act === "selectedpdf") {
        if (!selected.size) { alert("Select one or more questions while moving through the folder."); return; }
        downloadFile({topic:topicName()}, act === "selectedword" ? "word" : "pdf", true, Array.from(selected)).catch(notifyError);
      }
    });
    bar.addEventListener("change", function (ev) {
      if (ev.target && ev.target.id === "hmCtxPracticeSelect") {
        if (ev.target.checked) selected.add(id); else selected.delete(id);
      }
    });
    anchor.parentNode.insertBefore(bar, anchor);
    var select = document.getElementById("hmCtxPracticeSelect");
    if (select) select.checked = selected.has(id);
  }

  function tagPracticeQuestion() {
    var q = currentPracticeQuestion(), id = questionId(q);
    if (!q || !id) return;
    var value = prompt("Question tag", q.tag || "");
    if (value === null) return;
    callApi("/api/admin/practice-questions/manage", {action:"tag", question_id:id, tag:value.trim()})
      .then(function () { q.tag = value.trim(); alert("Question tag saved."); })
      .catch(notifyError);
  }

  async function openPracticeImport(topic) {
    if (!isAdminUser()) return;
    topic = String(topic || "Mini Quiz").trim();
    var content = '<p class="muted">Import questions into this same folder. Supported files: DOCX, PDF, TXT, CSV and JSON. Uploaded questions are previewed before saving.</p>' +
      '<label class="sub">Folder name</label><input id="hmCtxImportTopic" class="field" value="' + escText(topic) + '">' +
      '<label class="sub">Manual questions</label><textarea id="hmCtxImportText" class="field" rows="7" placeholder="Q1. Question text&#10;A) Option 1&#10;B) Option 2&#10;C) Option 3&#10;D) Option 4&#10;Answer: B&#10;Explanation: ..."></textarea>' +
      '<label class="sub">Upload DOCX / PDF</label><input id="hmCtxImportFile" class="field" type="file" accept=".docx,.pdf,.txt,.csv,.json">' +
      '<button id="hmCtxImportGo" class="btn" style="width:100%;margin-top:12px">Preview questions</button><div id="hmCtxImportStatus" class="hm-inline-status"></div>';
    var box = modal("Upload / Manual Question Entry", content);
    box.querySelector("#hmCtxImportGo").addEventListener("click", async function () {
      var status = box.querySelector("#hmCtxImportStatus"), file = box.querySelector("#hmCtxImportFile").files[0];
      var folder = box.querySelector("#hmCtxImportTopic").value.trim(), manual = box.querySelector("#hmCtxImportText").value.trim();
      if (!folder || (!file && !manual)) { status.textContent = "Enter a folder name and add manual questions or select a file."; return; }
      status.textContent = "Reading and validating questions…";
      try {
        var body = {topic:folder, question_type:"mcq", access_tier:"premium", preview_only:true};
        if (manual) body.manual_text = manual;
        if (file) { body.file_base64 = await toBase64(file); body.file_name = file.name; }
        var preview = await callApi("/api/admin/practice-questions", body);
        var rejected = Array.isArray(preview.rejected) ? preview.rejected.length : 0;
        status.textContent = "Valid: " + (preview.valid_count || 0) + " · Rejected: " + rejected + " · Duplicates skipped: " + (preview.duplicate_skipped || 0);
        if (!preview.valid_count || rejected) { status.textContent += " · Correct the rejected entries before saving."; return; }
        if (!confirm("Save " + preview.valid_count + " validated question(s) in " + folder + "?")) return;
        delete body.preview_only;
        var saved = await callApi("/api/admin/practice-questions", body);
        box.remove();
        alert("Saved " + saved.saved + " question(s) in " + folder + ".");
        if (typeof showPractice === "function") showPractice();
      } catch (e) { status.textContent = "Import failed: " + e.message; }
    });
  }

  async function renamePracticeFolder(topic) {
    var prefix = String(topic).startsWith("ICAR JRF PYQ · ") ? "ICAR JRF PYQ · " :
      (String(topic).startsWith("PYQ · ") ? "PYQ · " : "");
    var currentName = prefix ? String(topic).slice(prefix.length) : String(topic);
    var next = prompt("New folder name", currentName);
    if (next === null || !next.trim()) return;
    var nextName = prefix ? prefix + next.trim() : next.trim();
    if (nextName === topic) return;
    try {
      var result = await callApi("/api/admin/practice-questions/manage", {action:"rename_topic", topic:topic, new_topic:nextName});
      alert("Folder renamed. " + result.questions + " question(s) updated.");
      if (typeof showPractice === "function") showPractice();
    } catch (e) { notifyError(e); }
  }

  function addTopicControls() {
    if (!isAdminUser()) return;
    var topics = document.getElementById("topics");
    if (topics) {
      Array.prototype.forEach.call(topics.querySelectorAll(".testrow"), function (row) {
        if (row.querySelector(".hm-context-topic-tools")) return;
        var start = row.querySelector("button[data-topic]");
        if (!start) return;
        var topic = start.dataset.topic;
        var tools = document.createElement("div");
        tools.className = "hm-context-topic-tools";
        tools.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;margin:7px 0 10px";
        tools.innerHTML = '<button class="btn secondary" data-a="upload">Upload / Manual</button><button class="btn secondary" data-a="rename">Edit Folder Name</button><button class="btn secondary" data-a="word">Word</button><button class="btn secondary" data-a="pdf">PDF</button>';
        tools.addEventListener("click", function (ev) {
          var a = ev.target && ev.target.dataset ? ev.target.dataset.a : "";
          if (a === "upload") openPracticeImport(topic);
          if (a === "rename") renamePracticeFolder(topic);
          if (a === "word" || a === "pdf") downloadFile({topic:topic}, a, true).catch(notifyError);
        });
        row.appendChild(tools);
      });
    }
    // PYQ folder controls are injected into each existing card below, beside the student Open folder action.
    addPyqCardControls();
  }

  function addPyqCardControls() {
    if (!isAdminUser()) return;
    document.querySelectorAll("#pyqFolders .pyq-folder").forEach(function (card) {
      if (card.querySelector(".hm-context-pyq-tools")) return;
      var open = card.querySelector("button[data-topic]");
      if (!open) return;
      var topic = open.dataset.topic;
      var tools = document.createElement("div");
      tools.className = "hm-context-pyq-tools";
      tools.style.cssText = "display:flex;flex-wrap:wrap;gap:6px;margin-top:10px";
      tools.innerHTML = '<button class="btn secondary" data-a="upload">Upload / Manual</button><button class="btn secondary" data-a="rename">Edit Folder Name</button>' +
        '<button class="btn secondary" data-a="word">Word</button><button class="btn secondary" data-a="pdf">PDF</button>' +
        '<button class="btn secondary" data-a="paperword">Paper · Word</button><button class="btn secondary" data-a="paperpdf">Paper · PDF</button>' +
        '<button class="btn secondary" data-a="solutionword">Solutions · Word</button><button class="btn secondary" data-a="solutionpdf">Solutions · PDF</button>';
      tools.addEventListener("click", function (ev) {
        var button = ev.target.closest("button[data-a]"); if (!button) return;
        var a = button.dataset.a;
        if (a === "upload") openPracticeImport(topic);
        else if (a === "rename") renamePracticeFolder(topic);
        else if (a === "word" || a === "pdf") downloadFile({topic:topic}, a, true).catch(notifyError);
        else if (a === "paperword" || a === "paperpdf") downloadFile({topic:topic}, a === "paperword" ? "word" : "pdf", false).catch(notifyError);
        else if (a === "solutionword" || a === "solutionpdf") downloadFile({topic:topic}, a === "solutionword" ? "word" : "pdf", true).catch(notifyError);
      });
      card.appendChild(tools);
    });
  }

  async function loadTestEditor(mode) {
    if (!isAdminUser()) throw new Error("Admin access required.");
    var id = activeTestId();
    if (!id) throw new Error("Test ID not available.");
    if (/^icar_phd_jrf_srf__/.test(id)) throw new Error("This ICAR paper is a repository-backed static source; this editor cannot safely overwrite its source file yet.");
    var d = await callApi("/api/admin/mock-tests");
    var test = (d.tests || []).find(function (x) { return String(x.id || x.test_id) === id; });
    if (!test) throw new Error("Saved test not found in the Bot question source.");
    window.hmEditingTest = {id:id, test:test, questions:JSON.parse(JSON.stringify(test.questions || [])), inline:true, inlineMode:mode || "edit"};
    return window.hmEditingTest;
  }
  async function editTestQuestionInline(mode) {
    if (!isAdminUser()) return;
    mode = mode === "replace" ? "replace" : "edit";
    try {
      var state = await loadTestEditor(mode), q = questions[current] || {}, id = questionId(q);
      var ix = state.questions.findIndex(function (x) { return questionId(x) === id; });
      if (ix < 0) throw new Error("The current question could not be matched by its saved Question ID.");
      state.activeQuestionId = id;
      if (mode === "replace") {
        state.inlineMode = "replace";
        editTestQuestion(ix);
        ["hmTestEditQuestion","hmTestEditOptions","hmTestEditExplanation","hmTestEditReference","hmTestEditTag","hmTestEditBookReference","hmTestEditPageReference","hmTestEditSourceTitle","hmTestEditSourceDate","hmTestEditSourceReference"].forEach(function (name) { var el = document.getElementById(name); if (el) el.value = ""; });
        var tagOn = document.getElementById("hmTestEditTagOn"); if (tagOn) tagOn.checked = false;
        var ans = document.getElementById("hmTestEditAnswer"); if (ans) ans.value = "A";
        var title = document.querySelector("#hmTestQuestionEditModal h3"); if (title) title.textContent = "Replace Question · Q" + (ix + 1);
        var save = document.querySelector("#hmTestQuestionEditModal button[onclick^='saveTestQuestionEdit']"); if (save) save.textContent = "Replace Question";
      } else editTestQuestion(ix);
    } catch (e) { notifyError(e); }
  }
  async function addTestQuestionInline() {
    try {
      var state = await loadTestEditor("add");
      var id = "HMQ-" + Math.random().toString(36).slice(2, 14).toUpperCase();
      state.questions.push({id:id,question_id:id,question:"",options:["","","",""],correct:0,explanation:""});
      state.activeQuestionId = null; state.inlineMode = "add";
      editTestQuestion(state.questions.length - 1);
      ["hmTestEditQuestion","hmTestEditOptions","hmTestEditExplanation","hmTestEditReference"].forEach(function (name) { var el = document.getElementById(name); if (el) el.value = ""; });
    } catch (e) { notifyError(e); }
  }
  async function removeTestQuestionInline() {
    if (!confirm("Remove this question from the saved test?")) return;
    try {
      var state = await loadTestEditor("remove"), q = questions[current] || {}, id = questionId(q);
      var ix = state.questions.findIndex(function (x) { return questionId(x) === id; });
      if (ix < 0) throw new Error("Question could not be matched.");
      if (state.questions.length <= 1) throw new Error("The final question cannot be removed; add a replacement first.");
      state.activeQuestionId = id; state.questions.splice(ix, 1);
      await saveInlineTestChanges();
    } catch (e) { notifyError(e); }
  }
  async function saveInlineTestChanges() {
    var state = window.hmEditingTest; if (!state || !state.inline) return;
    try {
      var payload = Object.assign({}, state.test, {test_id:state.id, questions:state.questions});
      await callApi("/api/admin/mock-tests/update", payload);
      var mode = state.inlineMode || "edit";
      window.hmEditingTest = null;
      var modalEl = document.getElementById("hmTestQuestionEditModal"); if (modalEl) modalEl.remove();
      var message = mode === "add" ? "Question added to the saved test." :
        mode === "remove" ? "Question removed from the saved test." :
        mode === "replace" ? "Question replaced with a new Question ID." : "Question correction saved.";
      alert(message + " Changes apply to new attempts; the current attempt remains unchanged.");
    } catch (e) { notifyError(e); }
  }
  function addTestToolbar() {
    if (!isAdminUser() || !activeTestId() || /^icar_phd_jrf_srf__/.test(activeTestId())) return;
    var q = (typeof questions !== "undefined" && questions) ? questions[current] : null;
    if (!q || !questionId(q) || document.getElementById(testToolbarId)) return;
    var anchor = document.querySelector("#app #hmTestToolbar") || document.querySelector("#app .hm-test-toolbar") || document.querySelector("#app .qtext");
    if (!anchor) return;
    var bar = document.createElement("div");
    bar.id = testToolbarId; bar.className = "panel hm-inline-question-actions";
    bar.style.cssText = "display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:10px 0;padding:10px";
    bar.innerHTML = '<div style="grid-column:1/-1;font-size:11px;font-weight:800">ADMIN · SAVED TEST CONTROLS · ' + escText(questionId(q)) + '</div>' +
      '<button class="btn" data-a="edit">Edit</button><button class="btn secondary" data-a="replace">Replace</button>' +
      '<button class="btn secondary" data-a="remove">Remove</button><button class="btn secondary" data-a="add">＋ Add Question</button>' +
      '<button class="btn secondary" data-a="word">Full Test · Word</button><button class="btn secondary" data-a="pdf">Full Test · PDF</button>' +
      '<button class="btn secondary" data-a="paperword">Paper · Word (No Answers)</button><button class="btn secondary" data-a="paperpdf">Paper · PDF (No Answers)</button>' +
      '<button class="btn secondary" data-a="solutionword">Solutions · Word</button><button class="btn secondary" data-a="solutionpdf">Solutions · PDF</button>' +
      '<label class="sub" style="grid-column:1/-1;display:flex;align-items:center;gap:8px"><input type="checkbox" id="hmCtxSelectQuestion"> Select current question for download</label>' +
      '<button class="btn secondary" data-a="selectedword">Download Selected · Word</button><button class="btn secondary" data-a="selectedpdf">Download Selected · PDF</button>' +
      '<button class="btn secondary" data-a="thisword">This Question · Word</button><button class="btn secondary" data-a="thispdf">This Question · PDF</button>' +
      '<button class="btn secondary" data-a="upload" style="grid-column:1/-1">Upload Word / PDF or Manual Questions into this Test</button>';
    bar.addEventListener("change", function (ev) {
      if (ev.target && ev.target.id === "hmCtxSelectQuestion") {
        var id = questionId(q);
        if (ev.target.checked) selected.add(id); else selected.delete(id);
      }
    });
    bar.addEventListener("click", function (ev) {
      var a = ev.target && ev.target.dataset ? ev.target.dataset.a : "";
      if (a === "edit" || a === "replace") editTestQuestionInline(a);
      if (a === "remove") removeTestQuestionInline();
      if (a === "add") addTestQuestionInline();
      if (a === "upload") openTestImport(activeTestId());
      if (a === "word" || a === "pdf") downloadFile({test_id:activeTestId()}, a, true).catch(notifyError);
      if (a === "paperword" || a === "paperpdf") downloadFile({test_id:activeTestId()}, a === "paperword" ? "word" : "pdf", false).catch(notifyError);
      if (a === "solutionword" || a === "solutionpdf") downloadFile({test_id:activeTestId()}, a === "solutionword" ? "word" : "pdf", true).catch(notifyError);
      if (a === "thisword" || a === "thispdf") downloadFile({test_id:activeTestId()}, a === "thisword" ? "word" : "pdf", true, [questionId(q)]).catch(notifyError);
      if (a === "selectedword" || a === "selectedpdf") {
        if (!selected.size) { alert("Select one or more questions while navigating the test."); return; }
        downloadFile({test_id:activeTestId()}, a === "selectedword" ? "word" : "pdf", true, Array.from(selected)).catch(notifyError);
      }
    });
    anchor.parentNode.insertBefore(bar, anchor.nextSibling);
    var check = document.getElementById("hmCtxSelectQuestion");
    if (check) check.checked = selected.has(questionId(q));
  }

  async function openTestImport(id) {
    if (!isAdminUser()) return;
    var d = await callApi("/api/admin/mock-tests");
    var test = (d.tests || []).find(function (x) { return String(x.id || x.test_id) === String(id); });
    if (!test) { alert("Saved test not found."); return; }
    var content = '<p class="muted">Questions are appended to this test after Preview and confirmation. Existing Question IDs and order are preserved.</p>' +
      '<label class="sub">Manual questions</label><textarea id="hmCtxTestManual" class="field" rows="7" placeholder="Q1. Question&#10>A) Option 1&#10>B) Option 2&#10>Answer: A&#10>Explanation: ..."></textarea>' +
      '<label class="sub">Upload DOCX / PDF</label><input id="hmCtxTestFile" class="field" type="file" accept=".docx,.pdf,.txt,.csv,.json">' +
      '<button id="hmCtxTestPreview" class="btn" style="width:100%;margin-top:12px">Preview and validate</button><div id="hmCtxTestStatus" class="hm-inline-status"></div>';
    var box = modal("Upload / Manual Questions · " + (test.title || "Test"), content);
    box.querySelector("#hmCtxTestPreview").addEventListener("click", async function () {
      var status = box.querySelector("#hmCtxTestStatus"), file = box.querySelector("#hmCtxTestFile").files[0];
      var manual = box.querySelector("#hmCtxTestManual").value.trim();
      if (!file && !manual) { status.textContent = "Select a file or enter manual questions."; return; }
      var body = {test_id:id,title:test.title,test_type:test.test_type || "full_mock",series_category:test.series_category || "",access_tier:test.access_tier || "public",duration_minutes:test.duration_minutes || 120,append_questions:true,preview_only:true};
      try {
        status.textContent = "Parsing and validating…";
        if (manual) body.manual_text = manual;
        if (file) { body.file_base64 = await toBase64(file); body.file_name = file.name; }
        var preview = await callApi("/api/admin/mock-tests/update", body);
        status.textContent = "Valid questions: " + (preview.valid_count || 0) + " · Preview: " + (preview.preview_count || 0);
        if (!preview.preview_count) return;
        if (!confirm("Append " + preview.preview_count + " validated question(s) to " + test.title + "?")) return;
        delete body.preview_only;
        var result = await callApi("/api/admin/mock-tests/update", body);
        box.remove();
        alert("Added " + preview.preview_count + " question(s) to this saved test. The current attempt is unchanged; new attempts will use the updated question set.");
      } catch (e) { status.textContent = "Upload failed: " + e.message; }
    });
  }

  function testMetadataEdit(test) {
    if (!isAdminUser()) return;
    var content = '<label class="sub">Quiz / Test name</label><input id="hmCtxMetaTitle" class="field" value="' + escText(test.title || "") + '">' +
      '<label class="sub">Heading</label><input id="hmCtxMetaHeading" class="field" value="' + escText(test.heading || "") + '">' +
      '<label class="sub">Subheading / Instructions</label><textarea id="hmCtxMetaSubheading" class="field" rows="3">' + escText(test.subheading || "") + '</textarea>' +
      '<label class="sub">Sections / Question Ranges</label><textarea id="hmCtxMetaSections" class="field" rows="4" placeholder="Section A: Q1–20&#10;Section B: Q21–40">' + escText(test.section_layout || "") + '</textarea>' +
      '<label class="sub">Duration (minutes)</label><input id="hmCtxMetaDuration" class="field" type="number" min="1" max="600" value="' + escText(test.duration_minutes || 120) + '">' +
      '<button id="hmCtxMetaSave" class="btn" style="width:100%;margin-top:12px">Save quiz details</button><div id="hmCtxMetaStatus" class="hm-inline-status"></div>';
    var box = modal("Edit Quiz Details", content);
    box.querySelector("#hmCtxMetaSave").addEventListener("click", async function () {
      var status = box.querySelector("#hmCtxMetaStatus");
      var title = box.querySelector("#hmCtxMetaTitle").value.trim();
      var duration = Number(box.querySelector("#hmCtxMetaDuration").value);
      if (!title || !Number.isInteger(duration) || duration < 1 || duration > 600) { status.textContent = "Enter a valid title and duration."; return; }
      status.textContent = "Saving…";
      try {
        await callApi("/api/admin/mock-tests/details", {
          test_id:test.id || test.test_id,title:title,heading:box.querySelector("#hmCtxMetaHeading").value.trim(),
          subheading:box.querySelector("#hmCtxMetaSubheading").value.trim(),
          section_layout:box.querySelector("#hmCtxMetaSections").value.trim(),duration_minutes:duration,
          test_type:test.test_type || "full_mock",series_category:test.series_category || "",
          access_tier:test.access_tier || "public"
        });
        box.remove(); if (typeof showTests === "function") showTests(test.test_type === "test_series" ? "test_series" : "full_mock");
      } catch (e) { status.textContent = "Save failed: " + e.message; }
    });
  }

  function wrapTestCards() {
    if (typeof renderTestCard !== "function" || renderTestCard.__hmContextWrapped) return;
    var original = renderTestCard;
    var wrapped = function (test) {
      var html = original.apply(this, arguments);
      if (!isAdminUser()) return html;
      var id = String(test.id || test.test_id || "");
      if (!id) return html;
      var safe = JSON.stringify(test).replace(/</g, "\\u003c");
      var controls = '<div class="hm-context-card-tools" data-test-json="' + escText(safe) + '" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px">' +
        '<button class="btn secondary" data-a="details">Edit Details</button><button class="btn secondary" data-a="upload">Upload / Manual</button>' +
        '<button class="btn secondary" data-a="word">Download Word</button><button class="btn secondary" data-a="pdf">Download PDF</button>' +
        '<button class="btn secondary" data-a="paperword">Paper · Word</button><button class="btn secondary" data-a="paperpdf">Paper · PDF</button>' +
      '<button class="btn secondary" data-a="solutionword">Solutions · Word</button><button class="btn secondary" data-a="solutionpdf">Solutions · PDF</button></div>';
      return html.replace(/<\/div>\s*$/, controls + "</div>");
    };
    wrapped.__hmContextWrapped = true;
    renderTestCard = wrapped;
  }
  function bindTestCardTools() {
    document.querySelectorAll(".hm-context-card-tools:not([data-bound])").forEach(function (tools) {
      tools.dataset.bound = "1";
      tools.addEventListener("click", function (ev) {
        var btn = ev.target.closest("button[data-a]"); if (!btn) return;
        var data = {};
        try { data = JSON.parse(tools.dataset.testJson || "{}"); } catch (_) {}
        var id = data.id || data.test_id;
        if (btn.dataset.a === "details") testMetadataEdit(data);
        if (btn.dataset.a === "upload") openTestImport(id).catch(notifyError);
        if (btn.dataset.a === "word" || btn.dataset.a === "pdf") downloadFile({test_id:id,title:data.title}, btn.dataset.a, true).catch(notifyError);
        if (btn.dataset.a === "paperword" || btn.dataset.a === "paperpdf") downloadFile({test_id:id,title:data.title}, btn.dataset.a === "paperword" ? "word" : "pdf", false).catch(notifyError);
        if (btn.dataset.a === "solutionword" || btn.dataset.a === "solutionpdf") downloadFile({test_id:id,title:data.title}, btn.dataset.a === "solutionword" ? "word" : "pdf", true).catch(notifyError);
      });
    });
  }

  function decorate() {
    if (!isAdminUser()) return;
    addTopicControls();
    addPyqCardControls();
    addPracticeToolbar();
    addTestToolbar();
    bindTestCardTools();
  }

  function init() {
    if (!isAdminUser()) return;
    if (typeof renderPractice === "function" && !renderPractice.__hmContextWrapped) {
      var originalPractice = renderPractice;
      var wrappedPractice = function () { var r = originalPractice.apply(this, arguments); setTimeout(addPracticeToolbar, 0); return r; };
      wrappedPractice.__hmContextWrapped = true; renderPractice = wrappedPractice;
    }
    if (typeof renderQuestion === "function" && !renderQuestion.__hmContextWrapped) {
      var originalQuestion = renderQuestion;
      var wrappedQuestion = function () { var r = originalQuestion.apply(this, arguments); setTimeout(addTestToolbar, 0); return r; };
      wrappedQuestion.__hmContextWrapped = true; renderQuestion = wrappedQuestion;
    }
    if (typeof startTest === "function" && !startTest.__hmContextWrapped) {
      var originalStart = startTest;
      var wrappedStart = function (id) { window.hmActiveTestId = String(id || ""); selected.clear(); return originalStart.apply(this, arguments); };
      wrappedStart.__hmContextWrapped = true; startTest = wrappedStart;
    }
    if (typeof renderTestCard === "function") wrapTestCards();
    if (typeof saveTestQuestionChanges === "function" && !saveTestQuestionChanges.__hmContextWrapped) {
      var oldSave = saveTestQuestionChanges;
      var newSave = async function (inline) { if (window.hmEditingTest && window.hmEditingTest.inline) return saveInlineTestChanges(); return oldSave.apply(this, arguments); };
      newSave.__hmContextWrapped = true; saveTestQuestionChanges = newSave;
    }
    var root = document.getElementById("app");
    if (root && !observer && typeof MutationObserver !== "undefined") {
      observer = new MutationObserver(function () { decorate(); });
      observer.observe(root, {childList:true,subtree:true});
    }
    decorate();
  }

  window.hmContextAdmin = {
    openPracticeImport: openPracticeImport,
    openTestImport: openTestImport,
    download: downloadFile,
    renamePracticeFolder: renamePracticeFolder,
    editTestDetails: testMetadataEdit
  };
  var hmAdminBootAttempts = 0;
  function bootWhenAdminReady() {
    if (!isAdminUser()) {
      if (hmAdminBootAttempts++ < 60) window.setTimeout(bootWhenAdminReady, 500);
      return;
    }
    init();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", bootWhenAdminReady, {once:true});
  else bootWhenAdminReady();
})();