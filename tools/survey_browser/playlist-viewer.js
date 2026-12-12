const playlists = data.playlists;
const playlistLabels = {
    fixture:['入力ファイルと起動条件','Input files and launch settings'],
    results:['PyEmuera 3.1.0 / 3.2.0 の入力・実測結果','Inputs and observed results for PyEmuera 3.1.0 / 3.2.0'],
    args:['ゲーム引数','Game arguments'], python:['Python引数','Python arguments'],
    stdin:['標準入力（16進）','Standard input (hex)'], dirs:['作成するディレクトリ','Directories to create'],
    stdout:['標準出力','Standard output'], stderr:['標準エラー出力','Standard error'],
    analysis_log:['解析ログ','Analysis log'], emuera_log:['実行ログ','Execution log'],
    exit:['終了コード','Exit code'], diagnostic:['記録された診断','Recorded diagnostic'],
    last:['最後のケース出力','Last case output'], absent:['標準出力に現れなかったPRINTL','PRINTL lines absent from stdout'],
    evidence:['原票と生データ','Receipts and source bytes'], removed:['削除されたファイル','Removed files'],
    empty:['空（0バイト）','Empty (0 bytes)'], timeout:['時間切れ','Timed out'],
    scope:['観測範囲','Observation scope'], comparison:['両版の比較','Version comparison'],
};
const plText = key => bilingual(...playlistLabels[key]);
function plDisclosure(title, populate) {
    const details=el('details');
    details.append(el('summary',title));
    details.addEventListener('toggle', () => {
        if (details.open && details.children.length===1) details.append(populate());
    });
    return details;
}
function plBody(ref) {
    const node=el('div');
    const [pin,encoding]=ref.blob.split('/');
    const raw=playlists.bodies[ref.blob];
    if (raw.length) node.append(el('pre',raw));
    else node.append(el('p',plText('empty')));
    const source=el('small');
    source.append(anchor(ref.path,ref.path),ref.member ? ' › '+ref.member : '',
        el('br'),el('code',encoding+' · SHA-256 '+pin));
    if (ref.raw_sha256) source.append(el('br'),bilingual('収録時のパス置換前','Before publication path substitution'),
        ' · SHA-256 '+ref.raw_sha256);
    node.append(source);
    return node;
}
function plField(list,label,value) {
    list.append(el('dt',label),el('dd',String(value)));
}
function plFixture(fixture) {
    const panel=el('section'), fields=el('dl');
    fields.className='playlist-fields';
    plField(fields,plText('args'),JSON.stringify(fixture.args || fixture.arguments));
    if (fixture.python_flags) plField(fields,plText('python'),JSON.stringify(fixture.python_flags));
    plField(fields,plText('stdin'),fixture.stdin_hex || plText('empty'));
    if (fixture.stdin_text) {
        fields.append(el('dt',bilingual('標準入力の本文','Standard input text')+' · '+fixture.stdin_text.encoding),
            el('dd',fixture.stdin_text.text));
    }
    const dirs=fixture.ensure_dirs || fixture.empty_directories || fixture.empty_dirs;
    if (dirs?.length) plField(fields,plText('dirs'),dirs.join(', '));
    if (fixture.clock_control) plField(fields,bilingual('時計','Clock'),bilingual('固定時刻','Fixed time'));
    if (fixture.timeout_seconds) plField(fields,bilingual('制限時間（秒）','Time limit (seconds)'),fixture.timeout_seconds);
    panel.append(fields);
    for (const file of fixture.files) panel.append(plDisclosure(file.name,()=>plBody(file)));
    return panel;
}
function plRun(run) {
    const panel=el('div');
    panel.append(plDisclosure(plText('fixture')+' ('+run.fixture.files.length+')',()=>plFixture(run.fixture)));
    if (run.comparison) panel.append(el('p',plText('comparison')+' · '+run.comparison));
    const grid=el('div'); grid.className='playlist-versions';
    for (const [ver,result] of Object.entries(run.versions)) {
        const col=el('section'); col.dataset.version=ver;
        const suffix=ver==='3.2.0' ? bilingual('（版間比較の保存記録）',' (archived version comparison)') : '';
        col.append(el('h3','PyEmuera '+ver+suffix));
        const summary=el('dl'); summary.className='playlist-fields';
        plField(summary,plText('exit'),result.exit ?? '—');
        if (result.timeout || (result.termination && result.termination!=='exit'))
            plField(summary,plText('scope'),result.termination || plText('timeout'));
        if (result.last_case_output!=null) plField(summary,plText('last'),result.last_case_output);
        if (result.reach) plField(summary,plText('scope'),result.reach);
        const stop=result.diagnostic;
        if (stop) {
            const where=[stop.file,stop.line].filter(v=>v!=null).join(':');
            plField(summary,plText('diagnostic'),[where,stop.code,stop.message].filter(Boolean).join(' · '));
            if (stop.source_line) summary.lastElementChild.append(el('pre',stop.source_line));
        } else if (result.exit!==0) {
            plField(summary,plText('diagnostic'),bilingual('ファイルと行の記録なし。標準エラー出力を参照。',
                'No file and line recorded. See standard error.'));
        }
        if (result.removed?.length) plField(summary,plText('removed'),result.removed.join(', '));
        col.append(summary);
        for (const ref of result.outputs) {
            const title=playlistLabels[ref.name] ? plText(ref.name)+' · '+ref.name : ref.name;
            if (ref.name==='stdout' || ref.name==='stderr') {
                col.append(el('h4',title),plBody(ref));
            } else col.append(plDisclosure(title,()=>plBody(ref)));
        }
        if (result.absent?.length)
            col.append(plDisclosure(plText('absent'),()=>el('pre',result.absent.map(x=>x.line+' · '+x.text).join('\n'))));
        grid.append(col);
    }
    panel.append(grid);
    return panel;
}
function plSources(paths) {
    return plDisclosure(plText('evidence'),()=>{
        const list=el('ul');
        for (const path of paths) { const li=el('li'); li.append(anchor(path,path)); list.append(li); }
        return list;
    });
}
function plSupplementaryEvidence(saved) {
    const title = bilingual('保存済みの補完証拠', 'Saved supplementary evidence');
    return plDisclosure(title, () => {
        const panel = el('section');
        const entry = saved.observation;
        const {ledger, outcomes} = saved.main_replay;
        panel.append(el('p', bilingual(
            '主再生の判定に加え、別条件で保存された観測の出典を示します。',
            'This section shows the main replay outcomes and the sources of separately recorded observations.')),
            el('p', lang === 'ja' ? entry.scope_ja : entry.scope_en),
            el('p', `Windows: ${outcomes.windows} · Linux: ${outcomes.linux}`));
        const primary = el('p');
        primary.append(anchor(ledger.path, ledger.path + ':' + ledger.line), ' · SHA-256 ', el('code', ledger.sha256));
        panel.append(primary);
        const source = saved.observation_ledger;
        if (source.path !== ledger.path) {
            const recorded = el('p', bilingual('保存観測の台帳', 'Saved observation ledger') + ' · ');
            recorded.append(anchor(source.path, source.path + ':' + source.line), ' · SHA-256 ', el('code', source.sha256));
            panel.append(recorded);
        }

        const {evidence_locators, ...details} = entry.details;
        const sources = el('ul');
        for (const ref of evidence_locators) {
            const item = el('li');
            item.append(anchor(ref.path, ref.path), ref.pointer ? ' #' + ref.pointer : '',
                ' · SHA-256 ', el('code', ref.sha256));
            sources.append(item);
        }
        for (const ref of saved.readback_files) {
            const item = el('li');
            const location = ref.path + (ref.line ? ':' + ref.line : '');
            item.append(ref.availability === 'retained' ? anchor(ref.path, location) : el('code', location),
                ' · SHA-256 ', el('code', ref.sha256));
            if (ref.availability === 'recorded_path_only')
                item.append(' · ', bilingual('当時の所在記録のみ', 'Recorded path only'));
            sources.append(item);
        }
        panel.append(sources);
        const labels = {
            registered_condition: ['登録済みの観測条件', 'Registered observation condition'],
            successor_condition: ['後続の観測条件', 'Successor condition'],
            shared_recorded_execution: ['同じ保存実行の別ケース', 'Another case in the same recorded execution'],
            related_observation: ['関連観測', 'Related observation'],
        };
        for (const link of saved.case_links) {
            const row = el('p', bilingual(...labels[link.relation]) + ' · ');
            row.append(jump(1, link.case_id, link.case_id));
            panel.append(row);
        }
        panel.append(plDisclosure(bilingual('保存された観測範囲・値', 'Recorded scope and values'),
            () => el('pre', JSON.stringify(details, null, 2))));
        return panel;
    });
}

