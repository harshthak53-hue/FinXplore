// Homepage side menu and the "Manage your CSV data" popup (templates/home.html)
(() => {
  const drawer = document.getElementById("menu-drawer");
  const dialog = document.getElementById("data-dialog");
  const el = {
    title: document.getElementById("data-title"),
    sub: document.getElementById("data-sub"),
    tools: document.getElementById("data-tools"),
    banner: document.getElementById("data-banner"),
    table: document.getElementById("data-table"),
    foot: document.getElementById("data-foot"),
    file: document.getElementById("data-file"),
  };
  const PAGE_SIZE = 15;

  // ---- small helpers -------------------------------------------------------
  const make = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const button = (text, className, onClick) => {
    const node = make("button", `fx-act ${className || ""}`, text);
    node.type = "button";
    node.addEventListener("click", onClick);
    return node;
  };
  const rowsText = (n) => `${n} row${n === 1 ? "" : "s"}`;
  const heading = (column) => column.replace(/_/g, " ");

  async function request(url, options) {
    try {
      const res = await fetch(url, options);
      if (res.redirected) { window.location.href = res.url; return {}; } // session expired
      const body = await res.json().catch(() => ({}));
      return { ok: res.ok, body };
    } catch {
      return { ok: false, body: { error: "We could not reach the server. Check your connection." } };
    }
  }

  // ---- side menu -------------------------------------------------------------
  document.getElementById("menu-open").addEventListener("click", () => {
    drawer.showModal();
    loadCounts();
  });
  drawer.addEventListener("click", (event) => {
    if (event.target === drawer || event.target.closest("[data-close]")) drawer.close();
  });

  async function loadCounts() {
    const { ok, body } = await request("/api/data");
    document.querySelectorAll(".fx-csv-row").forEach((row) => {
      const info = ok ? body.tables.find((t) => t.kind === row.dataset.kind) : null;
      row.querySelector(".fx-csv-count").textContent =
        !info ? "Could not load" : info.rows ? rowsText(info.rows) : "No data yet";
    });
  }
  document.querySelectorAll(".fx-csv-row").forEach((row) =>
    row.addEventListener("click", () => openTable(row.dataset.kind)));

  // ---- the table popup ---------------------------------------------------------
  let data = null;      // what is saved: {kind, label, columns, numeric, enums, help, rows}
  let draft = [];       // the rows while editing
  let mode = "view";    // view | edit
  let page = 0;
  let query = "";
  let errors = {};      // "rowIndex:column" -> message
  let busy = false;
  let pendingFile = null;

  const changedCount = () => {
    if (mode !== "edit") return 0;
    let count = Math.abs(draft.length - data.rows.length);
    draft.forEach((row, i) => data.columns.forEach((column) => {
      const before = data.rows[i] ? String(data.rows[i][column] ?? "") : "";
      if (String(row[column] ?? "") !== before) count += 1;
    }));
    return count;
  };

  async function openTable(kind) {
    drawer.close();
    mode = "view"; page = 0; query = ""; errors = {}; pendingFile = null; data = null;
    el.title.textContent = "Loading...";
    el.sub.textContent = "";
    el.tools.replaceChildren();
    el.table.replaceChildren(make("p", "fx-data-empty", "Loading your table..."));
    el.foot.replaceChildren();
    setBanner();
    dialog.showModal();
    const { ok, body } = await request(`/api/data/${kind}`);
    if (!ok) {
      el.title.textContent = "Something went wrong";
      return setBanner(body.error || "We could not load this table.", "error");
    }
    data = body;
    render();
  }

  function setBanner(message, tone, actions) {
    el.banner.replaceChildren();
    el.banner.hidden = !message;
    if (!message) return;
    el.banner.className = `fx-banner fx-banner-${tone || "info"}`;
    el.banner.append(make("span", "", message));
    (actions || []).forEach((action) => el.banner.append(action));
  }

  function visibleRows() {
    const list = mode === "edit" ? draft : data.rows;
    if (mode === "edit" || !query) return list.map((row, index) => ({ row, index }));
    const q = query.toLowerCase();
    return list
      .map((row, index) => ({ row, index }))
      .filter(({ row }) => data.columns.some((c) => String(row[c] ?? "").toLowerCase().includes(q)));
  }

  function render() {
    el.title.textContent = `${data.label} data`;
    el.sub.textContent = mode === "edit"
      ? "Editing. Your changes are saved only when you press Save changes."
      : `${rowsText(data.rows.length)} · ${data.columns.length} columns`;
    renderTools();
    renderTable();
    renderFoot();
  }

  function renderTools() {
    el.tools.replaceChildren();
    if (mode === "view") {
      const search = make("input", "fx-search");
      search.type = "search";
      search.placeholder = "Search rows";
      search.value = query;
      search.setAttribute("aria-label", "Search rows");
      search.addEventListener("input", () => { query = search.value; page = 0; renderTable(); renderFoot(); });
      el.tools.append(
        button("Edit table", "", startEdit),
        button("Upload new CSV", "", () => el.file.click()),
        button("Download CSV", "", download),
        make("span", "fx-spacer"),
        search,
      );
    } else {
      const chip = make("span", "fx-chip", "");
      chip.id = "edit-chip";
      chip.textContent = chipText();
      el.tools.append(
        chip,
        button("+ Add row", "", addRow),
        make("span", "fx-spacer"),
        button("Cancel", "", cancelEdit),
        button("Save changes", "fx-act-primary", save),
      );
    }
    el.tools.querySelectorAll("button").forEach((b) => { b.disabled = busy; });
  }

  const chipText = () => { const n = changedCount(); return `Editing · ${n} change${n === 1 ? "" : "s"}`; };

  function renderTable() {
    const all = visibleRows();
    const pages = Math.max(1, Math.ceil(all.length / PAGE_SIZE));
    page = Math.min(page, pages - 1);
    const slice = all.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
    el.table.replaceChildren();
    if (!all.length) {
      el.table.append(make("p", "fx-data-empty", mode === "edit"
        ? "No rows yet. Press + Add row to start."
        : query ? "No rows match your search."
          : "No rows yet. Upload a CSV or press Edit table to add rows."));
      return;
    }
    if (mode === "edit") el.table.append(formatGuide());
    const table = make("table", "fx-table fx-data-table");
    const headRow = make("tr");
    data.columns.forEach((c) => headRow.append(make("th", data.numeric.includes(c) ? "num" : "", heading(c))));
    if (mode === "edit") headRow.append(make("th", "fx-del-col"));
    const head = make("thead");
    head.append(headRow);
    table.append(head);
    const body = make("tbody");
    slice.forEach(({ row, index }) => {
      const tr = make("tr");
      data.columns.forEach((c) => {
        const td = make("td", data.numeric.includes(c) ? "num" : "");
        if (mode === "view") td.textContent = row[c] ?? "";
        else td.append(cellEditor(row, index, c));
        tr.append(td);
      });
      if (mode === "edit") {
        const td = make("td", "fx-del-col");
        const del = button("Delete", "fx-act-icon", () => deleteRow(index));
        del.setAttribute("aria-label", `Delete row ${index + 1}`);
        del.textContent = "✕";
        td.append(del);
        tr.append(td);
      }
      body.append(tr);
    });
    table.append(body);
    el.table.append(table);
  }

  // The green "What each column needs" strip above the edit table
  function formatGuide() {
    const guide = make("div", "fx-guide");
    guide.append(make("strong", "", "What each column needs"));
    data.columns.forEach((c) => {
      const note = (data.help[c] || {}).note;
      if (!note) return;
      const chip = make("span", "fx-guide-chip");
      chip.append(make("b", "", heading(c)), document.createTextNode(`: ${note}`));
      guide.append(chip);
    });
    return guide;
  }

  function cellEditor(row, index, column) {
    const wrap = make("div", "fx-cell");
    const example = (data.help[column] || {}).example || "";
    let input;
    if (data.enums[column]) {
      input = make("select", "fx-cellin");
      ["", ...data.enums[column]].forEach((value) => {
        const option = make("option", "", value || `Choose: ${data.enums[column].join(", ")}`);
        option.value = value;
        input.append(option);
      });
      input.value = data.enums[column].includes(row[column]) ? row[column] : "";
    } else {
      input = make("input", "fx-cellin");
      input.type = column === "date" ? "date" : "text";  // "date" gives the calendar picker
      if (column !== "date") input.placeholder = example;
      if (data.numeric.includes(column)) input.inputMode = "decimal";
      input.value = row[column] ?? "";
    }
    input.setAttribute("aria-label", `${heading(column)}, row ${index + 1}`);
    const key = `${index}:${column}`;
    const showError = () => {
      wrap.querySelector(".fx-cell-error")?.remove();
      input.classList.toggle("fx-invalid", Boolean(errors[key]));
      if (errors[key]) wrap.append(make("span", "fx-cell-error", errors[key]));
    };
    const original = data.rows[index] ? String(data.rows[index][column] ?? "") : "";
    const markChanged = () => input.classList.toggle("fx-changed", String(row[column] ?? "") !== original);
    input.addEventListener("input", () => {
      row[column] = input.value;
      delete errors[key];
      showError();
      markChanged();
      document.getElementById("edit-chip").textContent = chipText();
    });
    wrap.append(input);
    showError();
    markChanged();
    return wrap;
  }

  function renderFoot() {
    el.foot.replaceChildren();
    const all = visibleRows();
    const pages = Math.max(1, Math.ceil(all.length / PAGE_SIZE));
    const from = all.length ? page * PAGE_SIZE + 1 : 0;
    const to = Math.min(all.length, (page + 1) * PAGE_SIZE);
    el.foot.append(make("span", "", all.length ? `Showing ${from}-${to} of ${rowsText(all.length)}` : ""));
    if (pages > 1) {
      const nav = make("span", "fx-pager");
      const prev = button("‹ Prev", "fx-act-link", () => { page -= 1; renderTable(); renderFoot(); });
      const next = button("Next ›", "fx-act-link", () => { page += 1; renderTable(); renderFoot(); });
      prev.disabled = page === 0;
      next.disabled = page >= pages - 1;
      nav.append(prev, make("span", "", `Page ${page + 1} of ${pages}`), next);
      el.foot.append(nav);
    }
  }

  // ---- editing ---------------------------------------------------------------------
  function startEdit() {
    draft = data.rows.map((row) => ({ ...row }));
    mode = "edit"; page = 0; errors = {};
    setBanner();
    render();
  }

  function cancelEdit() {
    if (changedCount() && !window.confirm("Discard your unsaved changes?")) return;
    mode = "view"; errors = {}; page = 0;
    setBanner();
    render();
  }

  function addRow() {
    const row = {};
    data.columns.forEach((c) => { row[c] = ""; });
    draft.push(row);
    errors = {};
    page = Math.floor((draft.length - 1) / PAGE_SIZE);
    renderTable(); renderFoot();
    document.getElementById("edit-chip").textContent = chipText();
  }

  function deleteRow(index) {
    draft.splice(index, 1);
    errors = {};
    renderTable(); renderFoot();
    document.getElementById("edit-chip").textContent = chipText();
  }

  function setBusy(value) {
    busy = value;
    el.tools.querySelectorAll("button").forEach((b) => { b.disabled = busy; });
  }

  function finished(body) {
    data = body;
    mode = "view"; page = 0; query = ""; errors = {}; pendingFile = null;
    render();
    setBanner(body.message, "success");
    loadCounts();
  }

  async function save() {
    setBusy(true);
    setBanner("Checking and saving...", "info");
    const { ok, body } = await request(`/api/data/${data.kind}/rows`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rows: draft }),
    });
    setBusy(false);
    if (ok) return finished(body);

    errors = {};
    let first = null;
    (body.errors || []).forEach((item) => {
      if (item.row && item.column) {
        errors[`${item.row - 1}:${item.column}`] = item.message;
        if (first === null) first = item.row - 1;
      }
    });
    const general = (body.errors || []).find((item) => !item.row || !item.column);
    const count = Object.keys(errors).length;
    setBanner(
      general ? general.message
        : count ? `${body.error} ${count} value${count === 1 ? "" : "s"} need${count === 1 ? "s" : ""} attention.`
          : body.error || "We could not save your changes.",
      "error");
    if (first !== null) page = Math.floor(first / PAGE_SIZE);
    renderTable(); renderFoot();
    el.table.querySelector(".fx-invalid")?.scrollIntoView({ block: "center" });
  }

  // ---- uploading a new file ----------------------------------------------------------
  el.file.addEventListener("change", () => {
    pendingFile = el.file.files[0] || null;
    el.file.value = "";
    if (!pendingFile || !data) return;
    setBanner(
      `Replace all ${rowsText(data.rows.length)} of your ${data.label} data with "${pendingFile.name}"?`,
      "info",
      [button("Replace", "fx-act-primary", upload), button("Cancel", "", () => { pendingFile = null; setBanner(); })],
    );
  });

  async function upload() {
    const form = new FormData();
    form.append("file", pendingFile);
    setBusy(true);
    setBanner("Checking, cleaning and saving your file...", "info");
    const { ok, body } = await request(`/api/data/${data.kind}/upload`, { method: "POST", body: form });
    setBusy(false);
    pendingFile = null;
    if (ok) return finished(body);
    setBanner(body.error || "We could not read this file.", "error");
  }

  // ---- download ----------------------------------------------------------------------
  function download() {
    const quote = (value) => `"${String(value ?? "").replace(/"/g, '""')}"`;
    const lines = [data.columns.join(",")]
      .concat(data.rows.map((row) => data.columns.map((c) => quote(row[c])).join(",")));
    const url = URL.createObjectURL(new Blob([lines.join("\r\n")], { type: "text/csv" }));
    const link = make("a");
    link.href = url;
    link.download = `${data.kind}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  // ---- closing -----------------------------------------------------------------------
  const closeData = () => {
    if (mode === "edit" && changedCount() && !window.confirm("Discard your unsaved changes?")) return;
    dialog.close();
  };
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog || event.target.closest("[data-close]")) closeData();
  });
  dialog.addEventListener("cancel", (event) => { // the Escape key
    if (mode === "edit" && changedCount()) { event.preventDefault(); closeData(); }
  });
})();