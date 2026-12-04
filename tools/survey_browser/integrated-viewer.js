
(async () => {
'use strict';
const data = JSON.parse(document.querySelector('#data').textContent);
if (data.playlists?.encoding === 'gzip-base64') {
    try {
        const packed = Uint8Array.from(atob(data.playlists.data), ch => ch.charCodeAt(0));
        const unpacked = new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
        data.playlists = await new Response(unpacked).json();
    } catch (error) {
        data.playlists = null;
        const note = document.createElement('p');
        note.setAttribute('role', 'alert');
        note.textContent = '再生資料を開けませんでした。ブラウザーを更新するか、同梱の原票を参照してください。'
                         + ' Replay data could not be opened. Update the browser or see the included evidence.';
        const results = document.getElementById('results');
        results.before(note);
        console.error(error);
    }
}
const texts = data.native.texts;
const saved = data.saved;
const frozen = data.frozenResults?.records || [];
const frozenByCase = new Map(frozen.map(row => [row.id,row]));
const readableCases = new Set(saved.coverage.caseIds);
const savedByCase = group(saved.records, row => [row.id]);
const savedByTarget = group(saved.records, row => row.roles.map(role => role.kind + ':' + role.name));
const registeredFollowups = group(Object.values(data.registeredCases || {})
    .map(entry => entry.case).filter(row => row?.related_case_id), row => [row.related_case_id]);
let lang = 'ja';

function evidenceLink(path) {
    const parts = path.split('/');
    if (parts.some(part => !part || part === '..' || part === '.' || /[:\\]/.test(part))) {
        throw new Error('Invalid evidence path');
    }
    return '../' + parts.map(encodeURIComponent).join('/');
}

/* NATIVE_RENDERER */
/* PLAYLIST_RENDERER */

const renderNative = card;
const labels = {
    ja: {
        title:'Emuera命令リファレンスと互換性調査', intro:'機能・書き方・期待される効果を読み、本家EmueraとPyEmueraの保存結果や根拠を確認できます。',
        scope:'694対象、主2,898シナリオ、構文114ケース、補助16項目。旧形式226対象は694対象の内数です。実行結果は同梱された保存資料の範囲で表示します。',
        tabs:['対象','シナリオ','構文','補助調査','旧形式','保存実行結果'], search:'対象名・ケースID・出力を検索',
        verdict:'判定', kind:'対象種別', genre:'機能ジャンル', all:'すべて', more:'さらに表示', requirements:'検証要件', cases:'関連ケース',
        related:'関連対象', evidence:'証拠資料', native:'本家・PyEmueraの保存実行結果', recovery:'選定された条件・観測と制限',
        none:'このケースに直接結び付く保存出力は、このページの収録資料では確認できません。',
        legacy:'原本の参照数 / 収録原本と派生結果の参照数', links:'収録原本と派生結果', gaps:'照合上の制約',
        modes:'登録モード', families:'構文分類', unclassified:'判定の記録なし',
        records:{correction:'訂正後の観測',projection:'保存記録の抜粋',supplement:'既存ケースの観測補足'},
        verdicts:{matched_in_finite_scope:'有限範囲で一致',matched_scoped:'局所一致',documented_difference:'記録済み差異',different_scoped:'範囲付き差異',unverified:'未検証',blocked:'中断・証拠不備等',mismatch:'不一致',not_recorded:'判定の記録なし'},
        kinds:['命令・構文','式関数','メソッドの命令形式','構造構文','演算子','代入構文','宣言','宣言修飾子'],
    },
    en: {
        title:'Emuera reference and compatibility survey', intro:'Read what each target does, how to write it, and its expected effects, then inspect saved Native Emuera and PyEmuera results and sources.',
        scope:'694 targets, 2,898 main scenarios, 114 grammar cases, and 16 supplemental items. The 226 legacy targets are part of the 694. Execution results are limited to the saved evidence included here.',
        tabs:['Targets','Scenarios','Grammar','Supplemental','Legacy','Saved execution results'], search:'Search targets, case IDs, or output',
        verdict:'Verdict', kind:'Target kind', genre:'Genre', all:'All', more:'Show more', requirements:'Verification requirements', cases:'Related cases',
        related:'Related targets', evidence:'Evidence guides', native:'Saved Native Emuera and PyEmuera results', recovery:'Selected conditions, observations, and limits',
        none:'The records in this page do not include saved output directly linked to this case.',
        legacy:'Original references / included originals and derived observations', links:'Included originals and derived observations', gaps:'Verification gaps',
        modes:'Registered modes', families:'Grammar families', unclassified:'No verdict recorded',
        records:{correction:'Corrected observation',projection:'Excerpt from saved record',supplement:'Additional observation for an existing case'},
        verdicts:{matched_in_finite_scope:'Match in finite scope',matched_scoped:'Scoped match',documented_difference:'Documented difference',different_scoped:'Scoped difference',unverified:'Unverified',blocked:'Interrupted or insufficient evidence',mismatch:'Mismatch',not_recorded:'No verdict recorded'},
        kinds:['Command/syntax','Expression function','Method as command','Structural syntax','Operator','Assignment syntax','Declaration','Declaration modifier'],
    },
};
const kinds = ['command_or_syntax','expression_function','method_as_command','structural_syntax',
    'operator','assignment_syntax','declaration','declaration_modifier'];
const savedIds = [...new Set([...saved.coverage.caseIds, ...frozenByCase.keys(), ...data.native.rows.map(row => row.id)])];
const sections = [data.targets,data.scenarios,data.grammar,data.supplemental,data.legacy,
    savedIds.map(id => ({id, i:id, v:byCaseVerdict(id)}))];
let scopedSection = -1;
let optimizedSection = -1;
if (playlists) {
    const withHistory=(records,historical)=>{
        const index=new Map(historical.map(row=>[row.i ?? row.case_id ?? row.id,row]));
        return Object.values(records).map(record=>({...index.get(record.id),id:record.id,case_id:record.id}));
    };
    sections[2]=withHistory(playlists.syntax,data.grammar);
    sections[3]=withHistory(playlists.items,data.supplemental);
    sections.push(withHistory(playlists.modes,data.supplementalModes));
    labels.ja.tabs.push('補助モード');
    labels.en.tabs.push('Supplemental modes');
    if (playlists.final_replay?.gui.length) {
        sections.push(playlists.final_replay.gui);
        labels.ja.tabs.push(playlists.scoped_acceptance ? '前回候補のGUI観測' : '最終候補のGUI観測');
        labels.en.tabs.push(playlists.scoped_acceptance ? 'Previous candidate GUI observations' : 'Final candidate GUI observations');
    }
    const scoped = playlists.scoped_acceptance;
    if (scoped) {
        scopedSection = sections.length;
        const inherited = Object.entries(scoped.inheritance).map(([suite,reason])=>({suite,reason}));
        sections.push([...inherited,...(scoped.host_comparison ? [scoped.host_comparison] : []),...scoped.results]);
        labels.ja.tabs.push('今回の局所追試と継承根拠');
        labels.en.tabs.push('Focused reruns and inheritance');
    }
    if (playlists.optimized_replay?.gui.length) {
        optimizedSection = sections.length;
        const optimized = playlists.optimized_replay;
        const results = [...optimized.gui];
        if (Object.keys(optimized.environment_followups ?? {}).length) {
            results.push({id:'formal-comspec-followups', title:'ComSpec', scope_ja:'正式回帰の初回と追試',
                scope_en:'Initial formal regression and reruns'});
        }
        sections.push(results);
        labels.ja.tabs.push('参照GUIの描画性能');
        labels.en.tabs.push('Reference GUI performance');
    }
    labels.ja.scope=labels.ja.scope.replace('補助16項目','補助16項目・83モード');
    labels.en.scope=labels.en.scope.replace('16 supplemental items','16 supplemental items with 83 modes');
}
const verdictOf = row => row.o ?? row.v ?? row.verdict ?? row.scenario_verdict ?? row.comparison_outcome ?? row.comparison ?? '';
const typed = (kind, name) => kind + ':' + name;
const get = id => document.getElementById(id);
const legacyAudit = new Map((data.frozenResults?.legacy || []).map(row =>
    [typed(row.kind,row.name), row]));
const targetByKey = new Map(data.targets.map(row => [typed(row.k,row.n),row]));
const genreList = [...(data.genres || [])].sort((a,b) => a.order - b.order);
const genreCounts = new Map(genreList.map(genre => [genre.id,0]));
for (const row of data.targets) for (const id of [row.g,...row.sg])
    genreCounts.set(id,(genreCounts.get(id) || 0) + 1);
function genresOf(row) {
    const target = row.g !== undefined ? row : targetByKey.get(typed(row.k,row.n));
    return target && target.g !== undefined ? [target.g,...target.sg] : [];
}
function byCaseVerdict(id) {
    return [...data.scenarios, ...data.grammar, ...data.supplementalModes]
        .find(row => (row.i ?? row.case_id) === id)?.v;
}
const priorityCases = new Set(data.priorityCaseIds);
const byId = new Map([...data.scenarios, ...data.grammar, ...data.supplementalModes].map(row => [row.i ?? row.case_id, row]));
const nativeByCase = group(data.native.rows, row => [row.id]);
const recoveryByCase = group(data.recovery, row => [row.id]);
const nativeByTarget = group(data.native.rows, row => row.roles.map(role => typed(role.kind,role.name)));
const recoveryByTarget = group(data.recovery, row => row.roles.map(role => typed(role.kind,role.name)));

function group(rows, keys) {
    const result = new Map();
    for (const row of rows) {
        for (const key of new Set(keys(row))) {
            if (!result.has(key)) result.set(key, []);
            result.get(key).push(row);
        }
    }
    return result;
}
function related(map, ids, typedMap, key) {
    return [...new Set([...(typedMap.get(key) || []), ...ids.flatMap(id => map.get(id) || [])
        .filter(row => row.roles.length === 0 || row.roles.some(role => typed(role.kind,role.name) === key))])];
}
function disclosure(title, rows, render) {
    const details = el('details');
    details.append(el('summary',title + ' (' + rows.length + ')'));
    details.addEventListener('toggle', () => {
        if (details.open && details.children.length === 1) {
            details.append(...rows.map(render));
        }
    });
    return details;
}
function renderRecovery(row) {
    const article = el('article');
    article.append(el('h3',row.id + ' · ' + labels[lang].records[row.type]));
    for (const [field, value] of Object.entries(row.fields)) {
        const title = (lang === 'ja' ? {
            recovered:'保存観測', recovered_context:'実行条件', limitations:'観測の制限',
            observations:'観測値', fixtures_and_initial_state:'入力・初期状態'
        } : {
            recovered:'Saved observations', recovered_context:'Run conditions', limitations:'Observation limits',
            observations:'Observed values', fixtures_and_initial_state:'Inputs and initial state'
        })[field] || field;
        article.append(el('h3',title), el('pre',fmt(value)));
    }
    return article;
}
function renderObservation(row) {
    const article = renderNative(row);
    for (const mode of row.native) {
        for (const asset of mode.assets.filter(asset => asset.role.startsWith('image'))) {
            const details = el('details');
            details.append(el('summary',mode.mode + ' · ' + (lang === 'ja' ? '保存画面' : 'Saved capture')));
            details.addEventListener('toggle', () => {
                if (details.open && details.children.length === 1) {
                    const image = el('img');
                    const path = 'evidence/native-oracle-20261117/' + asset.path;
                    image.src = evidenceLink(path);
                    image.alt = row.id + ' · ' + asset.role;
                    details.append(imageActions(
                        {src:image.src,id:row.id,type:mode.mode + ' · Native',role:asset.role,path},image));
                }
            });
            article.append(details);
        }
    }
    return article;
}
function renderSaved(row) {
    const article = el('article');
    const ja = lang === 'ja';
    article.append(el('h3',row.id + ' · ' + row.source.split('/')[1]));
    if (row.inputs?.length) article.append(disclosure(ja ? '入力ファイル' : 'Input files',row.inputs,asset => {
        const block = el('div');
        block.append(anchor(asset.path,asset.path.split('/').pop()),el('code',' SHA-256 ' + asset.sha256),
            el('pre',saved.texts[asset.sha256]));
        return block;
    }));
    if (row.shared) article.append(el('p',ja
        ? '複数ケースで共有した実行の記録です。ログ全体がこのケース固有の出力であるとは限りません。'
        : 'This run was shared by multiple cases. The full log may include output from other cases.'));
    for (const [field,value] of Object.entries(row.fields)) {
        if (value === null || value === '') continue;
        article.append(el('h3',field),el('pre',fmt(value)));
    }
    if (row.assets.length) article.append(disclosure(
        ja ? '出力・診断・画面' : 'Output, diagnostics, and captures',row.assets,asset => {
            const block = el('div');
            block.append(el('h3',[asset.mode,asset.role].filter(Boolean).join(' · ')));
            if (asset.image) {
                const image = el('img');
                image.loading = 'lazy';
                image.src = evidenceLink(asset.path);
                image.alt = row.id + ' · ' + asset.role;
                block.append(imageActions(
                    {src:image.src,id:row.id,type:row.source.split('/')[1],role:asset.role,path:asset.path},image));
            } else block.append(el('pre',saved.texts[asset.sha256]));
            block.append(anchor(asset.path,ja ? '元ファイル' : 'Original file'),
                el('p','SHA-256 ' + asset.sha256 + (asset.encoding ? ' · ' + asset.encoding : '')));
            return block;
        }));
    article.append(anchor(row.source,ja ? '出典の記録' : 'Source record'));
    return article;
}
function renderFrozen(row) {
    const article = el('article');
    const ja = lang === 'ja';
    article.append(el('h3',row.id));
    if (row.observation) {
        const title = row.followup
            ? (ja ? '保存ログ・比較票から確認した結果' : 'Results verified against saved logs and comparison records')
            : (ja ? '調査台帳に記録された観測・比較' : 'Observation or comparison recorded in the survey register');
        article.append(el('h3',title),el('pre',fmt(row.observation)));
    }
    for (const result of row.excerpts) {
        article.append(el('h3',[result.engine,result.mode,result.file].filter(Boolean).join(' · ')),
            el('pre',result.text),el('p','SHA-256 ' + result.sha256));
    }
    if (row.limits) article.append(el('p',row.limits));
    article.append(el('p',(ja ? '凍結ケース台帳 SHA-256 ' : 'Frozen case register SHA-256 ') + row.registry_sha256));
    return article;
}
function addObservations(article, native, recovery, showEmpty = true, extra = [], ids = []) {
    const d = labels[lang];
    if (native.length) article.append(disclosure(d.native,native,renderObservation));
    if (recovery.length) article.append(disclosure(d.recovery,recovery,renderRecovery));
    if (extra.length) article.append(disclosure(lang === 'ja' ? '追加の保存実行結果' : 'Additional saved results',extra,renderSaved));
    const actualRecovery = recovery.some(row => readableCases.has(row.id));
    const recovered = [...new Set(ids)].map(id => frozenByCase.get(id)).filter(Boolean);
    if (recovered.length) article.append(disclosure(
        lang === 'ja' ? '原調査から回収した観測・ログ抜粋' : 'Recovered observations and log excerpts',recovered,renderFrozen));
    if (showEmpty && !native.length && !extra.length && !actualRecovery && !recovered.length) article.append(el('p',d.none));
}
function anchor(path, text) {
    const link = el('a',text);
    link.href = evidenceLink(path);
    return link;
}
let pinned = null;
function pinImage(meta, source) {
    pinned = {...meta, source};
    get('pinZoom').value = '100';
    renderPin();
}
function renderPin() {
    const panel = get('pinPanel');
    document.body.classList.toggle('pin-open',Boolean(pinned));
    panel.hidden = !pinned;
    if (!pinned) return;
    get('pinImage').src = pinned.src;
    get('pinImage').alt = pinned.id + ' · ' + pinned.role;
    get('pinImage').style.width = get('pinZoom').value + '%';
    get('pinTitle').textContent = pinned.id;
    get('pinMeta').textContent = [pinned.type,pinned.role].filter(Boolean).join(' · ');
    get('pinFile').replaceChildren(anchor(pinned.path,bilingual('元ファイル','Original file')));
    get('pinClose').textContent = bilingual('固定解除','Unpin');
    const collapsed = panel.classList.contains('collapsed');
    get('pinToggle').textContent = collapsed ? bilingual('展開','Expand') : bilingual('折りたたむ','Collapse');
    get('pinZoomLabel').textContent = bilingual('表示サイズ','Size');
    get('pinLocate').textContent = bilingual('本文で確認','Show in text');
}
function relinkPin() {
    if (!pinned?.source || pinned.source.isConnected) return;
    const wanted = pinned.id + ' · ' + pinned.role;
    pinned.source = [...get('results').querySelectorAll('img')]
        .find(image => image.src === pinned.src && image.alt === wanted) || pinned.source;
}
function syncMenuPin() {
    const fixed = document.body.classList.contains('menu-fixed');
    const button = get('menuPin');
    button.textContent = fixed ? bilingual('メニュー固定中','Menu pinned')
                               : bilingual('メニューを固定','Pin menu');
    button.setAttribute('aria-pressed',String(fixed));
    const style = document.documentElement.style;
    const controlsBottom = Math.ceil(get('topControls').getBoundingClientRect().bottom);
    style.setProperty('--controls-clearance',(controlsBottom + 10) + 'px');
    if (fixed) style.setProperty('--pin-top',
        'calc(' + (get('searchBar').offsetHeight + 8) + 'px + .4rem)');
    else style.removeProperty('--pin-top');
    try { localStorage.setItem('survey-menu-pinned',fixed ? '1' : '0'); }
    catch (error) { /* storage may be unavailable offline or restricted; keep normal operation */ }
}
function stickyTop() {
    return document.body.classList.contains('menu-fixed')
        ? get('searchBar').offsetHeight + 8 : 0;
}
function imageActions(meta, image) {
    const box = el('div');
    const pin = el('button',bilingual('画像を固定','Pin image'));
    pin.type = 'button';
    pin.className = 'pin-actions';
    pin.addEventListener('click', () => pinImage(meta,image));
    box.append(image,pin);
    return box;
}
function jump(section, term, title) {
    const button = el('button',title);
    button.type = 'button';
    button.addEventListener('click', () => {
        selectSection(section, term);
        get('search').focus();
    });
    return button;
}
function caseEntry(id, section) {
    const row = byId.get(id);
    const item = el('p');
    item.append(jump(section,id,id));
    if (row) item.append(' · ' + verdictLabel(verdictOf(row)));
    return item;
}
function verdictLabel(code) {
    const d = labels[lang];
    return d.verdicts[code] || code || d.unclassified;
}
function showLegacy(article,row) {
    const ja = lang === 'ja';
    const d = labels[lang];
    const key = typed(row.k,row.n);
    const audit = legacyAudit.get(key);
    const cases = [...new Set([...(audit?.case_ids || []), ...(targetByKey.get(key)?.c || [])])];
    if (audit) {
        const statuses = ja ? {
            pin_verified:'凍結資料の監査で受入原票のSHA-256を照合済み',
            pin_not_verified:'受入原票のSHA-256を確認できなかった',
            not_directly_linked:'受入原票への直接参照なし',
        } : {
            pin_verified:'Acceptance record SHA-256 verified during the frozen-source audit',
            pin_not_verified:'Acceptance record SHA-256 could not be verified',
            not_directly_linked:'No direct acceptance record reference',
        };
        article.append(el('p',statuses[audit.accepted]));
        if (audit.decision) article.append(el('p',(ja ? '受入の記録' : 'Recorded decision') + ' · ' + audit.decision));
        if (audit.sha256) article.append(el('p','SHA-256 ' + audit.sha256));
        if (audit.readbacks.length) article.append(disclosure(ja ? '照合済みの読戻し資料' : 'Verified readback records',
            audit.readbacks, ref => el('p',[ref.schema_or_adapter,ref.sha256].filter(Boolean).join(' · '))));
    }
    const known = cases.filter(id => readableCases.has(id) || frozenByCase.has(id));
    article.append(el('p',ja ? '関連ケースの保存結果 ' + known.length + ' / ' + cases.length
        : 'Related cases with saved results: ' + known.length + ' / ' + cases.length));
    if (cases.length) article.append(disclosure(d.cases,cases,id => caseEntry(id,1)));
    for (const id of known) {
        const native = nativeByCase.get(id) || [];
        const recovery = recoveryByCase.get(id) || [];
        const extra = savedByCase.get(id) || [];
        const frozenResult = frozenByCase.get(id);
        const item = el('div');
        item.append(el('h3',id));
        addObservations(item,native,recovery,false,extra,frozenResult ? [id] : []);
        article.append(item);
    }
}
const sourceById = new Map(data.referenceSources.sources.map(s => [s.id,s]));
const localized = value => typeof value === 'string' ? value : (value?.[lang] || '');
function bilingual(ja,en) { return lang === 'ja' ? ja : en; }
function syntaxOf(ref) { return lang === 'en' ? (ref.syntax_en || ref.syntax) : ref.syntax; }
function checkpointRuns(value,result=[],depth=0) {
    if(!value || typeof value !== 'object' || depth>12 || result.length>=12)return result;
    if(Array.isArray(value.runs)) for(const run of value.runs) {
        if(run && /^(?:native(?:-|$)|public$)/.test(run.mode || '') &&
           (typeof run.done==='boolean' || run.error?.code))result.push(run);
        if(result.length>=12)break;
    }
    for(const [key,child] of Object.entries(value))if(key!=='runs')checkpointRuns(child,result,depth+1);
    return result;
}
function comparisonDigest(row) {
    const block=el('section');block.className='comparison-digest';
    const cases=row.c.map(id=>({id,verdict:verdictOf(byId.get(id) || {})}));
    const counts=new Map();
    for(const c of cases)counts.set(c.verdict,(counts.get(c.verdict)||0)+1);
    block.append(el('h4',bilingual('条件別の保存判定','Recorded case-level verdicts')),
        el('p',[...counts].map(([v,n])=>verdictLabel(v)+' '+n).join(' · ')),
        el('p',bilingual('対象全体の判定と各条件の判定は単位が異なります。以下は保存記録の参照案内で、独立不具合数や新たな実行結果ではありません。',
            'The target-wide verdict and individual case verdicts have different scopes. This is a guide to saved records, not a count of independent bugs or new executions.')));
    const differences=cases.filter(c=>['documented_difference','different_scoped','mismatch'].includes(c.verdict));
    if(differences.length) {
        const preview=disclosure(bilingual('差異のある条件を先に確認','Inspect differing conditions first'),differences.slice(0,8),c=> {
            const part=el('section');part.className='comparison-case';
            part.append(el('h4',c.id+' · '+verdictLabel(c.verdict)));
            const runs=checkpointRuns(frozenByCase.get(c.id)?.observation);
            if(runs.length) {
                part.append(el('p',bilingual('保存記録の完了欄と診断の抜粋（doneと自然終了は別）',
                    'Saved completion fields and diagnostics (done is distinct from natural exit)')));
                const table=el('table');const header=el('tr');
                for(const h of [bilingual('実装・モード','Engine / mode'),bilingual('記録された結果','Recorded result')])header.append(el('th',h));
                table.append(header);
                for(const run of runs) {
                    const tr=el('tr');
                    tr.append(el('td',(run.mode==='public'?'PyEmuera 3.0.0':'Native Emuera1824+v24')+' · '+run.mode));
                    const text=[];
                    if(typeof run.done==='boolean')text.push(bilingual('完了欄 (done): ','Recorded done: ')+String(run.done));
                    if(run.error?.code)text.push(bilingual('診断: ','Diagnostic: ')+run.error.code+(run.error.line?' · '+bilingual('行 ','line ')+run.error.line:'')+(run.error.body?' · '+String(run.error.body).slice(0,500):''));
                    if(run.native_exit_semantics)text.push(bilingual('終了方法の原記録: ','Recorded exit semantics: ')+run.native_exit_semantics);
                    tr.append(el('td',text.join(' / ')));table.append(tr);
                }
                part.append(table);
            } else part.append(el('p',bilingual('この要約欄へ転記できるdone・診断の欄はありません。値や差異の内容はケースの保存結果で確認してください。',
                'No done or diagnostic fields are available for this preview. Open the case records for its values and differences.')));
            part.append(jump(1,c.id,bilingual('この条件の保存結果を開く','Open saved results for this condition')));
            return part;
        });
        block.append(preview);preview.open=true;
        if(differences.length>8)block.append(el('p',bilingual('先頭8条件を表示しています。他の条件は関連ケースから開けます。',
            'The first eight conditions are previewed. Open other conditions from Related cases.')));
    }
    return block;
}
function sourceCitations(ref, field) {
    const sources = (ref.sources || []).filter(s => !field || !s.fields || s.fields.includes(field));
    return disclosure(bilingual('説明の根拠','Sources for this explanation'),sources,s => {
        const box = el('div');
        const source = sourceById.get(s.source_id);
        box.append(el('p',s.classification + ' · ' + (source?.title || s.source_id)));
        if (s.viewer_path) {
            const a = anchor(s.viewer_path, s.path + ':' + s.start_line + '–' + s.end_line);
            a.href += '#L' + s.start_line;
            box.append(a);
        } else if (s.url || s.section_url || source?.mirror_or_archive_url || source?.original_url) {
            const a = el('a',bilingual('外部資料（出典の確認）','External source (reference only)'));
            a.href = s.url || s.section_url || source.mirror_or_archive_url || source.original_url;
            if (s.anchor && !a.href.includes('#')) a.href += '#' + s.anchor;
            a.rel = 'noreferrer'; box.append(a);
        }
        if (s.section) box.append(el('p',bilingual('参照節: ','Section: ') + s.section));
        if (s.member_sha256) box.append(el('p','SHA-256 ' + s.member_sha256));
        box.append(el('p',localized(source?.documented_version)),el('p',s['note_' + lang] || ''));
        box.append(el('p',bilingual('確認時点: ','Checked at: ') + (source?.checked_at || bilingual('記録なし','not recorded')) +
            ' · ' + bilingual('権利: ','Rights: ') + (source?.license?.identifier || source?.license?.status || bilingual('個別の出典参照','see source record'))));
        if (source?.snapshot_timestamp) box.append(el('p',bilingual('実取得した保存日時（UTC）: ','Retrieved archive capture (UTC): ') + source.snapshot_timestamp));
        return box;
    });
}
function renderReference(row) {
    const ref = row.ref, body = el('div'); body.className = 'target-detail';
    const heading = (title, field) => {
        body.append(el('h3',title));
        if (field) body.append(sourceCitations(ref,field));
    };
    heading(bilingual('機能と使用方法','Function and usage'),'summary');
    body.append(el('p',localized(ref.summary)));
    heading(bilingual('構文','Syntax'),'syntax');
    for (const form of syntaxOf(ref)) body.append(el('pre',form));
    if (!ref.syntax.length) for (const u of ref.unconfirmed || []) body.append(el('p','UNCONFIRMED · ' + localized(u)));
    if (ref.parameters.length) {
        heading(bilingual('引数・パラメーター','Arguments and parameters'),'parameters');
        for (const p of ref.parameters) {
            const block = el('p');
            block.append(el('strong',p.name + ' · ' + p.type + (p.optional ? bilingual('（省略可）',' (optional)') : '') + ' '),localized(p));
            body.append(block);
        }
    }
    body.append(el('p',localized(ref.usage)), sourceCitations(ref,'usage'));
    heading(bilingual('使用例と通常期待される結果','Examples and expected effects'),'examples');
    if (!ref.examples.length) for (const u of ref.unconfirmed || []) body.append(el('p','UNCONFIRMED · ' + localized(u)));
    for (const ex of ref.examples) {
        const box = el('section'); box.className = 'example';
        box.append(el('p','EXAMPLE_DERIVED · ' + localized(ex.context)),el('pre',ex.erb),
            el('h4',bilingual('通常期待される結果（実機観測とは別）','Expected effect (separate from a runtime observation)')),
            el('p',localized(ex.expected)));
        if (ex.verification) box.append(el('p',bilingual('例の確認方法: ','Example validation: ') +
            localized(ex.verification.method) + ' · ' + (ex.verification['detail_' + lang] || '')));
        box.append(sourceCitations({sources:ex.source_refs.map(s=>({...s,classification:s.classification || 'SOURCE_CONFIRMED'}))}));
        body.append(box);
    }
    heading(bilingual('戻り値・副作用・状態変化','Return value, side effects, and state'),'effects');
    body.append(el('p',localized(ref.effects)));
    if (ref.related.length) {
        heading(bilingual('関連する対象','Related targets'));
        for (const t of ref.related) {
            if (targetByKey.has(typed(t.kind,t.name))) body.append(jump(0,typed(t.kind,t.name),t.name + ' · ' + (labels[lang].kinds[kinds.indexOf(t.kind)] || t.kind)));
        }
    }
    heading(bilingual('互換性の確認状況','Recorded compatibility'));
    body.append(el('p',bilingual('本家1824+v24とPyEmuera 3.0.0の比較判定: ','Native 1824+v24 versus PyEmuera 3.0.0: ') + verdictLabel(row.o)),
        el('p',localized(ref.limits)));
    body.append(comparisonDigest(row));
    if (ref.unconfirmed?.length) for (const u of ref.unconfirmed) body.append(el('p','UNCONFIRMED · ' + u.field + ' · ' + localized(u)));
    body.append(el('p',bilingual('以下は既存の実行で得られた保存観測です。上の独自例の実行結果を示すものではありません。共有実行・抜粋・未観測の条件は各記録で区別します。',
        'The records below are saved observations from earlier runs, not executions of the derived examples above. Shared runs, excerpts, and unobserved conditions are distinguished in each record.')));
    const key = typed(row.k,row.n);
    addObservations(body,related(nativeByCase,row.c,nativeByTarget,key),
        related(recoveryByCase,row.c,recoveryByTarget,key),true,related(savedByCase,row.c,savedByTarget,key),row.c);
    if (row.c.length) body.append(disclosure(labels[lang].cases,row.c,id=>caseEntry(id,1)));
    body.append(el('h3',labels[lang].requirements));
    body.append(disclosure(labels[lang].requirements,row.r,r => {
        const part = el('section'); part.className = 'requirement';
        part.append(el('h4',r.i));
        if (r.note) {
            const note=el('aside'); note.className='source-note';
            note.append(el('h4',bilingual('原要件を読む際の注記','Note on the historical requirement')),
                el('p',localized(r.note)),sourceCitations({sources:r.note.source_refs}));
            part.append(note);
        }

        if (r.observation) {
            const observation = r.observation;
            const title = observation.groups ? bilingual('保存した比較結果','Saved comparison results') :
                bilingual('追加の実機比較（4キャラ）','Additional runtime comparison (four characters)');
            const result = el('section');
            result.append(el('h4',title),el('p',localized(observation.scope)));
            for (const group of observation.groups || []) {
                if (group.case) result.append(jump(1,group.case,group.case));
                for (const run of group.runs) {
                    result.append(el('pre',[run.engine,...run.lines].join('\n')));
                }
            }
            for (const sample of observation.samples || []) {
                const [start,end]=sample.indices;
                const outcomes=sample.runs.map(run => {
                    const text=run.stop === null
                        ? run.value + bilingual('・継続',' and continues')
                        : bilingual(run.stop + '行目で停止','Stops at line ' + run.stop);
                    return run.engine + '  ' + text;
                });
                result.append(el('p','[' + start + ',' + end + ')'),el('pre',outcomes.join('\n')));
            }
            const link = el('a',bilingual('原ログ・再実行手順','Raw logs and replay instructions'));
            link.href = evidenceLink(lang === 'ja' ? observation.ja : observation.en);
            result.append(link);
            part.append(result);
        }

        if (r.boundaryObservation) {
            const details = el('details');
            details.dataset.boundaryRequirement = r.i;
            details.append(el('summary',bilingual('保存された境界条件の観測','Saved boundary observations')));
            details.append(el('p',bilingual(
                '各記録が示す観測範囲を掲載します。ケースの元の判定と、要件全体の充足は区別しています。',
                'Each record describes its observation scope. The historical case verdict and full requirement coverage are separate.')));
            for (const row of r.boundaryObservation) {
                const item = el('section');
                item.append(jump(1,row.case_id,row.case_id),el('p',row.historical_verdict));
                if (row.attribution !== 'typed_case') {
                    item.append(el('p',bilingual('共有fixture内の該当観測','Selected observation in a shared fixture')));
                }
                const scope = typeof row.scope === 'string' ? row.scope : JSON.stringify(row.scope,null,2);
                item.append(el('pre',scope));
                if (row.observations) item.append(el('pre',row.observations.map(
                    v => typeof v === 'string' ? v : JSON.stringify(v)).join('\n')));
                if (row.source_member) {
                    const source = el('a',bilingual('元の比較票','Original comparison record'));
                    source.href = evidenceLink(row.source_member);
                    item.append(source);
                }
                details.append(item);
            }
            if (r.boundaryReplay) {
                const replay = r.boundaryReplay;
                const item = el('section');
                item.append(el('h4',bilingual('追加の実機比較','Supplemental engine comparison')),
                    el('p',bilingual(replay.scope.ja,replay.scope.en)));
                const engines = {native:'Emuera1824+v24',public:'PyEmuera 3.0.0',f034:'PyEmuera 3.1.0.dev1 (f034)'};
                for (const [engine,runs] of Object.entries(replay.engines)) {
                    item.append(el('strong',engines[engine] || engine));
                    for (const [phase,lines] of Object.entries(runs)) {
                        const phases = {intact:bilingual('正常ファイル','Intact file'),
                            corrupt:bilingual('破損ファイル','Corrupted file'),
                            header:bilingual('正常セーブの先頭1バイトを変更','Intact save with first byte modified'),
                            escape:bilingual('正規表現のエスケープ','Regular-expression escaping'),
                            case_conversion:bilingual('英字とかなの混在','Mixed Latin and kana'),
                            space:bilingual('半角空白1文字','One ASCII space')};
                        item.append(el('p',phases[phase]),el('pre',lines.join('\n')));
                    }
                }
                if (replay.archived) {
                    const archived = replay.archived;
                    item.append(el('h4',bilingual('補助平面文字の保存観測','Archived supplementary-character observation')),
                        el('pre',archived.marker),anchor(archived.comparison,archived.case_id));
                    if (replay.supplementary_current) {
                        const link = el('p');
                        link.append(anchor(replay.supplementary_current,
                            bilingual('同じ入力での3.1.0.dev1（f034）比較票','Same-input replay on 3.1.0.dev1 (f034)')));
                        item.append(link);
                    }
                }
                if (replay.length_conditions) {
                    for (const condition of replay.length_conditions) {
                        const label = condition.condition === 'empty'
                            ? bilingual('空文字','Empty string') : bilingual('混在文字列 AあB','Mixed string AあB');
                        const links = el('p');
                        for (const [engine, stream] of Object.entries(condition.outputs)) {
                            links.append(anchor(stream.path, engines[engine] || engine), ' ');
                        }
                        links.append(anchor(condition.fixture,
                            bilingual('入力ERB','Input ERB') + ' L' + condition.line));
                        if (condition.replay) {
                            links.append(' ', anchor(condition.replay,bilingual('比較票','Comparison record')));
                        }
                        item.append(el('h4',label),el('pre',condition.marker),links);
                    }
                    const semantics = replay.source_semantics;
                    const links = el('p');
                    for (const [line, label] of [[semantics.byte_length_line,'STRLENS'],[semantics.utf16_length_line,'STRLENSU']]) {
                        const link = anchor(semantics.path,label + ' L' + line);
                        link.href += '#L' + line;
                        links.append(link, ' ');
                    }
                    const guide = anchor(lang === 'ja' ? 'harness/README.ja.md' : 'harness/README.md',
                        bilingual('保存観測の照合と再実行','Verify saved observations and rerun'));
                    guide.href += lang === 'ja' ? '#strlensuの境界条件' : '#strlensu-boundary-observations';
                    links.append(guide);
                    item.append(links);
                }
                const source = el('a',bilingual('比較票と原ログの参照','Comparison record and raw-log links'));
                source.href = evidenceLink(replay.source_member);
                item.append(source);
                if (replay.header_corruption) {
                    const link = el('p');
                    link.append(anchor(replay.header_corruption,
                        bilingual('ヘッダー改変試験の原票','Header modification evidence')));
                    item.append(link);
                }
                details.append(item);
            }
            const index = el('a',bilingual('観測範囲と収録ファイルのSHA-256','Observation scopes and shipped file hashes'));
            index.href = evidenceLink('evidence/boundary-observations/index.json');
            details.append(index);
            part.append(details);
        }
        part.append(el('p',lang === 'ja' ? r.plain : r.t));
        if (lang === 'ja') part.append(el('h4','日本語訳'),el('p',r.ja));
        const original = el('details'); original.append(el('summary',bilingual('英語原文と出典属性','Original English and source attributes')),
            el('p',r.t),el('p',r.status + ' · original_text_sha256: ' + r.hash + ' · derived_text_sha256: ' + r.derivedHash));
        part.append(original);
        for (const role of r.roles) {
            const p = el('p');
            const caseId = r.caseLinks[role.case];
            if (caseId) p.append(jump(1,caseId,caseId + ' (' + role.case + ')'));
            else p.append(el('code',role.case),bilingual('（要件原票の識別子。公開ケースIDとの個別対応表なし）',
                ' (requirement-source alias; no individual mapping to a public case ID)'));
            p.append(' · ' + role.field + ' · ' + role.role);
            part.append(p);
        }
        return part;
    }));
    body.append(el('h3',labels[lang].evidence),el('p',bilingual('fixture・入力・設定・環境・原出力・画像・SHA-256は、保存結果の各欄および次の資料から確認できます。',
        'Fixtures, inputs, settings, environments, original output, images, and SHA-256 values are available in the result sections and the following evidence guides.')));
    if (row.ev.length) body.append(disclosure(labels[lang].evidence,row.ev,entry => {
        const p = el('p'); p.append(anchor(lang === 'ja' ? entry.j : entry.e,entry.c)); return p;
    }));
    body.append(anchor('reference/SOURCES' + (lang === 'ja' ? '_ja' : '') + '.md',bilingual('文献の来歴・版・権利・取得上の制限','Literature provenance, versions, rights, and retrieval limits')));
    return body;
}

function normalCard(row) {
    const d = labels[lang];
    const article = el('article');
    if (section===scopedSection) {
        const scoped=playlists.scoped_acceptance;
        if (row.id==='gui-status-geometry') {
            article.append(el('h2',bilingual('GUIステータス表示の寸法と全文','GUI status geometry and complete text')),
                el('p',bilingual('計測時のエンジン','Engine used for the measurements')+' · '+row.engine_sha256),
                el('p',bilingual('GUIファイルの一致を確認した配布ソース','Distribution source matching the measured GUI files')+' · '+row.matching_host_source_zip_sha256),
                plDisclosure(bilingual('条件別の測定値','Measurements by condition'),()=>el('pre',JSON.stringify(row.measurement.observations,null,2))),
                anchor(row.evidence.path,bilingual('実窓の測定原票','Native window measurements')));
        } else if (row.suite) {
            const formal=row.suite==='regression' ? scoped.formal_comparison : null;
            const source=formal?.measured_source_zip_sha256 || (formal ? null : scoped.historical_source_zip_sha256);
            article.append(el('h2',row.suite+' · '+(formal ? bilingual('中間coreの全件実測','Full intermediate core run') : bilingual('過去の全件実測','Historical full run'))),
                el('p',row.reason[lang]),
                el('p','pyz SHA-256 '+(formal?.engine_sha256 || scoped.historical_engine_sha256)));
            if (source) article.append(el('p',bilingual('全件実測の製品ソースZIP','Source ZIP for the full run')+' · '+source));
            if (formal) article.append(el('p',Object.entries(formal.outcome_counts).map(([key,n])=>key+' '+n).join(' / ')),
                el('p',bilingual('照合した試験入力一式','Compared test inputs')+' · '+formal.test_inputs_sha256));
            article.append(anchor(formal?.ledger || scoped.historical_directory+'/'+row.suite+'.jsonl',bilingual('当時のID別原票','Original per-ID ledger')));
            if (row.suite==='regression') {
                article.append(el('p'),anchor(scoped.historical_directory+'/initial-failures.json',
                    bilingual('初回のFAIL・ERRORと当時の追試','Initial failures, errors and their follow-ups')));
                if (formal) article.append(el('p'),anchor(scoped.directory+'/core-regression-summary.json',
                    bilingual('中間coreの初回例外と受信メッセージ','Intermediate core exception and received message')));
                const pair=scoped.serial_comparison;
                if (pair) {
                    article.append(el('p'),anchor(pair.evidence.path,bilingual('同一実窓IDの直列対照','Serial comparison of the same window ID')));
                    for (const trial of pair.trials) article.append(el('p',trial.pyz_sha256+' · '+trial.outcome));
                }
                if (scoped.unmeasured_affected_formal_ids.length) article.append(el('p',
                    bilingual('影響対象のうち今回未実測','Affected IDs without a new measurement')+' · '+scoped.unmeasured_affected_formal_ids.join(', ')));
                article.append(plDisclosure(bilingual('今回の変更の影響を受ける正式ID','Formal IDs affected by this change'),
                    ()=>el('pre',scoped.affected_formal_ids.join('\n'))));
            }
        } else {
            article.append(el('h2',row.id+' · '+row.outcome),el('p',lang==='ja'?row.scope_ja:row.scope_en),
                el('p','pyz SHA-256 '+row.engine_sha256),
                el('p',bilingual('追試の製品ソースZIP','Source ZIP for this rerun')+' · '+row.source_zip_sha256),
                anchor(scoped.directory+'/results.jsonl',bilingual('今回測定した結果','Results measured in this rerun')));
            for (const ref of row.evidence) article.append(el('p'),anchor(ref.path,ref.path));
        }
        return article;
    }
    if (section === optimizedSection && row.id === 'formal-comspec-followups') {
        const {environment_followups: followups, formal_outcome_counts: initial} = playlists.optimized_replay;
        article.append(el('h2', bilingual('WindowsランチャーのComSpec追試', 'Windows launcher reruns with ComSpec')),
            el('p', bilingual('正式回帰の初回判定', 'Initial formal regression') + ' · ' +
                ['PASS', 'SKIP', 'ERROR', 'FAIL'].map(key => key + ' ' + (initial[key] ?? 0)).join(' / ')),
            el('p', bilingual('初回の隔離デスクトップにComSpecが渡らなかったため、標準のWindows ComSpecを復元し、同じソースとpyzで該当する2件を追試しました。',
                'The isolated desktop omitted ComSpec. The two affected tests were rerun on the same source and pyz with the standard Windows ComSpec restored.')));
        for (const result of Object.values(followups)) {
            const record = el('section');
            record.append(el('h3', result.test_id),
                el('p', bilingual('初回', 'Initial') + ' ' + result.initial_outcome +
                    ' / ' + bilingual('追試', 'Rerun') + ' ' + result.followup_outcome));
            if (result.followup_date) {
                record.append(el('p', bilingual('追試ログの保存時刻', 'Rerun log timestamp') + ' · ' + result.followup_date));
            }
            record.append(el('p', 'pyz SHA-256 ' + result.engine_sha256));
            const [receipt, ledger, log] = result.evidence;
            record.append(anchor(ledger.path, bilingual('初回原票の行', 'Initial ledger line') + ' ' + result.initial_ledger_line),
                ' · ', anchor(receipt.path, bilingual('追試の原票', 'Rerun receipt')));
            if (log) record.append(' · ', anchor(log.path, bilingual('テスト出力', 'Test output')));
            article.append(record);
        }
        return article;
    }
    if (section===7 || section===optimizedSection) {
        const measured = section===optimizedSection ? playlists.optimized_replay : playlists.final_replay;
        article.append(el('h2',row.title),el('p',row.id+' · PyEmuera 3.2.0'),
            el('p',lang==='ja' ? row.scope_ja : row.scope_en),
            el('code','pyz SHA-256 '+row.engine_sha256),
            el('p',bilingual('製品ソースZIP','Product source ZIP')+' · '+row.source_zip_sha256),
            plDisclosure(bilingual('測定値とチェック項目','Measurements and checks'),()=>
                el('pre',JSON.stringify(row.receipt,null,2))),
            el('p'),anchor(measured.directory+'/gui.jsonl',bilingual('GUI観測のJSONL','GUI observation ledger')));
        if (section===optimizedSection) {
            article.append(el('p'),anchor(measured.directory+'/paired-measurements.json',
                bilingual('交互計測の各試行','All alternating measurements')));
            article.append(el('p'),anchor(measured.directory+'/summary.json',
                bilingual('4再生リストの結果','Results of all four playlists')));
        }
        if (row.attachment) article.append(el('p'),anchor(measured.directory+'/'+row.attachment,
            bilingual('ホバー追試の原票・画面・差分 (ZIP)','Hover follow-up measurements, captures and patch (ZIP)')));
        return article;
    }
    const name = row.n ?? row.i ?? row.case_id ?? row.id;
    const badge = el('span',verdictLabel(verdictOf(row)));
    badge.className = 'badge';
    article.append(el('h2',name),badge);
    plCase(article,section,name);
    if (row.k) article.append(' · ' + (d.kinds[kinds.indexOf(row.k)] || row.k));
    if (section === 0) {
        article.dataset.target = typed(row.k,row.n);
        article.append(el('p',localized(row.ref.summary)),el('code',syntaxOf(row.ref)[0] || bilingual('直接呼出し構文は未確定','No direct invocation syntax established')),
            el('p',d.cases + ': ' + row.c.length));
        const detail = el('details'); detail.className = 'reference-detail';
        detail.append(el('summary',bilingual('使い方・期待結果・比較・証拠を読む','Read usage, expected effects, comparisons, and evidence')));
        detail.addEventListener('toggle', () => {
            if (detail.open && detail.children.length === 1) detail.append(renderReference(row));
        });
        article.append(detail);
        if (get('search').value.trim().toLowerCase() === row.n.toLowerCase() ||
            get('search').value.trim().toLowerCase() === typed(row.k,row.n).toLowerCase()) detail.open = true;
    } else if (section === 4) {
        article.append(el('p',d.legacy + ' · ' + row.op + ' / ' + row.cp.length));
        article.append(el('p',Object.entries(row.classes).map(([name,count]) => name + ' ' + count).join(' · ')));
        if (row.s) article.append(el('p',row.s));
        if (row.g.length) article.append(disclosure(d.gaps,row.g,code => el('p',code)));
        if (row.cp.length) article.append(disclosure(d.links,row.cp,entry => {
            const paragraph = el('p');
            paragraph.append(anchor(entry.p,entry.p));
            if (entry.view) paragraph.append(el('br'),anchor(entry.view,lang==='ja' ? 'HTMLで全文を表示' : 'Read the full artifact in HTML'));
            if (entry.m.length) paragraph.append(el('span',' › ' + entry.m.join(' › ')));
            if (entry.sha) paragraph.append(el('code',' SHA-256 ' + entry.sha));
            for (const match of entry.derived) {
                paragraph.append(el('br'),jump(1,match.case_id,match.case_id),el('code',' ' + match.pointer));
            }
            return paragraph;
        }));
        if (row.withheld?.length) article.append(disclosure(lang==='ja' ? '非公開の具体的な理由' : 'Reasons for withholding originals',row.withheld,entry => {
            const paragraph=el('p',entry.id+' · '+entry.reason+' ');
            paragraph.append(anchor(entry.view,lang==='ja' ? '個別審査' : 'Individual review'));
            return paragraph;
        }));
        showLegacy(article,row);
        article.append(jump(0,typed(row.k,row.n),d.tabs[0] + ' · ' + row.n));
    } else if (section === 3) {
        const modes = playlists ? sections[6].filter(mode=>playlists.modes[mode.id].item_ids.includes(row.id)) :
            data.supplementalModes.filter(mode => mode.work_item_ids.includes(row.id));
        article.append(disclosure(d.modes,modes,mode => {
            const item = el('article');
            item.append(el('h3',mode.case_id),el('p',verdictLabel(verdictOf(mode))));
            if (playlists) {
                const record=playlists.modes[mode.case_id];
                item.append(jump(6,mode.case_id,lang==='ja'?record.title_ja:record.title_en));
            }
            addObservations(item,nativeByCase.get(mode.case_id) || [],recoveryByCase.get(mode.case_id) || [],!playlists,savedByCase.get(mode.case_id) || []);
            return item;
        }));
    } else {
        if (section === 1 && priorityCases.has(name)) {
            const link = anchor('evidence/priority-182-readback-20261120/index.html',
                bilingual('このケースの保存証拠と照合範囲', 'Saved evidence and comparison scope for this case'));
            link.hash = name;
            article.append(link);
        }
        if (row.t?.length) article.append(disclosure(d.related,row.t,role => {
            const key = typed(role.kind,role.name);
            return jump(0,key,key);
        }));
        if (row.grammar_family_ids) {
            article.append(el('p',d.modes + ' · ' + row.case_mode_count));
            article.append(el('p',d.families + ' · ' + row.grammar_family_ids.join(', ')));
        }
        const historicalScope = section === 1 && data.historicalObservationScopes[name];
        if (historicalScope) article.append(el('p', historicalScope[lang]));
        if (section === 1) {
            const group = data.registeredCases?.[name];
            const parent = group?.case?.related_case_id;
            if (parent) {
                const reference = el('p', bilingual('元のケース ', 'Original case '));
                reference.append(jump(1, parent, parent));
                article.append(reference);
            }
            const followups = registeredFollowups.get(name);
            if (followups?.length) {
                const links = el('p', bilingual('追加観測 ', 'Follow-up observations '));
                for (const followup of followups) links.append(jump(1, followup.id, followup.id));
                article.append(links);
            }
            const registered = registeredObservations(group, lang, anchor);
            if (registered) article.append(registered);
        }
        const relatedObservation = section === 1 && data.relatedCaseObservations[name];
        if (relatedObservation) {
            const details = el('details');
            const heading = relatedObservation.cases.length
                ? bilingual('関連ケースの観測結果', 'Observations from related cases')
                : bilingual('起動条件と観測範囲', 'Launch conditions and observation scope');
            details.append(el('summary', heading),
                el('p', relatedObservation[lang]));
            if (data.acceptedStopBoundaries?.[name]) {
                details.append(el('p', bilingual('到達不能として確認した範囲', 'Accepted stop boundary')));
            }
            if (relatedObservation.cases.length) {
                const cases = el('ul');
                for (const caseId of relatedObservation.cases) {
                    const item = el('li');
                    item.append(caseEntry(caseId, 1));
                    cases.append(item);
                }
                details.append(cases);
            }
            details.append(anchor(relatedObservation.source, bilingual('比較票', 'Comparison record')));
            if (relatedObservation.scope_records) {
                const sources = el('ul');
                for (const record of relatedObservation.scope_records) {
                    const item = el('li');
                    item.append(anchor(record.path, record[lang]));
                    sources.append(item);
                }
                details.append(sources);
            }
            article.append(details);
        }
        if (section === 1 && data.verification.offline.includes(name)) {
            article.append(el('p', bilingual('保存済み出力を照合する', 'Verify the saved outputs')),
                el('pre', 'python -I harness/verify_historical_observations.py --case ' + name),
                el('p', bilingual('展開先のルートで実行します。入力と生出力のハッシュ、およびこのケースで観測した値を照合します。エンジンは起動しません。',
                    'Run from the extracted package root. This checks the input and raw output hashes and the values observed in this case without starting either engine.')));
        }
        if (section === 1 && data.verification.nativeWindows.includes(name)) {
            article.append(el('p', bilingual('本家Emueraのログを再実行して照合する（Windows）',
                    'Replay the Native Emuera log on Windows')),
                el('pre', 'python -I harness/replay_graphics232_exact.py . "path-to-Emuera1824+v24.exe" "shared-lock-dir" "new-output-dir" --case ' + name + ' --repeat 1'),
                el('p', bilingual('展開先のルートで実行します。引用符で囲まれた3箇所を、固定版Emueraの実行ファイル、既存の共有ロック用フォルダー、新しい出力先に置き換えます。本家ログを照合する手順です。',
                    'Run from the extracted package root. Replace the three quoted paths with the pinned Emuera executable, the existing shared lock directory, and a new output directory. This verifies the Native log.')));
        }
        const outputs = Object.entries(saved.runOutputs[name] || {}).filter(([, files]) => files.length);
        const recovered = row.rawEvidence;
        if (recovered) {
            const indexedOutputs = Object.values(recovered.outputs).flat();
            const onlyByteMatch = id => data.rawAssets[id].assignment === 'byte_match_only_output';
            const groups = [
                [bilingual('同一バイト列の入力コピー','Byte-match input copies'), recovered.inputs.byte_match_only],
                [bilingual('共有バッチ入力','Shared batch inputs'), recovered.inputs.shared_inputs],
                [bilingual('ケース紐付け証拠','Case-linked evidence assets'), recovered.inputs.case_linked_evidence],
                [bilingual('ケースに紐付く過去出力','Case-attributed historical outputs'), indexedOutputs.filter(id => !onlyByteMatch(id))],
                [bilingual('SHA一致の出力参照','SHA-matched output references'), indexedOutputs.filter(onlyByteMatch)],
            ];
            if (recovered.frozen_array_readback) {
                groups.push([bilingual('照合済み保存配列入力','Verified archived array input'), [recovered.frozen_array_readback.input]]);
                groups.push([bilingual('保存配列出力','Archived array outputs'), Object.values(recovered.frozen_array_readback.outputs).flat()]);
            }
            if (groups.some(([, ids]) => ids.length) || recovered.supplemental_links.length) {
                const panel = el('details');
                panel.append(el('summary', bilingual('証拠ファイル参照と入力の分類',
                    'Evidence file links and input classifications')));
                panel.append(el('p', bilingual('参照や同一入力の確認は、全条件・環境を含むシナリオ再現を意味しません。',
                    'Asset links and verified shared inputs do not establish reproduction of the full scenario and environment.')));
                if (indexedOutputs.some(onlyByteMatch)) panel.append(el('p', bilingual(
                    'SHA一致の出力参照で確認できるのはファイルの内容です。実行との対応はケース別の比較票や実行記録で確認してください。',
                    'SHA-matched output references verify content. Use the case-level comparison or run receipt for attribution.')));
                if (recovered.supplemental_links.some(link => link.collection === 'numeric-lexical-originals-20261125')) {
                    panel.append(el('p', bilingual(
                        '原入力とログは17ケースで共有しています。対象ケースの BEGIN・END と観測値を比較票で確認できます。',
                        'The original input and logs cover 17 cases. The comparison record identifies each case’s BEGIN and END markers and observed values.')));
                }
                if (recovered.supplemental_links.some(link =>
                    link.collection === 'variadic261-originals-20261113' &&
                    link.availability === 'shared_batch_marker_observations')) {
                    panel.append(el('p', bilingual(
                        '正常値の12ケースは原入力とログを共有しています。ケースごとのマーカーは索引で確認できます。',
                        'The 12 normal-value cases share the original input and logs. The case index identifies each probe marker.')));
                }
                const sharedArrayBatch = recovered.supplemental_links.some(link =>
                    link.collection === 'ARRAYMUTATION180_SHARED_BATCH');
                const charaArrayBatch = recovered.supplemental_links.some(link =>
                    link.collection === 'chara-array-invocation-161');
                const throwAssertEvidence = recovered.supplemental_links.some(link =>
                    link.collection === 'throw-stop-20261113-62' ||
                    link.collection === 'assert-command-20261113-111');
                const saveIoDeleteReadonly = recovered.supplemental_links.some(link =>
                    link.collection === 'save-io-boundaries-20261113-204');
                const initrandNarrowing = recovered.supplemental_links.some(link =>
                    link.collection === 'initrand-index-narrowing-20261113-260');
                const recoveredBatch = recovered.supplemental_links.find(
                    link => link.source === 'recovered_historical_batch_invocation');
                if (sharedArrayBatch) panel.append(el('p', bilingual(
                    'この3ケースはMUT0〜MUT17を含む共有バッチログを参照します。U0159/U0162の本家レシートは同じfixtureと本家ログを示しますが、5秒後もプロセス未終了・終了コード未観測で、後処理で終了しています。U0163は公開3.0.0のバッチ出力です。凍結原票から回収した起動情報に、使用した入力・版・引数と出力のSHA-256を記録しました。',
                    'These three cases link to shared batch logs covering MUT0–MUT17. Native receipts U0159/U0162 identify the same fixture and Native log; the process had not exited after five seconds, no exit code was observed, and cleanup terminated it. U0163 is the 3.0.0 batch output. The recovered invocation identifies the inputs, engine, arguments and output hashes.')));
                if (recoveredBatch) {
                    const guide = lang === 'ja' ? recoveredBatch.verification_path_ja : recoveredBatch.verification_path_en;
                    const route = el('p');
                    route.append(anchor(recoveredBatch.path, bilingual('PyEmuera 3.0.0の起動情報', 'PyEmuera 3.0.0 invocation')),
                        document.createTextNode(' · '),
                        anchor(guide, bilingual('再実行手順', 'Replay instructions')));
                    panel.append(route);
                }
                if (charaArrayBatch) panel.append(el('p', bilingual(
                    '4件は同じ元ERB・設定・共有バッチログを参照します。各ケースの対象マーカーはリンク先manifestに記載しています。CSVは空ディレクトリ、本家ログは2回とも同一SHA、自然終了は未観測です。Py側は公開3.0.0 Pyz SHAで固定しています。',
                    'All four cases refer to the same original ERB, configuration and shared batch logs. The linked manifest lists each case’s marker selection. CSV is an empty directory; both Native logs have the same SHA, and natural exit was not observed. The Py side is pinned to the public 3.0.0 Pyz SHA.')));
                if (throwAssertEvidence) panel.append(el('p', bilingual(
                    'THROW01はERB 3行目のTHROWで停止し、両エンジンとも診断にTHROW_MARKERを含みます。本家はGUI診断、公開3.0.0は終了コード1とE_SCRIPTのstderrで、診断形式は異なります。ASSERT02はdebug有効のASSERT 0で、本家2回同一ログと公開--debug実行がTRACE_BEFORE_ASSERT後に停止します。通常モードのPy実行は探索的で判定根拠外です。本家probe・表示cropは非公開保持で、SHA-256を各manifestに固定しています。',
                    'THROW01 stops at the THROW on ERB line 3 and both engines include THROW_MARKER in the diagnostic. The Native GUI window and the public 3.0.0 E_SCRIPT stderr differ in form. ASSERT02 compares debug-enabled ASSERT 0: two identical Native debug runs and the public --debug run stop after TRACE_BEFORE_ASSERT. The normal-mode Py run is exploratory and outside the verdict basis. Native probes and the display crop stay private with their SHA-256 pinned in each manifest.')));
                if (saveIoDeleteReadonly) panel.append(el('p', bilingual(
                    'SAVEIO204_delete_readonlyは読み込み専用save03.savへのDELDATA 3を比較します。本家2回のOSエラーログには観測runの私的saveパスが含まれるため、公開分はそのパスのみsave03.savへ置換したマスク派生で、元ログSHA-256はmanifestに保持しています。公開3.0.0はE_INTERNALのPermissionErrorで停止し、本家の自然終了は未観測です。原入力・設定・スロットのSHAは商品コミット635ec6bのmanifestに固定しています。',
                    'SAVEIO204_delete_readonly compares DELDATA 3 against a readonly save03.sav. Both Native OS-error logs embed the observing run’s private save path, so the public copies are masked derived excerpts replacing only that path with save03.sav; the original log SHA-256 values stay pinned in the manifest. The public 3.0.0 side stops with the E_INTERNAL PermissionError and the Native natural exit was not observed. The original input, setting and slot digests are pinned to product commit 635ec6b.')));
                if (initrandNarrowing) panel.append(el('p', bilingual(
                    'INITRAND260の2カードは同一のZZ260入力と両エンジンの観測を共有します。通常条件は両側で同じ仮説値を再現し、負indexでは本家がNEG AFTER以降へ進むのに対し公開3.0.0はERB 19行目のE_RANDOM_STATEで停止します。比較票はrunパスをマスクした派生で、親審査時のステータスもそのまま収録しています。製品d983a6dの再生出力は本家原ログ8f6bfe64と全文一致です。',
                    'The two INITRAND260 cards share one ZZ260 input and both-engine observations. The normal condition reproduces the same hypothesis values on both sides; at the negative index the Native run continues through NEG AFTER while public 3.0.0 stops with E_RANDOM_STATE at ERB line 19. The comparison record is republished with masked run paths and its parent-review status retained verbatim. The product replay at d983a6d reproduces the Native original log 8f6bfe64 byte-for-byte.')));
                panel.addEventListener('toggle', () => {
                    if (!panel.open || panel.dataset.populated) return;
                    panel.dataset.populated = '1';
                    for (const [title, ids] of groups) {
                        if (!ids.length) continue;
                        const group = el('details');
                        group.append(el('summary', title + ' · ' + ids.length));
                        group.addEventListener('toggle', () => {
                            if (!group.open || group.children.length > 1) return;
                            for (const id of ids) {
                                const file = data.rawAssets[id];
                                const item = el('p');
                                const role = ({
                                    shared_batch_original_ERB_U0164:bilingual('共有バッチERB入力 U0164','Shared batch ERB input U0164'),
                                    shared_batch_original_ERH:bilingual('共有バッチERH入力','Shared batch ERH input'),
                                    shared_batch_native_configuration:bilingual('本家レシート照合済み設定','Configuration checked by Native receipts'),
                                    shared_batch_native_log_U0158_MUT0_MUT17:bilingual('共有バッチ本家ログ U0158 (MUT0–MUT17)','Shared batch Native log U0158 (MUT0–MUT17)'),
                                    historical_shared_batch_pyemuera_log_U0163_MUT0_MUT17:bilingual('過去PyEmuera共有バッチログ U0163 (MUT0–MUT17)','Historical PyEmuera shared batch log U0163 (MUT0–MUT17)'),
                                    shared_batch_character_array_ERB_input:bilingual('共有文字配列fixture ERB','Shared character-array fixture ERB'),
                                    shared_batch_game_configuration:bilingual('共有文字配列設定','Shared character-array configuration'),
                                    shared_batch_native_log_CHARARRAY0_23_two_identical_runs:bilingual('共有本家ログ CHARARRAY0–23 (2回同一)','Shared Native log CHARARRAY0–23 (two identical runs)'),
                                    historical_shared_batch_pyemuera_3_0_log_CHARARRAY0_23:bilingual('過去PyEmuera 3.0.0ログ CHARARRAY0–23','Historical PyEmuera 3.0.0 log CHARARRAY0–23'),
                                    shared_game_configuration:bilingual('共有ゲーム設定','Shared game configuration'),
                                    throw01_case_fixture_ERB:bilingual('THROW01ケースERB入力','THROW01 case ERB input'),
                                    assert02_debug_case_fixture_ERB:bilingual('ASSERT02 debugケースERB入力','ASSERT02 debug case ERB input'),
                                    saveio204_delete_readonly_case_fixture_ERB:bilingual('SAVEIO204ケースERB入力','SAVEIO204 case ERB input'),
                                    initrand260_shared_case_fixture_ERB:bilingual('INITRAND260共有ケースERB入力','INITRAND260 shared case ERB input'),
                                    native_log_THROW01_single_observed_run:bilingual('本家ログ THROW01 (1回観測)','Native log THROW01 (single observed run)'),
                                    native_log_ASSERT02_debug_two_identical_runs:bilingual('本家ログ ASSERT02 debug (2回同一)','Native log ASSERT02 debug (two identical runs)'),
                                    native_debug_console_log_ASSERT02_two_identical_runs:bilingual('本家debugコンソールログ (2回同一)','Native debug console log (two identical runs)'),
                                    native_log_delete_readonly_native_01_masked_derived:bilingual('本家ログ delete_readonly native-01 (マスク派生)','Native log delete_readonly native-01 (masked derived)'),
                                    native_log_delete_readonly_native_02_masked_derived:bilingual('本家ログ delete_readonly native-02 (マスク派生)','Native log delete_readonly native-02 (masked derived)'),
                                    native_log_ZZ260_INITRAND_two_identical_runs:bilingual('本家ログ ZZ260_INITRAND (2回同一)','Native log ZZ260_INITRAND (two identical runs)'),
                                    historical_pyemuera_3_0_stdout_BEFORE_THROW:bilingual('過去PyEmuera 3.0.0 stdout BEFORE_THROW','Historical PyEmuera 3.0.0 stdout BEFORE_THROW'),
                                    historical_pyemuera_3_0_stderr_E_SCRIPT_THROW_MARKER:bilingual('過去PyEmuera 3.0.0 stderr E_SCRIPT','Historical PyEmuera 3.0.0 stderr E_SCRIPT'),
                                    historical_pyemuera_3_0_debug_stdout:bilingual('過去PyEmuera 3.0.0 debug stdout','Historical PyEmuera 3.0.0 debug stdout'),
                                    historical_pyemuera_3_0_debug_stderr_E_ASSERT:bilingual('過去PyEmuera 3.0.0 debug stderr E_ASSERT','Historical PyEmuera 3.0.0 debug stderr E_ASSERT'),
                                    exploratory_pyemuera_3_0_normal_mode_stdout:bilingual('探索的通常モードstdout (判定根拠外)','Exploratory normal-mode stdout (outside the verdict basis)'),
                                    exploratory_pyemuera_3_0_normal_mode_stderr_empty:bilingual('探索的通常モードstderr (空)','Exploratory normal-mode stderr (empty)'),
                                    historical_pyemuera_3_0_log_pre_command_snapshot:bilingual('過去PyEmuera 3.0.0ログ (コマンド前snapshot)','Historical PyEmuera 3.0.0 log (pre-command snapshot)'),
                                    historical_pyemuera_3_0_stdout_stops_at_NEG_BEFORE:bilingual('過去PyEmuera 3.0.0 stdout (NEG BEFOREで停止)','Historical PyEmuera 3.0.0 stdout (stops at NEG BEFORE)'),
                                    historical_pyemuera_3_0_stderr_E_RANDOM_STATE_line_19:bilingual('過去PyEmuera 3.0.0 stderr E_RANDOM_STATE 19行目','Historical PyEmuera 3.0.0 stderr E_RANDOM_STATE line 19'),
                                    historical_pyemuera_3_0_log:bilingual('過去PyEmuera 3.0.0ログ','Historical PyEmuera 3.0.0 log'),
                                })[file.role] || file.role;
                                item.append(anchor(file.path, file.path), el('code',
                                    ' · ' + role + ' · SHA-256 ' + file.sha256 + ' · ' + file.source));
                                if (file.archive_member) item.append(el('code', ' · ' + file.archive_member));
                                if (file.role === 'historical_native_display' || file.role === 'historical Native output crop') {
                                    const capture = el('img');
                                    capture.src = evidenceLink(file.path);
                                    capture.alt = bilingual('Emuera1824+v24の保存画面', 'Saved Emuera1824+v24 display');
                                    capture.loading = 'lazy';
                                    capture.style.display = 'block';
                                    capture.style.maxWidth = '100%';
                                    item.append(capture);
                                }
                                if (file.preview !== undefined) item.append(el('pre', file.preview));
                                group.append(item);
                            }
                        });
                        panel.append(group);
                    }
                    const savedComparisons = recovered.supplemental_links.filter(
                        link => link.source === 'saved_three_engine_observations' || link.source === 'verified_archived_launch_inputs' || link.source === 'case_bound_find_element' || link.source === 'case_bound_paired_boundary' || link.source === 'case_bound_original_observations' || link.source === 'case_bound_archived_transcripts' || link.source === 'case_bound_print_display' || link.source === 'case_bound_csv_string' || link.source === 'case_bound_historical_batch' || link.source === 'case_bound_csv_process' || link.source === 'case_bound_numeric_variadic' || link.source === 'case_bound_display_batches' || link.source === 'case_bound_operator_batches' || link.source === 'case_bound_graphics_cases' || link.source === 'case_bound_wait_and_array' || link.source === 'case_bound_grouped_graphics_bar' || link.source === 'case_bound_observation_boundary' || link.source === 'case_bound_priority_current' || link.source === 'case_bound_saved_regression' || link.source === 'case_bound_new_guard_followup' || link.source === 'case_bound_successor_boundary');
                    if (savedComparisons.length) {
                        panel.append(disclosure(
                            bilingual('保存済みの比較結果', 'Saved comparison results'),
                            savedComparisons, link => {
                                const item = el('section');
                                item.append(el('pre', link.preview),
                                    anchor(link.path, bilingual('記録元を開く', 'Open source record')),
                                    el('code', ' · SHA-256 ' + link.sha256));
                                if (link.verification_path_ja) item.append(anchor(lang === 'ja' ? link.verification_path_ja : link.verification_path_en, bilingual('照合手順', 'Verification procedure')));
                                for (const file of link.observation_files || []) {
                                    const line = el('div');
                                    line.append(anchor(file.path, file.label));
                                    item.append(line);
                                }
                                return item;
                            }));
                    }
                    const pairedReplays = recovered.supplemental_links.filter(link =>
                        link.source === 'paired_launch_replay');
                    if (pairedReplays.length) {
                        panel.append(disclosure(
                            bilingual('本家の保存観測とCLI再実行', 'Saved Native observations and CLI replay'),
                            pairedReplays, link => {
                                const item = el('section');
                                item.append(anchor(link.path, bilingual('照合記録を開く', 'Open comparison record')),
                                    el('code', ' · SHA-256 ' + link.sha256), el('pre', link.preview));
                                return item;
                            }));
                    }
                    const sharedStreams = recovered.supplemental_links.filter(link =>
                        link.availability === 'shared_cli_stream_replay');
                    if (sharedStreams.length) {
                        panel.append(disclosure(
                            bilingual('共有実行で再現したCLI出力', 'Reproduced CLI output from shared runs'),
                            sharedStreams, link => {
                                const item = el('section');
                                item.append(el('h4', link.role),
                                    anchor(link.path, bilingual('出力ファイル', 'Output file')),
                                    el('code', ' · SHA-256 ' + link.sha256),
                                    el('p', bilingual('終了コード ', 'Exit code ') + link.exit_code),
                                    el('pre', link.preview || bilingual('（出力なし）', '(Empty output)')),
                                    anchor(link.record_path, bilingual('入力・起動引数の索引', 'Input and launch index')));
                                return item;
                            }));
                    }
                    const newReplays = recovered.supplemental_links.filter(link =>
                        link.availability === 'new_engine_replay_output');
                    if (newReplays.length) {
                        panel.append(disclosure(
                            bilingual('原入力で新たに採取した実行結果', 'New runs on the original input'),
                            newReplays, link => {
                                const item = el('section');
                                item.append(anchor(link.path, link.role),
                                    el('code', ' · SHA-256 ' + link.sha256),
                                    el('pre', link.preview));
                                return item;
                            }));
                    }
                    const archivedDerived = recovered.supplemental_links.filter(link =>
                        link.availability === 'archived_derived_output');
                    if (archivedDerived.length) {
                        panel.append(disclosure(
                            bilingual('保存ログの公開用写し', 'Public copies of archived logs'),
                            archivedDerived, link => {
                                const item = el('section');
                                item.append(anchor(link.path, link.role),
                                    el('code', ' · SHA-256 ' + link.sha256),
                                    el('pre', link.preview));
                                return item;
                            }));
                    }
                    const observerFollowups = recovered.supplemental_links.filter(link =>
                        link.availability === 'corrected_observer_followup');
                    if (observerFollowups.length) {
                        panel.append(el('p', bilingual(
                            '元の試行で不足した観測について、入力条件や観測方法を調整した後続試行の結果を参照できます。',
                            'These follow-up runs adjust the input or observation method to capture what the original run could not.')));
                        panel.append(disclosure(
                            bilingual('後続試行の結果', 'Follow-up results'),
                            observerFollowups, link => {
                                const item = el('section');
                                item.append(anchor(link.path, link.role),
                                    el('code', ' · SHA-256 ' + link.sha256),
                                    ...(link.preview === undefined ? [] : [el('pre', link.preview)]));
                                if (link.is_image) {
                                    const image = el('img');
                                    const src = evidenceLink(link.path);
                                    const role = link.path.endsWith('/after-enter.png')
                                        ? bilingual('空Enter後の本家画面', 'Native screen after empty Enter')
                                        : bilingual('空Enter前の本家画面', 'Native screen before empty Enter');
                                    image.src = src;
                                    image.alt = name + ' · ' + role;
                                    image.loading = 'lazy';
                                    item.append(imageActions({id:name, type:'Emuera', role, path:link.path, src}, image));
                                }
                                return item;
                            }));
                    }
                    const executionRoutes = recovered.supplemental_links.filter(
                        link => link.source === 'portable_execution_route');
                    if (executionRoutes.length) {
                        panel.append(disclosure(
                            bilingual('照合・再実行の入口', 'Verification and replay routes'),
                            executionRoutes, link => {
                                const section = el('section');
                                const guide = lang === 'ja' ? link.verification_path_ja : link.verification_path_en;
                                section.append(anchor(guide, bilingual('照合手順', 'Verification procedure')),
                                    el('p', link.record_pointer),
                                    anchor(link.path, bilingual('ケース別索引', 'Case index')));
                                for (const ref of link.route_sources) {
                                    const line = el('p');
                                    line.append(anchor(ref.path, ref.path), el('code', ' · ' + ref.case_pointer));
                                    section.append(line);
                                }
                                return section;
                            }));
                    }
                    const otherLinks = recovered.supplemental_links.filter(link =>
                        link.source !== 'portable_execution_route' &&
                        link.source !== 'recovered_historical_batch_invocation' &&
                        link.source !== 'saved_three_engine_observations' &&
                        link.source !== 'verified_archived_launch_inputs' &&
                        link.source !== 'case_bound_find_element' &&
                        link.source !== 'case_bound_paired_boundary' &&
                        link.source !== 'case_bound_original_observations' &&
                        link.source !== 'case_bound_archived_transcripts' &&
                        link.source !== 'case_bound_print_display' &&
                        link.source !== 'case_bound_csv_string' &&
                        link.source !== 'case_bound_historical_batch' &&
                        link.source !== 'case_bound_csv_process' &&
                        link.source !== 'case_bound_numeric_variadic' &&
                        link.source !== 'case_bound_display_batches' &&
                        link.source !== 'case_bound_operator_batches' &&
                        link.source !== 'case_bound_graphics_cases' &&
                        link.source !== 'case_bound_wait_and_array' &&
                        link.source !== 'case_bound_grouped_graphics_bar' &&
                        link.source !== 'case_bound_observation_boundary' &&
                        link.source !== 'case_bound_priority_current' &&
                        link.source !== 'case_bound_saved_regression' &&
                        link.source !== 'case_bound_new_guard_followup' &&
                        link.source !== 'case_bound_successor_boundary' &&
                        !['new_engine_replay_output', 'corrected_observer_followup', 'archived_derived_output', 'shared_cli_stream_replay'].includes(link.availability));
                    if (otherLinks.length) {
                        const refs = el('details');
                        refs.append(el('summary', bilingual(
                            charaArrayBatch ? '共有バッチ範囲と照合元' : (throwAssertEvidence || saveIoDeleteReadonly || initrandNarrowing) ? '回収証拠の範囲と固定元' : 'fixture-layoutと本家実行レシート',
                            charaArrayBatch ? 'Shared batch scope and pinned source' : (throwAssertEvidence || saveIoDeleteReadonly || initrandNarrowing) ? 'Recovered evidence scope and pinned sources' : 'Fixture layout and Native run receipts')));
                        refs.addEventListener('toggle', () => {
                            if (!refs.open || refs.children.length > 1) return;
                            for (const link of otherLinks) {
                                const item = el('p');
                                if (link.path) {
                                    item.append(anchor(link.path, link.role + ' · ' + link.path),
                                        el('code', ' · SHA-256 ' + link.sha256 + ' · ' + link.source));
                                } else if (link.availability === 'py_original_input_receipt_not_included') {
                                    item.append(el('span', bilingual(
                                        'U0163の過去Py出力に対応する元入力レシートは、この参照セットに含まれません。',
                                        'The original input receipt paired with the historical U0163 Py output is not included in this reference set.')));
                                } else item.append(el('pre', JSON.stringify(link, null, 2)));
                                refs.append(item);
                            }
                        });
                        panel.append(refs);
                    }
                });
                article.append(panel);
            }
        }
        addObservations(article,nativeByCase.get(name) || [],recoveryByCase.get(name) || [],
            !outputs.length && !article.querySelector('.playlist-readback'),savedByCase.get(name) || [],[name]);
        if (outputs.length) {
            const panel = el('details');
            panel.append(el('summary', bilingual('実行ログの全文', 'Full run logs')));
            panel.append(el('p', bilingual('複数の条件を含むログがあります。このケースへの到達は、該当する値・マーカー・診断で確認してください。',
                'Some runs cover multiple conditions. Check the value, marker or diagnostic for this case to verify it was reached.')));
            for (const [engine, files] of outputs) {
                panel.append(disclosure(engine, files, file => {
                    const item = el('section');
                    item.append(anchor(file.path, file.path), el('code', ' SHA-256 ' + file.sha256),
                        el('pre', saved.texts[file.sha256]));
                    return item;
                }));
            }
            article.append(panel);
        }
    }
    return article;
}
const nativeSearch = new Map(data.native.rows.map(row => [row, JSON.stringify(row).toLowerCase() + ' ' +
    row.roles.map(role => typed(role.kind,role.name)).join(' ').toLowerCase() + ' ' +
    [...row.native,...row.py].flatMap(mode => mode.assets.map(asset => texts[asset.sha256] || '')).join('\n').toLowerCase()]));
const resultSearch = new Map(sections[5].map(row => [row, [
    row.id,
    ...(nativeByCase.get(row.id) || []).map(native => nativeSearch.get(native)),
    ...(savedByCase.get(row.id) || []).flatMap(result => [
        JSON.stringify(result.fields),
        result.roles.map(role => typed(role.kind,role.name)).join(' '),
        ...result.assets.map(asset => saved.texts[asset.sha256] || ''),
    ]),
    ...(recoveryByCase.get(row.id) || []).map(result => JSON.stringify(result.fields)),
    JSON.stringify(frozenByCase.get(row.id) || ''),
    ...(byId.get(row.id)?.t || []).map(role => typed(role.kind,role.name)),
].join(' ').toLowerCase()]));
let section = 0, matches = [], shown = 0;
const targetSearch = new Map(data.targets.map(row => [row,{
    name:row.n.toLowerCase(), typed:typed(row.k,row.n).toLowerCase(),
    related:JSON.stringify(row.ref.related).toLowerCase(),
    explanation:JSON.stringify([row.ref.summary,row.ref.syntax,row.ref.syntax_en,row.ref.usage,row.ref.parameters,row.ref.effects,row.ref.examples]).toLowerCase(),
    detail:JSON.stringify([row.r,row.c,row.ev]).toLowerCase(),
}]));
function searchRank(row, query) {
    const x = targetSearch.get(row);
    if (!x) return 6;
    if (x.name === query || x.typed === query) return 0;
    if (x.name.startsWith(query)) return 1;
    if (x.name.includes(query)) return 2;
    if (x.related.includes(query)) return 3;
    if (x.explanation.includes(query)) return 4;
    return 5;
}

function setOptions(select, options) {
    const previous = select.value;
    select.replaceChildren(...options.map(([value,text]) => {
        const option = el('option',text);
        option.value = value;
        return option;
    }));
    select.value = options.some(([value]) => value === previous) ? previous : '*';
}
function selectSection(index, term) {
    section = index;
    if (term !== undefined) get('search').value = term;
    get('kind').value = '*';
    get('verdict').value = '*';
    get('genre').value = '*';
    localize();
}
function localize(limit=30) {
    const d = labels[lang];
    document.documentElement.lang = lang;
    document.title = d.title;
    for (const id of ['title','intro','scope','more']) get(id).textContent = d[id];
    get('referenceHelp').textContent = bilingual('使い方・情報の区分・再生成方法','Usage, evidence classes, and regeneration');
    get('referenceHelp').href = '../reference/README' + (lang === 'ja' ? '.ja' : '') + '.md';
    get('glossary').textContent = bilingual('専門用語の対訳','Bilingual glossary');
    get('glossary').href = '../reference/glossary.html';
    get('arrayColorMatrix').textContent = bilingual('多次元配列・ColorMatrixの比較（15条件）','Multidimensional arrays and ColorMatrix comparison (15 conditions)');
    get('arrayColorMatrix').href = evidenceLink('evidence/array-and-colormatrix-20261201/index.html');
    get('exitConfirmation').textContent = bilingual('終了確認の本家比較', 'Native exit confirmation comparison');
    get('exitConfirmation').href = evidenceLink('evidence/version-comparison-3.2.0/exit-confirmation/README' + (lang === 'ja' ? '.ja' : '') + '.md');
    const {mainTotal,mainReadable,mainRaw,mainExcerptOnly} = saved.coverage;
    const format = number => number.toLocaleString(lang);
    get('coverage').textContent = lang === 'ja'
        ? '主シナリオ ' + format(mainReadable) + ' / ' + format(mainTotal) + ' 件で実行結果を閲覧できます。ログ本文または画面あり ' + format(mainRaw) + ' 件、観測の抜粋のみ ' + format(mainExcerptOnly) + ' 件。'
        : 'Execution results are readable for ' + format(mainReadable) + ' of ' + format(mainTotal) + ' main scenarios. ' + format(mainRaw) + ' have log text or captures, and ' + format(mainExcerptOnly) + ' have observation excerpts only.';
    if (data.frozenResults) {
        const readable = new Set([...saved.coverage.mainCaseIds, ...frozen.map(row => row.id)]);
        const followupOnly = data.scenarios.filter(row => !readable.has(row.i)
            && row.rawEvidence?.supplemental_links.some(link =>
                link.availability === 'corrected_observer_followup' && link.preview?.trim())).length;
        get('coverage').textContent = lang === 'ja'
            ? '主シナリオ ' + format(readable.size) + ' / ' + format(mainTotal)
              + ' 件で保存された結果を閲覧できます。原ログ・画面や比較票からの抜粋を含みます。'
              + (followupOnly ? ' 別の ' + format(followupOnly) + ' 件では、観測用コードを調整した後続試行の結果を閲覧できます。' : '')
            : 'Saved results are readable for ' + format(readable.size) + ' of ' + format(mainTotal)
              + ' main scenarios, including original logs, screen captures, and excerpts from comparison records.'
              + (followupOnly ? ' A further ' + format(followupOnly) + ' have readable follow-up results obtained with adjusted observation code.' : '');
    }
    get('language').textContent = lang === 'ja' ? 'English' : '日本語';
    if (playlists) get('coverage').append(' '+bilingual(
        'シナリオ・構文・補助モードでは、PyEmuera 3.1.0 と 3.2.0 の入力、出力本文、診断を比較できます。',
        'Open a scenario, grammar case or supplemental mode to compare the inputs, output text and diagnostics for PyEmuera 3.1.0 and 3.2.0.'));
    get('searchLabel').textContent = d.search;
    get('verdictLabel').textContent = d.verdict;
    get('kindText').textContent = d.kind;
    get('kindLabel').hidden = section !== 0 && section !== 4;
    get('genreText').textContent = d.genre;
    get('genreLabel').hidden = section !== 0 && section !== 4;
    get('tabs').replaceChildren(...d.tabs.map((name,i) => {
        const button = el('button',name + ' (' + sections[i].length.toLocaleString(lang) + ')');
        button.type = 'button';
        button.setAttribute('aria-pressed',String(section === i));
        button.addEventListener('click', () => selectSection(i));
        return button;
    }));
    setOptions(get('kind'),[['*',d.all],...kinds.map((kind,i) => [kind,d.kinds[i]])]);
    setOptions(get('genre'),[['*',d.all],...genreList.map(genre => [genre.id,
        (lang === 'ja' ? genre.ja : genre.en) + ' (' + (genreCounts.get(genre.id) || 0).toLocaleString(lang) + ')'])]);
    const verdicts = [...new Set(sections[section].map(verdictOf))];
    setOptions(get('verdict'),[['*',d.all],...verdicts.map(v => [v,verdictLabel(v)])]);
    search(limit,true);
    renderPin();
    syncMenuPin();
}
function search(limit=30, keepView=false) {
    const query = get('search').value.trim().toLowerCase();
    const terms = query.split(/\s+/).filter(Boolean);
    const choice = get('verdict').value, kind = get('kind').value, genre = get('genre').value;
    const matchPlaylist=playlistSearch(section,terms);
    matches = sections[section].filter(row => {
        if (choice !== '*' && verdictOf(row) !== choice) return false;
        if ((section === 0 || section === 4) && kind !== '*' && row.k !== kind) return false;
        if ((section === 0 || section === 4) && genre !== '*' && !genresOf(row).includes(genre)) return false;
        if (!terms.length) return true;
        const target = targetSearch.get(row);
        const haystack = target ? [target.typed,target.related,target.explanation,target.detail].join(' ') :
            (resultSearch.get(row) || (JSON.stringify(row) + ' ' + (row.k ? typed(row.k,row.n) : '')).toLowerCase());
        return terms.every(term => haystack.includes(term)) || matchPlaylist(row);
    });
    if (section === 0 && query) matches.sort((a,b) => searchRank(a,query)-searchRank(b,query) ||
        (a.k === 'expression_function' ? -1 : 0) - (b.k === 'expression_function' ? -1 : 0) || a.n.localeCompare(b.n));
    get('count').textContent = matches.length.toLocaleString(lang) + ' / ' + sections[section].length.toLocaleString(lang);
    get('results').replaceChildren();
    shown = 0;
    showMore(Number.isInteger(limit) ? Math.max(30,limit) : 30);
    // Keep the top of the refreshed list visible so filter changes never strand the user mid-page.
    const resultsTop = get('results').getBoundingClientRect().top;
    if (!keepView && resultsTop < stickyTop() - 1) scrollTo(0,scrollY + resultsTop - stickyTop() - 8);
}
function showMore(amount=30) {
    const render = normalCard;
    const end = Math.min(shown + (Number.isInteger(amount) ? amount : 30),matches.length);
    get('results').append(...matches.slice(shown,end).map(render));
    shown = end;
    get('more').hidden = shown >= matches.length;
}
function directDetails(parent) {
    const ancestor = parent.matches('details') ? parent : null;
    return [...parent.querySelectorAll('details')].filter(d => d.parentElement.closest('details') === ancestor);
}
function disclosureState(parent) {
    return directDetails(parent).map(d => ({open:d.open,children:d.open ? disclosureState(d) : []}));
}
function restoreDisclosures(parent,states) {
    const details=directDetails(parent);
    states.forEach((state,index) => {
        const d=details[index]; if(!d)return;
        d.open=state.open;
        if(state.open) {
            // Populate the same lazy disclosure before restoring its descendants.
            d.dispatchEvent(new Event('toggle'));
            restoreDisclosures(d,state.children);
        }
    });
}
function cardKey(card) { return card.dataset.target || card.querySelector(':scope > h2')?.textContent; }
function visibleSummaries(card) { return [...card.querySelectorAll('summary')].filter(s=>s.getBoundingClientRect().height>0); }
let lastDisclosureAnchor=null;
get('results').addEventListener('click',event=> {
    const summary=event.target.closest('summary');if(summary)lastDisclosureAnchor=summary;
});
get('language').addEventListener('click', () => {
    const cards=[...get('results').children];
    const expanded=new Map(cards.map(card=>[cardKey(card),disclosureState(card)]));
    const inViewport=element=> {const r=element.getBoundingClientRect();return r.height>0 && r.top>=0 && r.top<innerHeight;};
    const selected=lastDisclosureAnchor?.isConnected && inViewport(lastDisclosureAnchor) ? lastDisclosureAnchor :
        cards.flatMap(visibleSummaries).find(inViewport);
    const anchor=selected ? selected.closest('#results > article') :
        cards.find(card=>{const r=card.getBoundingClientRect();return r.bottom>0 && r.top<innerHeight;});
    const anchorKey=anchor && cardKey(anchor), anchorTop=(selected || anchor)?.getBoundingClientRect().top;
    const summaryIndex=selected ? visibleSummaries(anchor).indexOf(selected) : -1;
    const x=scrollX,y=scrollY,limit=shown;
    lang=lang === 'ja' ? 'en' : 'ja'; localize(limit);
    for(const card of get('results').children) {
        const state=expanded.get(cardKey(card)); if(state)restoreDisclosures(card,state);
    }
    requestAnimationFrame(()=>requestAnimationFrame(()=> {
        const current=[...get('results').children].find(card=>cardKey(card)===anchorKey);
        const point=current && (summaryIndex>=0 ? visibleSummaries(current)[summaryIndex] : current);
        scrollTo(x,point ? scrollY+point.getBoundingClientRect().top-anchorTop : y);
        lastDisclosureAnchor=point?.tagName==='SUMMARY' ? point : null;
    }));
});
get('search').addEventListener('input', search);
get('verdict').addEventListener('change', search);
get('kind').addEventListener('change', search);
get('genre').addEventListener('change', search);
get('more').addEventListener('click', showMore);
get('pinClose').addEventListener('click', () => { pinned = null; renderPin(); });
get('pinToggle').addEventListener('click', () => {
    get('pinPanel').classList.toggle('collapsed');
    renderPin();
});
get('pinLocate').addEventListener('click', () => {
    if (!pinned) return;
    relinkPin();
    if (pinned.source?.isConnected) {
        pinned.source.scrollIntoView({block:'center',behavior:'smooth'});
        return;
    }
    selectSection(5,pinned.id);
});
get('pinZoom').addEventListener('input', () => {
    get('pinImage').style.width = get('pinZoom').value + '%';
});
get('menuPin').addEventListener('click', () => {
    document.body.classList.toggle('menu-fixed');
    syncMenuPin();
});
addEventListener('resize', syncMenuPin);
try { if (localStorage.getItem('survey-menu-pinned') === '1') document.body.classList.add('menu-fixed'); }
catch (error) { /* unavailable storage simply keeps the default normal mode */ }
if (sections.length>7 && (location.hash==='#gui' || location.hash==='#gui-en')) {
    section=7;
    lang=location.hash==='#gui-en' ? 'en' : 'ja';
}
if (scopedSection>=0 && ['#scoped','#scoped-en'].includes(location.hash)) {
    section=scopedSection;
    lang=location.hash==='#scoped-en' ? 'en' : 'ja';
}
localize();
})();

