// Netlify serves precomputed node values, with one shared SVG per town.
async function recordedValues(town, kind, index, signal) {
  const chunk = index - index % 10;
  const response = await fetch("/maps/" + town + "-" + kind + "-" + chunk + ".json", { signal });
  if (!response.ok) throw new Error("Scenario unavailable");
  return (await response.json())[index % 10];
}

function paintSupply(container, values) {
  const circles = container.querySelectorAll("[data-node]");
  const rows = container.querySelectorAll("tbody tr[data-worst]");
  circles.forEach((circle, index) => {
    const name = circle.dataset.node;
    const [demand, delivered, ratio, pressure, color, worst] = values.nodes[name];
    Object.assign(circle.dataset, {
      demand: demand.toFixed(2) + " m³", delivered: delivered.toFixed(2) + " m³",
      ratio: ratio.toFixed(1) + "%", pressure: pressure === null ? "—" : pressure.toFixed(1) + " m",
      worst: String(Boolean(worst)),
    });
    circle.setAttribute("fill", color);
    circle.setAttribute("r", worst ? "3.6" : "2.6");
    circle.classList.toggle("shortfall", Boolean(worst));
    circle.classList.toggle("current-node", name === values.first);
    circle.querySelector("title").textContent = name + " · demand " + circle.dataset.demand + " · supply " + circle.dataset.ratio;
    rows[index].dataset.worst = circle.dataset.worst;
    rows[index].cells[1].textContent = demand.toFixed(2);
    rows[index].cells[2].textContent = ratio.toFixed(1);
  });
  const picker = container.querySelector("[data-node-picker]");
  for (const option of picker.options) option.defaultSelected = option.value === values.first;
  picker.value = values.first;
  const selected = container.querySelector(".current-node");
  for (const field of container.querySelectorAll("[data-node-value]")) {
    field.textContent = selected.dataset[field.dataset.nodeValue];
  }
}

window.recordedPreview = async function(town, minutes, signal) {
  const [response, values] = await Promise.all([
    fetch("/maps/" + town + ".txt", { signal }),
    recordedValues(town, "slider", minutes / 30 - 1, signal),
  ]);
  if (!response.ok) throw new Error("Map unavailable");
  const fragment = document.createElement("div");
  fragment.innerHTML = await response.text();
  const time = String(Math.floor(minutes / 60)).padStart(2,"0") + (minutes % 60 ? ":30" : ":00");
  fragment.querySelector("h3").textContent = town + " · 00:00–" + time;
  fragment.querySelector("svg title").textContent = town + " supply at " + time;
  paintSupply(fragment, values);
  return fragment.innerHTML;
};

const query = new URLSearchParams(location.search);
const filters = document.querySelector(".library-runs form");
if (filters && ["network", "method", "status"].some(name => query.get(name))) {
  const rows = document.querySelectorAll(".library-runs tbody tr");
  let count = 0;
  for (const field of filters.querySelectorAll("select")) field.value = query.get(field.name) || "";
  for (const row of rows) {
    row.hidden = [["network","networkName"],["method","method"],["status","status"]]
      .some(([param,key]) => query.get(param) && row.dataset[key] !== query.get(param));
    if (!row.hidden) count++;
  }
  document.querySelector(".results-count").textContent = count + " of " + rows.length + " runs";
  if (!count) document.querySelector(".library-runs tbody").innerHTML = '<tr><td colspan="8">No runs match these filters.</td></tr>';
  filters.insertAdjacentHTML("beforeend", '<a class="filter-reset" href="/#library">Reset</a>');
}

const draws = document.querySelector("[data-scenarios]");
if (draws && query.has("draw")) {
  const number = Number(query.get("draw"));
  const view = document.querySelector("#scenario-results");
  view.hidden = true;
  const status = document.createElement("p");
  status.setAttribute("role","status");
  draws.after(status);
  draws.querySelectorAll("a").forEach(link => link.remove());
  if (Number.isInteger(number) && number >= 1 && number <= 200) {
    status.textContent = "Loading scenario " + number + "…";
    draws.elements.draw.value = number;
    if (number > 1) draws.insertAdjacentHTML("beforeend", '<a href="?draw=' + (number-1) + '">Previous</a>');
    if (number < 200) draws.insertAdjacentHTML("beforeend", '<a href="?draw=' + (number+1) + '">Next</a>');
    recordedValues(draws.dataset.scenarios, "draw", number-1).then(values => {
      paintSupply(view, values);
      view.querySelector("h2").textContent = "Scenario " + number;
      const metrics = view.querySelector("section:last-child");
      metrics.querySelector("h2").textContent = values.rejected ? "Rejected" : "Passed limits";
      metrics.querySelector(".rejection-summary")?.remove();
      if (values.rejected) {
        const reason = document.createElement("p");
        reason.className = "rejection-summary";
        reason.textContent = values.rejected + ". Map values are diagnostic only.";
        metrics.querySelector("h2").after(reason);
      }
      metrics.querySelector("thead th:last-child").textContent = "Scenario " + number;
      const cells = metrics.querySelectorAll("tbody td:last-child");
      [values.equity, values.decile, values.volume].forEach((value, i) => cells[i].textContent = value);
      view.querySelector("select").dispatchEvent(new Event("change"));
      status.remove();
      view.hidden = false;
    }).catch(() => { status.textContent = "Could not load this draw. Please retry."; });
  } else {
    status.textContent = "Choose a draw from 1 to 200.";
  }
}
