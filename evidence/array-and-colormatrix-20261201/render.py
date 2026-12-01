from __future__ import annotations
import hashlib, html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "observations.json").read_text(encoding="utf-8"))
ENGINES = ("V0", "V1", "V2", "GUI", "current")
LABELS = {
    "V0": "V0 · バニラPyEmuera pyz実測 / Vanilla PyEmuera pyz run",
    "V1": "V1 · バニラPyEmuera pyz実測 / Vanilla PyEmuera pyz run",
    "V2": "V2 · バニラPyEmuera pyz実測 / Vanilla PyEmuera pyz run",
    "GUI": "GUI · 派生PyEmuera GUI実験版実測 / Derived PyEmuera GUI experimental build run",
    "current": "current · 現行版実測 / Current build run",
}

def esc(value):
    return html.escape(str(value), quote=True)

def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=2)

def checked_file(path: Path, expected: str, label: str, filename_hash=False):
    path = path.resolve()
    if not path.is_relative_to(ROOT.resolve()):
        raise ValueError(f"{label}: path escapes evidence directory: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"{label}: missing file: {path}")
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    wanted = path.stem if filename_hash else expected.lower()
    if actual.lower() != wanted:
        raise ValueError(f"{label}: SHA-256 mismatch for {path}: expected {wanted}, got {actual}")
    return path

def artifact(title, rel, path):
    content = path.read_text(encoding="utf-8-sig", errors="replace")
    return (f'<details class="artifact"><summary>{esc(title)} · '
            f'<a href="{esc(rel)}">open original file</a></summary><pre>{esc(content)}</pre></details>')

def fixture_panels(case):
    blocks=[]
    for rel, digest in case.get("fixture", {}).items():
        path=checked_file(ROOT / "fixtures" / case["id"] / rel, digest, f"fixture {case['id']}/{rel}")
        blocks.append(artifact(f"Fixture · {rel} · SHA-256 {digest}", f"fixtures/{case['id']}/{rel}", path))
    return "".join(blocks)

def color_rows(case, values):
    # Only matrix case tuple element 2 is an ARGB color; leave every other value uncolored.
    if not case.get("id", "").startswith("matrix_"):
        return ""
    rows=[]
    for row in values:
        if len(row) < 2:
            continue
        value=row[1]
        if isinstance(value, int) and 0 <= value <= 0xFFFFFFFF:
            a,r,g,b=(value>>24)&255,(value>>16)&255,(value>>8)&255,value&255
            rows.append(f'<span class="swatch" style="background:#{r:02X}{g:02X}{b:02X}"></span> '
                        f'ARGB {value} / 0x{value:08X} · A={a} R={r} G={g} B={b}')
    return '<div class="colors">' + '<br>'.join(rows) + '</div>' if rows else ''

def run_cell(case, engine, run):
    if not run:
        return '<td class="missing">未実施 / Not run</td>'
    err=run.get("error")
    error_html="—" if err is None else (
        f'<b>{esc(err.get("code", ""))}</b>: {esc(err.get("message", ""))}'
        + (f'<br><code>{esc(err.get("file", ""))}:{esc(err.get("line", ""))}</code>' if err.get("file") or err.get("line") else "")
    )
    values=run.get("values", [])
    panels=[]
    for stream in ("stdout", "stderr"):
        rel=run.get(stream)
        if rel:
            path=checked_file(ROOT / rel, "", f"{stream} {case['id']} {engine}", filename_hash=True)
            panels.append(artifact(stream, rel, path))
    state="完了 / complete" if run.get("completed") else "未完了 / incomplete"
    return (f'<td><div><b>rc {esc(run.get("rc"))}</b> · {state}</div>'
            f'<div class="values"><b>値 / Values</b><pre>{esc(pretty(values))}</pre>{color_rows(case, values)}</div>'
            f'<div><b>診断 / Diagnostic</b><p>{error_html}</p></div>{"".join(panels)}</td>')

cards=[]
native_summary = json.loads((ROOT / "native/readback.json").read_bytes())
if native_summary["engine_sha256"] != DATA["native_exe_sha256"]:
    raise ValueError("Native engine fingerprint mismatch")
if set(native_summary["cases"]) != {case["id"] for case in DATA["cases"]}:
    raise ValueError("Native case set mismatch")
for case in DATA.get("cases", []):
    direct = native_summary["cases"][case["id"]]
    log_rel = "native/" + direct["log"]
    raw_log = checked_file(ROOT / log_rel, direct["log_sha256"], case["id"]).read_text(encoding="utf-16")
    cells="".join(run_cell(case, e, case.get("runs", {}).get(e)) for e in ENGINES)
    cards.append(f'''<article class="case" id="{esc(case['id'])}">
<header><h2>{esc(case['id'])}</h2><div class="issues">{''.join(f'<span class="issue-tag">{esc(i)}</span> ' for i in case.get('issues', []))}</div></header>
<section class="expected"><b>本家ソース解析由来の期待値 / Expected from Native source analysis</b><p>本家の実行結果ではありません。This is not a measurement from running Native.</p><pre>{esc(pretty(case.get('native_expected', {})))}</pre></section>
<section><b>本家Emuera1824+v24の実測 / Observed on Native v24</b><pre>{esc(raw_log)}</pre><a href="{esc(log_rel)}">本家の原ログ / Native log (UTF-16)</a></section>
<div class="table-wrap"><table><thead><tr>{''.join(f'<th>{esc(LABELS[e])}<br><small>SHA-256 {esc(DATA.get("engines", {}).get(e, {}).get("sha256", "未登録 / unavailable"))}</small></th>' for e in ENGINES)}</tr></thead><tbody><tr>{cells}</tr></tbody></table></div>
<details class="fixture-group"><summary>Fixture files · {len(case.get('fixture', {}))}</summary>{fixture_panels(case)}</details></article>''')

diagnostic_rel=DATA.get("native_log", {}).get("excerpt", "native-diagnostic.txt")
diagnostic=ROOT / diagnostic_rel
if not diagnostic.is_file():
    raise FileNotFoundError(f"Native diagnostic excerpt missing: {diagnostic}")
diag=diagnostic.read_text(encoding="utf-8", errors="replace")
engine_rows=[]
for name, info in DATA.get("engines", {}).items():
    engine_rows.append(f'<tr><th>{esc(LABELS.get(name,name))}</th><td><code>{esc(info.get("sha256",""))}</code></td><td><code>{esc(info.get("source_result_sha256",info.get("python","")))}</code></td></tr>')
page=f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>配列・ColorMatrix evidence / observations</title>
<style>
:root{{color-scheme:light dark;font:15px/1.55 system-ui,"Yu Gothic UI",Meiryo,sans-serif}}body{{margin:0;background:#111827;color:#e5e7eb}}main{{max-width:1500px;margin:auto;padding:24px}}a{{color:#7dd3fc}}h1{{margin-bottom:4px}}.notice,.expected{{background:#1e293b;border:1px solid #475569;border-radius:10px;padding:14px;margin:14px 0}}.notice strong{{color:#fbbf24}}.case{{margin:28px 0;padding:18px;border:1px solid #475569;border-radius:12px;background:#172033}}h2{{margin:0}}.issues{{margin-top:5px}}.issue-tag{{display:inline-block;margin-right:8px;padding:1px 7px;border-radius:10px;background:#334155;color:#cbd5e1}}.table-wrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;min-width:1250px;margin:14px 0}}th,td{{border:1px solid #475569;padding:10px;vertical-align:top;text-align:left;width:20%}}thead th{{background:#24334c;position:sticky;top:0}}small{{font-weight:400;overflow-wrap:anywhere}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1220;padding:10px;border-radius:6px;margin:6px 0}}code{{overflow-wrap:anywhere}}.artifact{{margin:6px 0}}summary{{cursor:pointer;color:#93c5fd}}.missing{{color:#fbbf24}}.swatch{{display:inline-block;width:18px;height:18px;border:1px solid white;vertical-align:middle}}.colors{{margin:6px 0}}.values{{margin-top:9px}}.meta{{overflow-wrap:anywhere}}
</style></head><body><main><p><a href="README.ja.md">日本語 README</a> · <a href="README.md">English README</a></p><h1>配列・ColorMatrix 証拠ビューア</h1><p>Array and ColorMatrix evidence viewer · 2026-12-01</p>
<div class="notice"><strong>観測区分 / Evidence distinction</strong><br>native_expectedは本家ソース解析由来で、本家実測値ではありません。V0・V1・V2は各バニラPyEmuera pyzの実測、GUIは派生PyEmuera GUI実験版の実測です。currentは現行版の実測です。未実施は明記しています。<br>native_expected is source-derived, not a Native runtime measurement. V0–V2 are measured runs of the respective vanilla PyEmuera pyz builds. GUI is a measured run of a derived PyEmuera GUI experimental build. current is the current build run. Unperformed runs are marked.</div>
<p class="meta">ケース / Cases: {len(cards)} · Color swatches represent only the second value (ARGB) of matrix case rows.<br>Fixture and complete stdout/stderr contents are embedded; links open their original files relative to this page.</p>
<h2>Engine fingerprints</h2><table><thead><tr><th>Engine</th><th>SHA-256</th><th>Source result / environment</th></tr></thead><tbody>{''.join(engine_rows)}</tbody></table>
<h2>保存された本家診断 / Preserved Native diagnostic</h2><p>{esc(DATA.get('native_log',{}).get('scope',''))} · <a href="{esc(diagnostic_rel)}">open original diagnostic file</a></p><pre>{esc(diag)}</pre>
{''.join(cards)}<footer><p><a href="README.ja.md">日本語 README</a> · <a href="README.md">English README</a></p><p>生成元: render.py + observations.json · This renderer did not run Native or any engine.</p></footer></main></body></html>'''
(ROOT / "index.html").write_text(page, encoding="utf-8", newline="\n")
print(f"wrote index.html: {len(cards)} cases, {len(page)} characters")
