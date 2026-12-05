import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";

interface Measurement {
  id: string; claim: string; estimate: string; name: string; panel: "budget" | "pooled"; setting: string;
  tally: number | null; tally_open: boolean; value: string; lo: string | null; hi: string | null; n: string; unit: string; evidence: string;
}
interface Claim { id: string; text: string; label: string; evidence: string[]; display_values: string[] }
interface BenchData extends StudyData { measurements: Measurement[]; scale: { min: string; max: string; margin: string; margin_claim: string } }

const PREF_KEY = "thriftllm-bench";
const DEFAULT_PAIR = { a: "indep-1e-4", b: "emp-1e-4" };
const SAVED_PAIR = { a: "size-1", b: "size-4plus" };
const PANELS: { key: Measurement["panel"]; title: string }[] = [
  { key: "budget", title: "At 1e-4 USD per query, 432 test queries" },
  { key: "pooled", title: "Pooled over the 5 budgets" },
];

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string): HTMLElementTagNameMap[K] => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};

function tallySvg(m: Measurement): SVGSVGElement {
  const ns = "http://www.w3.org/2000/svg";
  const count = m.tally ?? 0;
  const width = 5 * count + (m.tally_open ? 8 : 0);
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "tally");
  svg.setAttribute("viewBox", `0 0 ${width} 16`);
  svg.setAttribute("width", String(width));
  svg.setAttribute("height", "16");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  let d = "";
  for (let i = 0; i < count; i++) d += `M${2 + 5 * i} 1v14`;
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", d);
  svg.append(path);
  if (m.tally_open) {
    const open = document.createElementNS(ns, "path");
    open.setAttribute("class", "tally-open");
    open.setAttribute("d", count === 2 ? `M${2 + 5 * count} 1v14` : `M${5 * count + 1} 8h6M${5 * count + 4} 5v6`);
    svg.append(open);
  }
  return svg;
}

