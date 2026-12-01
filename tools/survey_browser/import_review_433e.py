
"""Build the offline survey browser from the publication candidate."""
import argparse
from collections import Counter
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from saved_case_results import collect

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[1]
OBSERVATIONS = 'evidence/saved-case-observations/observations.json'
NATIVE = 'evidence/native-oracle-20261117'
RECOVERY = 'evidence/case-observation-recovery-20261117'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def jsonl(path):
    return [json.loads(line) for line in read(path).splitlines()]


def key(target):
    return target['kind'], target['name']


def execution_route_links(root):
    portable_routes = 'evidence/execution-routes-521/index.json'
    route_raw = (root / portable_routes).read_bytes()
    route_pin = hashlib.sha256(route_raw).hexdigest()
    route_book = json.loads(route_raw)
    links = {}
    for cid, row in route_book['cases'].items():
        route_choice = route_book['procedures'].get(row.get('replay'))
        records = []
        for kind in ('input', 'output', 'later'):
            section = row[kind]
            if not section:
                continue
            for ref in (section if kind == 'later' else section['refs']):
                if ref['path'] not in [item['path'] for item in records]:
                    records.append({'path': ref['path'], 'sha256': ref['sha256'],
                                    'case_pointer': ref['pointer']})
        links[cid] = {
            'path': portable_routes, 'record_path': portable_routes, 'sha256': route_pin,
            'record_pointer': '/cases/' + cid, 'collection': 'execution-routes-521',
            'source': 'portable_execution_route', 'availability': 'public_derived',
            'role': 'ケース別の照合・再実行手順 / Case verification and replay instructions',
            'verification_path_ja': route_choice.get('documentation_ja', route_choice['documentation']) if route_choice else 'evidence/execution-routes-521/README.md',
            'verification_path_en': route_choice['documentation'] if route_choice else 'evidence/execution-routes-521/README.md',
            'route_sources': records,
        }
    return links


