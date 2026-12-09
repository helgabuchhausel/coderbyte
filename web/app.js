(() => {
  "use strict";

  const state = {
    manifest: [],
    activeCategory: "All",
    searchQuery: "",
    selectedId: null,
    sourceCache: new Map(),
    pyodideState: "loading", // "loading" | "ready" | "error"
    runSolutionJson: null,
    pendingRun: null,
  };

  const el = {
    repoToolCount: document.getElementById("repo-tool-count"),
    toolSearch: document.getElementById("tool-search"),
    categoryPills: document.getElementById("category-pills"),
    toolList: document.getElementById("tool-list"),
    toolListEmpty: document.getElementById("tool-list-empty"),
    workspaceLoading: document.getElementById("workspace-loading"),
    workspaceCard: document.getElementById("workspace-card"),
    toolCategoryBadge: document.getElementById("tool-category-badge"),
    toolTitle: document.getElementById("tool-title"),
    toolSummary: document.getElementById("tool-summary"),
    examplesSection: document.getElementById("examples-section"),
    exampleChips: document.getElementById("example-chips"),
    runnerForm: document.getElementById("runner-form"),
    toolInputLabel: document.getElementById("tool-input-label"),
    toolInput: document.getElementById("tool-input"),
    inputHint: document.getElementById("input-hint"),
    runButton: document.getElementById("run-button"),
    resultBanner: document.getElementById("result-banner"),
    resultBadge: document.getElementById("result-badge"),
    resultMeta: document.getElementById("result-meta"),
    resultValue: document.getElementById("result-value"),
    sourceFilename: document.getElementById("source-filename"),
    sourceCode: document.getElementById("source-code"),
  };

  const PY_KEYWORDS = new Set([
    "import",
    "from",
    "def",
    "class",
    "return",
    "if",
    "elif",
    "else",
    "for",
    "while",
    "in",
    "not",
    "and",
    "or",
    "try",
    "except",
    "raise",
    "with",
    "as",
    "pass",
    "break",
    "continue",
    "True",
    "False",
    "None",
  ]);

  const PY_BUILTINS = new Set([
    "int",
    "str",
    "len",
    "max",
    "min",
    "all",
    "any",
    "zip",
    "enumerate",
    "range",
    "print",
    "input",
    "list",
    "dict",
    "set",
    "abs",
    "sum",
  ]);

  // Single-pass tokenizer so comments, strings, keywords, and numbers never overlap.
  const PY_TOKEN_RE =
    /(#[^\n]*)|([rRfFbBuU]{0,2}(?:'''[\s\S]*?'''|"""[\s\S]*?"""|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"))|\b(def)\s+([A-Za-z_]\w*)\s*\(([^)]*)\)|\b([A-Za-z_]\w*)\b|\b(\d+(?:\.\d+)?)\b/g;

  function appendToken(parent, text, className) {
    if (!text) return;
    if (!className) {
      parent.appendChild(document.createTextNode(text));
      return;
    }
    const span = document.createElement("span");
    span.className = className;
    span.textContent = text;
    parent.appendChild(span);
  }

  function renderHighlightedPython(codeEl, source) {
    const fragment = document.createDocumentFragment();
    let lastIndex = 0;
    PY_TOKEN_RE.lastIndex = 0;

    let match;
    while ((match = PY_TOKEN_RE.exec(source)) !== null) {
      if (match.index > lastIndex) {
        appendToken(fragment, source.slice(lastIndex, match.index), null);
      }

      const [
        fullMatch,
        commentTok,
        stringTok,
        defKw,
        fnName,
        fnParams,
        identTok,
        numTok,
      ] = match;

      if (commentTok !== undefined) {
        appendToken(fragment, commentTok, "tok-comment");
      } else if (stringTok !== undefined) {
        appendToken(fragment, stringTok, "tok-str");
      } else if (defKw !== undefined) {
        const afterDef = fullMatch.slice(defKw.length);
        const fnStart = afterDef.indexOf(fnName);
        const parenStart = afterDef.indexOf("(", fnStart + fnName.length);
        appendToken(fragment, defKw, "tok-kw");
        appendToken(fragment, afterDef.slice(0, fnStart), null);
        appendToken(fragment, fnName, "tok-fn");
        appendToken(fragment, afterDef.slice(fnStart + fnName.length, parenStart + 1), null);
        appendToken(fragment, fnParams, "tok-param");
        appendToken(fragment, ")", null);
      } else if (identTok !== undefined) {
        if (PY_KEYWORDS.has(identTok)) {
          appendToken(fragment, identTok, "tok-kw");
        } else if (PY_BUILTINS.has(identTok)) {
          appendToken(fragment, identTok, "tok-fn");
        } else {
          appendToken(fragment, identTok, null);
        }
      } else if (numTok !== undefined) {
        appendToken(fragment, numTok, "tok-num");
      } else {
        appendToken(fragment, fullMatch, null);
      }

      lastIndex = PY_TOKEN_RE.lastIndex;
    }

    if (lastIndex < source.length) {
      appendToken(fragment, source.slice(lastIndex), null);
    }

    codeEl.replaceChildren(fragment);
  }

  function setEngineStatus(status) {
    state.pyodideState = status;
  }

  function getSelectedTool() {
    return state.manifest.find((item) => item.id === state.selectedId) || null;
  }

  function getFilteredTools() {
    const query = state.searchQuery.trim().toLowerCase();
    return state.manifest.filter((tool) => {
      const matchesCategory =
        state.activeCategory === "All" || tool.category === state.activeCategory;
      if (!matchesCategory) return false;
      if (!query) return true;
      return (
        tool.title.toLowerCase().includes(query) ||
        tool.summary.toLowerCase().includes(query) ||
        tool.category.toLowerCase().includes(query)
      );
    });
  }

  function renderCategories() {
    const categories = ["All", ...new Set(state.manifest.map((t) => t.category))];
    el.categoryPills.replaceChildren();
    for (const category of categories) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "pill-btn" + (state.activeCategory === category ? " active" : "");
      btn.textContent = category;
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", String(state.activeCategory === category));
      btn.addEventListener("click", () => {
        state.activeCategory = category;
        renderCategories();
        renderToolList();
      });
      el.categoryPills.appendChild(btn);
    }
  }

  function renderToolList() {
    const tools = getFilteredTools();
    el.toolList.replaceChildren();
    el.toolListEmpty.classList.toggle("hidden", tools.length > 0);

    for (const tool of tools) {
      const isActive = tool.id === state.selectedId;
      const li = document.createElement("li");
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "tool-card-btn" + (isActive ? " active" : "");
      if (isActive) {
        btn.setAttribute("aria-current", "true");
      }

      const row = document.createElement("div");
      row.className = "tool-card-row";

      const titleSpan = document.createElement("span");
      titleSpan.className = "tool-card-title";
      titleSpan.textContent = tool.title;
      row.appendChild(titleSpan);

      if (isActive) {
        const dot = document.createElement("span");
        dot.className = "tool-card-dot";
        dot.setAttribute("aria-hidden", "true");
        row.appendChild(dot);
      }

      const catSpan = document.createElement("span");
      catSpan.className = "tool-card-category";
      catSpan.textContent = tool.category;

      btn.append(row, catSpan);
      btn.addEventListener("click", () => selectTool(tool.id));
      li.appendChild(btn);
      el.toolList.appendChild(li);
    }
  }

  function hideResult() {
    el.resultBanner.classList.add("hidden");
    el.resultBanner.classList.remove(
      "result-success",
      "result-false",
      "result-waiting",
      "result-error"
    );
    el.resultBadge.textContent = "";
    el.resultMeta.textContent = "";
    el.resultValue.textContent = "";
  }

  function showError(message) {
    el.resultBanner.className = "result-banner result-error";
    el.resultBadge.textContent = "Check Input";
    el.resultMeta.textContent = "";
    el.resultValue.textContent = message;
  }

  function showSuccess(tool, payload) {
    const fmt = tool.output_format || { kind: "text" };
    if (fmt.kind === "boolean_map") {
      const truthy = Array.isArray(fmt.truthy) ? fmt.truthy : ["true", "1"];
      const isTrue = truthy.includes(payload.raw_value);
      el.resultBanner.className =
        "result-banner " + (isTrue ? "result-success" : "result-false");
      el.resultBadge.textContent = isTrue ? "Pass" : "Result";
      el.resultMeta.textContent = `Raw output: ${payload.raw_value}`;
      el.resultValue.textContent = isTrue
        ? fmt.true_label || "Yes"
        : fmt.false_label || "No";
      return;
    }

    el.resultBanner.className = "result-banner result-success";
    el.resultBadge.textContent = "Result";
    if (fmt.kind === "number") {
      el.resultMeta.textContent = fmt.unit || "";
      el.resultValue.textContent = fmt.unit
        ? `${payload.formatted_value} ${fmt.unit}`
        : payload.formatted_value;
      return;
    }

    el.resultMeta.textContent = "";
    el.resultValue.textContent =
      payload.formatted_value === "" ? "(empty text)" : payload.formatted_value;
  }

  async function loadToolSource(filename) {
    if (state.sourceCache.has(filename)) {
      return state.sourceCache.get(filename);
    }
    const resp = await fetch(`./${encodeURIComponent(filename)}`);
    if (!resp.ok) {
      throw new Error(`Could not load ${filename} (HTTP ${resp.status}).`);
    }
    const text = await resp.text();
    state.sourceCache.set(filename, text);
    return text;
  }

  function configureInputField(tool) {
    const spec = tool.input || {};
    el.toolInputLabel.textContent = spec.label || "Input";
    el.toolInput.value = "";
    el.toolInput.placeholder = spec.placeholder || "";

    if (spec.type === "integer") {
      el.toolInput.type = "number";
      el.toolInput.step = "1";
      if (typeof spec.min === "number") {
        el.toolInput.min = String(spec.min);
      } else {
        el.toolInput.removeAttribute("min");
      }
      if (typeof spec.max === "number") {
        el.toolInput.max = String(spec.max);
      } else {
        el.toolInput.removeAttribute("max");
      }
      el.toolInput.removeAttribute("maxlength");
      const minText = typeof spec.min === "number" ? spec.min : 0;
      const maxText = typeof spec.max === "number" ? spec.max : 200;
      el.inputHint.textContent = `Enter a whole number between ${minText} and ${maxText}.`;
    } else {
      el.toolInput.type = "text";
      el.toolInput.removeAttribute("min");
      el.toolInput.removeAttribute("max");
      el.toolInput.removeAttribute("step");
      const maxLen = typeof spec.max_length === "number" ? spec.max_length : 5000;
      el.toolInput.maxLength = maxLen;
      el.inputHint.textContent = `Up to ${maxLen.toLocaleString()} characters.`;
    }
  }

  async function selectTool(toolId) {
    const tool = state.manifest.find((t) => t.id === toolId);
    if (!tool) return;

    state.selectedId = tool.id;
    state.pendingRun = null;
    renderToolList();
    hideResult();

    el.workspaceLoading.classList.add("hidden");
    el.workspaceCard.classList.remove("hidden");

    el.toolCategoryBadge.textContent = tool.category;
    el.toolTitle.textContent = tool.title;
    el.toolSummary.textContent = tool.summary;
    el.sourceFilename.textContent = tool.file;
    el.sourceCode.textContent = "Loading Python source…";

    configureInputField(tool);

    const examples = Array.isArray(tool.examples) ? tool.examples : [];
    el.exampleChips.replaceChildren();
    el.examplesSection.classList.toggle("hidden", examples.length === 0);
    for (const ex of examples) {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "chip-btn";
      chip.textContent = `${ex.label}: "${ex.value}"`;
      chip.addEventListener("click", () => {
        el.toolInput.value = ex.value;
        executeCurrentTool();
      });
      el.exampleChips.appendChild(chip);
    }

    try {
      const source = await loadToolSource(tool.file);
      if (state.selectedId === tool.id) {
        renderHighlightedPython(el.sourceCode, source);
      }
    } catch (err) {
      if (state.selectedId === tool.id) {
        el.sourceCode.textContent = err.message;
      }
    }
  }

  function validateClientInput(tool, rawValue) {
    const spec = tool.input || {};
    if (spec.type === "integer") {
      const trimmed = rawValue.trim();
      if (!trimmed || !/^-?\d+$/.test(trimmed)) {
        return "Please enter a valid whole number (digits only).";
      }
      const num = Number(trimmed);
      const min = typeof spec.min === "number" ? spec.min : 0;
      const max = typeof spec.max === "number" ? spec.max : 200;
      if (!Number.isSafeInteger(num) || num < min || num > max) {
        return `Please enter a whole number between ${min} and ${max}.`;
      }
      return null;
    }

    const maxLen = typeof spec.max_length === "number" ? spec.max_length : 10000;
    if (rawValue.length > maxLen) {
      return `Input is too long (maximum ${maxLen} characters).`;
    }
    if (spec.allow_empty === false && rawValue === "") {
      return "Please enter some text before running.";
    }
    return null;
  }

  async function executeCurrentTool() {
    const tool = getSelectedTool();
    if (!tool) return;

    const rawValue = el.toolInput.value;
    const clientError = validateClientInput(tool, rawValue);
    if (clientError) {
      showError(clientError);
      return;
    }

    if (state.pyodideState === "loading") {
      state.pendingRun = { toolId: tool.id, rawValue };
      el.resultBanner.className = "result-banner result-waiting";
      el.resultBadge.textContent = "Waiting";
      el.resultMeta.textContent = "";
      el.resultValue.textContent =
        "Python engine is still loading—your result will appear automatically in a moment.";
      return;
    }

    if (state.pyodideState === "error" || !state.runSolutionJson) {
      showError(
        "The interactive Python engine could not be loaded (you may be offline). You can still inspect the Python source code below."
      );
      return;
    }

    el.runButton.disabled = true;
    try {
      const source = await loadToolSource(tool.file);
      const rawJson = state.runSolutionJson(
        source,
        tool.function,
        rawValue,
        JSON.stringify(tool.input || {})
      );
      const payload = JSON.parse(rawJson);
      if (state.selectedId !== tool.id) return;

      if (payload.ok) {
        showSuccess(tool, payload);
      } else {
        showError(payload.error || "Unable to process input.");
      }
    } catch (err) {
      showError(err.message || "Execution failed.");
    } finally {
      el.runButton.disabled = false;
    }
  }

  function waitForPyodideScript() {
    if (typeof window.loadPyodide === "function") {
      return Promise.resolve();
    }
    const scriptEl = document.getElementById("pyodide-script");
    if (!scriptEl) {
      return Promise.reject(new Error("Pyodide script tag not found."));
    }
    return new Promise((resolve, reject) => {
      scriptEl.addEventListener("load", () => {
        if (typeof window.loadPyodide === "function") {
          resolve();
        } else {
          reject(new Error("Pyodide loaded without loadPyodide."));
        }
      });
      scriptEl.addEventListener("error", () => {
        reject(new Error("Failed to download Pyodide runtime."));
      });
    });
  }

  async function initPyodideEngine() {
    try {
      await waitForPyodideScript();
      const pyodide = await window.loadPyodide();
      const runnerResp = await fetch("./web/runner.py");
      if (!runnerResp.ok) {
        throw new Error(`Could not load web/runner.py (HTTP ${runnerResp.status}).`);
      }
      const runnerSource = await runnerResp.text();
      await pyodide.runPythonAsync(runnerSource);
      state.runSolutionJson = pyodide.globals.get("run_solution_json");
      setEngineStatus("ready");

      if (state.pendingRun && state.pendingRun.toolId === state.selectedId) {
        el.toolInput.value = state.pendingRun.rawValue;
        state.pendingRun = null;
        executeCurrentTool();
      }
    } catch (err) {
      console.error("Pyodide initialization error:", err);
      setEngineStatus("error");
      if (state.pendingRun && state.pendingRun.toolId === state.selectedId) {
        state.pendingRun = null;
        showError(
          "The interactive Python engine could not be loaded. Check your internet connection and reload."
        );
      }
    }
  }

  async function bootstrap() {
    el.toolSearch.addEventListener("input", (event) => {
      state.searchQuery = event.target.value;
      renderToolList();
    });

    el.runnerForm.addEventListener("submit", (event) => {
      event.preventDefault();
      executeCurrentTool();
    });

    const pyodidePromise = initPyodideEngine();

    try {
      const resp = await fetch("./web/manifest.json");
      if (!resp.ok) {
        throw new Error(`Failed to load web/manifest.json (HTTP ${resp.status}).`);
      }
      const manifest = await resp.json();
      state.manifest = Array.isArray(manifest) ? manifest : [];
      if (el.repoToolCount) {
        el.repoToolCount.textContent = String(state.manifest.length);
      }
      renderCategories();
      renderToolList();
      if (state.manifest.length > 0) {
        await selectTool(state.manifest[0].id);
      } else {
        el.workspaceLoading.textContent = "No Python tools found in manifest.";
      }
    } catch (err) {
      el.workspaceLoading.textContent = `Could not load tool directory: ${err.message}`;
    }

    await pyodidePromise;
  }

  document.addEventListener("DOMContentLoaded", bootstrap);
})();
