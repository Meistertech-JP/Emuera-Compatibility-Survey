"""Render the public grouped-regression readback as self-contained HTML."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


_DATA_PATH = Path(__file__).with_name("grouped_html_data.json")
_STYLE = """
body{font:16px/1.55 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#18212b;background:#f5f7fa}
h1,h2{line-height:1.2}header,.panel{background:#fff;border:1px solid #d9e0e8;border-radius:10px;padding:1rem 1.25rem;margin:1rem 0}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem}.lang{border-left:4px solid #4276a8;padding-left:1rem}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#101923;color:#e8f0f7;padding:1rem;border-radius:8px}
code{overflow-wrap:anywhere}.muted{color:#526272}.status{font-weight:650;color:#244e36}a{color:#175c9c}
"""


def _data() -> dict[str, Any]:
    return json.loads(_DATA_PATH.read_text(encoding="utf-8"))


def _e(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _list(items: list[str]) -> str:
    if not items:
        return "<p class=\"muted\">記録なし / No recorded excerpt</p>"
    return "<pre>" + _e("\n".join(items)) + "</pre>"


def _evidence_label(value: str) -> str:
    labels = {
        "direct_fixture_and_execution_readback": "入力・実行読戻しあり / fixture and execution readback",
        "case_bound_comparison_readback": "ケース別比較読戻し / case-bound comparison readback",
        "partial_readback_shared_py_output": "部分読戻し・PyEmuera共通出力 / partial readback, shared PyEmuera output",
        "case_bound_input_and_execution_readback": "入力・両エンジン実行読戻しあり / input and both-engine execution readback",
    }
    return labels.get(value, value)


def _verdict_label(value: str) -> str:
    labels = {
        "different_scoped": "記録範囲内で差異 / different within recorded scope",
        "matched_scoped": "記録範囲内で一致 / matched within recorded scope",
    }
    return labels.get(value, value)


def _case_page(case: dict[str, Any], *, inline: bool = False) -> str:
    identity = _e(case["case_id"])
    ja_evidence = []
    en_evidence = []
    for item in case.get("evidence", []):
        ja_evidence.append(
            f"<section><h3>{_e(item['label_ja'])}</h3>{_list(item.get('lines_ja', []))}</section>"
        )
        en_evidence.append(
            f"<section><h3>{_e(item['label_en'])}</h3>{_list(item.get('lines_en', []))}</section>"
        )

    provenance = []
    for item in case.get("hashes", []):
        provenance.append(
            "<li>"
            + _e(item["label"])
            + ": <code>"
            + _e(item["sha256"])
            + "</code></li>"
        )
    hashes_html = "<ul>" + "".join(provenance) + "</ul>" if provenance else "<p>未収録 / Not available</p>"
    archive_members = []
    for item in case.get("archive_provenance", []):
        archive_members.append(
            "<li><strong>"
            + _e(item["label"])
            + "</strong><br><code>"
            + _e(item["member"])
            + "</code><br><span class=\"muted\">SHA-256</span> <code>"
            + _e(item["sha256"])
            + "</code></li>"
        )
    archive_html = ""
    if archive_members:
        archive_html = (
            "<section class=\"panel\"><h2>凍結アーカイブ内の出典メンバー / Frozen archive member provenance</h2><ul>"
            + "".join(archive_members)
            + "</ul></section>"
        )
    fixture = case.get("input", {}).get("fixture_text")
    fixture_html = ""
    if fixture:
        fixture_html = (
            "<div class=\"cols\"><section class=\"panel\"><h2>入力fixture / Input fixture</h2><pre>"
            + _e(fixture)
            + "</pre></section><section class=\"panel\" lang=\"en\"><h2>Input fixture</h2><pre>"
            + _e(fixture)
            + "</pre></section></div>"
        )

    content = f"""<p>{_e(case['target'])} · {_e(_verdict_label(case['verdict']))} · {_e(_evidence_label(case['evidence_class']))}</p>
<div class="cols"><section class="lang"><h2>日本語</h2><p>{_e(case['summary_ja'])}</p><p>{_e(case['limitation_ja'])}</p></section>
<section class="lang" lang="en"><h2>English</h2><p>{_e(case['summary_en'])}</p><p>{_e(case['limitation_en'])}</p></section></div>
<section class="panel"><h2>SHA-256 / 証拠ハッシュ</h2>{hashes_html}</section>
{archive_html}
{fixture_html}
<div class="cols"><section class="panel"><h2>公開読戻し抜粋 / Public readback excerpts</h2>{''.join(ja_evidence)}</section>
<section class="panel" lang="en"><h2>Public readback excerpts</h2>{''.join(en_evidence)}</section></div>
<p class="muted">保存された有限範囲の証拠です。新たな実行を意味しません。 / These are retained finite-scope records, not a fresh execution.</p>
"""
    if inline:
        return f"<details><summary>観測と制限 / Observations and limits</summary>{content}</details>"
    return f"""<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{identity} — grouped readback</title><style>{_STYLE}</style>
<header><p><a href="index.html">一覧へ / All cases</a></p><h1>{identity}</h1>
<div>{content}</div></header>
</html>"""


def grouped_html_views(index: dict[str, Any], *, inline: bool = False) -> dict[str, str]:
    """Return bilingual, standalone HTML pages keyed by grouped case ID.

    ``index`` is the public priority readback index object. The renderer uses
    it only to confirm the requested group membership. Curated, sanitized
    excerpts and hashes are bundled beside this module.
    """
    if not isinstance(index, dict) or not isinstance(index.get("cases"), list):
        raise TypeError("index must be a public readback index with a cases list")

    public_group = {
        row.get("case_id")
        for row in index["cases"]
        if isinstance(row, dict)
        and row.get("semantic_recheck", {}).get("scope") == "grouped_regression"
    }
    cases = _data()["cases"]
    expected = {case["case_id"] for case in cases}
    if public_group != expected:
        raise ValueError("public grouped_regression case set does not match bundled data")
    return {case["case_id"]: _case_page(case, inline=inline) for case in cases}


def write_grouped_html_site(index: dict[str, Any], output_dir: str | Path) -> Path:
    """Write an offline index and one standalone page per grouped case."""
    views = grouped_html_views(index)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)

    links = []
    for case_id, page in views.items():
        filename = f"{case_id}.html"
        (destination / filename).write_text(page, encoding="utf-8", newline="\n")
        links.append(f'<li><a href="{_e(filename)}">{_e(case_id)}</a></li>')

    summary = _data()["coverage"]
    overview = f"""<!doctype html>
<html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grouped readback cases</title><style>{_STYLE}</style>
<header><h1>Grouped readback cases / グループ化した読戻しケース</h1>
<p>42件 · 入力・出力の公開記録をケース別に確認できます。 / 42 cases with case-level public readback.</p>
<p>{_e(summary['paired_or_diagnostic_cases'])}件すべてにケース固有の入力または実行・診断マーカーを収録。配列20件も入力SHA、Native値、PyEmuera診断をケース別に復元しました。 / All 42 cases include case-specific input or execution/diagnostic markers. The 20 array cases now include recovered input hashes, Native values, and PyEmuera diagnostics.</p></header>
<div class="cols"><section class="panel"><h2>ケース一覧</h2><ul>{''.join(links)}</ul></section>
<section class="panel" lang="en"><h2>Case list</h2><ul>{''.join(links)}</ul></section></div></html>"""
    (destination / "index.html").write_text(overview, encoding="utf-8", newline="\n")
    return destination / "index.html"


__all__ = ["grouped_html_views", "write_grouped_html_site"]