function plM3Observations(supplement) {
    const panel = el('section');
    panel.append(el('h4', bilingual('条件別の追加観測', 'Follow-up observations by condition')),
        el('p', lang === 'ja' ? supplement.condition_delta_ja ?? supplement.condition_delta : supplement.condition_delta));
    for (const run of supplement.runs) {
        panel.append(plDisclosure(run.run_id + ' · ' + run.engine_sha256.slice(0, 8), () => {
            const details = el('section');
            details.append(el('p', 'SHA-256 ' + run.engine_sha256));
            if (run.observed !== undefined) details.append(el('pre', JSON.stringify(run.observed, null, 2)));
            for (const ref of run.evidence) {
                const link = el('p');
                link.append(anchor(ref.path, ref.path));
                if (ref.pointer) link.append(el('code', ' ' + ref.pointer));
                details.append(link);
            }
            return details;
        }));
    }
    return panel;
}
function plFormalReview() {
    const review = playlists?.review05;
    const formal = playlists?.formal;
    const rows = formal?.rows ?? review?.playlists.regression;
    if (!rows) return;
    let container = get('formalReview');
    if (!container) {
        container = el('section');
        container.id = 'formalReview';
        get('searchBar').before(container);
    }
    const count = Object.keys(rows).length;
    container.replaceChildren(plDisclosure(bilingual('製品正式回帰 · 保存結果', 'Formal product regression · saved results')
        + ' (' + count + ')', () => {
        const panel = el('section'), label = el('label', bilingual('正式試験ID ', 'Formal test ID '));
        const id = el('input');
        id.type = 'search';
        label.append(id);
        const result = el('div');
        result.setAttribute('aria-live', 'polite');
        id.addEventListener('input', () => {
            const key = id.value.trim();
            const row = Object.hasOwn(rows, key) ? rows[key] : null;
            result.replaceChildren();
            if (row) {
                for (const [host, status] of Object.entries(row.platforms)) {
                    result.append(el('span', (host === 'windows' ? 'Windows' : 'Linux') + ' · ' + status.outcome), el('br'));
                    if (Object.keys(status.readback ?? {}).length)
                        result.append(el('pre', JSON.stringify(status.readback, null, 2)));
                }
                if (row.separate_native_check)
                    result.append(el('p', bilingual('Windowsの本家単独実行 · PASS', 'Separate Native run on Windows · PASS')));
            } else if (key) result.textContent = bilingual('該当する試験IDがありません。', 'No exact test ID match.');
        });
        const identity = el('p'), ledger = el('p');
        identity.append(el('code', 'pyz SHA-256 ' + (formal?.engine_sha256 ?? review.engine_sha256)));
        ledger.append(anchor(formal?.archive ?? review.directory+'/regression.jsonl',
            bilingual('正式回帰の全結果', 'Full formal regression results')));
        panel.append(identity, ledger, label, result);
        return panel;
    }));
}
function plCase(article,index,id) {
    if (!playlists) return;
    const group=[null,playlists.main,playlists.syntax,playlists.items,null,null,playlists.modes][index];
    const record=group?.[id];
    if (!record) return;
    if (record.title_ja) article.append(el('p',lang==='ja'?record.title_ja:record.title_en));
    if (index===3) {
        const obs=record.observations;
        if (obs.scope_ja) article.append(el('p',lang==='ja'?obs.scope_ja:obs.scope_en));
        article.append(plSources(record.evidence));
        return;
    }
    if (index===6) {
        const nav=el('p');
        for (const item of record.item_ids) nav.append(jump(3,item,
            bilingual('補助項目','Supplemental item')+' · '+(lang==='ja'?playlists.items[item].title_ja:playlists.items[item].title_en)));
        article.append(nav);
    }
    if (record.native_readback) article.append(plDisclosure(
        bilingual('本家Emueraの保存ログ', 'Saved Native Emuera log'), () => {
            const panel=el('div'), native=record.native_readback;
            panel.append(el('p',bilingual('元の入力条件で取得したログです。自然終了は未確認です。',
                'Log captured under the original input conditions. Natural termination is unverified.')),
                el('p', el('code', 'Emuera SHA-256 ' + native.native_sha256)),
                plBody(native.output),
                anchor(native.receipt, bilingual('取得記録', 'Capture receipt')));
            return panel;
        }));
    if (record.transcript_followup) article.append(plDisclosure(
        bilingual('本家ログとの再照合', 'Native transcript follow-up'), () => {
            const panel = el('section');
            const result = record.transcript_followup;
            panel.append(el('p', el('code', 'Emuera SHA-256 ' + result.native_sha256)),
                el('p', el('code', 'PyEmuera SHA-256 ' + result.engine_sha256)),
                plBody(result.output));
            if (result.observation_followup) {
                panel.append(el('p', bilingual(
                    'このケースには追加の記録があります。端末だけで確認できなかった項目は、下の「追加照合と観測範囲」を参照してください。',
                    'This case has more evidence. See “Follow-up comparison and scope” below for observations beyond terminal replay.')));
            }
            panel.append(el('h4', bilingual('端末出力の初回比較（追加観測前）', 'Initial terminal comparison before follow-up')));
            for (const [host, entry] of Object.entries(result.platforms)) {
                const label = host === 'windows' ? 'Windows' : 'Linux';
                const outcome = entry.outcome === 'matched_scoped'
                    ? bilingual('保存ログの範囲で一致', 'Matched the saved transcript') : entry.outcome;
                panel.append(el('p', label + ' · ' + outcome));
                if (entry.change_from_native === 'compatibility_improvement') {
                    panel.append(plDisclosure(
                        label + ' · ' + bilingual('修正前のログ', 'Transcript before correction'),
                        () => el('pre', entry.prior_log.join('\n'))));
                }
            }
            panel.append(anchor(result.receipt, bilingual('実行記録', 'Replay receipts')));
            return panel;
        }));
    if (record.native_comparison) article.append(plDisclosure(
        bilingual('本家を基準にした両OSの再生結果', 'Native-based replay on both operating systems'), () => {
            const panel = el('section');
            const result = record.native_comparison;
            panel.append(el('p', 'Emuera SHA-256 ' + result.native_sha256),
                el('p', 'PyEmuera SHA-256 ' + result.engine_sha256));
            const outcomes = {
                matched_scoped: bilingual('観測範囲で一致', 'Match within the observed scope'),
                different: bilingual('観測範囲で不一致', 'Difference within the observed scope'),
                unverified: bilingual('未確認', 'Unverified'),
                verified_finite_scope: bilingual('所定の観測範囲で確認', 'Verified within the specified scope'),
            };
            if (result.observation_followup) {
                panel.append(el('p', bilingual(
                    'このケースには追加の記録があります。端末だけで確認できなかった項目は、下の「追加照合と観測範囲」を参照してください。',
                    'This case has more evidence. See “Follow-up comparison and scope” below for observations beyond terminal replay.')));
            }
            panel.append(el('h4', bilingual('保存した端末出力の再比較', 'Recomparison of saved terminal output')));
            for (const [host, entry] of Object.entries(result.platforms)) {
                const label = host === 'windows' ? 'Windows' : 'Linux';
                panel.append(el('p', `${label} · ${outcomes[entry.outcome] || entry.outcome}`));
                const scope = lang === 'ja' ? entry.scope_ja : entry.scope_en;
                if (scope) panel.append(el('p', scope));
                for (const condition of entry.conditions ?? []) {
                    const summary = `${condition.condition_key.slice(0, 12)} · ${outcomes[condition.outcome] || condition.outcome}`;
                    panel.append(plDisclosure(summary, () => {
                        const details = el('div');
                        const limit = lang === 'ja' ? condition.scope_ja : condition.scope_en;
                        if (limit) details.append(el('p', limit));
                        for (const [state, count] of Object.entries(condition.check_counts)) {
                            const labels = {matched: bilingual('一致', 'Match'), different: bilingual('不一致', 'Difference'),
                                unverified: bilingual('未確認', 'Unverified'),
                verified_finite_scope: bilingual('所定の観測範囲で確認', 'Verified within the specified scope'),
                                text_difference_unclassified: bilingual('未分類の表示差', 'Unclassified display difference')};
                            details.append(el('p', `${labels[state] || state} · ${count}`));
                        }
                        for (const point of condition.observations ?? []) {
                            const status = point.outcome === 'matched'
                                ? bilingual('一致', 'Match') : bilingual('判定', 'Verdict') + ' ' + point.outcome;
                            details.append(plDisclosure(point.channel + ' · ' + status, () => {
                                const readback = el('section');
                                readback.append(el('pre', bilingual('本家', 'Native') + '\n'
                                    + JSON.stringify(point.expected, null, 2)),
                                el('pre', bilingual('実測', 'Observed') + '\n'
                                    + JSON.stringify(point.actual, null, 2)));
                                return readback;
                            }));
                        }
                        for (const missing of condition.missing) details.append(el('p', missing));
                        if (condition.evidence.length) details.append(plSources(condition.evidence));
                        return details;
                    }));
                }
                if (entry.change_from_native === 'compatibility_improvement') {
                    panel.append(el('p', bilingual('比較した旧ビルドから本家互換性が改善',
                        'Native compatibility improved since the comparison build')));
                }
                if (entry.differences?.length) panel.append(plDisclosure(
                    label + ' · ' + bilingual('不一致の観測値', 'Observations with differences'), () => {
                        const details = el('div');
                        for (const point of entry.differences) {
                            details.append(el('p', point.channel),
                                el('pre', bilingual('本家', 'Native') + ' · ' + JSON.stringify(point.expected)
                                    + '\n' + bilingual('実測', 'Observed') + ' · ' + JSON.stringify(point.actual)));
                        }
                        return details;
                    }));
            }
            const gui = result.gui_followup;
            if (gui) {
                const observed = el('section');
                observed.append(el('h4', bilingual('実GUIでの追加観測', 'Follow-up observation in the actual GUI')),
                    el('p', outcomes[gui.outcome] || gui.outcome),
                    el('p', gui.registered_case_id));
                for (const [host, sha] of Object.entries(gui.engine_sha256_by_host)) {
                    const label = host === 'windows' ? 'Windows' : 'Linux';
                    observed.append(el('p', label + ' SHA-256 ' + sha));
                }
                observed.append(anchor(gui.receipt, bilingual('GUIの照合記録', 'GUI comparison receipt')));
                panel.append(observed);
            }
            const followup = result.observation_followup;
            if (followup) {
                const updated = result.current_recomparison;
                const states = {
                    reused_native: bilingual('保存済みの本家観測と一致', 'Match with saved Native observations'),
                    renewed_native: bilingual('追加の本家実測と一致', 'Match with new Native observations'),
                    native_stop: bilingual('本家の停止条件まで一致', 'Match through the Native stop'),
                    alternate_route: bilingual('別の実行経路で確認', 'Verified via another execution route'),
                    implementation_fixed: bilingual('実装修正後に確認', 'Verified after an implementation fix'),
                    environment_difference: bilingual('実行環境に由来する差', 'Environment-dependent difference'),
                    partial: bilingual('一部の観測点を確認', 'Some observations verified'),
                    different: outcomes.different,
                    unverified: outcomes.unverified,
                };
                const section = el('section');
                section.append(el('h4', bilingual('追加照合と観測範囲', 'Follow-up comparison and scope')),
                    el('p', states[followup.result] || followup.result),
                    el('p', lang === 'ja' ? followup.scope_ja : followup.scope_en));
                const supplemental = followup.supplemental_execution;
                if (supplemental) {
                    const engines = supplemental.condition_platforms
                        ? ['windows', 'linux'].map(host => `${host}: ${[...new Set(Object.values(supplemental.condition_platforms)
                            .map(platforms => platforms[host].engine_sha256))].join(', ')}`).join(' · ')
                        : supplemental.engine_sha256;
                    const receipt = el('p', bilingual('追加計測のエンジンSHA-256 ', 'Supplemental execution engine SHA-256 ')
                        + engines + ' · ');
                    receipt.append(anchor(supplemental.archive.path, bilingual('実行原票', 'Execution receipts')));
                    section.append(receipt);
                }
                for (const difference of followup.observed_differences || []) {
                    section.append(plDisclosure(difference.condition_key + ' · '
                        + bilingual('条件別の差と未確認項目', 'Condition-specific differences and missing observations'), () => {
                        const details = el('section');
                        for (const host of ['windows', 'linux']) {
                            for (const point of difference.platforms[host] || []) {
                                details.append(el('p', host + ' · ' + point.channel),
                                    el('pre', bilingual('本家', 'Native') + '\n' + JSON.stringify(point.expected, null, 2)),
                                    el('pre', bilingual('実測', 'Observed') + '\n' + JSON.stringify(point.actual, null, 2)));
                            }
                        }
                        return details;
                    }));
                }
                section.append(el('h4', bilingual('保存した端末出力の再比較', 'Recomparison of saved terminal output')));
                for (const [host, value] of Object.entries(updated.platforms)) {
                    const hostLabel = host === 'windows' ? 'Windows' : 'Linux';
                    section.append(plDisclosure(`${hostLabel} · ${outcomes[value.outcome] || value.outcome}`, () => {
                        const details = el('section');
                        for (const condition of value.conditions) {
                            details.append(el('p', condition.condition_key + ' · '
                                + (outcomes[condition.outcome] || condition.outcome)));
                            for (const field of condition.missing || []) details.append(el('p', field));
                            for (const point of condition.checks || []) {
                                details.append(plDisclosure(`${point.channel} · ${point.outcome}`, () => {
                                    const observed = el('div');
                                    observed.append(el('pre', bilingual('本家', 'Native') + '\n'
                                        + JSON.stringify(point.expected, null, 2)),
                                    el('pre', bilingual('実測', 'Observed') + '\n'
                                        + JSON.stringify(point.actual, null, 2)),
                                    anchor(point.source.path, bilingual('本家の記録', 'Native record')));
                                    return observed;
                                }));
                            }
                        }
                        return details;
                    }));
                }
                const sources = [...new Set([followup.record.path, updated.receipt,
                    ...followup.evidence.map(item => item.path)])];
                section.append(plSources(sources));
                panel.append(section);
            }
            panel.append(anchor(result.receipt, bilingual('ケース別実行記録', 'Per-case replay receipts')));
            return panel;
        }));
    const details=plDisclosure(plText('results'),()=>{
        const content=el('div');
        if (index===1) {
            content.append(el('p',plText('scope')+' · '+record.archived_evidence_level));
            const byKey=new Map();
            for (const condition of [...record.conditions,...record.controls]) {
                if (!byKey.has(condition.run_key)) byKey.set(condition.run_key,new Set());
                byKey.get(condition.run_key).add(condition.scope);
            }
            for (const [key,scopes] of byKey) {
                const heading=[...scopes].join(', ')+' · '+key.slice(0,12);
                const render=()=>plRun(playlists.runs[key]);
                if (byKey.size===1) content.append(el('p',heading),render());
                else content.append(plDisclosure(heading,render));
            }
        } else {
            content.append(plRun(record));
            if (Object.keys(record.historical_markers).length)
                content.append(plDisclosure(bilingual('過去の観測マーカー','Historical markers'),()=>{
                    const box=el('div');
                    for (const [route,markers] of Object.entries(record.historical_markers))
                        box.append(el('h4',route),el('pre',markers.join('\n')));
                    return box;
                }));
            content.append(plSources(record.evidence));
        }
        return content;
    });
    details.className='playlist-readback';
    article.append(details);
    const suite=({1:'main',2:'syntax',6:'supplemental'})[index];
    const review = playlists.review05;
    const readback = review?.playlists[suite]?.[id];
    if (readback) article.append(plDisclosure(
        bilingual('過去の記録 · WindowsとLinux', 'Archived results · Windows and Linux') + ' · 3.2.0 / ' + review.engine_sha256.slice(0, 12), () => {
            const panel = el('section');
            panel.append(el('code', 'pyz SHA-256 ' + review.engine_sha256));
            if (readback.native_compatibility) {
                panel.append(el('h4', bilingual('本家Emueraとの比較', 'Comparison with Native Emuera')));
                for (const [os, result] of Object.entries(readback.native_compatibility)) {
                    panel.append(plDisclosure((os === 'windows' ? 'Windows' : 'Linux') + ' · ' + result.outcome, () => {
                        const box = el('div');
                        for (const condition of result.conditions) {
                            const pair = condition.native;
                            const heading = lang === 'ja' ? pair.scope_ja : pair.scope_en;
                            if (heading) box.append(el('p', heading));
                            if (pair.missing?.length) box.append(el('pre', pair.missing.join('\n')));
                            for (const check of pair.checks) {
                                box.append(el('p', check.channel + ' · ' + check.outcome),
                                    el('pre', JSON.stringify({expected:check.expected, actual:check.actual}, null, 2)),
                                    anchor(check.source.path, plText('evidence')));
                            }
                        }
                        return box;
                    }));
                }
                if (readback.platform_comparison) {
                    panel.append(plDisclosure(bilingual('同じビルドのOS間照合', 'Same-build comparison across operating systems'),
                        () => el('pre', JSON.stringify(readback.platform_comparison, null, 2))));
                }
                if (readback.platforms) panel.append(el('h4', bilingual('保存済みPyEmuera 3.1.0との版間比較',
                    'Comparison with saved PyEmuera 3.1.0 observations')));
            }
            for (const [os, result] of Object.entries(readback.platforms ?? {})) {
                panel.append(el('h4', os === 'windows' ? 'Windows' : 'Linux'),
                    el('p', result.outcome), el('pre', JSON.stringify(result.readback ?? {}, null, 2)));
            }
            if (readback.supplementary_evidence) {
                panel.append(plSupplementaryEvidence(readback.supplementary_evidence));
            }
            if (readback.additional_observation && (!readback.supplementary_evidence ||
                    JSON.stringify(readback.additional_observation) !== JSON.stringify(readback.supplementary_evidence.observation))) {
                const entry = readback.additional_observation;
                panel.append(el('h4', bilingual('追加観測', 'Additional observation')),
                    el('p', lang === 'ja' ? entry.scope_ja : entry.scope_en),
                    el('pre', JSON.stringify(entry.details ?? {}, null, 2)));
            }
            if (readback.m3_case_review) {
                const {record, source, supplementary_evidence: supplement} = readback.m3_case_review;
                const labels = {
                    '元の条件で対象後観測一致': 'Matched after the target under the original conditions',
                    '本家仕様上後状態なし＋停止と直前作用一致': 'Matched the Native stop and preceding effects',
                    '修正後一致': 'Matched after correction',
                    '派生fixtureで形式・格納先一致': 'Matched format and destination in a derived fixture',
                    '派生条件で対象診断停止一致': 'Matched the target diagnostic stop under derived conditions',
                    '限定・未確認': 'Partial or unverified',
                };
                panel.append(plDisclosure(bilingual('初期の追加観測（222件）の個別判定', 'Earlier follow-up observations (222 cases)'), () => {
                    const result = el('section');
                    const verdict = record['m3判定'];
                    result.append(el('p', lang === 'ja' ? verdict : labels[verdict] ?? verdict),
                        el('p', record['判断根拠']), anchor(source.path, source.path + ':' + source.line),
                        el('p', 'SHA-256 ' + source.sha256));
                    if (supplement) result.append(plM3Observations(supplement));
                    return result;
                }));
            }
            panel.append(anchor(review.directory+'/'+suite+'.jsonl', plText('evidence')));
            return panel;
        }));
    for (const final of [playlists.final_replay,playlists.optimized_replay]) {
    const row=final?.playlists[suite]?.[id];
    if (row) article.append(plDisclosure((final===playlists.optimized_replay
        ? bilingual('3.2.0 描画高速化後の版間比較','3.2.0 version comparison after GUI optimization')
        : bilingual('3.2.0 開発時の版間比較','Version comparison during 3.2.0 development')) + ' · ' + final.engine_sha256.slice(0, 12),()=>{
        const panel=el('section');
        panel.append(el('code','pyz SHA-256 '+final.engine_sha256),
            el('p',bilingual('初回全件の製品ソースZIP','Product source ZIP for the initial full run')+' · '+final.source_zip_sha256));
        if (suite==='main') {
            for (const [condition,outcome] of Object.entries(row.run_comparisons))
                panel.append(el('p',condition+' · '+outcome));
            panel.append(anchor(final.directory+'/main-runs.jsonl',
                bilingual('条件ごとの観測と出力のSHA-256','Observations and output hashes by condition')));
        } else if (suite==='syntax') {
            const fields=el('dl');
            fields.className='playlist-fields';
            plField(fields,plText('exit'),row.exit_code);
            if (row.last_case_output!=null) plField(fields,plText('last'),row.last_case_output);
            if (row.diagnostic) {
                const d=row.diagnostic;
                plField(fields,plText('diagnostic'),d.file+':'+d.line+' · '+d.code+' · '+d.message);
            }
            panel.append(fields,anchor(final.directory+'/syntax-captures.zip',
                bilingual('標準出力・標準エラー・ログの原票ZIP','Captured streams and logs (ZIP)')));
        } else {
            panel.append(el('p',plText('exit')+' · '+row.observed.exit_code));
            for (const channel of ['stdout','stderr','analysis_log','emuera_log']) {
                if (row.observed[channel]) panel.append(plDisclosure(plText(channel),()=>el('pre',row.observed[channel])));
            }
        }
        panel.append(el('p'),anchor(final.directory+'/'+suite+'.jsonl',plText('evidence')));
        return panel;
    }));
    }
}

