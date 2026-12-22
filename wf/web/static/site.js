const mapInspectors = new WeakMap();

for (const button of document.querySelectorAll("[data-print]")) {
  button.hidden = false;
  button.addEventListener("click", () => window.print());
}

document.querySelectorAll("[data-map]").forEach(attachMap);

function attachMap(workspace) {
  const controls = workspace.querySelector("[data-node-controls]");
  const picker = workspace.querySelector("[data-node-picker]");
  const worstOnly = workspace.querySelector("[data-worst-only]");
  const nodes = new Map(
    Array.from(workspace.querySelectorAll("[data-node]"), node => [node.dataset.node, node]),
  );
  const readout = workspace.querySelectorAll("[data-node-value]");
  let current = nodes.get(picker.value);

  function selectNode(name) {
    const node = nodes.get(name);
    if (!node || node.hasAttribute("hidden")) return;

    current?.classList.remove("current-node");
    current = node;
    current.classList.add("current-node");
    picker.value = name;
    for (const field of readout) field.textContent = node.dataset[field.dataset.nodeValue];
  }

  function inspect(name) {
    selectNode(name);
    const pair = workspace.closest("[data-map-sync]");
    if (pair) {
      for (const other of pair.querySelectorAll("[data-map]")) {
        if (other !== workspace) mapInspectors.get(other)?.(name);
      }
    }
  }

  mapInspectors.set(workspace, selectNode);
  controls.hidden = false;
  workspace.classList.add("interactive-map");
  picker.addEventListener("change", () => inspect(picker.value));
  workspace.querySelector("svg").addEventListener("click", event => {
    const node = event.target.closest("[data-node]");
    if (node) inspect(node.dataset.node);
  });
  worstOnly.addEventListener("change", () => {
    for (const item of workspace.querySelectorAll("[data-worst]")) {
      item.toggleAttribute("hidden", worstOnly.checked && item.dataset.worst !== "true");
    }
    for (const option of picker.options) {
      option.disabled = nodes.get(option.value).hasAttribute("hidden");
      option.hidden = option.disabled;
    }
    if (current.hasAttribute("hidden")) {
      const available = Array.from(picker.options).find(option => !option.disabled);
      if (available) inspect(available.value);
    }
  });
}

const scene = document.querySelector("#explore");
if (scene) {
  const network = scene.querySelector("#benchmark");
  network.addEventListener("change", () => {
    for (const panel of scene.querySelectorAll("[data-network]")) {
      panel.hidden = panel.dataset.network !== network.value;
    }
    document.querySelector(".nav-action").href =
      scene.querySelector("[data-network]:not([hidden]) .chart-footer a").href;
  });
  network.dispatchEvent(new Event("change"));

  for (const [selector, panels] of [[".chapters", ".story"], [".measures", ".glass [data-network]"]]) {
    const group = scene.querySelector(selector);
    group.hidden = false;
    const buttons = group.querySelectorAll("button");
    buttons.forEach((button, index) => {
      button.addEventListener("click", () => {
        buttons.forEach(item => item.setAttribute("aria-pressed", String(item === button)));
        for (const panel of scene.querySelectorAll(panels)) {
          panel.querySelectorAll(":scope > p, :scope > .bars").forEach((item, i) => {
            item.hidden = index !== i;
          });
        }
      });
    });
  }

  const motion = scene.querySelector("#motion");
  motion.hidden = false;
  motion.addEventListener("click", () => {
    const paused = scene.classList.toggle("paused");
    motion.textContent = paused ? "Resume motion" : "Pause motion";
  });
}

