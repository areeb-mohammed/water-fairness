---
name: water-fairness-ui
description: Build and review Water Fairness run tables, network maps, comparisons, operator schedules, approval forms, and reports. Use for changes to wf/web or visual, accessibility, and print checks on these pages.
---

# Water Fairness UI

Read the UI rules in the repository root's `AGENTS.md` twice before writing HTML or CSS. Use them as the source for the palette, font sizes, typography, and layout. Read the current task for its required routes and checks.

- Use FastAPI and Jinja2 templates, one plain stylesheet, and self-hosted IBM Plex Sans and Mono. Keep JavaScript limited to interactions that need it.
- Use semantic tables with scoped headers and put units in the column headers. Right-align numbers with tabular figures. Keep run metadata in a thin top bar and place the network map beside the results on wide screens. Stack those sections on narrow screens and keep any table overflow within its own container.
- Draw the SVG from network coordinates on the server. Use the same map extent and scale for before-and-after comparisons. Pair the cividis supply scale with a labelled legend, text values, and an outline for the worst-served nodes. Give demand, supply ratio, and node ID in each node's title and make the data available in text to keyboard and screen reader users.
- Show the recorded approval state wherever a schedule appears. Use the specified simulation-only label until approval is recorded. Keep the schedule's zone, valve, times, duration, and sign-off readable in a black-and-white A4 printout.
- Use the run data for metrics, units, and report figures. Keep missing values visible and distinct from zero.

For the pages in scope, use TestClient for route and form checks. Capture Playwright screenshots at 1440 × 900 and 390 × 844 under `docs/screens/`, compare each with the UI rules, and fix any violations. Run axe in Playwright and resolve serious and critical findings. For the schedule, also print to PDF and verify that it fits one A4 page.
