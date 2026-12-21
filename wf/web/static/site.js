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