const lab = document.querySelector("#schedule-lab");
if (lab) {
  const results = JSON.parse(lab.querySelector("#town-data").textContent);
  const slider = lab.querySelector("#cutoff");
  const rows = lab.querySelectorAll("[data-town]");
  const pane = lab.querySelector("#preview-map");
  const status = lab.querySelector("#map-status");
  const benchmark = document.querySelector("#benchmark");
  const town = new URLSearchParams(location.search).get("town");
  if (Object.hasOwn(results, town)) {
    benchmark.value = town;
    benchmark.dispatchEvent(new Event("change"));
  }
  let active = benchmark.value;
  let timer, request;
  let visible = false;

  async function loadMap(name, minutes) {
    const controller = new AbortController();
    request = controller;
    const url = pane.dataset.url.replace("/TOWN/1140", "/" + encodeURIComponent(name) + "/" + minutes);
    try {
      const html = window.recordedPreview
        ? await window.recordedPreview(name, minutes, controller.signal)
        : await fetch(url, { signal: controller.signal }).then(response => {
          if (!response.ok) throw new Error("Map unavailable");
          return response.text();
        });
      if (controller.signal.aborted) return;
      const previous = pane.dataset.town === name ? pane.querySelector("select")?.value : null;
      pane.innerHTML = html;
      pane.dataset.town = name;
      const workspace = pane.querySelector("[data-map]");
      if (workspace) {
        attachMap(workspace);
        if (previous) mapInspectors.get(workspace)(previous);
      }
      pane.hidden = false;
      status.textContent = "";
    } catch (error) {
      if (!controller.signal.aborted) status.textContent = "Map unavailable. Move the slider or select a town to retry.";
    }
  }

  function updateImpact() {
    const minutes = Number(slider.value);
    const time = [Math.floor(minutes / 60), minutes % 60].map(n => String(n).padStart(2, "0")).join(":");
    slider.setAttribute("aria-valuetext", time);
    lab.querySelector("#close-time").value = time;
    slider.style.setProperty("--elapsed", ((minutes - 30) / 1410 * 100) + "%");
    for (const row of rows) {
      const name = row.dataset.town;
      const current = results[name][minutes];
      const baseline = results[name][1140];
      const score = Number(current.equity) * 100;
      const change = score - Number(baseline.equity) * 100;
      row.classList.toggle("selected-run", name === active);
      row.querySelector("button").setAttribute("aria-pressed", String(name === active));
      const value = row.querySelector("[data-score]");
      value.textContent = current.rejected ? "Rejected" : score.toFixed(1);
      value.classList.toggle("rejected", Boolean(current.rejected));
      row.querySelector("i").style.width = score + "%";
      row.querySelector("[data-change]").textContent = current.rejected || baseline.rejected
        ? "—" : (change > 0.05 ? "+" : "") + change.toFixed(1);
      row.querySelector("[data-water]").textContent = Number(current.volume).toLocaleString("en-US", { maximumFractionDigits: 0 });
    }
    const result = results[active][minutes];
    lab.querySelector("#town-note").textContent = active + " at " + time + " · " +
      (result.rejected ? "Rejected. " + result.rejected + "." :
       "Equity " + (result.equity * 100).toFixed(1) + "%. Lowest tenth " + (result.worst_decile * 100).toFixed(1) + "%.") +
      " Minimum pressure " + Number(result.pressure).toFixed(2) + " m.";
    if (!visible) return;
    clearTimeout(timer);
    request?.abort();
    pane.hidden = true;
    status.textContent = "Simulating " + active + " at " + time + "…";
    timer = setTimeout(() => loadMap(active, minutes), 280);
  }

  function selectTown(name) {
    active = name;
    updateImpact();
  }
  for (const row of rows) row.querySelector("button").addEventListener("click", () => selectTown(row.dataset.town));
  benchmark.addEventListener("change", () => selectTown(benchmark.value));
  slider.addEventListener("input", updateImpact);
  lab.querySelector("#reset-time").addEventListener("click", () => {
    slider.value = 1140;
    updateImpact();
  });
  updateImpact();
  const observer = new IntersectionObserver(entries => {
    if (entries.some(entry => entry.isIntersecting)) {
      visible = true;
      observer.disconnect();
      updateImpact();
    }
  });
  observer.observe(lab);
}
