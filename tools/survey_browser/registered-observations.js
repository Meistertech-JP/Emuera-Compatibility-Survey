function registeredObservations(group, language, link) {
    if (!group) return null;
    const ja = language === 'ja';
    const block = document.createElement('section');
    const title = document.createElement('h3');
    title.textContent = ja ? '版別の観測と比較' : 'Observations and comparisons by version';
    block.append(title);
    function paragraph(parent, text) {
        const p = document.createElement('p');
        p.textContent = text;
        parent.append(p);
    }
    if (group.case) paragraph(block, group.case.purpose[language]);
    for (const run of group.runs) {
        const details = document.createElement('details');
        const summary = document.createElement('summary');
        summary.textContent = run.engine + ' @' + run.engine_sha256.slice(0,12) + ' · ' + run.id;
        details.append(summary);
        paragraph(details, 'SHA-256 ' + run.engine_sha256);
        paragraph(details, run.execution.environment + ' · ' + run.execution.outcome);
        for (const obs of group.observations.filter(row => row.run_id === run.id)) {
            paragraph(details, obs.id + ' · ' + obs.channel + ' · ' + obs.scope[language]);
            const pre = document.createElement('pre');
            pre.textContent = obs.status === 'observed' ? JSON.stringify(obs.value, null, 2)
                : obs.status === 'unreachable' ? (ja ? '到達不能' : 'Unreachable')
                : (ja ? '未観測' : 'Unobserved');
            details.append(pre);
        }
        for (const artifactId of new Set([...run.fixture, ...run.evidence])) {
            const artifact = group.artifacts[artifactId];
            const p = document.createElement('p');
            p.append(link(artifact.path, artifact.path), ' · ' + artifact.sha256);
            details.append(p);
        }
        block.append(details);
    }
    const verdicts = ja ? {matched: '一致', different: '差異', insufficient: '比較に必要な観測なし'}
        : {matched: 'Match', different: 'Difference', insufficient: 'Insufficient observation'};
    for (const row of group.comparisons) {
        paragraph(block, verdicts[row.verdict] + ' · ' + row.scope[language] + ' · '
            + row.observations.join(' / ') + ' · ' + row.requirement_ids.join(', '));
    }
    return block;
}
