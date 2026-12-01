#!/usr/bin/env python3
"""Build the offline, bilingual priority save evidence view."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "cases.json"
INDEX_PATH = HERE / "index.html"
MANIFEST_PATH = HERE / "manifest.json"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def read_asset(path: str) -> tuple[bytes, str | None]:
    candidate = (HERE / path).resolve(strict=True)
    candidate.relative_to(HERE)
    raw = candidate.read_bytes()
    suffix = candidate.suffix.lower()
    if suffix in {".sav", ".dat"}:
        return raw, None
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw, raw.decode("utf-16")
    try:
        return raw, raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        if suffix == ".log":
            return raw, raw.decode("cp932", errors="replace")
        return raw, None


def _page_payload(data: dict) -> dict:
    cases = []
    for case in data["cases"]:
        item = dict(case)
        item["artifacts"] = []
        for artifact in case.get("artifacts", []):
            raw, preview = read_asset(artifact["path"])
            if preview is not None:
                preview = preview.replace("\r\n", "\n").replace("\r", "\n")
            item["artifacts"].append({**artifact, "preview": preview})
        cases.append(item)
    return {"scope": data["scope"], "cases": cases}


def render_index(data: dict) -> bytes:
    payload = json.dumps(_page_payload(data), ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    document = r'''<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<link rel="icon" href="data:,">
<title>Priority save case evidence</title>
<style>

:root {
  font-family: Inter, "Yu Gothic UI", Meiryo, sans-serif;
  color: #17232b;
  background: #eef2f1;
  font-synthesis: none;
  --ink: #17232b;
  --muted: #5d6c72;
  --line: #d7e0dd;
  --paper: #fff;
  --teal: #087e78;
  --soft: #e7f3f0;
  --amber: #9a5a13;
}

* { box-sizing: border-box; }
body { margin: 0; }
a { color: var(--teal); }
button, input, select { font: inherit; }
.wrap { max-width: 1440px; margin: 0 auto; padding: 32px 28px 64px; }
.hero { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 28px; align-items: end; padding: 12px 0 28px; border-bottom: 1px solid var(--line); }
.eyebrow { text-transform: uppercase; letter-spacing: .16em; font-size: 11px; color: var(--teal); font-weight: 750; }
.hero h1 { font-size: clamp(30px, 4vw, 52px); letter-spacing: -.045em; line-height: 1.02; margin: 12px 0; }
.hero p { max-width: 850px; color: var(--muted); line-height: 1.6; margin: 0; }
.counts { display: flex; gap: 10px; flex-wrap: wrap; justify-content: flex-end; }
.count { background: var(--paper); border: 1px solid var(--line); padding: 12px 15px; border-radius: 12px; min-width: 100px; }
.count strong { display: block; font-size: 24px; letter-spacing: -.04em; }
.count span { font-size: 11px; color: var(--muted); }
.toolbar { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; padding: 18px 0; }
.toolbar input { min-width: 260px; flex: 1; }
.toolbar input, .toolbar select, .toolbar button { border: 1px solid var(--line); border-radius: 9px; background: #fff; padding: 10px 12px; color: var(--ink); }
.toolbar button { cursor: pointer; font-weight: 650; }
.toolbar button.active { background: var(--ink); color: #fff; border-color: var(--ink); }
.countline { color: var(--muted); font-size: 13px; margin-left: auto; }
.case { background: var(--paper); border: 1px solid var(--line); border-radius: 16px; margin: 0 0 18px; overflow: hidden; box-shadow: 0 4px 18px #233a3510; }
.casehead { display: flex; justify-content: space-between; align-items: flex-start; gap: 20px; padding: 20px 22px 16px; border-bottom: 1px solid var(--line); }
.casehead h2 { font-size: 20px; line-height: 1.3; margin: 6px 0 5px; overflow-wrap: anywhere; }
.caseid { font-family: "IBM Plex Mono", Consolas, monospace; font-size: 11px; color: var(--muted); overflow-wrap: anywhere; }
.chips { display: flex; gap: 7px; flex-wrap: wrap; justify-content: flex-end; }
.chip { border-radius: 99px; padding: 6px 10px; background: var(--soft); color: #145b56; font-size: 11px; font-weight: 700; white-space: nowrap; }
.chip.different { background: #fff0dc; color: var(--amber); }
.casebody { padding: 18px 22px 22px; }
.question { font-weight: 650; margin: 0 0 14px; }
.panels { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
.panel { min-width: 0; background: #f7f9f8; border: 1px solid var(--line); border-radius: 12px; padding: 13px; }
.panel h3 { font-size: 12px; letter-spacing: .07em; text-transform: uppercase; color: var(--teal); margin: 0 0 9px; }
.panel p, .condition p { font-size: 13px; line-height: 1.55; color: #33434a; margin: 0 0 9px; }
.mapline { font-size: 11px; color: var(--muted); margin-top: 13px; }
.condition { margin-top: 15px; border: 1px solid var(--line); border-radius: 12px; padding: 14px; background: #fbfcfc; }
.condition h3 { margin: 0 0 10px; font-size: 14px; }
.condition-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 9px; }
.artifact { border-top: 1px solid #dfe7e4; padding-top: 8px; margin-top: 9px; }
.artifact summary { font-size: 12px; font-weight: 650; cursor: pointer; overflow-wrap: anywhere; }
.artifact-meta { font: 10px/1.55 "IBM Plex Mono", Consolas, monospace; color: var(--muted); overflow-wrap: anywhere; margin: 6px 0; }
.artifact a { font-size: 11px; font-weight: 650; text-decoration: none; }
.artifact a:hover { text-decoration: underline; }
pre { max-height: 340px; overflow: auto; white-space: pre-wrap; overflow-wrap: anywhere; background: #18272d; color: #e8f3ef; border-radius: 8px; padding: 11px; font: 11px/1.5 "IBM Plex Mono", Consolas, monospace; margin: 8px 0 0; }
pre.command { max-height: 150px; background: #eaf3f1; color: #183a3b; }
.notice { border-left: 3px solid #c88735; background: #fff8ed; padding: 12px 15px; margin: 12px 0; color: #61451f; font-size: 12px; line-height: 1.55; }
.foot { border-top: 1px solid var(--line); margin-top: 30px; padding-top: 16px; color: var(--muted); font-size: 12px; line-height: 1.6; }
.empty { padding: 30px; text-align: center; color: var(--muted); }
[hidden] { display: none !important; }
@media (max-width: 950px) {
  .panels { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .condition-grid { grid-template-columns: 1fr 1fr; }
  .hero { grid-template-columns: 1fr; }
  .counts { justify-content: flex-start; }
}
@media (max-width: 560px) {
  .wrap { padding: 20px 13px 42px; }
  .panels, .condition-grid { grid-template-columns: 1fr; }
  .casehead { display: block; padding: 16px; }
  .chips { justify-content: flex-start; margin-top: 12px; }
  .casebody { padding: 14px; }
  .countline { width: 100%; margin-left: 0; }
  .toolbar input { min-width: 100%; }
}
@media print {
  body { background: #fff; }
  .wrap { max-width: none; padding: 0; }
  .toolbar { display: none; }
  .case, .condition { break-inside: avoid; }
  .case { box-shadow: none; }
  .panels { grid-template-columns: repeat(2, 1fr); }
  pre { max-height: none; white-space: pre-wrap; color: #111; background: #f2f2f2; }
  .artifact a { color: #111; }
}
</style>
</head>
<body>
<main class="wrap">
<header class="hero"><div><div class="eyebrow" data-i18n="eyebrow"></div><h1 data-i18n="title"></h1><p data-i18n="lede"></p></div><div class="counts"><div class="count"><strong>11</strong><span data-i18n="savevarCount"></span></div><div class="count"><strong>3</strong><span data-i18n="corruptCount"></span></div><div class="count"><strong>14</strong><span data-i18n="totalCount"></span></div></div></header>
<section class="toolbar" aria-label="Filters"><input id="query" type="search" data-i18n-placeholder="search" aria-label="Search cases"><select id="family" aria-label="Case group"><option value="all" data-i18n="allGroups"></option><option value="SAVEVAR parser">SAVEVAR parser</option><option value="SAVEVAR Analysis">SAVEVAR Analysis</option><option value="corrupt-save">corrupt_save</option></select><button id="ja" class="active" type="button">日本語</button><button id="en" type="button">English</button><span id="countline" class="countline"></span></section>
<section id="cases" aria-live="polite"></section>
<footer class="foot"><p data-i18n="limits"></p><p data-i18n="source"></p></footer>
</main>
<script id="page-data" type="application/json">''' + payload + r'''</script>
<script>
(()=>{
const data = JSON.parse(document.getElementById("page-data").textContent);
const strings = {
  ja: {
    eyebrow: "互換性調査 · 優先saveケース",
    title: "Saveケース別の証拠ビュー",
    lede: "入力fixture、Emuera Native、PyEmuera 3.0.0の記録出力をケースIDごとに照合します。各リンク先は収録した原バイトまたは明示した正規化投影です。",
    savevarCount: "SAVEVARケース",
    corruptCount: "corrupt_saveケース",
    totalCount: "対象ケース",
    search: "case ID・コマンド・内容を検索",
    allGroups: "全グループ",
    showing: "件を表示",
    input: "入力",
    native: "Native",
    py: "PyEmuera 3.0.0",
    comparison: "比較",
    download: "収録ファイル",
    binary: "バイナリfixture",
    bytes: "byte",
    hash: "SHA-256",
    sourceRef: "出典記録",
    map: "調査case map",
    condition: "条件",
    family: "種別",
    verdict: "判定",
    noResults: "該当するケースはありません。",
    limits: "範囲と限界。これは既存記録のオフライン可搬ビューで、新規engine実行ではありません。SAVEVAR parser 10件では3.0.0が未実装handlerで停止し、引数別挙動を比較できません。SAVEVAR Analysis 1件は静的解析です。腐敗saveの形式はengineごとに異なります。Natural exit、画面描画、未記録の状態は推定しません。",
    source: "出典と権利。ケースmap、保存済み出力と検証記録はケース別に参照します。エンジンのlicense/noticesを同梱していますが、各fixtureや派生ログの個別権利を独立に拡張するものではありません。",
  },
  en: {
    eyebrow: "Compatibility survey · priority save cases",
    title: "Save case evidence views",
    lede: "Review each case ID across its input fixture, Emuera Native, and recorded PyEmuera 3.0.0 output. Links open included original bytes or an explicitly identified normalized projection.",
    savevarCount: "SAVEVAR cases",
    corruptCount: "corrupt_save cases",
    totalCount: "cases in scope",
    search: "Search case ID, command, or text",
    allGroups: "All groups",
    showing: "shown",
    input: "Input",
    native: "Native",
    py: "PyEmuera 3.0.0",
    comparison: "Comparison",
    download: "Included file",
    binary: "Binary fixture",
    bytes: "bytes",
    hash: "SHA-256",
    sourceRef: "Source record",
    map: "Survey case map",
    condition: "Condition",
    family: "Type",
    verdict: "Verdict",
    noResults: "No matching cases.",
    limits: "Scope and limits. This is an offline portable view of existing records, not a fresh engine run. In the ten SAVEVAR parser cases, 3.0.0 stops at its unimplemented handler, so argument-specific behavior cannot be compared. The additional SAVEVAR Analysis case is static analysis. Corrupt saves use engine-specific formats. Natural exit, screen rendering, and unrecorded state are not inferred.",
    source: "Sources and rights. Case-map entries, saved outputs, and verification records are referenced per case. Engine license/notices are included, but do not independently expand rights for each fixture or derived log.",
  },
};

let language = "ja";
const caseList = document.getElementById("cases");
const queryInput = document.getElementById("query");
const familySelect = document.getElementById("family");
const countLine = document.getElementById("countline");

function localized(value) {
  if (value && typeof value === "object") return value[language] || value.en || "";
  return String(value ?? "");
}

function label(key) {
  return strings[language][key] || key;
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function artifactDetails(artifact) {
  const details = element("details", "artifact");
  const name = artifact.path.split("/").pop();
  details.append(element("summary", "", `${artifact.side || ""} · ${name}`));
  details.append(element("div", "artifact-meta",
    `${artifact.size} ${label("bytes")} · ${label("hash")} ${artifact.sha256}`));
  if (artifact.source_sha256) {
    details.append(element("div", "artifact-meta", `source ${label("hash")} ${artifact.source_sha256}`));
  }
  if (artifact.source_ref) {
    details.append(element("div", "artifact-meta", `${label("sourceRef")} · ${artifact.source_ref}`));
  }
  if (artifact.projection_note) details.append(element("div", "notice", artifact.projection_note));
  const download = element("a", "", label("download"));
  download.href = artifact.path;
  download.download = name;
  details.append(download);
  if (artifact.preview !== null && artifact.preview !== undefined) {
    details.append(element("pre", "", artifact.preview));
  } else {
    details.append(element("div", "artifact-meta", `${label("binary")} · ${artifact.size} ${label("bytes")}`));
  }
  return details;
}

function panel(title, summary, files, command) {
  const section = element("section", "panel");
  section.append(element("h3", "", title));
  if (summary) section.append(element("p", "", localized(summary)));
  if (command) section.append(element("pre", "command", command));
  for (const file of files) section.append(artifactDetails(file));
  return section;
}

function renderCondition(caseRecord, condition) {
  const section = element("section", "condition");
  const heading = `${label("condition")} · ${condition.name} · ${condition.classification || ""}`;
  section.append(element("h3", "", heading));
  const paths = new Set(condition.artifacts || []);
  const artifacts = caseRecord.artifacts.filter((artifact) => paths.has(artifact.path));
  const columns = element("div", "condition-grid");
  columns.append(
    panel(label("input"), condition.input_summary || condition.summary,
      artifacts.filter((artifact) => artifact.role === "input"), condition.input_command),
    panel(label("native"), condition.native_observation || condition.native_summary,
      artifacts.filter((artifact) => artifact.role === "output" && artifact.side === "Emuera")),
    panel(label("py"), condition.pyemuera_observation || condition.pyemuera_summary,
      artifacts.filter((artifact) => artifact.role === "output" && artifact.side === "PyEmuera 3.0.0")),
  );
  section.append(columns);
  return section;
}

function renderCase(caseRecord) {
  const card = element("article", "case");
  const header = element("header", "casehead");
  const titleGroup = element("div");
  titleGroup.append(element("div", "caseid", caseRecord.case_id));
  titleGroup.append(element("h2", "", localized(caseRecord.title)));
  header.append(titleGroup);
  const chips = element("div", "chips");
  chips.append(element("span", "chip", caseRecord.family));
  const different = String(localized(caseRecord.verdict)).includes("different");
  chips.append(element("span", different ? "chip different" : "chip",
    `${label("verdict")} · ${localized(caseRecord.verdict)}`));
  header.append(chips);
  card.append(header);

  const body = element("div", "casebody");
  body.append(element("p", "question", localized(caseRecord.question)));
  const artifacts = caseRecord.artifacts || [];
  const conditions = caseRecord.conditions || [];
  const generalArtifacts = conditions.length
    ? artifacts.filter((artifact) => !artifact.condition)
    : artifacts;
  const panels = element("div", "panels");
  panels.append(
    panel(label("input"), caseRecord.input_summary,
      generalArtifacts.filter((artifact) => artifact.role === "input"), caseRecord.input_command),
    panel(label("native"), caseRecord.native_summary,
      generalArtifacts.filter((artifact) => artifact.role === "output" && artifact.side === "Emuera")),
    panel(label("py"), caseRecord.pyemuera_summary,
      generalArtifacts.filter((artifact) => artifact.role === "output" && artifact.side === "PyEmuera 3.0.0")),
    panel(label("comparison"), caseRecord.comparison, []),
  );
  body.append(panels);
  for (const condition of conditions) body.append(renderCondition(caseRecord, condition));

  const map = caseRecord.case_map || {};
  const mapText = `${label("map")} · ${map.pointer || ""} · line ${map.line || "—"} · ${label("family")} ${map.semantic_scope || ""}`;
  body.append(element("div", "mapline", mapText));
  card.append(body);
  return card;
}

function render() {
  const query = queryInput.value.trim().toLowerCase();
  const selectedFamily = familySelect.value;
  const selected = data.cases.filter((caseRecord) => {
    const matchesFamily = selectedFamily === "all" || caseRecord.family === selectedFamily;
    const matchesQuery = !query || JSON.stringify(caseRecord).toLowerCase().includes(query);
    return matchesFamily && matchesQuery;
  });
  caseList.replaceChildren(...selected.map(renderCase));
  countLine.textContent = `${selected.length} ${label("showing")} / ${data.cases.length}`;
  document.documentElement.lang = language;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = label(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.placeholder = label(node.dataset.i18nPlaceholder);
  });
  document.getElementById("ja").classList.toggle("active", language === "ja");
  document.getElementById("en").classList.toggle("active", language === "en");
  if (selected.length === 0) caseList.append(element("div", "empty", label("noResults")));
}

document.getElementById("ja").addEventListener("click", () => {
  language = "ja";
  render();
});
document.getElementById("en").addEventListener("click", () => {
  language = "en";
  render();
});
queryInput.addEventListener("input", render);
familySelect.addEventListener("change", render);
const linkedCase = new URLSearchParams(location.search).get("case");
if (data.cases.some(record => record.case_id === linkedCase)) queryInput.value = linkedCase;
render();
})();
</script>
</body></html>
'''
    return document.encode("utf-8")


def file_manifest() -> dict:
    files = []
    for path in sorted(HERE.rglob("*")):
        if path.is_file() and path != MANIFEST_PATH:
            raw = path.read_bytes()
            files.append({"path": path.relative_to(HERE).as_posix(), "size": len(raw), "sha256": sha256(raw)})
    return {"schema": "priority-save-caseviews-files.v1", "manifest_excludes_itself": True, "files": files}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if generated files are stale")
    args = parser.parse_args()
    expected_index = render_index(load_data())
    expected_manifest = (json.dumps(file_manifest(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if args.check:
        if not INDEX_PATH.is_file() or INDEX_PATH.read_bytes() != expected_index:
            raise SystemExit("index.html is stale; run build.py")
        if not MANIFEST_PATH.is_file() or MANIFEST_PATH.read_bytes() != expected_manifest:
            raise SystemExit("manifest.json is stale; run build.py")
        print("Generated index and file manifest are current.")
        return
    INDEX_PATH.write_bytes(expected_index)
    expected_manifest = (json.dumps(file_manifest(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    MANIFEST_PATH.write_bytes(expected_manifest)
    print(f"Built {INDEX_PATH.name} and {MANIFEST_PATH.name} for {len(load_data()['cases'])} cases.")


if __name__ == "__main__":
    main()