def collect_baseline(root, frozen_review=None, asset_codecs=None):
    def load(path):
        return json.loads(read(root / path))

    survey = load('results/survey.json')
    case_map = load('results/SURVEY_CASE_EVIDENCE_MAP.json')
    # Decode only reviewed transcript/fixture assets with a declared encoding.
    # The byte digest still identifies the unmodified file linked by the viewer.
    preview_index = load('evidence/transfer-and-loop-text.json')
    preview_index.update(load('evidence/numeric-lexical-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/variadic261-originals-20261113/text-previews.json'))
    preview_index.update(load('evidence/assignment-goto-savenos-originals-20261113/text-previews.json'))
    preview_index.update(load('evidence/rend-draw-originals-20261115/text-previews.json'))
    preview_index.update(load('evidence/ref-modifier-originals-20261115/text-previews.json'))
    preview_index.update(load('evidence/color-reset-print-originals/text-previews.json'))
    preview_index.update(load('evidence/htmlprint-inactive-originals-20261113/text-previews.json'))
    preview_index.update(load('evidence/sortchara-nonchar-originals-20261116/text-previews.json'))
    preview_index.update(load('evidence/print-and-transfer-originals-20261116/text-previews.json'))
    preview_index.update(load('evidence/select-concat-originals-20261113/text-previews.json'))
    preview_index.update(load('evidence/forcewait-skip-originals-20261114/text-previews.json'))
    preview_index.update(load('evidence/macrofunc01-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/savechara-and-cr-originals-20261114-15/text-previews.json'))
    preview_index.update(load('evidence/font-client-223-originals-20261113/text-previews.json'))
    preview_index.update(load('evidence/gui-buffer-originals-20261113-14/text-previews.json'))
    preview_index.update(load('evidence/input-font-shape-originals-20261113-15/text-previews.json'))
    preview_index.update(load('evidence/remaining-cli-comparison-originals-20261113-17/text-previews.json'))
    preview_index.update(load('evidence/control-flow-input-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/declaration-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/priority-182-readback-20261120/path-redacted-previews.json'))
    preview_index.update(load('evidence/grouped-original-output-20261125/text-previews.json'))
    preview_index.update(load('evidence/priority-output-sides-20261125/text-previews.json'))
    preview_index.update(load('evidence/graphics-scope-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/catch-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/trylist-owner-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/trylist-boundaries-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/function-list-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/argument-syntax-originals-20261125/text-previews.json'))
    preview_index.update(load('evidence/try-jump-followup-20261116/text-previews.json'))
    preview_index.update(load('evidence/loop-delimiter-comparison-20261116/text-previews.json'))
    preview_index.update(load('evidence/fontstyle-required-observations-20261115/text-previews.json'))
    preview_index.update(load('evidence/opcont268-historical/text-previews.json'))
    for item in load('evidence/opcont262-followup/index.json')['inputs_by_run']['native-01'].values():
        path = item['original_path']
        preview_index[path] = 'cp932' if path.endswith('.config') else 'utf-8-sig'
    preview_index.update(load('evidence/phase2-historical-readback/text-previews.json'))
    preview_index.update(load('evidence/math-method-historical/text-previews.json'))
    preview_index.update(load('evidence/operator264-265-historical/text-previews.json'))
    preview_index.update(load('evidence/opretry267-historical/text-previews.json'))
    preview_index.update(load('evidence/oneinputs-historical/text-previews.json'))
    preview_index.update(load('evidence/csv-string-historical/text-previews.json'))
    preview_index.update(load('evidence/carray-historical/text-previews.json'))
    preview_index.update(load('evidence/scalar-functions-historical/text-previews.json'))
    preview_index.update(load('evidence/loop-and-stopped-state-historical/text-previews.json'))
    preview_index.update(load('evidence/oneinput-empty-historical/text-previews.json'))
    preview_index.update(load('evidence/convert-order-historical/text-previews.json'))
    preview_index.update(load('evidence/skipdisp-nesting-historical/text-previews.json'))
    preview_index.update(load('evidence/scalar-functions-followup-historical/text-previews.json'))
    preview_index.update(load('evidence/csv-numeric-gates-historical/text-previews.json'))
    preview_index.update(load('evidence/level-threshold-boundaries-historical/text-previews.json'))
    preview_index.update(load('evidence/csv-numeric-fields-historical/text-previews.json'))
    preview_index.update(load('evidence/basic-functions-historical/text-previews.json'))
    preview_index.update(load('evidence/misc-runtime-historical/text-previews.json'))
    preview_index.update(load('evidence/operand-and-guard-historical/text-previews.json'))
    preview_index.update(load('evidence/refs-and-scalar-guards-historical/text-previews.json'))
    preview_index.update(load('evidence/match-find-order-historical/text-previews.json'))
    preview_index.update(load('evidence/printwait-resumption-followup/text-previews.json'))
    preview_index.update(load('evidence/return-msort-historical/text-previews.json'))
    preview_index.update(load('evidence/find-boundaries-historical/text-previews.json'))
    preview_index.update(load('evidence/money-formats-historical/text-previews.json'))
    preview_index.update(load('evidence/pilot-matched-historical/text-previews.json'))
    preview_index.update(load('evidence/pilot-match-errors-historical/text-previews.json'))
    preview_index.update(load('evidence/unicode-controls-historical/text-previews.json'))
    preview_index.update(load('evidence/printformk-counted-historical/text-previews.json'))
    preview_index.update(load('evidence/numeric-operation-logs-historical/text-previews.json'))
    preview_index.update(load('evidence/event-add-historical/text-previews.json'))
    preview_index.update(load('evidence/math-static-skipped-historical/text-previews.json'))
    preview_index.update(load('evidence/csv-decl-tinput-historical/text-previews.json'))
    preview_index.update(load('evidence/chara-add-boundaries-historical/text-previews.json'))
    preview_index.update(load('evidence/cupcheck-boundaries-historical/text-previews.json'))
    preview_index.update(load('evidence/strfindu-singletons-historical/text-previews.json'))
    preview_index.update(load('evidence/sprite-shop-style-historical/text-previews.json'))
    preview_index.update(load('evidence/money-align-oneinput-historical/text-previews.json'))
    preview_index.update(load('evidence/randomize-state-historical/text-previews.json'))
    preview_index.update(load('evidence/chara-flag-screen-historical/text-previews.json'))
    preview_index.update(load('evidence/older-cli-streams-historical/text-previews.json'))
    preview_index.update(load('evidence/operator-logic-batches-historical/text-previews.json'))
    preview_index.update(load('evidence/palam-upcheck-complete-historical/text-previews.json'))
    preview_index.update(load('evidence/display-data-html-batches-historical/text-previews.json'))
    preview_index.update(load('evidence/training-chara-batches-historical/text-previews.json'))
    preview_index.update(load('evidence/printkd212-c212-historical/text-previews.json'))
    preview_index.update(load('evidence/varset-cvarset-batches-historical/text-previews.json'))
    preview_index.update(load('evidence/matcharray-parent-historical/text-previews.json'))
    preview_index.update(load('evidence/auto-v2-expr-001-032-historical/text-previews.json'))
    preview_index.update(load('evidence/displaystate-method-historical/text-previews.json'))
    preview_index.update(load('evidence/getnum-222-historical/text-previews.json'))
    preview_index.update(load('evidence/strdata-188-historical/text-previews.json'))
    preview_index.update(load('evidence/graphics232-observed-historical/text-previews.json'))
    preview_index.update(load('evidence/math254-original-historical/text-previews.json'))
    preview_index.update(load('evidence/uiquery236-original-historical/text-previews.json'))
    preview_index.update(load('evidence/forcekana213-original-historical/text-previews.json'))
    preview_index.update(load('evidence/htmlbuffer219-rule-o01-original-historical/text-previews.json'))
    preview_index.update(load('evidence/charquery226-01-original-historical/text-previews.json'))
    preview_index.update(load('evidence/refcommand210-observed-historical/text-previews.json'))
    preview_index.update(load('evidence/trainlife220-queue-copy-observed-historical/text-previews.json'))
    preview_index.update(load('evidence/calljump206-original-historical/text-previews.json'))
    preview_index.update(load('evidence/begin209-original-historical/text-previews.json'))
    preview_index.update(load('evidence/arraysearchinvoke-original-historical/text-previews.json'))
    preview_index.update(load('evidence/barconfig194-original-historical/text-previews.json'))
    preview_index.update(load('evidence/skip-call-classic-original-historical/text-previews.json'))
    preview_index.update(load('evidence/flow255-original-historical/text-previews.json'))
    preview_index.update(load('evidence/html-tooltip-original-historical/text-previews.json'))
    preview_index.update(load('evidence/sprite-position-original-historical/text-previews.json'))
    preview_index.update(load('evidence/clock-convert-original-historical/text-previews.json'))
    preview_index.update(load('evidence/mathboundary200-original-historical/text-previews.json'))
    preview_index.update(load('evidence/spcharainvoke-original-historical/text-previews.json'))
    preview_index.update(load('evidence/stringmethod-next-strfind-strfindu-historical/text-previews.json'))
    preview_index.update(load('evidence/gui38-py-cli-streams-original-historical/text-previews.json'))
    preview_index.update(load('evidence/unicode-bit-original-historical/text-previews.json'))
    preview_index.update(load('evidence/putform217-intcmp-eq-le-historical/text-previews.json'))
    preview_index.update(load('evidence/save-rand-string-original-historical/text-previews.json'))
    preview_index.update(load('evidence/methodtext-original-historical-07/text-previews.json'))
    preview_index.update(load('evidence/encodeuniorder190-original-historical-07/text-previews.json'))
    preview_index.update(load('evidence/config-lookup-method-original-historical/text-previews.json'))
    preview_index.update(load('evidence/string-style130-original-historical/text-previews.json'))
    preview_index.update(load('evidence/declaration-groupmatch-original-historical/text-previews.json'))
    preview_index.update(load('evidence/ucunit-gate-charatu-original-historical/text-previews.json'))
    preview_index.update(load('evidence/find-numeric-n4-gate-original-historical/text-previews.json'))
    preview_index.update(load('evidence/find-numeric-n4-boundaries-original-historical/text-previews.json'))
    preview_index.update(load('evidence/string-method-boundaries-original-historical/text-previews.json'))
    preview_index.update(load('results/printdata-61-text-previews.json'))
    preview_index.update(load('results/remaining-96-slice-text-previews.json'))
    preview_index.update(load('results/remaining-96-unicode-text-previews.json'))
    preview_index.update(load('results/target-priority-text-previews.json'))
    preview_index.update(load('results/operator-normal-text-previews.json'))
    preview_index.update(load('results/math-case-text-previews.json'))
    preview_index.update(load('results/prints-skip-text-previews.json'))
    preview_index.update(load('evidence/isnumeric-method-normal-historical/text-previews.json'))
    preview_index.update(load('evidence/toint-method-normal-historical/text-previews.json'))
    preview_index.update(load('evidence/printskip238-original-historical/text-previews.json'))
    preview_index.update(load('evidence/stringinvoke-substringexpr-original-historical/text-previews.json'))
    preview_index.update(load('evidence/boundary242-jump-missing-dead-original-historical/text-previews.json'))
    preview_index.update(load('evidence/search02-strfind-neg1-original-historical/text-previews.json'))
    preview_index.update(load('evidence/arrayordereffect-matchexpr-original-historical/text-previews.json'))
    preview_index.update(load('evidence/boundary241-original-historical/text-previews.json'))
    preview_index.update(load('results/printplain196-character-copy-text-previews.json'))
    preview_index.update(load('results/level-train-stop-text-previews.json'))
    preview_index.update(load('evidence/level-current-fixtures-recovered/text-previews.json'))
    preview_index.update(load('evidence/tryform-20261116-session-readback/text-previews.json'))
    preview_index.update(load('results/macrofunc-select-original-text-previews.json'))
    preview_index.update(load('evidence/level-custom-session-readback/text-previews.json'))
    preview_index.update(load('evidence/input-default-delall-session-readback/text-previews.json'))
    preview_index.update(load('evidence/swapchara-own-guards-session-readback/text-previews.json'))
    preview_index.update(load('evidence/chara-lookup-normal-session-readback/text-previews.json'))
    preview_index.update(load('evidence/wait-sequences-session-readback/text-previews.json'))
    preview_index.update(load('evidence/csv-absent99-original-historical/text-previews.json'))
    preview_index.update(load('evidence/shape-and-arrayshift-verified-originals/text-previews.json'))
    preview_index.update(load('evidence/inrange-config-original-historical/text-previews.json'))
    preview_index.update(load('evidence/aggregate-find-original-historical/text-previews.json'))
    preview_index.update(load('evidence/const-original-historical/text-previews.json'))
    preview_index.update(load('evidence/observed-boundary-original-historical/text-previews.json'))
    preview_index.update(load('evidence/event-persist-original-historical/text-previews.json'))
    preview_index.update(load('evidence/mixed-text-array-original-historical/text-previews.json'))
    preview_index.update(load('evidence/sprite-eight-original-historical/text-previews.json'))
    preview_index.update(load('evidence/textio-malformed-original-historical/text-previews.json'))
    preview_index.update(load('evidence/encoding-search-original-historical/text-previews.json'))
    preview_index.update(load('evidence/parser-timing-original-historical/text-previews.json'))
    preview_index.update(load('evidence/p38unused-original-historical/text-previews.json'))
    preview_index.update(load('evidence/scalar-define-original-historical/text-previews.json'))
    preview_index.update(load('evidence/abs-stopped-observer-historical/text-previews.json'))
    preview_index.update(load('evidence/timed-input-seven-original-historical/text-previews.json'))
    preview_index.update(load('evidence/for-counter-displays-original-historical/text-previews.json'))
    preview_index.update(load('evidence/character-lifecycle-183-original-historical/text-previews.json'))
    preview_index.update(load('evidence/compound-248-original-historical/text-previews.json'))
    preview_index.update(load('evidence/power-unicode-original-historical/text-previews.json'))
    preview_index.update(load('evidence/print16-original-historical/text-previews.json'))
    preview_index.update(load('evidence/verbatim-channels-original-historical/text-previews.json'))
    preview_index.update(load('evidence/compound-248-zero-original-historical/text-previews.json'))
    preview_index.update(load('evidence/unicode-six-exact-fixtures-historical/text-previews.json'))
    preview_index.update(load('evidence/config-stopped-state-historical/text-previews.json'))
    preview_index.update(load('evidence/varsize-dimensions-historical/text-previews.json'))
    preview_index.update(load('evidence/persistent-modifier-guards-historical/text-previews.json'))
    preview_index.update(load('evidence/persistent-roundtrip-historical/text-previews.json'))
    preview_index.update(load('evidence/chara-lookup-fault-original-historical/text-previews.json'))
    preview_index.update(load('evidence/unicode-cr-if-catch-historical/text-previews.json'))
    preview_index.update(load('evidence/shared-select-buffer-cp932-historical/text-previews.json'))
    preview_index.update(load('evidence/selectcase-normal-original-historical/text-previews.json'))
    preview_index.update(load('evidence/noskip-parser-timing-historical/text-previews.json'))
    preview_index.update(load('evidence/global-save-and-ref-guard-historical/text-previews.json'))
    preview_index.update(load('evidence/saveio-faults-original-historical/text-previews.json'))
    preview_index.update(load('evidence/csvbase-asymmetric-original-historical/text-previews.json'))
    preview_index.update(load('evidence/oneinput-invalid-retry-original-historical/text-previews.json'))
    preview_index.update(load('evidence/operator-decrement-original-historical/text-previews.json'))
    preview_index.update(load('evidence/log-domain-original-historical/text-previews.json'))
    preview_index.update(load('evidence/kana-encode-reset-original-historical/text-previews.json'))
    preview_index.update(load('evidence/strjoin-stopped-state-original-historical/text-previews.json'))
    preview_index.update(load('evidence/data-query-boundary-original-historical/text-previews.json'))
    preview_index.update(load('evidence/varsave207-original-historical/text-previews.json'))
    preview_index.update(load('evidence/charasave208-original-historical/text-previews.json'))
    preview_index.update(load('evidence/active-key-original-historical/text-previews.json'))
    preview_index.update(load('evidence/active-real-original-historical/text-previews.json'))
    preview_index.update(load('evidence/tostr-current-original-historical/text-previews.json'))
    preview_index.update(load('evidence/methodstyle135-original-historical/text-previews.json'))
    preview_index.update(load('evidence/csv-numeric-sp-original-historical/text-previews.json'))
    preview_index.update(load('evidence/color-fromname-original-historical/text-previews.json'))
    preview_index.update(load('evidence/printform-four-original-historical/text-previews.json'))
    preview_index.update(load('evidence/bit185-original-historical/text-previews.json'))
    preview_index.update(load('evidence/rand-live-original-historical/text-previews.json'))
    preview_index.update(load('evidence/permission-and-availability-original-historical/text-previews.json'))
    preview_index.update(load('evidence/save-load-permission-original-historical/text-previews.json'))
    preview_index.update(load('evidence/noskip-loadvar-original-historical/text-previews.json'))
    preview_index.update(load('evidence/loadvar-dynamic-original-historical/text-previews.json'))
    preview_index.update(load('evidence/array-range-invocation-original-historical/text-previews.json'))
    preview_index.update(load('evidence/irccase02-original-historical/text-previews.json'))
    preview_index.update(load('evidence/array-range-controls-original-historical/text-previews.json'))
    preview_index.update(load('evidence/continue-finite-original-historical/text-previews.json'))
    preview_index.update(load('evidence/math-helper-original-historical/text-previews.json'))
    preview_index.update(load('evidence/continue-dispatch-original-historical/text-previews.json'))
    preview_index.update(load('evidence/declaration-controls-original-historical/text-previews.json'))
    preview_index.update(load('evidence/input-boundary-original-historical/text-previews.json'))
    preview_index.update(load('evidence/substring-bounds-original-historical/text-previews.json'))
    preview_index.update(load('evidence/oneinputs-boundary-original-historical/text-previews.json'))
    preview_index.update(load('evidence/outputlog-collision-original-dialogs/text-previews.json'))
    preview_index.update(load('evidence/methodstyle-boundaries-original-historical/text-previews.json'))
    preview_index.update(load('evidence/savevar-prep-original-historical/text-previews.json'))
    preview_index.update(load('evidence/charquery-corrupt-original-historical/text-previews.json'))
    preview_index.update(load('evidence/try-flow-original-historical/text-previews.json'))
    preview_index.update(load('evidence/expression-boundary-original-historical/text-previews.json'))
    preview_index.update(load('evidence/search-table-original-historical/text-previews.json'))
    preview_index.update(load('evidence/mismatched-next-original-comparison/text-previews.json'))
    preview_index.update(load('evidence/addcopy-minimal-boundary244-original-historical/text-previews.json'))
    preview_index.update(load('evidence/declaration28-original-historical/text-previews.json'))
    preview_index.update(load('evidence/define-empty-expansion-original-historical/text-previews.json'))
    preview_index.update(load('evidence/loop-continue-transcripts-historical/text-previews.json'))
    preview_index.update(load('evidence/pilot-boundary-parallel-transcripts/text-previews.json'))
    preview_index.update(load('evidence/pilot-printw-historical-review/text-previews.json'))
    preview_index.update(load('evidence/pilot-overflow-and-sif-observations/text-previews.json'))
    preview_index.update(load('evidence/phase2-case-registered-observations/text-previews.json'))
    preview_index.update(load('evidence/phase2-registered-fixtures-and-inputs/text-previews.json'))
    preview_index.update(load('evidence/phase2-crop-comparisons/text-previews.json'))
    preview_index.update(load('evidence/phase2-crop-replay-inputs/text-previews.json'))
    preview_index.update(load('evidence/pilot-archived-outputs-and-whitespace/text-previews.json'))
    preview_index.update(load('evidence/arraycopy-ifchain-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/archived-command-group-observations/text-previews.json'))
    preview_index.update(load('evidence/form-command-archived-comparisons/text-previews.json'))
    preview_index.update(load('evidence/opcont262-valid-prefix/text-previews.json'))
    preview_index.update(load('evidence/finite-command-observations-archived/text-previews.json'))
    preview_index.update(load('evidence/unicode-html-color-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/gettime-archived-data-inputs/text-previews.json'))
    preview_index.update(load('evidence/power-followup-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/shift-boundary-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/method-call-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/tryccall-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/set-print-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/textio-gate-readback-historical/text-previews.json'))
    preview_index.update(load('evidence/array-sort-split-upcheck-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/flow-original-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/flow-visible-crops-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/misc-exact-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/column-local-readback-historical/text-previews.json'))
    preview_index.update(load('evidence/global-save-sortkey-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/legacy-visual-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/print-wait-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/typed-routes-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/role-and-key-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/bounded-expression-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/debug-case218-archived-observations/text-previews.json'))
    preview_index.update(load('evidence/historical-partial-observations/text-previews.json'))
    preview_index.update(load('evidence/wait-and-blank-input-originals/text-previews.json'))
    preview_index.update(load('evidence/active-key-release-supplement/text-previews.json'))
    preview_index.update(load('evidence/printvw-postwait-originals/text-previews.json'))
    preview_index.update(load('evidence/printvw-empty-enter-followup/text-previews.json'))
    preview_index.update(load('evidence/fontclient223-expressions-originals/text-previews.json'))
    preview_index.update(load('evidence/console-host-observations-originals/text-previews.json'))
    new_replay_codecs = load('evidence/strcmp268-new-replay/text-previews.json')
    new_replay_codecs.update(load('evidence/mismatched-next-new-replay/text-previews.json'))
    new_replay_codecs.update(load('evidence/outputlog-collision-new-replay/text-previews.json'))
    for case_id in ('PRINTVKWC15', 'PRINTVDWC15'):
        folder = f'evidence/wait-c15-20261117/{case_id}'
        new_replay_codecs[f'{folder}/native-history.bin'] = 'utf-16'
        new_replay_codecs[f'{folder}/py-stdout.bin'] = 'cp932'
        new_replay_codecs[f'{folder}/py-stderr.bin'] = 'cp932'
    new_replay_codecs.update(load('evidence/uncalled-native-followup/text-previews.json'))
    new_replay_codecs.update(load('evidence/setanimetimer-operand-followup-20261126/text-previews.json'))
    new_replay_codecs.update(load('evidence/console-and-input-replays-166/text-previews.json'))
    new_replay_codecs.update(load('evidence/case289-exact-replays-188/text-previews.json'))
    new_replay_codecs.update(load('evidence/p37-clock-replay-evidence-197/text-previews.json'))
    new_replay_codecs.update(load('evidence/varsave-ref-stop-replays-198/text-previews.json'))
    new_replay_codecs.update(load('evidence/uiquery239-native-release-followup/text-previews.json'))
    new_replay_codecs.update(load('evidence/cliconsole228-host-replay-followup/text-previews.json'))
    new_replay_codecs.update(load('evidence/case289-native-postfatal-followup/text-previews.json'))
    new_replay_codecs.update(load('evidence/priority-methodstyle-native-log-followup/text-previews.json'))
    find_element_folder = 'evidence/find-element-string-64-20261117/'
    find_element_roots = {'bundle': find_element_folder,
                          'peer': 'evidence/observation-adapter-183-20261117/data/'}
    for fixture in load(find_element_folder + 'conditions.json')['fixtures']:
        for name, entry in fixture['inputs'].items():
            path = find_element_roots[entry['root']] + entry['path']
            preview_index[path] = 'cp932' if name.endswith('.config') else 'utf-8-sig'
    array_range_index = load('evidence/priority-array-run-inputs/index.json')
    for case in array_range_index['cases'].values():
        preview_index[case['fixture']['path']] = 'utf-8-sig'
        preview_index[case['native_config']['path']] = 'cp932'
    preview_index.update(load('evidence/priority-order-savevar-run-inputs-169/text-previews.json'))
    preview_index.update(load('evidence/priority-display-array-run-inputs-170/text-previews.json'))
    preview_index.update(load('evidence/priority-addspchara-run-inputs-171/text-previews.json'))
    preview_index.update(load('evidence/priority-expression-run-inputs-171/text-previews.json'))
    preview_index.update(load('evidence/priority-order-inputs-172/text-previews.json'))
    preview_index.update(load('evidence/priority-pilot-inputs-173/text-previews.json'))
    preview_index.update(load('evidence/priority-methodstyle-tinput-inputs-174/text-previews.json'))
    preview_index.update(load('evidence/priority-math-tryjump-inputs-175/text-previews.json'))
    preview_index.update(load('evidence/priority-multi-condition-inputs-176/text-previews.json'))
    preview_index.update(load('evidence/csv-numeric-input-links-177/text-previews.json'))
    preview_index.update(load('evidence/grouped-fixture-inputs-178/text-previews.json'))
    preview_index.update(load('evidence/selected-array-endpoints-input-links-179/text-previews.json'))
    preview_index.update(load('evidence/adapter-input-links-180/text-previews.json'))
    preview_index.update(load('evidence/phase2-native-config-links-181/text-previews.json'))
    preview_index.update(load('evidence/native-config-fixture-links-182/text-previews.json'))
    preview_index.update(load('evidence/register-run-input-links-183/text-previews.json'))
    preview_index.update(load('evidence/native-visual-input-links-184/text-previews.json'))
    preview_index.update(load('evidence/native-debug-input-links-185/text-previews.json'))
    preview_index.update(load('evidence/specialized-fixture-input-links-186/text-previews.json'))
    preview_index.update(load('evidence/scalar-configured-input-links-187/text-previews.json'))
    preview_index.update(load('evidence/input-and-const-fixture-links-189/text-previews.json'))
    preview_index.update(load('evidence/pilot-and-stopped-state-input-links-190/text-previews.json'))
    preview_index.update(load('evidence/c2-wait-default-originals-191/text-previews.json'))
    preview_index.update(load('evidence/c2-native-probe-configs-192/text-previews.json'))
    preview_index.update(load('evidence/c2-parallel-p35-originals-193/text-previews.json'))
    preview_index.update(load('evidence/c2-native-order-phase2-194/text-previews.json'))
    preview_index.update(load('evidence/c2-wait-and-print-configs-195/text-previews.json'))
    preview_index.update(load('evidence/c2-initial-native-configs-196/text-previews.json'))
    blocked_root = 'evidence/blocked-historical-inputs-20261127'
    blocked_inputs = load(f'{blocked_root}/index.json')['cases']
    for case in case_map['cases']:
        cid = case['case_id']
        if cid not in blocked_inputs:
            continue
        recovered = case['recovered_evidence']['inputs']
        if case['verdict'] != 'blocked' or any(recovered.values()):
            raise ValueError('Unexpected base state for recovered blocked input: ' + cid)
        registered = set()
        for files in blocked_inputs[cid]['runs'].values():
            for relative_name, item in files.items():
                path = f"{blocked_root}/{item['file']}"
                if path in registered:
                    continue
                registered.add(path)
                raw = (root / path).read_bytes()
                if len(raw) != item['bytes'] or hashlib.sha256(raw).hexdigest() != item['sha256']:
                    raise ValueError('Recovered input digest mismatch: ' + path)
                codec = 'utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig'
                try:
                    raw.decode(codec)
                except UnicodeDecodeError:
                    codec = 'cp932'
                preview_index[path] = codec
                recovered['case_linked_evidence'].append(len(case_map['raw_assets']))
                case_map['raw_assets'].append({
                    'path': path, 'sha256': item['sha256'],
                    'role': f'Historical blocked attempt input ({relative_name})',
                    'source': 'frozen_historical_input_readback',
                    'assignment': 'case_linked_evidence',
                })
    preview_index.update(new_replay_codecs)
    for asset in case_map['raw_assets']:
        encoding = preview_index.get(asset['path'])
        if encoding:
            original = (root / asset['path']).read_bytes()
            if hashlib.sha256(original).hexdigest() != asset['sha256']:
                raise ValueError('Text preview digest mismatch: ' + asset['path'])
            asset['preview'] = original.decode(encoding)
            if asset_codecs is not None:
                asset_codecs[asset['path']] = encoding
    recovered_by_case = {row['case_id']: row['recovered_evidence']
                         for row in case_map['cases']}
    shared_group = 'evidence/shared-run-readback-20261127'
    shared_index = load(f'{shared_group}/index.json')
    stream_path = f'{shared_group}/cli-streams.json'
    if (root / stream_path).is_file():
        streams = load(stream_path)
        previews = {}
        for cid, record in streams['cases'].items():
            for run_id in record['runs']:
                run = streams['runs'][run_id]
                for engine, version in run['versions'].items():
                    version_name = {'archived': '3.0.0', 'candidate': '3.1.0.dev1'}[engine]
                    for channel, output in version['outputs'].items():
                        path = output['path']
                        encoding = output.get('encoding', 'cp932')
                        preview_key = (path, encoding)
                        if preview_key not in previews:
                            raw = (root / path).read_bytes()
                            previews[preview_key] = (hashlib.sha256(raw).hexdigest(), raw.decode(encoding))
                        sha, preview = previews[preview_key]
                        if sha != output['sha256']:
                            raise ValueError('CLI stream digest mismatch: ' + path)
                        recovered_by_case[cid]['supplemental_links'].append({
                            'path': path, 'sha256': sha,
                            'collection': 'shared-run-readback-20261127',
                            'role': f'PyEmuera {version_name} · {run_id} · {channel}',
                            'source': 'shared_cli_stream_replay',
                            'availability': 'shared_cli_stream_replay',
                            'record_path': stream_path,
                            'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
                            'preview': preview,
                            'exit_code': version['returncode'], 'encoding': encoding,
                        })
    shared_labels = {
        'recorded_input_identity_and_raw_replay': '元の実行票・入力・保存出力を照合 / Original input pins and raw stream replay',
        'archived_invocation_with_reproduced_streams': '当時の入力ハッシュなし・保存出力は再現 / Archived invocation and reproduced streams',
        'archived_invocation_without_input_hashes': '当時の入力ハッシュなし / Archived invocation without input hashes',
    }
    for cid, case in shared_index['cases'].items():
        source = case['file']
        link = f'{shared_group}/{source}'
        role = shared_labels[case['source_scope']]
        if case.get('observation_scope') == 'shared_TRYCCALL_guard':
            role += ' (共通TRYCCALLガード / shared TRYCCALL guard)'
        recovered_by_case[cid]['supplemental_links'].append({
            'path': link, 'sha256': case['file_sha256'],
            'collection': 'shared-run-readback-20261127',
            'role': role, 'source': 'shared_run_readback', 'availability': 'public_derived',
            'record_path': link, 'record_pointer': case['pointer'],
        })
    for cid, case in shared_index['cases'].items():
        fresh = case.get('new_observation')
        if fresh is None:
            continue
        link = f"{shared_group}/{fresh['file']}"
        recovered_by_case[cid]['supplemental_links'].append({
            'path': link, 'sha256': fresh['file_sha256'],
            'collection': 'shared-run-readback-20261127',
            'role': '新規CLI再生結果 / New CLI replay observations',
            'source': 'new_cli_observation', 'availability': 'public_derived',
            'record_path': link, 'record_pointer': fresh['pointer'],
        })
    for cid in ('CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION',
                'REFCOMMAND210_UNREACHED_REBIND', 'VARSAVE207_UNREACHED_PLAN'):
        links = recovered_by_case[cid]['supplemental_links']
        links[:] = [link for link in links
                    if link.get('source') not in ('portable_execution_route', 'paired_launch_replay')]
    paired_path = 'evidence/paired-launch-replays-20261127/index.json'
    paired_raw = (root / paired_path).read_bytes()
    paired_sha = hashlib.sha256(paired_raw).hexdigest()
    for cid, entry in json.loads(paired_raw)['cases'].items():
        if cid not in recovered_by_case:
            raise ValueError('Unknown paired replay case: ' + cid)
        recovered_by_case[cid]['supplemental_links'].append({
            'path': paired_path, 'sha256': paired_sha,
            'collection': 'paired-launch-replays-20261127',
            'role': '本家の保存観測とCLI再実行 / Saved Native observations and CLI replay',
            'source': 'paired_launch_replay', 'availability': 'public_derived',
            'record_path': paired_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
        if cid == 'CASE289_ABORT_DEC_NONLVALUE_RAW_TEXT_SERIALIZATION':
            recovered_by_case[cid]['supplemental_links'][-1].update(
                verification_path_ja='evidence/dec-nonlvalue-exact-followup/README.ja.md',
                verification_path_en='evidence/dec-nonlvalue-exact-followup/README.md')
    bitmap_path = 'evidence/uncreated-bitmap-state-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'uncreated-bitmap-state-replay',
            'role': '未作成ビットマップの比較 / Uncreated bitmap comparison',
            'source': 'uncreated_bitmap_state_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/uncreated-bitmap-gsave-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'uncreated-bitmap-gsave-replay',
            'role': '未作成ビットマップのGSAVE / GSAVE on an uncreated bitmap',
            'source': 'uncreated_bitmap_gsave_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/uncreated-background-bitmap-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'uncreated-background-bitmap-replay',
            'role': '未作成の背景ビットマップ / Uncreated background bitmap',
            'source': 'uncreated_background_bitmap_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/missing-sprite-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'missing-sprite-replay',
            'role': '未登録スプライト・未作成画像 / Missing sprite or bitmap',
            'source': 'missing_sprite_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/missing-graphics-save-slot-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'missing-graphics-save-slot-replay',
            'role': '保存画像なしのGLOAD / GLOAD with missing image',
            'source': 'missing_graphics_save_slot_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/missing-graphics-resource-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'missing-graphics-resource-replay',
            'role': '画像ファイルなしのGCREATEFROMFILE / Missing graphics resource',
            'source': 'missing_graphics_resource_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/empty-background-range-removal/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'empty-background-range-removal',
            'role': '空の背景に対するCBGREMOVERANGE / Empty background range removal',
            'source': 'empty_background_range_removal', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/invalid-sprite-animation-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'invalid-sprite-animation-replay',
            'role': '不在のアニメーション / Missing sprite animation',
            'source': 'invalid_sprite_animation_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/sprite-position-update-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'sprite-position-update-replay',
            'role': '既存スプライトの座標更新 / Existing sprite position update',
            'source': 'sprite_position_update_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/input239-evaluation-error-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'input239-evaluation-error-replay',
            'role': 'INPUTMOUSEKEYの引数評価エラー / INPUTMOUSEKEY argument evaluation error',
            'source': 'input239_evaluation_error_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/sprite-animation-metadata-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'sprite-animation-metadata-replay',
            'role': '空のアニメーションの登録 / Empty animation registration',
            'source': 'sprite_animation_metadata_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/sprite-color-bmp-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'sprite-color-bmp-replay',
            'role': 'BMPスプライトの色取得 / BMP sprite color lookup',
            'source': 'sprite_color_bmp_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/setanimetimer-return-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'setanimetimer-return-replay',
            'role': 'SETANIMETIMERの戻り値 / SETANIMETIMER return value',
            'source': 'setanimetimer_return_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/background-button-return-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'background-button-return-replay',
            'role': '背景ボタン追加時の戻り値 / Background button return value',
            'source': 'background_button_return_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    preview_path = 'evidence/shared-observation-previews/index.json'
    for cid, entry in load(preview_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': entry['source'], 'sha256': entry['source_sha256'],
            'collection': 'shared-observation-previews',
            'role': '本家・公開版・開発版の保存比較 / Saved Native, release and development comparison',
            'source': 'saved_three_engine_observations', 'availability': 'public_derived',
            'record_path': preview_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    bitmap_path = 'evidence/inputmousekey-timeout-replay/index.json'
    bitmap_raw = (root / bitmap_path).read_bytes()
    bitmap_sha = hashlib.sha256(bitmap_raw).hexdigest()
    for cid, entry in json.loads(bitmap_raw)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bitmap_path, 'sha256': bitmap_sha,
            'collection': 'inputmousekey-timeout-replay',
            'role': '入力待機の期限切れ / Primitive input deadline expiry',
            'source': 'inputmousekey_timeout_replay', 'availability': 'public_derived',
            'record_path': bitmap_path, 'record_pointer': '/cases/' + cid.replace('~', '~0').replace('/', '~1'),
            'preview': entry['preview'],
        })
    launch_readback = 'evidence/archived-launch-inputs-readback/index.json'
    for cid, row in load(launch_readback)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': launch_readback, 'record_path': launch_readback,
            'sha256': '97802837a019e1e840908fec8379c6969823d96cc1bc11ec0de4ff1d01dbf5d8',
            'record_pointer': '/cases/' + cid,
            'collection': 'archived-launch-inputs-readback',
            'source': 'verified_archived_launch_inputs', 'availability': 'public_derived',
            'role': '保全入力による公開版の再実行 / Release replay from archived inputs',
            'preview': row['preview'],
        })
    find_element_trace = 'evidence/find-element-case-trace/index.json'
    for cid, evidence in load(find_element_trace)['cases'].items():
        sources = [
            {'label': name, 'path': asset['path']} for name, asset in evidence['inputs'].items()
        ]
        for mode, run in evidence['observations'].items():
            sources.append({'label': mode, 'path': run['raw']['path']})
            if run['stderr']:
                sources.append({'label': mode + ' stderr', 'path': run['stderr']['path']})
        recovered_by_case[cid]['supplemental_links'].append({
            'path': find_element_trace, 'record_path': find_element_trace, 'sha256': 'a0a63c798239fdcd0bdfcf7037f6f9308b181b9884c21eed3b5a3c25ed372222',
            'record_pointer': '/cases/' + cid, 'collection': 'find-element-case-trace',
            'source': 'case_bound_find_element', 'availability': 'public_derived',
            'role': '文字列検索の入力と観測 / String search inputs and observations',
            'preview': evidence['preview'], 'observation_files': sources,
        })
    paired_boundary = 'evidence/paired-boundary-case-trace/index.json'
    for cid, evidence in load(paired_boundary)['cases'].items():
        sources = [{'label': file['path'].split(cid + '/', 1)[1], 'path': file['path']}
                   for file in evidence['inputs']]
        sources.extend({'label': mode, 'path': item['asset']['path']}
                       for mode, item in evidence['native_runs'].items())
        sources.extend({'label': 'PyEmuera ' + stream, 'path': item['asset']['path']}
                       for stream, item in evidence['released_cli'].items())
        recovered_by_case[cid]['supplemental_links'].append({
            'path': paired_boundary, 'record_path': paired_boundary, 'sha256': '28517d9ff23b6807650977daa957fd8d3a52b8dcc500cc01a8663f4ff39cf144',
            'record_pointer': '/cases/' + cid, 'collection': 'paired-boundary-case-trace',
            'source': 'case_bound_paired_boundary', 'availability': 'public_derived',
            'role': '入力・本家・公開版の保存観測 / Inputs and saved Native and release observations',
            'preview': evidence['preview'], 'observation_files': sources,
        })
    original_trace = 'evidence/original-observations-case-trace/index.json'
    for cid, evidence in load(original_trace)['cases'].items():
        sources = [{'label': key, 'path': asset['path']} for key, asset in evidence['inputs'].items()]
        sources.extend({'label': result['label'], 'path': result['asset']['path']}
                       for result in evidence['outputs'].values())
        recovered_by_case[cid]['supplemental_links'].append({
            'path': original_trace, 'record_path': original_trace, 'sha256': 'd47d37c0cab3f9141c170d7e3b6ebfbe72b3676b5f9a6ec9e5058687c2398472',
            'record_pointer': '/cases/' + cid, 'collection': 'original-observations-case-trace',
            'source': 'case_bound_original_observations', 'availability': 'public_derived',
            'role': '保存比較と実行条件 / Archived comparison and execution conditions',
            'preview': evidence['preview'], 'observation_files': sources,
        })
    transcripts = 'evidence/archived-transcripts-case-trace/index.json'
    material = load(transcripts)
    for cid, record in material['cases'].items():
        files = []
        for condition in record['conditions'].values():
            files.extend({'label': item['label'], 'path': item['path']} for item in condition['inputs'])
            files.extend({'label': item['label'], 'path': item['asset']['path']} for item in condition['outputs'])
        recovered_by_case[cid]['supplemental_links'].append({
            'path': transcripts, 'record_path': transcripts, 'sha256': '8146790bd4fc07eb2a084136cd76cae755652da6e97bc7feae83b599c0c2c4c2',
            'record_pointer': '/cases/' + cid, 'collection': 'archived-transcripts-case-trace',
            'source': 'case_bound_archived_transcripts', 'availability': 'public_derived',
            'role': '保存実行の結果 / Archived execution observations',
            'preview': record['preview'], 'observation_files': files,
        })
    for cid, correction in material['display_corrections'].items():
        prior_link, = (link for link in recovered_by_case[cid]['supplemental_links']
                       if link['source'] == 'case_bound_original_observations')
        prior_link.update({'path': transcripts, 'record_path': transcripts,
                           'record_pointer': '/display_corrections/' + cid, 'sha256': '8146790bd4fc07eb2a084136cd76cae755652da6e97bc7feae83b599c0c2c4c2',
                           'preview': correction['preview']})
    print_display_trace = 'evidence/print-display-case-trace/index.json'
    for cid, record in load(print_display_trace)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': print_display_trace, 'record_path': print_display_trace, 'sha256': 'c8333583c74673c74cebf82b0d568ff54754aa4c426a8b23854b3cee6fd47119',
            'record_pointer': '/cases/' + cid, 'collection': 'print-display-case-trace',
            'source': 'case_bound_print_display', 'availability': 'public_derived',
            'role': 'ケース固有の表示結果 / Case-specific display observations',
            'preview': record['preview'], 'observation_files': record['files'],
        })
    csv_string_trace = 'evidence/csv-string-case-trace/index.json'
    for cid, record in load(csv_string_trace)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': csv_string_trace, 'record_path': csv_string_trace, 'sha256': '38d0d9de85342216c0ba0a4bf0182b05bbd20c548cf7c244becd60a2f724c021',
            'record_pointer': '/cases/' + cid, 'collection': 'csv-string-case-trace',
            'source': 'case_bound_csv_string', 'availability': 'public_derived',
            'role': 'ケース固有の表示結果 / Case-specific display observations',
            'preview': record['preview'], 'observation_files': record['files'],
        })
    historical_batch_trace = 'evidence/historical-batch-case-trace/index.json'
    for cid, record in load(historical_batch_trace)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': historical_batch_trace, 'record_path': historical_batch_trace, 'sha256': '3e35d364be65de41d29616f9253030c35b48d92fd2b09c699d656ecfdda4851c',
            'record_pointer': '/cases/' + cid, 'collection': 'historical-batch-case-trace',
            'source': 'case_bound_historical_batch', 'availability': 'public_derived',
            'role': 'ケース固有の表示結果 / Case-specific display observations',
            'preview': record['preview'], 'observation_files': record['files'],
        })
    csv_process = 'evidence/csv-string-process-historical/verified-preview.json'
    for cid, record in load(csv_process)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': csv_process, 'record_path': csv_process, 'sha256': 'f9cce98eb5705b10a7a77daa38cce8becf1e52d31b0d5a1065bb0f9b99499f45',
            'record_pointer': '/cases/' + cid, 'collection': 'csv-string-process-historical',
            'source': 'case_bound_csv_process', 'availability': 'public_derived',
            'role': '保存ストリームと検証手順 / Saved streams and verification',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/csv-string-process-historical/README.ja.md', 'verification_path_en': 'evidence/csv-string-process-historical/README.md',
        })
    numeric_variadic = 'evidence/numeric-variadic-saved-replay/index.json'
    for cid, record in load(numeric_variadic)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': numeric_variadic, 'record_path': numeric_variadic, 'sha256': '5cd5b91db7965781dac8a59143fef2c360a2444451f59493cc1a69c32048922d',
            'record_pointer': '/cases/' + cid, 'collection': 'numeric-variadic-saved-replay',
            'source': 'case_bound_numeric_variadic', 'availability': 'public_derived',
            'role': '保存観測と再実行 / Saved observations and replays',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/numeric-variadic-saved-replay/README.ja.md', 'verification_path_en': 'evidence/numeric-variadic-saved-replay/README.md',
        })
    display_batches = 'evidence/verified-display-batches/index.json'
    for cid, record in load(display_batches)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': display_batches, 'record_path': display_batches, 'sha256': '7fe3f990a7a9c66a6e2624d4b8961e43885b0f761c1ff28cc17e468163954681',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-display-batches',
            'source': 'case_bound_display_batches', 'availability': 'public_derived',
            'role': '表示履歴・標準出力 / Display history and stdout',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-display-batches/README.ja.md', 'verification_path_en': 'evidence/verified-display-batches/README.md',
        })
    operator_batches = 'evidence/verified-operator-batches/index.json'
    for cid, record in load(operator_batches)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': operator_batches, 'record_path': operator_batches, 'sha256': '29dc0ca27d717fc0cefb4c1630ece5195cbf0cd4ac5c609326d352f9dfde807a',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-operator-batches',
            'source': 'case_bound_operator_batches', 'availability': 'public_derived',
            'role': '演算子・代入の保存観測 / Saved operators and assignments',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-operator-batches/README.ja.md', 'verification_path_en': 'evidence/verified-operator-batches/README.md',
        })
    graphics_cases = 'evidence/verified-graphics-cases/index.json'
    for cid, record in load(graphics_cases)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': graphics_cases, 'record_path': graphics_cases, 'sha256': '7d3ee35f879984a83a62d58c905aa0b4d875f1eeedca6135ffc260ba35c89750',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-graphics-cases',
            'source': 'case_bound_graphics_cases', 'availability': 'public_derived',
            'role': '描画命令の保存観測 / Saved graphics observations',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-graphics-cases/README.ja.md', 'verification_path_en': 'evidence/verified-graphics-cases/README.md',
        })
    wait_and_array = 'evidence/verified-wait-and-array/index.json'
    for cid, record in load(wait_and_array)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': wait_and_array, 'record_path': wait_and_array, 'sha256': '2f481271210911c2a8ff7557178eba31994ce0f57c0c4970d67e678dee5f3c0a',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-wait-and-array',
            'source': 'case_bound_wait_and_array', 'availability': 'public_derived',
            'role': '待機付き表示・キャラクター配列 / Print waits and character arrays',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-wait-and-array/README.ja.md', 'verification_path_en': 'evidence/verified-wait-and-array/README.md',
        })
    grouped_graphics_bar = 'evidence/verified-grouped-graphics-bar/index.json'
    for cid, record in load(grouped_graphics_bar)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': grouped_graphics_bar, 'record_path': grouped_graphics_bar, 'sha256': 'a73f9af2e721ad76274bef331236ab0d65a0a0c1aa289f489c56055ff577c380',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-grouped-graphics-bar',
            'source': 'case_bound_grouped_graphics_bar', 'availability': 'public_derived',
            'role': 'バー・設定・描画の保存観測 / Saved bar, configuration and graphics observations',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-grouped-graphics-bar/README.ja.md', 'verification_path_en': 'evidence/verified-grouped-graphics-bar/README.md',
        })
    observation_boundaries = 'evidence/verified-observation-boundaries/index.json'
    for cid, record in load(observation_boundaries)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': observation_boundaries, 'record_path': observation_boundaries, 'sha256': '78c0b591de9c13899737a04cfb2132b83a9a6a15ffefb49dda0f3c8a5846f1e8',
            'record_pointer': '/cases/' + cid, 'collection': 'verified-observation-boundaries',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '関連観測と適用範囲 / Related observations and scope',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/verified-observation-boundaries/README.ja.md', 'verification_path_en': 'evidence/verified-observation-boundaries/README.md',
        })
    current_priority = 'evidence/priority-current-pyz-five/index.json'
    for cid, record in load(current_priority)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': current_priority, 'record_path': current_priority, 'sha256': 'a906191a1181ad3e896b63d3180581c5d88aa544a0f3df7a733ee9e3c89e1d45',
            'record_pointer': '/cases/' + cid, 'collection': 'priority-current-pyz-five',
            'source': 'case_bound_priority_current', 'availability': 'public_derived',
            'role': '現行候補での再実行 / Current candidate replay',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/priority-current-pyz-five/README.ja.md', 'verification_path_en': 'evidence/priority-current-pyz-five/README.md',
        })
    saved_seven = 'evidence/saved-seven-regressions/index.json'
    for cid, record in load(saved_seven)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': saved_seven, 'record_path': saved_seven, 'sha256': '2c0184b126dcae399efa434c87c17baf1e4c71bf39787ed7362b1c8460061716',
            'record_pointer': '/cases/' + cid, 'collection': 'saved-seven-regressions',
            'source': 'case_bound_saved_regression', 'availability': 'public_derived',
            'role': '保存ログと製品回帰 / Saved logs and product regression',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/saved-seven-regressions/README.ja.md', 'verification_path_en': 'evidence/saved-seven-regressions/README.md',
        })
    guard_followups = 'evidence/individual-catch-guard-followups/index.json'
    for cid, record in load(guard_followups)['by_historical_parent'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': guard_followups, 'record_path': guard_followups, 'sha256': '4da98147b17783e8a5901855a52d22276c76915c79434838739bad0a662a76e9',
            'record_pointer': '/by_historical_parent/' + cid, 'collection': 'individual-catch-guard-followups',
            'source': 'case_bound_new_guard_followup', 'availability': 'public_derived',
            'role': '命令形式ごとの新規追試 / New per-command follow-ups',
            'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/individual-catch-guard-followups/README.ja.md', 'verification_path_en': 'evidence/individual-catch-guard-followups/README.md',
        })
    successor_boundaries = 'evidence/successor-boundary-followups/index.json'
    for cid, record in load(successor_boundaries)['by_case'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': successor_boundaries, 'record_path': successor_boundaries, 'sha256': 'c0c7038b560edfab27ac62b891dcfb67d459606abe052b5f40a582c7171d736b',
            'record_pointer': '/by_case/' + cid, 'collection': 'successor-boundary-followups',
            'source': 'case_bound_successor_boundary', 'availability': 'public_derived',
            'role': '後続ケースの比較と停止位置 / Successor comparisons and stop positions', 'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/successor-boundary-followups/README.ja.md', 'verification_path_en': 'evidence/successor-boundary-followups/README.md',
        })
    foreground = 'evidence/uiquery237-foreground/index.json'
    for cid, record in load(foreground)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': foreground, 'record_path': foreground, 'sha256': '3bc74702fc494c530a8180588c8ab144cde34994832ee80d00f2095c7c6f1be5',
            'record_pointer': '/cases/' + cid, 'collection': 'uiquery237-foreground',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '前面の入力・ウィンドウ状態 / Foreground input and window state', 'preview': record['preview'], 'observation_files': record['files'],
            'verification_path_ja': 'evidence/uiquery237-foreground/README.ja.md', 'verification_path_en': 'evidence/uiquery237-foreground/README.md',
        })
    money_format_current = 'evidence/money-format-current/index.json'
    for cid, record in load(money_format_current)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': money_format_current, 'record_path': money_format_current, 'sha256': 'feeef691c2835c3bd1e886ae7fe5f86db683c92cebc7abcc5bea1af3ca410e80',
            'record_pointer': '/cases/' + cid, 'collection': 'money-format-current',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'MONEYSTRの引数順序・停止位置 / MONEYSTR argument order and stop location', 'preview': record['preview'], 'observation_files': record['files'],
        })
    gui_phase_links = 'evidence/graphics-gui-phases-20261125/case-links.json'
    for cid, row in load(gui_phase_links)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': gui_phase_links, 'record_path': gui_phase_links, 'sha256': '8c4fafc1ce07b03cd41bd96b1dc59e67ba2f7493caf366578d9b8c67a3e2f496',
            'record_pointer': '/cases/' + cid, 'collection': 'native-gui-phases',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '本家GUIの関連観測 / Related Native GUI observation', 'preview': row['preview'], 'observation_files': row['files'] + [
                {'path': 'evidence/graphics-gui-phases-20261125/index.json', 'sha256': '3bac6731d2aa3fb7c65aead6f27eeb3e29ca2a61e318bee069f6da48d955c6fa', 'label': 'GUI phase index'}
            ],
        })
    case_observations = 'evidence/case-linked-array-corrupt-outputs/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'f470b5f74448db0dfe2f3682f334fdd122596fa1ed0307471c9458e57f653c64',
            'record_pointer': '/cases/' + cid, 'collection': 'array-corrupt-outputs',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '配列範囲・破損セーブの保存結果 / Saved array-range and corrupt-save observations', 'preview': row['preview'], 'observation_files': row['files'] + [
                {'path': row['source'], 'sha256': comparison['sources'][row['source']], 'label': 'Original comparison provenance'}
            ],
        })
    case_observations = 'evidence/regex-order-current/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'bd92f67f7ded6a4dc05b649995cbba077aa428b696cbec91415e51c6c10cb1e6',
            'record_pointer': '/cases/' + cid, 'collection': 'regex-order-current',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '正規表現の引数評価順序 / Regex argument evaluation order', 'preview': row['preview'], 'observation_files': row['files'] + [
                {'path': row['source'], 'sha256': comparison['sources'][row['source']], 'label': 'Original comparison provenance'}
            ],
        })
    case_observations = 'evidence/strcmp-current/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'debd6656e2efd555ee28136090775d044f93e21d8d60b2bd48f44990710c7ba6',
            'record_pointer': '/cases/' + cid, 'collection': 'strcmp-current',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '文字列比較の画面観測 / String comparison screen observations', 'preview': row['preview'], 'observation_files': row['files'] + [
                {'path': row['source'], 'sha256': comparison['sources'][row['source']], 'label': 'Original comparison provenance'}
            ],
        })
    case_observations = 'evidence/ucunit-html-roundtrip/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '5a36fe46d26b44e05dc5474a977d1347ec14dd94ef8133355b452f32a35ee1d1',
            'record_pointer': '/cases/' + cid, 'collection': 'ucunit-html-roundtrip',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'HTML読み戻し（派生実行） / HTML readback (derived runs)', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/display-flow-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '00409b749e09b095da676b8dddcf2b37fe48b7053289acc91229a38971dfd782',
            'record_pointer': '/cases/' + cid, 'collection': 'display-flow-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '表示履歴と後続処理 / Display history and continuation', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/palam-html-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '81bc274f8cf71799f15dd7bd8368b78ab0252cf5533b132b3bf992cb988b0936',
            'record_pointer': '/cases/' + cid, 'collection': 'palam-html-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'パラメータ表示の履歴 / Parameter display history', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/shared-receipt-case-links/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '96b65e87604409962c4c303d4802a8b12150d54a04ea9916b1f6b5ffc90a7b34',
            'record_pointer': '/cases/' + cid, 'collection': 'shared-receipt-case-links',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '保存済み共有走のケース別照合 / Case readback from archived shared runs', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/followup-output-and-shared/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'd592925fa4846057193ece4dffa5401b2736d1b450ccf7e7730be774d8f41fa5',
            'record_pointer': '/cases/' + cid, 'collection': 'followup-output-and-shared',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '表示状態と共有走の照合 / Display state and shared-run observations', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/spriteabsent-saved-comparison/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'acf655908d4ce39a2cbef0620eb8c9f5d921760da261e055582822f38dc578fb',
            'record_pointer': '/cases/' + cid, 'collection': 'spriteabsent-saved-comparison',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '未作成スプライトの保存比較 / Saved comparisons for absent sprites', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/barstr-prefault/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '29329aeaf0dc555f224ac0b2893ba16282784518d283d080a17ed612133bceaa',
            'record_pointer': '/cases/' + cid, 'collection': 'barstr-prefault',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'BARSTR停止前の表示読み戻し / Display readback before BARSTR stops', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/strform-prefault/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'c025f842a460a0c2efb366e58125ad9b5a8c86d02f35508f4861cf78e547666c',
            'record_pointer': '/cases/' + cid, 'collection': 'strform-prefault',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'STRFORM停止前の表示と結果欄 / Display and result slots before STRFORM stops', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/argument-prefault/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'be2edd75e4d9825d0c1e7a1421026c5a6a993405de571144820113cd2581b0fa',
            'record_pointer': '/cases/' + cid, 'collection': 'argument-prefault',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '引数で停止する前の表示と結果欄 / Display and result slots before argument errors', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/math-prefault/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '216b032bac48fa7d3e8384a64ded1fac90630c686a4ee3f4786de0e0e26fc400',
            'record_pointer': '/cases/' + cid, 'collection': 'math-prefault',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '数値関数が停止する前の表示と結果欄 / Display and result slots before numeric errors', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/crop-text-followup/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '8ad2e8fe865d4cb88085f0401d16f1495286c78238316fd2982714efca6b1a0c',
            'record_pointer': '/cases/' + cid, 'collection': 'crop-text-followup',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '旧画面クロップの同条件テキスト確認 / Text readback for archived screen crops', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/form-radix-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '9bddf3a86b4713323f0fd26ef0497e194cb6b77cfca0721c72664ac7992b1dfc',
            'record_pointer': '/cases/' + cid, 'collection': 'form-radix-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '動的呼出しと基数エラーの実測 / Dynamic-call and invalid-radix readback', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/range-boundary-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '5bcd1f1e51f898327901aa3c1b1dbb1cb308cf308d0ee6df9073168414d2d839',
            'record_pointer': '/cases/' + cid, 'collection': 'range-boundary-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '範囲指定エラー直前の観測 / Observations just before invalid range calls', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/helper-stop-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'f758a9f5ceeeaec4b872e41e3eb8587b355337019fc012790b89428121a50e5e',
            'record_pointer': '/cases/' + cid, 'collection': 'helper-stop-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '失敗する処理で到達した評価の観測 / Observations at failing evaluation boundaries', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/final-guard-readback/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'df9fceb00a002b3ad681c280a4144d4ac5d98f45bd63d36660d2c4e8495d438b',
            'record_pointer': '/cases/' + cid, 'collection': 'final-guard-readback',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '算術と集計の停止直前 / Before decrement and aggregate errors', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/invocation-paired-23/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'ae4412bf0c6283824192d0993f75ab918e44b27791ca92b14aa03d817268e6ef',
            'record_pointer': '/cases/' + cid, 'collection': 'invocation-paired-23',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '固定入力での本家・公開版・現行版の再観測 / Native, release and current fixed-input observations', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/scoped-cli-current-103/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'c3edb49b4ffa70b054ca2a29ee7d66d742c3e1649a1176bcdd9a0a5ae9cc855c',
            'record_pointer': '/cases/' + cid, 'collection': 'scoped-cli-current-103',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '固定入力のCLI再照合・本家保存ログ / Fixed-input CLI replay and archived Native log', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/shared-cli-current-93/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '4e807c369a97e2ea7d73f96c7381c9c4e6a5ae7c9d50b6f1afb3203921f2726f',
            'record_pointer': '/cases/' + cid, 'collection': 'shared-cli-current-93',
            'verification_path_ja': 'evidence/shared-cli-current-93/README.md', 'verification_path_en': 'evidence/shared-cli-current-93/README.md',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '共有走からのケース別観測 / Case observations from shared replays', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/historical-shared-149/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '893bd761d37e55b58a8b0e1d3037781b01b6d650a0a2bf98b0faf0237491aa08',
            'record_pointer': '/cases/' + cid, 'collection': 'historical-shared-149',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '当時の実行ログによる比較 / Comparison of archived executions', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/printnormal240-fixed-native/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'e4c5fdd4003e84f18fb6cb734863d3b567387f007fd25cc72e2d7e61789ae0cb',
            'record_pointer': '/cases/' + cid, 'collection': 'printnormal240-fixed-native',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '固定入力での待機解除 / Wait resumption with fixed input', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/sprite-and-clock-controls/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': '7810155c53438ab44f153b7ba48edce7a3b466d023cbf7a70d20ef02521e8118',
            'record_pointer': '/cases/' + cid, 'collection': 'sprite-and-clock-controls',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'スプライトと時計の新規観測 / New sprite and clock observations', 'preview': row['preview'], 'observation_files': row['files'],
        })
    case_observations = 'evidence/pilot-and-stop-observations/index.json'
    comparison = load(case_observations)
    for cid, row in comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_observations, 'record_path': case_observations, 'sha256': 'f8fe7a71f97fc650d574b493c2e8121f21c15ac92ca18d4042f3667ccf072eef',
            'record_pointer': '/cases/' + cid, 'collection': 'pilot-and-stop-observations',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '初期ケースと停止時の再照合 / Early and stopped-case readback', 'preview': row['preview'], 'observation_files': row['files'],
        })
    array_range_observations = 'evidence/array-range-current-20/index.json'
    array_range_comparison = load(array_range_observations)
    for cid, row in array_range_comparison['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': array_range_observations, 'record_path': array_range_observations, 'sha256': 'd7301d14e8e41b1f36d2d7f577ed0b8260e409a195b122616a1cdf55d04e48ac',
            'record_pointer': '/cases/' + cid, 'collection': 'array-range-current-20',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '配列範囲の再実行 / Array-range replays', 'preview': row['preview'], 'observation_files': row['files'],
        })
    string_search_replay = 'evidence/find-element-current-64/index.json'
    for cid, row in load(string_search_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': string_search_replay, 'record_path': string_search_replay, 'sha256': 'dd4bfdd310a66af80dd148d1c2dc2ce8e32cc7d05a982ae125ded2371ffbadfb',
            'record_pointer': '/cases/' + cid, 'collection': 'find-element-current-64',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '文字列配列検索の再実行 / String-array search replay',
            'verification_path_ja': 'evidence/find-element-current-64/README.md', 'verification_path_en': 'evidence/find-element-current-64/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    regex_strcmp_replay = 'evidence/regex-strcmp-current-09/index.json'
    for cid, row in load(regex_strcmp_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': regex_strcmp_replay, 'record_path': regex_strcmp_replay, 'sha256': 'b45996ea7e48067cea06f026fac827d677a506136d75286cea8f12a2916ebf30',
            'record_pointer': '/cases/' + cid, 'collection': 'regex-strcmp-current-09',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '正規表現の評価順と文字列比較 / Regex evaluation order and string comparison',
            'verification_path_ja': 'evidence/regex-strcmp-current-09/README.md', 'verification_path_en': 'evidence/regex-strcmp-current-09/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    printwait_replay = 'evidence/printwait-current-02/index.json'
    for cid, row in load(printwait_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printwait_replay, 'record_path': printwait_replay, 'sha256': '8c2e2ff6549bc4e77fc57dc701198ff3559de572bafe2149828054e54c9dcc7e',
            'record_pointer': '/cases/' + cid, 'collection': 'printwait-current-02',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '待機解除と停止位置 / Wait resumption and stop line',
            'verification_path_ja': 'evidence/printwait-current-02/README.md', 'verification_path_en': 'evidence/printwait-current-02/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    printwait_replay = 'evidence/input239-current-02/index.json'
    for cid, row in load(printwait_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printwait_replay, 'record_path': printwait_replay, 'sha256': 'e394cb1e7ddd0bc3cd8ada75c61f9b0686c7dbf43d3de2855daf16977dba2bdc',
            'record_pointer': '/cases/' + cid, 'collection': 'input239-current-02',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '期限なしの入力と停止位置 / Input without a deadline and stop line',
            'verification_path_ja': 'evidence/input239-current-02/README.md', 'verification_path_en': 'evidence/input239-current-02/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    console_replay = 'evidence/cliconsole228-current/index.json'
    for cid, row in load(console_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': console_replay, 'record_path': console_replay, 'sha256': 'dc332f75eb0a97fd2ce043c3abb4c01ed57411b293fa21888cfc321cb3656e93',
            'record_pointer': '/cases/' + cid, 'collection': 'cliconsole228-current',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '実行環境ごとの画面寸法 / Client dimensions by host',
            'verification_path_ja': 'evidence/cliconsole228-current/README.md', 'verification_path_en': 'evidence/cliconsole228-current/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    active_key_replay = 'evidence/active-key-current-04/index.json'
    for cid, row in load(active_key_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': active_key_replay, 'record_path': active_key_replay, 'sha256': 'ecf2d99782fe7ee971f24177020ed99417f57bf2a563fb34aecec2577e75f0a8',
            'record_pointer': '/cases/' + cid, 'collection': 'active-key-current-04',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': 'キー状態とホスト境界 / Key state and host boundary',
            'verification_path_ja': 'evidence/active-key-current-04/README.md', 'verification_path_en': 'evidence/active-key-current-04/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    case289_replay = 'evidence/case289-current-03/index.json'
    for cid, row in load(case289_replay)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case289_replay, 'record_path': case289_replay, 'sha256': 'cad1c7946879632b28dbb43298889e563b131139a3c75d64a6feecb211d3ec71',
            'record_pointer': '/cases/' + cid, 'collection': 'case289-current-03',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '停止後の変数値 / Post-error variable values',
            'verification_path_ja': 'evidence/case289-current-03/README.md', 'verification_path_en': 'evidence/case289-current-03/README.md',
            'preview': row['preview'], 'observation_files': row['files'],
        })
    recovered = 'evidence/recovery-260/index.json'
    for cid, row in load(recovered)['cases'].items():
        comparison = row.get('saved_comparison', row.get('successor'))
        preview = comparison if isinstance(comparison, str) else json.dumps(comparison, ensure_ascii=False, indent=2)
        recovered_by_case[cid]['supplemental_links'].append({
            'path': recovered, 'record_path': recovered, 'sha256': '745fc54cfa66b775a95664866a17422a86ae51a6c72c85d24476d897bd8f3e68',
            'record_pointer': '/cases/' + cid, 'collection': 'recovery-260',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '回復した比較証拠 / Recovered comparison evidence',
            'verification_path_ja': 'evidence/recovery-260/README.md', 'verification_path_en': 'evidence/recovery-260/README.md',
            'preview': preview, 'observation_files': row['files'],
        })
    compared = 'evidence/saved-comparisons-486/index.json'
    comparison_docs = {}
    def archived_text(contents, encoding):
        if encoding:
            return contents.decode(encoding)
        if contents.startswith((b'\xff\xfe', b'\xfe\xff')):
            return contents.decode('utf-16')
        if contents.startswith(b'\xef\xbb\xbf'):
            return contents.decode('utf-8-sig')
        candidates = set()
        for encoding in ('utf-8', 'cp932'):
            try:
                value = contents.decode(encoding)
            except UnicodeDecodeError:
                continue
            if all(char.isprintable() or char in '\r\n\t' for char in value):
                candidates.add(value)
        return candidates.pop() if len(candidates) == 1 else ''

    for cid, row in load(compared)['cases'].items():
        priority = row.get('priority_difference')
        ref = priority['comparison'] if priority else row['saved_observation']
        preview = ''
        if ref:
            name = ref['path']
            if name not in comparison_docs:
                comparison_docs[name] = load(name)
            observation = comparison_docs[name]
            for part in ref['pointer'][1:].split('/'):
                segment = part.replace('~1', '/').replace('~0', '~')
                observation = observation[int(segment)] if isinstance(observation, list) else observation[segment]
            if priority:
                preview = observation['preview']
            else:
                explanation = observation['observation']
                if explanation and not isinstance(explanation, str):
                    explanation = json.dumps(explanation, ensure_ascii=False, indent=2)
                preview = '\n\n'.join(filter(None, [
                    explanation,
                    *[str(x['engine']) + '\n' + x['text'] for x in observation['excerpts'] if x.get('text')],
                ]))
        files = []
        for side in ('Emuera', 'PyEmuera'):
            files.extend({'label': side + ': ' + item['role'], 'path': item['path'],
                           'sha256': item['sha256'], 'bytes': item['bytes']}
                         for item in row['archived_assets'].get(side, [])[:2])
        if not preview:
            parts = []
            for file in files:
                codec = preview_index.get(file['path'])
                contents = (root / file['path']).read_bytes()
                if hashlib.sha256(contents).hexdigest() != file['sha256']:
                    raise ValueError('Archived output digest mismatch: ' + file['path'])
                display = archived_text(contents, codec)
                if display:
                    parts.append(file['label'] + '\n' + display[:1600] +
                                 ('\n[…] ' if len(display) > 1600 else ''))
            preview = '\n\n'.join(parts)
        recovered_by_case[cid]['supplemental_links'].append({
            'path': compared, 'record_path': compared, 'sha256': '2044289a82d9fc22f5d747ad9648daff4a2bf5bc0440fe666d240833b68bfc6c',
            'record_pointer': '/cases/' + cid, 'collection': 'saved-comparisons-486',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '保存済みの比較証拠 / Archived comparison evidence',
            'verification_path_ja': 'evidence/saved-comparisons-486/README.md', 'verification_path_en': 'evidence/saved-comparisons-486/README.md',
            'preview': preview, 'observation_files': files,
        })
    active_foreground = 'evidence/active-key-foreground/index.json'
    for cid, row in load(active_foreground)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': active_foreground, 'record_path': active_foreground, 'sha256': 'bf6ee634816e327f5d5206c4bb597bb0ca76190ccc839912ef950b2de1cfb0a7',
            'record_pointer': '/cases/' + cid, 'collection': 'active-key-foreground',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '前面・キー解放時の3者比較 / Foreground key-release comparison across three engines',
            'verification_path_ja': 'evidence/active-key-foreground/README.md', 'verification_path_en': 'evidence/active-key-foreground/README.md',
            'preview': '\n'.join(row['observed_lines']), 'observation_files': row['files'],
        })
    redirected_limit = 'アクティブなCLIでの比較は未観測 / Active CLI comparison remains unobserved'
    for cid in load(active_foreground)['cases']:
        prior_links = [link for link in recovered_by_case[cid]['supplemental_links']
                       if link.get('collection') == 'paired-launch-replays-20261127']
        if len(prior_links) != 1 or redirected_limit not in prior_links[0].get('preview', ''):
            raise ValueError('Missing redirected-run scope note: ' + cid)
        prior_links[0]['preview'] = prior_links[0]['preview'].replace(
            redirected_limit,
            'このリダイレクト試験では前面のCLIを比較していません。後続の前面コンソール試験は別の比較票に掲載しています。 / '
            'This redirected run did not compare an active CLI. See the separate foreground console comparison for the later observations.')
    for cid, link in execution_route_links(root).items():
        recovered_by_case[cid]['supplemental_links'].append(link)
    original_conditions_path = 'evidence/original-run-conditions/index.json'
    for cid, condition in load(original_conditions_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': original_conditions_path, 'record_path': original_conditions_path,
            'sha256': 'd0d03f8e30f0c180f28e39cd2c3b0a062a8b1222c9fa07d3acdffdaed5cd148c', 'record_pointer': '/cases/' + cid,
            'collection': 'original-run-conditions', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '実行条件と後続検証 / Run conditions and follow-up verification',
            'verification_path_ja': 'evidence/original-run-conditions/README.md',
            'verification_path_en': 'evidence/original-run-conditions/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    wait_c15_path = 'evidence/wait-c15-direct-readback/index.json'
    for cid, condition in load(wait_c15_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': wait_c15_path, 'record_path': wait_c15_path,
            'sha256': '0a512aefc41241a3304d619df9c797c05eedeb7ef256312898cd40273c34c76e', 'record_pointer': '/cases/' + cid,
            'collection': 'wait-c15-direct-readback', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '原fixtureの比較記録 / Original fixture captures',
            'verification_path_ja': 'evidence/wait-c15-direct-readback/README.md',
            'verification_path_en': 'evidence/wait-c15-direct-readback/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    printnormal240_origins_path = 'evidence/printnormal240-frozen-origins/index.json'
    for cid, condition in load(printnormal240_origins_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printnormal240_origins_path, 'record_path': printnormal240_origins_path,
            'sha256': '7c875bdb71e3de14695ece7235e608d19d6289d0128fc8979cef94f6e7747ea5', 'record_pointer': '/cases/' + cid,
            'collection': 'printnormal240-frozen-origins', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '当時の実行条件 / Historical launch conditions',
            'verification_path_ja': 'evidence/printnormal240-frozen-origins/README.md',
            'verification_path_en': 'evidence/printnormal240-frozen-origins/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    barhtml_savenos_original_conditions_path = 'evidence/barhtml-savenos-original-conditions/index.json'
    for cid, condition in load(barhtml_savenos_original_conditions_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': barhtml_savenos_original_conditions_path, 'record_path': barhtml_savenos_original_conditions_path,
            'sha256': '3aac8e9136c01e4370790a6247e68f30b7442e12b00773a179ad538109b3c0dc', 'record_pointer': '/cases/' + cid,
            'collection': 'barhtml-savenos-original-conditions', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'BAR・HTML・SAVENOSの起動条件と出力 / Original BAR, HTML and SAVENOS conditions and output',
            'verification_path_ja': 'evidence/barhtml-savenos-original-conditions/README.md',
            'verification_path_en': 'evidence/barhtml-savenos-original-conditions/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    refcommand_parser_boundary_path = 'evidence/refcommand-parser-boundary/index.json'
    for cid, condition in load(refcommand_parser_boundary_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': refcommand_parser_boundary_path, 'record_path': refcommand_parser_boundary_path,
            'sha256': '01adafd67cd4770759bec14177864eb1d0a7e9d9da202c5a2acd1bf327c2eabb', 'record_pointer': '/cases/' + cid,
            'collection': 'refcommand-parser-boundary', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'REFの引数検査と停止位置 / REF argument validation and stop location',
            'verification_path_ja': 'evidence/refcommand-parser-boundary/README.md',
            'verification_path_en': 'evidence/refcommand-parser-boundary/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    argbound246_original_launches_path = 'evidence/argbound246-original-launches/index.json'
    for cid, condition in load(argbound246_original_launches_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': argbound246_original_launches_path, 'record_path': argbound246_original_launches_path,
            'sha256': 'b8c2d184bb37dda53dfc1fa5cbf9351442aab3fe10f8b6a7ad32284702e8aaa4', 'record_pointer': '/cases/' + cid,
            'collection': 'argbound246-original-launches', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '原票の起動条件と結果 / Original launch and result',
            'verification_path_ja': 'evidence/argbound246-original-launches/README.md',
            'verification_path_en': 'evidence/argbound246-original-launches/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    priority42_raw_recovered_path = 'evidence/priority42-raw-recovered/index.json'
    for cid, condition in load(priority42_raw_recovered_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': priority42_raw_recovered_path, 'record_path': priority42_raw_recovered_path,
            'sha256': '0eef961cd8814a3a14a400f5e8eb8b196d1ede3bf500f7580ba1421ef36b00b4', 'record_pointer': '/cases/' + cid,
            'collection': 'priority42-raw-recovered', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '保存ログと先行実行 / Archived logs and earlier replay',
            'verification_path_ja': 'evidence/priority42-raw-recovered/README.md',
            'verification_path_en': 'evidence/priority42-raw-recovered/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    eventdecl_raw_readback_path = 'evidence/eventdecl-raw-readback/index.json'
    for cid, condition in load(eventdecl_raw_readback_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': eventdecl_raw_readback_path, 'record_path': eventdecl_raw_readback_path,
            'sha256': '164fe441abee3582484e7406949fc1f5840f40b110a18da7d2ca9e64e4c90650', 'record_pointer': '/cases/' + cid,
            'collection': 'eventdecl-raw-readback', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'イベント宣言の出力履歴 / Event declaration history',
            'verification_path_ja': 'evidence/eventdecl-raw-readback/README.md',
            'verification_path_en': 'evidence/eventdecl-raw-readback/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    functiondecl_raw_readback_path = 'evidence/functiondecl-raw-readback/index.json'
    for cid, condition in load(functiondecl_raw_readback_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': functiondecl_raw_readback_path, 'record_path': functiondecl_raw_readback_path,
            'sha256': 'da843c009ce34a8148619aaa6c4e68ef05f9f051b6da32a392e86c248ea592ec', 'record_pointer': '/cases/' + cid,
            'collection': 'functiondecl-raw-readback', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '関数宣言の出力履歴 / Function declaration history',
            'verification_path_ja': 'evidence/functiondecl-raw-readback/README.md',
            'verification_path_en': 'evidence/functiondecl-raw-readback/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    savevar_parser_final_replay_path = 'evidence/savevar-parser-final-replay/index.json'
    for cid, condition in load(savevar_parser_final_replay_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': savevar_parser_final_replay_path, 'record_path': savevar_parser_final_replay_path,
            'sha256': '467342a2c3140d0a4d52317c1f7d7117c00b2021018ee8e1d9ffae3e68e90757', 'record_pointer': '/cases/' + cid,
            'collection': 'savevar-parser-final-replay', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '現候補の引数検査 / Current candidate argument checks',
            'verification_path_ja': 'evidence/savevar-parser-final-replay/README.md',
            'verification_path_en': 'evidence/savevar-parser-final-replay/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    method_boundary_original_launches_path = 'evidence/method-boundary-original-launches/index.json'
    for cid, condition in load(method_boundary_original_launches_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': method_boundary_original_launches_path, 'record_path': method_boundary_original_launches_path,
            'sha256': '10fb275816d72e30acbee5276d0c733e9dcbd3323163098c0313ba350de7df54', 'record_pointer': '/cases/' + cid,
            'collection': 'method-boundary-original-launches', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'INRANGE・LIMITの起動条件と保存結果 / Original INRANGE and LIMIT conditions and observations',
            'verification_path_ja': 'evidence/method-boundary-original-launches/README.md',
            'verification_path_en': 'evidence/method-boundary-original-launches/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    shared_original_launches_path = 'evidence/shared-original-launches/index.json'
    for cid, condition in load(shared_original_launches_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': shared_original_launches_path, 'record_path': shared_original_launches_path,
            'sha256': '70a139bdfa0679da14b3181aac1252ea15305a43c1c971ef991f9eb90d434abe', 'record_pointer': '/cases/' + cid,
            'collection': 'shared-original-launches', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '共有実行の起動票と入力・出力 / Original shared launches, inputs and outputs',
            'verification_path_ja': 'evidence/shared-original-launches/README.md',
            'verification_path_en': 'evidence/shared-original-launches/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    graphics80_final_cli_path = 'evidence/graphics80-final-cli/index.json'
    for cid, condition in load(graphics80_final_cli_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': graphics80_final_cli_path, 'record_path': graphics80_final_cli_path,
            'sha256': '1928cb9583e189792920b9875fc692afcb5bdba9caa6712e335b3ae149f2f686', 'record_pointer': '/cases/' + cid,
            'collection': 'graphics80-final-cli', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '本家の描画観測とPyEmueraの実行結果 / Native graphics observations and PyEmuera results',
            'verification_path_ja': 'evidence/graphics80-final-cli/README.md',
            'verification_path_en': 'evidence/graphics80-final-cli/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    priority_final_conditions_path = 'evidence/priority-final-conditions/index.json'
    for cid, condition in load(priority_final_conditions_path)['cases'].items():
        if cid in {
            'PRINTPALAM_ZERO_BORDER_20261114', 'PRINTPALAM_ZERO_COLUMN_WRAP_20261114',
        }:
            condition = {**condition, 'preview': (
                '旧再実行ではキャラクターCSVとPALAM.CSVが欠落し、PRINTPALAMには到達していません。'
                '正しい入力での結果は「実行条件と比較観測」を参照してください。\n'
                'The earlier replay lacked the character and PALAM CSVs and never reached PRINTPALAM. '
                'See Run conditions and compared observations for the full-fixture result.\n\n'
                + condition['preview']
            )}
        recovered_by_case[cid]['supplemental_links'].append({
            'path': priority_final_conditions_path, 'record_path': priority_final_conditions_path,
            'sha256': 'bad6f3779caad6a09fcd9a6d7aa502429d6e7c98bfff5daa08ef98ee6a5b3548', 'record_pointer': '/cases/' + cid,
            'collection': 'priority-final-conditions', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '優先差異の固定入力と実行結果 / Priority differences and process observations',
            'verification_path_ja': 'evidence/priority-final-conditions/README.md',
            'verification_path_en': 'evidence/priority-final-conditions/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    shared_search_final_cli_path = 'evidence/shared-search-final-cli/index.json'
    for cid, condition in load(shared_search_final_cli_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': shared_search_final_cli_path, 'record_path': shared_search_final_cli_path,
            'sha256': '45ec44a5b5455cc8b310c0143fa15303437afe92ca645bad45bd6390ec1cd9be', 'record_pointer': '/cases/' + cid,
            'collection': 'shared-search-final-cli', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '共有実行81件と配列検索64件 / 81 shared cases and 64 array-search cases',
            'verification_path_ja': 'evidence/shared-search-final-cli/README.md',
            'verification_path_en': 'evidence/shared-search-final-cli/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    graphics_same_input_contract_path = 'evidence/graphics-same-input-contract/index.json'
    for cid, condition in load(graphics_same_input_contract_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': graphics_same_input_contract_path, 'record_path': graphics_same_input_contract_path,
            'sha256': '7b0e669047e4d8f23bf613e2e3b28bfb509acc339b017e6bfa45090c90f2d1a2', 'record_pointer': '/cases/' + cid,
            'collection': 'graphics-same-input-contract', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '描画系34件の同一入力比較 / 34 graphics cases with the same inputs',
            'verification_path_ja': 'evidence/graphics-same-input-contract/README.md',
            'verification_path_en': 'evidence/graphics-same-input-contract/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    printdata_original_results_path = 'evidence/printdata-original-results/index.json'
    for cid, condition in load(printdata_original_results_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printdata_original_results_path, 'record_path': printdata_original_results_path,
            'sha256': 'bdb3ee6dde30b30c4df98b52884439bbe57e4268e22a40987eebb4f020bb6d7a', 'record_pointer': '/cases/' + cid,
            'collection': 'printdata-original-results', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'PRINTDATA系61件の実行比較 / PRINTDATA family: 61 execution comparisons',
            'verification_path_ja': 'evidence/printdata-original-results/README.md',
            'verification_path_en': 'evidence/printdata-original-results/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    loadchara_original_results_path = 'evidence/loadchara-original-results/index.json'
    for cid, condition in load(loadchara_original_results_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': loadchara_original_results_path, 'record_path': loadchara_original_results_path,
            'sha256': '690e192bf06c61ef260f2af57628c765ac4cb2325bc2be59b1a29bf7a49fbcdb', 'record_pointer': '/cases/' + cid,
            'collection': 'loadchara-original-results', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'LOADCHARAの5条件と10入力配置 / LOADCHARA: five conditions and ten input layouts',
            'verification_path_ja': 'evidence/loadchara-original-results/README.md',
            'verification_path_en': 'evidence/loadchara-original-results/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    csvnum_original_results_path = 'evidence/csvnum-original-results/index.json'
    for cid, condition in load(csvnum_original_results_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': csvnum_original_results_path, 'record_path': csvnum_original_results_path,
            'sha256': '5a30e4d02d891c15ca7c7926e34cd1c51349853920136cde8a54965dd21f5d2d', 'record_pointer': '/cases/' + cid,
            'collection': 'csvnum-original-results', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'CSVNUMの45件 / CSVNUM: 45 execution comparisons',
            'verification_path_ja': 'evidence/csvnum-original-results/README.md',
            'verification_path_en': 'evidence/csvnum-original-results/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    printdata_original_wait_inputs_path = 'evidence/printdata-original-wait-inputs/index.json'
    for cid, condition in load(printdata_original_wait_inputs_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printdata_original_wait_inputs_path, 'record_path': printdata_original_wait_inputs_path,
            'sha256': '13622d27583aed3a57d495c93dc666b00725811cd4483cf6003276ed49180c4e', 'record_pointer': '/cases/' + cid,
            'collection': 'printdata-original-wait-inputs', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'PRINTDATAの待機入力原票7件 / PRINTDATA: seven original wait inputs',
            'verification_path_ja': 'evidence/printdata-original-wait-inputs/README.md',
            'verification_path_en': 'evidence/printdata-original-wait-inputs/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    invocation_current_cli_23_path = 'evidence/invocation-current-cli-23/index.json'
    for cid, condition in load(invocation_current_cli_23_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': invocation_current_cli_23_path, 'record_path': invocation_current_cli_23_path,
            'sha256': 'e5ceb2f2c9220fdc8858d0cdfac2c36c0c6ac4c0414a9e68008eabc90de8c6d7', 'record_pointer': '/cases/' + cid,
            'collection': 'invocation-current-cli-23', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '固定入力23件の現行CLI再実行 / Current CLI on 23 pinned inputs',
            'verification_path_ja': 'evidence/invocation-current-cli-23/README.md',
            'verification_path_en': 'evidence/invocation-current-cli-23/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    printkd212_current_history_path = 'evidence/printkd212-current-history/index.json'
    for cid, condition in load(printkd212_current_history_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': printkd212_current_history_path, 'record_path': printkd212_current_history_path,
            'sha256': '601a36a36eea87362430eece96c1acde82b13fb35038b83bed984f6132e4baab', 'record_pointer': '/cases/' + cid,
            'collection': 'printkd212-current-history', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'PRINTKD212の表示履歴 / PRINTKD212 display history',
            'verification_path_ja': 'evidence/printkd212-current-history/README.md',
            'verification_path_en': 'evidence/printkd212-current-history/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    case289_current_pyz_path = 'evidence/case289-current-pyz/index.json'
    for cid, condition in load(case289_current_pyz_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case289_current_pyz_path, 'record_path': case289_current_pyz_path,
            'sha256': '44cead491046854c1163663e2ce935cc0b1f447a3ce564a9c229c1b88a603ab8', 'record_pointer': '/cases/' + cid,
            'collection': 'case289-current-pyz', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'CASE289の停止時状態 / CASE289 post-fault state',
            'verification_path_ja': 'evidence/case289-current-pyz/README.md',
            'verification_path_en': 'evidence/case289-current-pyz/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    display_data_and_training_current_path = 'evidence/display-data-and-training-current/index.json'
    for cid, condition in load(display_data_and_training_current_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': display_data_and_training_current_path, 'record_path': display_data_and_training_current_path,
            'sha256': 'ddbf7efd6d4555674b5febfe645d10e681d41060a26f3a5092ea345bda1c0d9c', 'record_pointer': '/cases/' + cid,
            'collection': 'display-data-and-training-current', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '表示と育成の共有100件 / Display and training: 100 shared cases',
            'verification_path_ja': 'evidence/display-data-and-training-current/README.md',
            'verification_path_en': 'evidence/display-data-and-training-current/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    csv_slice_and_unicode_current_path = 'evidence/csv-slice-and-unicode-current/index.json'
    for cid, condition in load(csv_slice_and_unicode_current_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': csv_slice_and_unicode_current_path, 'record_path': csv_slice_and_unicode_current_path,
            'sha256': '13d72c8783e6e61db0e76b0095a582092f0a0d4978db813a69607c78ec11a977', 'record_pointer': '/cases/' + cid,
            'collection': 'csv-slice-and-unicode-current', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': 'CSV・文字列・Unicodeの96件 / CSV, string slice and Unicode: 96 cases',
            'verification_path_ja': 'evidence/csv-slice-and-unicode-current/README.md',
            'verification_path_en': 'evidence/csv-slice-and-unicode-current/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    matcharray_control_lookup_path = 'evidence/matcharray-control-and-lookup-current/index.json'
    for cid, condition in load(matcharray_control_lookup_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': matcharray_control_lookup_path, 'record_path': matcharray_control_lookup_path,
            'sha256': '09f7a125d4c6a3f519edc88a6610da5f1a89ed2e73dc58ac31c657811bd6150b', 'record_pointer': '/cases/' + cid,
            'collection': 'matcharray-control-and-lookup-current', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '配列探索・制御構文・照会の再比較 / Array search, control flow and lookup replays',
            'verification_path_ja': 'evidence/matcharray-control-and-lookup-current/README.md',
            'verification_path_en': 'evidence/matcharray-control-and-lookup-current/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    alternate_replays_path = 'evidence/alternate-evidence-replays-current/index.json'
    for cid, condition in load(alternate_replays_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': alternate_replays_path, 'record_path': alternate_replays_path,
            'sha256': '8e9a7cddaabc79b638d37e2da137cf92d93ec99f16e67b0bf4960d8cc052a2d1', 'record_pointer': '/cases/' + cid,
            'collection': 'alternate-evidence-replays-current', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '再実行と実測結果 / Replay procedures and observations',
            'verification_path_ja': 'evidence/alternate-evidence-replays-current/README.md',
            'verification_path_en': 'evidence/alternate-evidence-replays-current/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    alternate_replays_path = 'evidence/graphics-operator-and-regex-replays-current/index.json'
    for cid, condition in load(alternate_replays_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': alternate_replays_path, 'record_path': alternate_replays_path,
            'sha256': 'd0b7af161c2d6cc24bc9a441c0a72cecb352949ad4f79cb43492349c1cee8fd4', 'record_pointer': '/cases/' + cid,
            'collection': 'graphics-operator-and-regex-replays-current', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '描画・演算子・正規表現の再実行 / Graphics, operator and regex replays',
            'verification_path_ja': 'evidence/graphics-operator-and-regex-replays-current/README.md',
            'verification_path_en': 'evidence/graphics-operator-and-regex-replays-current/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    alternate_replays_path = 'evidence/direct-conditions-and-bounded-routes/index.json'
    alternate_replays_sha = hashlib.sha256((root / alternate_replays_path).read_bytes()).hexdigest()
    for cid, condition in load(alternate_replays_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': alternate_replays_path, 'record_path': alternate_replays_path,
            'sha256': alternate_replays_sha, 'record_pointer': '/cases/' + cid,
            'collection': 'direct-conditions-and-bounded-routes', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '原入力・観測と再実行範囲 / Original inputs, observations and replay scope',
            'verification_path_ja': 'evidence/direct-conditions-and-bounded-routes/README.md',
            'verification_path_en': 'evidence/direct-conditions-and-bounded-routes/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    saved_predicate_evidence_path = 'evidence/saved-comparison-predicates/index.json'
    for cid, condition in load(saved_predicate_evidence_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': saved_predicate_evidence_path, 'record_path': saved_predicate_evidence_path,
            'sha256': '9830f52dd99ed40530912bb1fdbf5fa725c059ad43f02e9f4350aa7acae8c093', 'record_pointer': '/cases/' + cid,
            'collection': 'saved-comparison-predicates', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '保存比較の判定根拠 / Saved comparison findings',
            'verification_path_ja': 'evidence/saved-comparison-predicates/README.md',
            'verification_path_en': 'evidence/saved-comparison-predicates/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    runtime_condition_readback_path = 'evidence/runtime-condition-readbacks/index.json'
    for cid, condition in load(runtime_condition_readback_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': runtime_condition_readback_path, 'record_path': runtime_condition_readback_path,
            'sha256': '0e796b84d99f656af6e39134c7b9009ca783f3666b4b5846cc59c1689764675f', 'record_pointer': '/cases/' + cid,
            'collection': 'runtime-condition-readbacks', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '元の実行条件の照合 / Original runtime condition readbacks',
            'verification_path_ja': 'evidence/runtime-condition-readbacks/README.md',
            'verification_path_en': 'evidence/runtime-condition-readbacks/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    case_condition_comparison_path = 'evidence/case-condition-comparisons/index.json'
    comparison_index_sha = hashlib.sha256((root / case_condition_comparison_path).read_bytes()).hexdigest()
    for cid, condition in load(case_condition_comparison_path)['cases'].items():
        recovered_by_case[cid]['supplemental_links'].append({
            'path': case_condition_comparison_path, 'record_path': case_condition_comparison_path,
            'sha256': comparison_index_sha, 'record_pointer': '/cases/' + cid,
            'collection': 'case-condition-comparisons', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '実行条件と比較観測 / Run conditions and compared observations',
            'verification_path_ja': 'evidence/case-condition-comparisons/README.md',
            'verification_path_en': 'evidence/case-condition-comparisons/README.md',
            'preview': condition['preview'], 'observation_files': condition['files'],
        })

    current_engine_path = 'evidence/current-three-engine/index.json'
    current_engines = load(current_engine_path)
    for cid, row in current_engines['cases'].items():
        marks = row['markers']
        if isinstance(marks, dict):
            preview = '\n\n'.join(side + '\n' + '\n'.join(marks[side])
                                  for side in ('native', 'release', 'candidate'))
        else:
            preview = '\n'.join(marks)
            if row.get('public_diagnostic_code'):
                preview += '\nPyEmuera 3.0.0: ' + row['public_diagnostic_code']
        recovered_by_case[cid]['supplemental_links'].append({
            'path': current_engine_path, 'record_path': current_engine_path,
            'sha256': 'c4607ea72aebb0f10f0ff7c9916453cd026075f71b6d17084b04a515d15fec91', 'record_pointer': '/cases/' + cid,
            'collection': 'current-three-engine', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '現行版と本家の実行結果 / Current build and Native observations',
            'verification_path_ja': 'evidence/current-three-engine/README.md', 'verification_path_en': 'evidence/current-three-engine/README.md', 'preview': preview,
            'observation_files': list(current_engines['launches'][row['launch']]['files'].values()),
        })
    strcmp_logs_path = 'evidence/strcmp-native-logs/index.json'
    for cid, row in load(strcmp_logs_path)['cases'].items():
        preview = '\n\n'.join(label + '\n' + '\n'.join(row['observations'][side])
                              for side, label in [('native','Emuera1824+v24'),
                                                  ('public','PyEmuera 3.0.0'),
                                                  ('candidate','PyEmuera 3.1.0.dev1')])
        recovered_by_case[cid]['supplemental_links'].append({
            'path': strcmp_logs_path, 'record_path': strcmp_logs_path,
            'sha256': '0563dccf55a13b98613fd0bcb6a7cd591b4274a79386d1637a0f8042a4745ee0', 'record_pointer': '/cases/' + cid,
            'collection': 'strcmp-native-logs', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '文字列比較の観測ログ / String comparison observation logs',
            'verification_path_ja': 'evidence/strcmp-native-logs/README.md', 'verification_path_en': 'evidence/strcmp-native-logs/README.md',
            'preview': preview, 'observation_files': list(row['files'].values()),
        })
    strcmp_logs_path = 'evidence/p37-current-clock/index.json'
    for cid, row in load(strcmp_logs_path)['cases'].items():
        preview = '\n'.join(label + '  ' + run['observation']['RESULT_0'] + '  ' +
                            run['observation']['RESULTS_0'] + '  [' +
                            run['observation']['before_local'] + ' – ' +
                            run['observation']['after_local'] + ']'
                            for label, run in row['runs'].items())
        recovered_by_case[cid]['supplemental_links'].append({
            'path': strcmp_logs_path, 'record_path': strcmp_logs_path,
            'sha256': 'db4219a45cdfbd6ef6936ca1ea97737cc6241509fed4f7c437041cb3e3371a0d', 'record_pointer': '/cases/' + cid,
            'collection': 'p37-current-clock', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '実時計の起動窓と出力 / Live clock values and launch windows',
            'verification_path_ja': 'evidence/p37-current-clock/README.md', 'verification_path_en': 'evidence/p37-current-clock/README.md',
            'preview': preview, 'observation_files': list(row['files'].values()),
        })
    raw_compare_path = 'evidence/scoped-cli-raw-comparison-103/index.json'
    raw_compare_source_files = {r['path']: r for r in load('manifests/public-file-set.json')['files']}
    for cid, row in load(raw_compare_path)['cases'].items():
        preview = []
        for label, fields in [('公開 / Public 3.0.0', row['public']),
                              ('現行 / Current 3.1.0.dev1', row['candidate'])]:
            preview.append(label)
            for field, title in [('markers_match', '順序付きマーカー / Ordered markers'),
                               ('stop_line_match', '停止行 / Stop line'),
                               ('diagnostic_match', '診断原文 / Exact diagnostic')]:
                text = {True: '一致 / Match', False: '差あり / Difference',
                        None: '比較項目外 / Not compared'}[fields[field]]
                preview.append(title + '  ' + text)
            for _, source, line, code, message in fields['numbered_diagnostics']:
                preview.append(f'{source}:{line} {code} {message}')
            if 'save_path_difference' in fields:
                preview.append('保存ファイル名のみ形式固有 / Backend-specific save filename')
            preview.append('')
        recovered_by_case[cid]['supplemental_links'].append({
            'path': raw_compare_path, 'record_path': raw_compare_path,
            'sha256': 'd3b7248a193d682ce756006a1ec1928ebd2d66d20995784de3eb837c22c6ddf3', 'record_pointer': '/cases/' + cid,
            'collection': 'scoped-cli-raw-comparison-103', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '本家原ログとの再照合 / Comparison against saved Native logs',
            'verification_path_ja': 'evidence/scoped-cli-raw-comparison-103/README.md', 'verification_path_en': 'evidence/scoped-cli-raw-comparison-103/README.md',
            'preview': '\n'.join(preview).rstrip(),
            'observation_files': [{'path': path, 'sha256': raw_compare_source_files[path]['sha256'],
                                   'size': raw_compare_source_files[path]['size'], 'label': '本家原ログ / Native source log'}
                                  for path in row['native_raw_bindings']],
        })
    bg_lifecycle_index = 'evidence/background-lifecycle-display/index.json'
    for cid, row in load(bg_lifecycle_index)['cases'].items():
        phases = ('表示中 / Layers visible', '範囲解除後 / After range removal',
                  '全解除後 / After clearing all layers')
        files = []
        preview = ['本家・派生入力の追試 / Native follow-up with derived fixtures']
        for label, point in zip(phases, row['captures'], strict=True):
            preview.append(label + ' · 赤画素 / Red pixels ' + str(point['red_pixels']))
            for asset_type, kind in [('crop', 'クロップ / Crop'), ('log', 'ログ / Log')]:
                asset = point[asset_type]
                files.append({**asset, 'path': 'evidence/background-lifecycle-display/' + asset['path'],
                              'label': label + ' · ' + kind})
        recovered_by_case[cid]['supplemental_links'].append({
            'path': bg_lifecycle_index, 'record_path': bg_lifecycle_index,
            'sha256': '6ab46f0750e8f6195b8879e8ba7d3f1b20da202cc43046ec6714cdca2094b506', 'record_pointer': '/cases/' + cid,
            'collection': 'background-lifecycle-display', 'source': 'case_bound_observation_boundary',
            'availability': 'public_derived',
            'role': '背景レイヤーの画像観測 / Background layer captures',
            'verification_path_ja': 'evidence/background-lifecycle-display/README.md',
            'verification_path_en': 'evidence/background-lifecycle-display/README.md',
            'preview': '\n'.join(preview), 'observation_files': files,
        })
    retry = load('evidence/opcont268-historical/index.json')
    isolated_retry = load('evidence/opretry267-historical/index.json')
    individual_followups = {name: load('evidence/' + name + '/index.json')
                            for name in ('printwait-resumption-followup', 'active-key-release-supplement',
                                         'printvw-empty-enter-followup')}
    for recovered in recovered_by_case.values():
        for link in recovered['supplemental_links']:
            availability = link.get('availability')
            if availability == 'corrected_observer_followup' and link['collection'] in individual_followups:
                _, group, case_id, output_group, engine, position = link['record_pointer'].split('/')
                output = individual_followups[link['collection']]['cases'][case_id]['followup_outputs'][engine][int(position)]
                if (group, output_group) != ('cases', 'followup_outputs') or (
                        link['path'], link['sha256']) != (
                            'evidence/' + link['collection'] + '/' + output['file'], output['sha256']):
                    raise ValueError('Invalid corrected-observer source: ' + case_id)
                contents = (root / link['path']).read_bytes()
                if hashlib.sha256(contents).hexdigest() != link['sha256']:
                    raise ValueError('Corrected-observer digest mismatch: ' + link['path'])
                codec = preview_index.get(link['path'])
                if codec is not None:
                    link['preview'] = contents.decode(codec)
                elif output['role'] == 'historical Native output crop' and contents.startswith(b'\x89PNG\r\n\x1a\n'):
                    link['is_image'] = True
                else:
                    raise ValueError('No preview codec for corrected-observer source: ' + link['path'])
                continue
            if availability == 'corrected_observer_followup' and link['collection'] == 'opretry267-historical':
                _, group, case_id, run_group, route, output_group, name = link['record_pointer'].split('/')
                case = isolated_retry['cases'][case_id]
                output = case['runs'][route]['outputs'][name]
                if (group, run_group, output_group) != ('cases', 'runs', 'outputs') or (
                        link['path'], link['sha256']) != (output['path'], output['sha256']):
                    raise ValueError('Invalid isolated corrected-observer source: ' + case_id)
                contents = (root / link['path']).read_bytes()
                if hashlib.sha256(contents).hexdigest() != link['sha256']:
                    raise ValueError('Corrected-observer digest mismatch: ' + link['path'])
                link['preview'] = contents.decode(preview_index[link['path']])
                continue
            if availability == 'corrected_observer_followup':
                _, group, case_id, line_field, route = link['record_pointer'].split('/')
                case = retry['cases'][case_id]
                output = retry['runs'][route]['output']
                if (group, line_field) != ('cases', 'first_line_1_based') or (
                        link['path'] != 'evidence/opcont268-historical/' + output['file']
                        or link['sha256'] != output['sha256']):
                    raise ValueError('Invalid corrected-observer source: ' + case_id)
                contents = (root / link['path']).read_bytes()
                if hashlib.sha256(contents).hexdigest() != link['sha256']:
                    raise ValueError('Corrected-observer digest mismatch: ' + link['path'])
                lines = contents.decode(preview_index[link['path']]).splitlines()
                start = case['first_line_1_based'][route] - 1
                length = case['line_count'][route]
                segment = lines[start:start + length]
                if len(segment) != length or segment[0] != case['selected_lines'][route][0]:
                    raise ValueError('Corrected-observer line range does not match: ' + case_id)
                link['preview'] = '\n'.join(segment)
                continue
            if availability not in ('new_engine_replay_output', 'archived_derived_output'):
                continue
            contents = (root / link['path']).read_bytes()
            if hashlib.sha256(contents).hexdigest() != link['sha256']:
                raise ValueError('New replay digest mismatch: ' + link['path'])
            link['preview'] = contents.decode(new_replay_codecs[link['path']])
    locator = load('evidence/legacy226-source-locator-20261118/locator.json')
    restored_path = root/'evidence/legacy226-restored/index.json'
    restored = load('evidence/legacy226-restored/index.json') if restored_path.is_file() else {'files':[]}
    restored_views = {r['public_file']['path']:r['readable_view']['path']
                      for r in restored['files'] if r.get('public_file')}
    trace = root / 'evidence/694-target-trace-20261117/requirements/requirements.jsonl'
    requirements = defaultdict(list)
    reference = load('reference/entries.json')
    descriptions = {key(r['typed_key']): r for r in reference['entries']}
    genres = load('reference/genres.json')
    target_genres = load('reference/target-genres.json')
    genre_ids = {g['id'] for g in genres['genres']}
    genre_by_target = {}
    for row in target_genres['targets']:
        target = key(row['typed_key'])
        if target in genre_by_target:
            raise ValueError('Duplicate genre assignment: ' + repr(target))
        if row['primary'] not in genre_ids:
            raise ValueError('Unknown primary genre: ' + row['primary'])
        if len(set(row['secondary'])) != len(row['secondary']) or any(
                secondary not in genre_ids or secondary == row['primary']
                for secondary in row['secondary']):
            raise ValueError('Invalid secondary genres: ' + repr(target))
        genre_by_target[target] = row
    if set(genre_by_target) != set(descriptions):
        missing = set(descriptions) - set(genre_by_target)
        extra = set(genre_by_target) - set(descriptions)
        raise ValueError('Genre assignments do not match reference targets: '
                        + repr((sorted(missing), sorted(extra))))
    translated = {r['requirement_id']: r for r in jsonl(root / 'reference/requirements_ja.jsonl')}
    aliases = {r['case_alias']:r['case_id'] for r in load(
        'evidence/694-target-trace-20261117/requirements/case-id-crosswalk.json')['mappings']}
    notes = {r['requirement_id']:r for r in load('reference/requirement-notes.json')['notes']}

    observations = load('reference/requirement-observations.json')['requirements']
    for req, evidence in observations.items():
        original = translated[req]
        if evidence['typed_key'] != original['typed_key'] or evidence['original_text_sha256'] != original['original_text_sha256']:
            raise ValueError('Observation belongs to a different requirement: ' + req)
        for member in (evidence['ja'], evidence['en'], evidence['record']):
            path = Path(member)
            if path.is_absolute() or '..' in path.parts or not (root / path).is_file():
                raise ValueError('Missing or unsafe observation link: ' + member)

    boundary = load('evidence/boundary-observations/index.json')['requirements']
    main_cases = {case['case_id']: case for case in survey['main_scenarios']}
    for req, evidence in boundary.items():
        original = translated[req]
        if evidence['typed_key'] != original['typed_key'] or evidence['original_text_sha256'] != original['original_text_sha256']:
            raise ValueError('Invalid boundary requirement: ' + req)
        for item in evidence['scoped_witnesses']:
            case = main_cases[item['case_id']]
            if item['historical_verdict'] != case['scenario_verdict']:
                raise ValueError('Invalid boundary verdict: ' + item['case_id'])
            if item['attribution'] == 'typed_case' and evidence['typed_key'] not in case['targets']:
                raise ValueError('Invalid boundary target: ' + item['case_id'])
    for row in jsonl(trace):
        translation = translated[row['requirement_id']]
        if any(translation.get(k) != v for k, v in row.items()):
            raise ValueError('Original requirement changed: ' + row['requirement_id'])
        requirements[key(row['typed_key'])].append({
            'i': row['requirement_id'], 't': row['verification_requirement'],
            'status': row['text_status'],
            'ja': translation['ja'], 'plain': translation['plain_ja'],
            'hash': row['original_text_sha256'], 'derivedHash': row['derived_text_sha256'],
            'roles': row['case_roles'],
            'caseLinks': {r['case']:aliases[r['case']] for r in row['case_roles'] if r['case'] in aliases},
            'note': notes.get(row['requirement_id']),
            **({'boundaryObservation': boundary[row['requirement_id']]['scoped_witnesses']} if row['requirement_id'] in boundary else {}),
            **({'observation': observations[row['requirement_id']]} if row['requirement_id'] in observations else {}),
        })
    evidence = defaultdict(list)
    for row in load('results/evidence-index.json')['entries']:
        for case in {row['case_id'], *row['historical_case_ids']}:
            evidence[key(row['target']), case].append(row)
    targets = []
    for row in survey['targets']:
        typed = key(row)
        genre = genre_by_target[typed]
        links = {}
        for case in row['case_ids']:
            for entry in evidence[typed, case]:
                links[(entry['case_id'], entry['readme_ja'])] = {
                    'c': entry['case_id'], 'j': entry['readme_ja'], 'e': entry['readme_en'],
                }
        targets.append({
            'k': row['kind'], 'n': row['name'], 'o': row['comparison_outcome'],
            'g': genre['primary'], 'sg': genre['secondary'],
            'c': row['case_ids'], 'r': requirements[typed], 'ev': list(links.values()),
            'ref': descriptions[typed],
        })

    old_html = read(root / NATIVE / 'docs/native-oracle.html')
    original = json.loads(re.findall(r'<script(?: [^>]*)?>(.*?)</script>', old_html, re.S)[0])
    recovery = []
    sources = (
        ('marker-recovery/current-candidate-corrections.jsonl', 'correction'),
        ('observations.jsonl', 'projection'),
        ('marker-recovery/risk-observations.jsonl', 'supplement'),
    )
    for path, category in sources:
        for row in jsonl(root / RECOVERY / path):
            if category == 'correction':
                fields = row['fields']
            elif category == 'projection':
                fields = {k: row[k] for k in ('recovered', 'recovered_context', 'limitations') if row[k]}
            else:
                fields = {'observations': row['projection']}
            recovery.append({'id': row['case_id'], 'roles': row['targets'], 'v': row['scenario_verdict'],
                             'type': category, 'fields': fields})

    case_ids = set(recovered_by_case)
    collection_index = load('harness/historical-observation-collections.json')
    offline_cases = {
        case_id
        for collection in collection_index['collections']
        for case_id in load(f'evidence/{collection}/index.json')['cases']
    }
    offline_cases.update(
        case['case_id']
        for collection in collection_index['batch_collections']
        for case in load(f"evidence/{collection['name']}/index.json")['cases']
        if case['case_id'].startswith(tuple(collection['case_prefixes']))
    )
    offline_cases.update(load('harness/direct-historical-observations.json'))
    native_cases = {
        row['case_id']
        for row in load('evidence/graphics-38-cases-20261117/cases.json')['cases']
    }
    if not offline_cases | native_cases <= case_ids:
        raise ValueError('Verification entry refers to an unknown main scenario')
    if any(not re.fullmatch(r'[A-Za-z0-9_.-]+', case_id) for case_id in offline_cases | native_cases):
        raise ValueError('Case ID is not a safe command argument')

    historical_scopes = {}
    for collection in ('fontclient223-expressions-originals', 'console-host-observations-originals'):
        for case_id, entry in load(f'evidence/{collection}/index.json')['cases'].items():
            scope = entry.get('observed', entry)
            if case_id not in case_ids or case_id in historical_scopes:
                raise ValueError('Invalid observation scope: ' + case_id)
            historical_scopes[case_id] = {lang: scope['scope_' + lang] for lang in ('ja', 'en')}
    for case_id, scope in array_range_index['cases'].items():
        if case_id not in case_ids or case_id in historical_scopes:
            raise ValueError('Invalid array-range observation scope: ' + case_id)
        historical_scopes[case_id] = {lang: scope['scope_' + lang] for lang in ('ja', 'en')}
    related_observations = load('results/related-case-observations.json')
    for case_id, row in related_observations.items():
        source = root / row['source']
        source_raw = source.read_bytes()
        source_document = json.loads(source_raw)
        source_cases = set(source_document.get('cases', {}))
        # These reports retain separate run layouts for shared clocks and saves.
        for name in ('persistent', 'loadglobal', 'clocklive199', 'gettime_interval_sentinels'):
            section = source_document.get(name, {})
            if isinstance(section, dict):
                source_cases.update(section.get('cases', {}))
                if section.get('case_id') == case_id:
                    source_cases.add(case_id)
        records = row.get('scope_records', ())
        referenced_pins = {reference['sha256'] for reference in records}
        crop_keys = (name for name, entry in source_document.items()
                     if isinstance(entry, dict) and entry.get('crop_sha256') in referenced_pins)
        if (source_document.get('case_id') == case_id or case_id in source_document
                or any(name.startswith(case_id + '-') for name in crop_keys)):
            source_cases.add(case_id)
        related = row['cases']
        supported_cases = source_cases.copy()
        for reference in records:
            path = root / reference['path']
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != reference['sha256']:
                raise ValueError('Invalid related evidence pin: ' + reference['path'])
            if path.suffix == '.json':
                record = json.loads(raw)
                supported_cases.update(record.get('cases', {}))
        if (case_id not in case_ids or len(related) != len(set(related))
                or not related and case_id not in source_cases
                or case_id in related or not set(related) <= case_ids & supported_cases
                or any(not all(recovered_by_case[cid]['outputs'].values()) for cid in related)
                or hashlib.sha256(source_raw).hexdigest() != row['source_sha256']):
            raise ValueError('Invalid related observation mapping: ' + case_id)

    geometry_path = 'evidence/skip-call-classic-original-historical/CLASSIC243/geometry-index.json'
    geometry_raw = (root / geometry_path).read_bytes()
    geometry_pin = hashlib.sha256(geometry_raw).hexdigest()
    geometry_readme = 'evidence/skip-call-classic-original-historical/README.md'
    for case_id in json.loads(geometry_raw)['cases']:
        recovered_by_case[case_id]['supplemental_links'].append({
            'path': geometry_path, 'record_path': geometry_path, 'sha256': geometry_pin,
            'record_pointer': '/cases/' + case_id, 'collection': 'classic243-geometry',
            'source': 'case_bound_observation_boundary', 'availability': 'public_derived',
            'role': '描画領域の独立実測 / Independent display-area measurements',
            'verification_path_ja': geometry_readme, 'verification_path_en': geometry_readme,
            'preview': {'$field': 'preview'}, 'observation_files': {'$field': 'files'},
        })
    data = {
        'referenceSources': load('reference/sources.json'),
        'glossary': load('reference/glossary.json'),
        'genres': genres['genres'],
        'targets': targets,
        'priorityCaseIds': [case['case_id'] for case in
                            load('evidence/priority-182-readback-20261120/index.json')['cases']],
        'verification': {'offline': sorted(offline_cases), 'nativeWindows': sorted(native_cases)},
        'scenarios': [{'i': row['case_id'], 'v': row['scenario_verdict'],
                       't': row['targets'], 'rawEvidence': recovered_by_case[row['case_id']]}
                      for row in survey['main_scenarios']],
        'relatedCaseObservations': related_observations,
        'historicalObservationScopes': historical_scopes,
        'rawAssets': case_map['raw_assets'],
        'grammar': survey['grammar_cases'],
        'supplemental': survey['supplemental_items'],
        'supplementalModes': survey['supplemental_modes'],
        'legacy': [{
            'k': row['kind'], 'n': row['name'], 'o': row['row_outcome'],
            's': row['acceptance_schema'], 'g': row['gap_codes'],
            'cp': [{'p': ref['path'], 'sha': ref['sha256'], 'm': ref.get('archive_members', []),
                    'derived': ref.get('derived', []), 'view':restored_views.get(ref['path'])}
                   for ref in row['references'] if ref['classification'] in {'PUBLIC_INCLUDED','PUBLIC_DERIVED'}],
            'classes': dict(Counter(ref['classification'] for ref in row['references'])),
            'withheld': [{'id':ref['id'],'view':ref['readable_view'],'reason':ref['selection_reason_ja']}
                         for ref in row['references'] if ref['classification']=='PRIVATE_RETAINED' and ref.get('readable_view')],
            'op': sum(1 for ref in row['references'] if ref['original_exists']),
        } for row in locator['records']],
        'native': original,
        'recovery': recovery,
        'saved': collect(root, survey, original, recovery),
    }
    if frozen_review is not None:
        wanted = {row['i'] for row in data['scenarios']}
        coverage = data['saved']['coverage']
        existing = set(coverage['mainCaseIds']) - set(coverage['revisionNewCaseIds'])
        recovered = [row['id'] for row in frozen_review['records']]
        if len(recovered) != len(set(recovered)) or not set(recovered) <= wanted - existing:
            raise ValueError('Invalid frozen result case mapping')
        if frozen_review['baseline'] != len(existing):
            raise ValueError('Frozen result baseline changed')
        screen_root = root / 'evidence/chara-flag-screen-historical'
        screen_records = json.loads(read(screen_root / 'index.json'))['cases']
        excluded = {'CHARAFLAG01': 'e77e26cbfdce01ae225099c06fc9c860e4b7717accc5c4bf79781a3be6e7017b', 'CHARASPFLAG01': '9c085c9b98f5615b27d34392cf2f699201da12d84272e13fdb60eb42532ad450'}
        for row in frozen_review['records']:
            case = row['id']
            if case not in excluded:
                continue
            proof = screen_records[case]
            [old] = [item for item in row['excerpts'] if item['sha256'] == excluded[case]]
            [crop] = [item for item in proof['outputs']['Emuera']
                      if item['file'].endswith('/crop-transcription.txt')]
            raw = (screen_root / crop['file']).read_bytes()
            if old['engine'] != 'Emuera' or hashlib.sha256(raw).hexdigest() != crop['sha256']:
                raise ValueError(f'Unexpected flag case excerpt: {case}')
            row['excerpts'] = [{
                'engine': 'Emuera', 'mode': 'GUI crop / 画面クロップ',
                'file': crop['file'], 'text': raw.decode('utf-8').strip(), 'sha256': crop['sha256'],
            } if entry is old else entry for entry in row['excerpts']]
            row['limits'] = proof['comparison_scope'] + ' ' + proof['limitations']
        data['frozenResults'] = frozen_review
    return data

if __name__ == '__main__':
    from case_catalog import migrate
    parser = argparse.ArgumentParser(description="Import the accepted historical survey into an empty catalog directory.")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    codecs = {}
    data = collect_baseline(DEFAULT_ROOT, json.loads(read(DEFAULT_ROOT / OBSERVATIONS)), codecs)
    migrate(DEFAULT_ROOT, data, args.destination, codecs)
