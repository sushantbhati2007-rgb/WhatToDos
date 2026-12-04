// WHATTODO: add / update / delete / undo / redo / search, bina page reload ke.
// Ye file templates/index.html me `url_for('static', filename='js/app.js')` se load hoti hai.

(function () {
"use strict";

  // ---------- Elements ----------
  const tbody = document.getElementById("todoBody");
  const form = document.getElementById("todoForm");
  const editSno = document.getElementById("editSno");
  const titleEl = document.getElementById("title");
  const descEl = document.getElementById("desc");
  const submitBtn = document.getElementById("submitBtn");
  const cancelBtn = document.getElementById("cancelBtn"); // optional
  const undoBtn = document.getElementById("undoBtn");     // optional
  const redoBtn = document.getElementById("redoBtn");     // optional
  const searchForm = document.getElementById("searchForm");
  const searchInput = document.getElementById("searchInput");
  const searchBy = document.getElementById("searchBy");

  if (!tbody || !form) return; // is page par todo table nahi hai

  // ---------- Helpers ----------
  function currentSearch() {
    const q = searchInput ? searchInput.value : "";
    const by = searchBy ? searchBy.value : "title";
    return "q=" + encodeURIComponent(q) + "&by=" + encodeURIComponent(by);
  }

  function showMsg(text, category) {
    let box = document.getElementById("msgBox");
    if (!box) {
      box = document.createElement("div");
      box.id = "msgBox";
      const container = document.querySelector(".container") || document.body;
      container.prepend(box);
    }
    box.className = "alert alert-" + (category || "success") + " mt-3";
    box.textContent = text;
    box.style.display = "block";
    clearTimeout(box._timer);
    box._timer = setTimeout(function () {
      box.style.display = "none";
    }, 2500);
  }

  // ---------- Render ----------
  function render(data) {
    tbody.innerHTML = "";

    if (!data.todos.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 5;
      td.className = "text-center text-muted";
      td.textContent = "No tasks found.";
      tr.appendChild(td);
      tbody.appendChild(tr);
    }

    data.todos.forEach(function (t) {
      const tr = document.createElement("tr");
      tr.id = "row-" + t.sno;

      const th = document.createElement("th");
      th.scope = "row";
      th.textContent = t.sno;

      const tdTitle = document.createElement("td");
      tdTitle.textContent = t.title; // textContent = XSS se bachav

      const tdDesc = document.createElement("td");
      tdDesc.textContent = t.desc;

      const tdTime = document.createElement("td");
      tdTime.textContent = t.date_created;

      const tdAction = document.createElement("td");

      const editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "btn btn-outline-primary btn-sm me-1";
      editBtn.textContent = "Update";
      editBtn.addEventListener("click", function () { startEdit(t); });

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-outline-danger btn-sm";
      delBtn.textContent = "Delete";
      delBtn.addEventListener("click", function () {
        if (confirm("Delete this todo?")) post("/delete/" + t.sno);
      });

      tdAction.append(editBtn, delBtn);
      tr.append(th, tdTitle, tdDesc, tdTime, tdAction);
      tbody.appendChild(tr);
    });

    if (undoBtn) undoBtn.disabled = !data.can_undo;
    if (redoBtn) redoBtn.disabled = !data.can_redo;
  }

  // ---------- Server calls ----------
  async function load() {
    try {
      const res = await fetch("/api/todos?" + currentSearch());
      render(await res.json());
    } catch (err) {
      showMsg("Could not load tasks. Is the server running?", "danger");
    }
  }

  // POST bhejta hai, JSON list wapas aati hai, table dobara draw hoti hai.
  // Return: server ka data (ya null agar error).
  async function post(url, formData) {
    try {
      const res = await fetch(url + "?" + currentSearch(), {
        method: "POST",
        headers: { "X-Requested-With": "fetch" },
        body: formData,
      });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      render(data);
      if (data.message) showMsg(data.message, data.category);
      return data;
    } catch (err) {
      showMsg("Something went wrong. Please try again.", "danger");
      return null;
    }
  }

  // ---------- Add / Update form ----------
  function resetForm() {
    form.reset();
    editSno.value = "";
    submitBtn.textContent = "Submit";
    if (cancelBtn) cancelBtn.style.display = "none";
  }

  function startEdit(t) {
    editSno.value = t.sno;
    titleEl.value = t.title;
    descEl.value = t.desc;
    submitBtn.textContent = "Update";
    if (cancelBtn) cancelBtn.style.display = "inline-block";
    titleEl.focus();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    const sno = editSno.value;
    const data = await post(sno ? "/update/" + sno : "/", new FormData(form));
    // Validation warning aaye to form me data rehne do
    if (data && data.category !== "warning") resetForm();
  });

  if (cancelBtn) cancelBtn.addEventListener("click", resetForm);

  // ---------- Undo / Redo ----------
  if (undoBtn) undoBtn.addEventListener("click", function () { post("/undo"); });
  if (redoBtn) redoBtn.addEventListener("click", function () { post("/redo"); });

  // ---------- Search (type karte hi) ----------
  if (searchInput && searchBy) {
    let timer;
    searchInput.addEventListener("input", function () {
      clearTimeout(timer);
      timer = setTimeout(load, 250);
    });

    searchBy.addEventListener("change", function () {
      // "Created date" chunne par calendar input aa jata hai
      searchInput.type = searchBy.value === "date" ? "date" : "text";
      searchInput.value = "";
      searchInput.placeholder =
        searchBy.value === "sno" ? "Enter number..." : "Search...";
      load();
    });

    if (searchForm) {
      searchForm.addEventListener("submit", function (e) {
        e.preventDefault();
        load();
      });
      const clearBtn = searchForm.querySelector("[data-clear]");
      if (clearBtn) {
        clearBtn.addEventListener("click", function () {
          searchInput.value = "";
          load();
        });
      }
    }
  }

  // ---------- Pehli baar ----------
  load();
})();