// Search shared runs and deduplicated byte content once per term rather than
// copying whole transcripts into every case in a shared fixture.
function playlistSearch(index,terms) {
    if (!playlists || ![1,2,3,6].includes(index) || !terms.length) return () => false;
    const termCaches=terms.map(()=>({blobs:new Map(),runs:new Map()}));
    function runMatch(run,term,cache) {
        if (!cache.runs.has(run)) {
            const refs=[...run.fixture.files,...Object.values(run.versions).flatMap(v=>v.outputs)];
            const matches=JSON.stringify(run).toLowerCase().includes(term) || refs.some(ref=>{
                if (!cache.blobs.has(ref.blob)) cache.blobs.set(ref.blob,playlists.bodies[ref.blob].toLowerCase().includes(term));
                return cache.blobs.get(ref.blob);
            });
            cache.runs.set(run,matches);
        }
        return cache.runs.get(run);
    }
    return row=>{
        const id=row.i ?? row.case_id ?? row.id;
        const record=[null,playlists.main,playlists.syntax,playlists.items,null,null,playlists.modes][index][id];
        if (!record) return false;
        let runs;
        if (index===1) runs=[...record.conditions,...record.controls].map(r=>playlists.runs[r.run_key]);
        else if (index===3) runs=record.fixture.mode_ids.map(k=>playlists.modes[k]);
        else runs=[record];
        const meta=JSON.stringify([row.i,row.case_id,row.id,row.v,row.t,record.id,record.title_ja,record.title_en,record.observations,record.evidence,record.fixture?.mode_ids]).toLowerCase();
        return terms.every((term,i)=>meta.includes(term) || runs.some(run=>runMatch(run,term,termCaches[i])));
    };
}