function pathNode(text: string): DocumentFragment {
  const frag = document.createDocumentFragment();
  for (const part of text.split(/(?<=[/#_.@])/)) { frag.append(part, document.createElement("wbr")); }
  return frag;
}

function relation(a: Measurement, b: Measurement): { kind: string; text: string } {
  if (a.id === b.id) return { kind: "same measurement", text: "The same measurement is chosen twice." };
  if (a.panel === "budget" && b.panel === "budget")
    return { kind: "same setting", text: "Same setting and chosen sets: 1e-4 USD per query, 432 test queries. Paired comparison: C10." };
  if (a.panel === "pooled" && b.panel === "pooled")
    return { kind: "same setting", text: "Same setting, pooled over the 5 budgets; the groups hold different query-budget pairs." };
  return { kind: "different settings", text: "Different settings: read them side by side, not as a paired difference." };
}

function render(raw: StudyData): void {
  const data = raw as BenchData;
  const byId = new Map(data.measurements.map((m) => [m.id, m]));
  const claims = new Map((data.claims as unknown as Claim[]).map((c) => [c.id, c]));
  const saved = readPrefs(PREF_KEY, DEFAULT_PAIR);
  const pair = { a: byId.has(saved.a) ? saved.a : DEFAULT_PAIR.a, b: byId.has(saved.b) ? saved.b : DEFAULT_PAIR.b };

  app.replaceChildren();
  const form = el("div", { class: "pickers" });
  const pickers: Record<"a" | "b", HTMLSelectElement> = { a: el("select", { id: "pick-a" }), b: el("select", { id: "pick-b" }) };
  (["a", "b"] as const).forEach((side) => {
    const wrap = el("div", { class: "picker" });
    const label = el("label", { for: `pick-${side}` }, side === "a" ? "First" : "Second");
    for (const panel of PANELS) {
      const group = el("optgroup", { label: panel.title });
      for (const m of data.measurements.filter((x) => x.panel === panel.key)) group.append(el("option", { value: m.id }, m.name));
      pickers[side].append(group);
    }
    pickers[side].value = pair[side];
    pickers[side].addEventListener("change", () => { pair[side] = pickers[side].value; update(); });
    wrap.append(label, pickers[side]);
    form.append(wrap);
  });

  const note = el("p", { id: "compare-note", class: "compare-note", "aria-live": "polite" });
  const cards = el("div", { class: "stack-grid cards" });
  const cardEls = { a: el("article", { id: "card-a", class: "card" }), b: el("article", { id: "card-b", class: "card" }) };
  cards.append(cardEls.a, cardEls.b);

  const figure = el("figure", { class: "chart", id: "chart" });
  const caption = el("figcaption", {}, `Gap above the realized vote score with 95% intervals; dashed rule: the ${data.scale.margin} margin.`);
  figure.append(caption);
  const min = parseFloat(data.scale.min), max = parseFloat(data.scale.max);
  const pos = (v: string) => `${(((parseFloat(v) - min) / (max - min)) * 100).toFixed(2)}%`;
  const rows = new Map<string, HTMLElement>();
  for (const panel of PANELS) {
    figure.append(el("h3", { class: "panel-title" }, panel.title));
    const list = el("ul", { class: "rows" });
    for (const m of data.measurements.filter((x) => x.panel === panel.key)) {
      const row = el("li", { class: "row", "data-id": m.id });
      const label = el("div", { class: "row-label" });
      if (m.tally) label.append(tallySvg(m));
      label.append(el("span", { class: "row-name" }, m.name));
      label.append(el("span", { class: "row-pick" }));
      const track = el("div", { class: "track", "aria-hidden": "true" });
      track.append(el("span", { class: "rule zero", style: `left:${pos("0")}` }), el("span", { class: "rule margin", style: `left:${pos(data.scale.margin)}` }));
      if (m.lo && m.hi) track.append(el("span", { class: "ci", style: `left:${pos(m.lo)};width:calc(${pos(m.hi)} - ${pos(m.lo)})` }));
      track.append(el("span", { class: `dot ${m.estimate === "PA_emp" ? "dot-emp" : ""}`, style: `left:${pos(m.value)}` }));
      const value = el("div", { class: "row-value" }, m.value);
      if (m.lo && m.hi) value.append(" ", `(${m.lo} to ${m.hi})`);
      if (m.panel === "pooled") value.append(el("span", { class: "row-n" }, `n = ${m.n} pairs`));
      row.append(label, track, value);
      list.append(row);
      rows.set(m.id, row);
    }
    figure.append(list);
  }
  const axis = el("div", { class: "row axis-row", "aria-hidden": "true" });
  const axisTrack = el("div", { class: "axis-track" });
  axisTrack.append(el("span", { style: `left:${pos("0")}` }, "0"), el("span", { style: `left:${pos(data.scale.margin)}` }, data.scale.margin));
  axis.append(el("div"), axisTrack, el("div"));
  figure.append(axis);

  const actions = el("div", { class: "bench-actions" });
  const exportBtn = el("button", { id: "export", class: "button primary", type: "button" }, "Download comparison");
  const playBtn = el("button", { id: "play", class: "button", type: "button" }, "Play set sizes");
  const pauseBtn = el("button", { id: "pause", class: "button", type: "button" }, "Pause");
  const playState = el("p", { id: "playstate", class: "playstate", role: "status" }, "ready");
  actions.append(exportBtn, playBtn, pauseBtn, playState);
  if (reducedMotion.matches) { playBtn.hidden = true; pauseBtn.hidden = true; playState.textContent = "set-size steps shown without motion"; }

  app.append(form, note, cards, figure, actions);

  function fillCard(card: HTMLElement, side: "a" | "b", m: Measurement): void {
    const c = claims.get(m.claim)!;
    card.replaceChildren();
    const title = el("h3", { class: "card-title" });
    title.append(el("span", { class: "card-side" }, side === "a" ? "First: " : "Second: "));
    if (m.tally) title.append(tallySvg(m));
    title.append(m.name, el("span", { class: "card-setting" }, m.setting));
    card.append(title);
    const value = el("p", { class: "card-value" });
    value.append(el("span", { class: "num big" }, m.value), " ", m.lo && m.hi ? `(${m.lo} to ${m.hi})` : "(no interval reported)");
    card.append(value, el("p", { class: "card-claim" }, `${c.id}, ${c.label}`));
    const more = el("details", { class: "card-evidence" });
    more.append(el("summary", {}, "Evidence"), el("p", { class: "claim-text" }, c.text));
    const paths = el("p", { class: "paths" });
    [m.evidence, ...c.evidence.filter((e) => e !== m.evidence)].forEach((e, i) => { if (i) paths.append(el("br")); paths.append(pathNode(e)); });
    more.append(paths);
    card.append(more);
  }

  function update(): void {
    const a = byId.get(pair.a)!, b = byId.get(pair.b)!;
    pickers.a.value = a.id; pickers.b.value = b.id;
    fillCard(cardEls.a, "a", a);
    fillCard(cardEls.b, "b", b);
    note.textContent = relation(a, b).text;
    for (const [id, row] of rows) {
      row.classList.toggle("is-picked", id === a.id || id === b.id);
      const tag = row.querySelector<HTMLElement>(".row-pick")!;
      tag.textContent = id === a.id && id === b.id ? "first and second" : id === a.id ? "first" : id === b.id ? "second" : "";
    }
    writePrefs(PREF_KEY, pair);
  }

  exportBtn.addEventListener("click", () => {
    const a = byId.get(pair.a)!, b = byId.get(pair.b)!;
    const strip = (m: Measurement) => ({ id: m.id, claim: m.claim, estimate: m.estimate, name: m.name, setting: m.setting, value: m.value, lo: m.lo, hi: m.hi, n: m.n, unit: m.unit, evidence: m.evidence });
    downloadJson("thriftllm-gap-comparison.json", { comparison: { first: strip(a), second: strip(b), relation: relation(a, b).kind } }, data, [...new Set([a.claim, b.claim])]);
  });

  const sizes = data.measurements.filter((m) => m.panel === "pooled").map((m) => m.id);
  let fresh = true;
  const playback = new Playback(sizes.length, 1200, (i) => { pair.b = sizes[i]; update(); }, (s) => { playState.textContent = s; if (s === "done") fresh = true; });
  playBtn.addEventListener("click", () => { if (fresh) playback.jump(0); fresh = false; playback.play(); });
  pauseBtn.addEventListener("click", () => playback.pause());
  if (reducedMotion.matches) { pair.b = sizes[sizes.length - 1]; }

  document.querySelector("#open-saved")?.addEventListener("click", () => { pair.a = SAVED_PAIR.a; pair.b = SAVED_PAIR.b; fresh = true; update(); });
  update();
  renderClaims(data.claims as unknown as Claim[]);
}

const CLAIM_GROUPS: { title: string; ids: string[] }[] = [
  { title: "Mechanism, 1,728 historical queries", ids: ["C2"] },
  { title: "At 1e-4 USD per query, 432 test queries", ids: ["C1", "C3", "C6", "C7", "C8", "C10"] },
  { title: "Across the 5 budgets", ids: ["C4", "C5"] },
  { title: "Selecting with PA_emp instead, at 1e-4 and across the 5 budgets", ids: ["C9"] },
  { title: "Development slice, 349 historical queries", ids: ["C11"] },
  { title: "Checks on the whole run", ids: ["C12"] },
];

function renderClaims(list: Claim[]): void {
  const box = document.querySelector<HTMLElement>("#claims-list")!;
  const byId = new Map(list.map((c) => [c.id, c]));
  const placed = new Set(CLAIM_GROUPS.flatMap((g) => g.ids));
  const groups = [...CLAIM_GROUPS, { title: "Other claims", ids: list.map((c) => c.id).filter((id) => !placed.has(id)) }];
  const nodes: HTMLElement[] = [];
  for (const g of groups) {
    const items = g.ids.map((id) => byId.get(id)).filter((c): c is Claim => c !== undefined);
    if (!items.length) continue;
    nodes.push(el("h3", { class: "claim-group" }, g.title));
    const ul = el("ul", { class: "claim-list" });
    for (const c of items) {
      const li = el("li");
      const meta = el("p", { class: "claim-meta" }, `Label: ${c.label}. Evidence: `);
      c.evidence.forEach((e, i) => { if (i) meta.append(", "); meta.append(pathNode(e)); });
      li.append(el("p", {}, `${c.id}. ${c.text}`), meta);
      ul.append(li);
    }
    nodes.push(ul);
  }
  box.replaceChildren(...nodes);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    if (!Array.isArray((data as BenchData).measurements)) throw new Error("unexpected data shape");
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
