const mapInspectors = new Map();

for (const button of document.querySelectorAll("[data-print]")) {
  button.hidden = false;
  button.addEventListener("click", () => window.print());
}

for (const workspace of document.querySelectorAll("[data-map]")) {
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
