"""Keep the census sections of STATUS on one published measurement cohort."""

SPECIAL = {'assembly: inline asm', 'codegen: unimplemented opcode',
           'dependency not compiled'}
LABELS = {
    'native-boundary: outside original function lacks a checked native binding': 'Missing checked outside-original binding',
    'native-boundary: source ABI differs from matching-image FUNC_PROTO': 'Source/native FUNC_PROTO ABI mismatch',
    'kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage': 'Live allocation lacks kernel storage',
    'btf_prototype: native argument pointee must be scalar or a scalar-only struct': 'Native pointee restriction',
    'ownership: # must be referenced or trusted': 'Reference/trust obligation',
    'btf_prototype: arg## reference type(\'<symbol>\') size cannot be determined: -#': 'Native reference size unavailable',
    'assembly: inline asm': 'Inline asm',
    'codegen: unimplemented opcode': 'Unimplemented opcode',
    'dependency not compiled': 'Dependency not compiled',
}


def replace_line(lines, prefixes, replacement):
    matches = [i for i, line in enumerate(lines) if line.startswith(prefixes)]
    if not matches:
        lines.extend(['', replacement])
        return
    lines[matches[0]] = replacement
    for i in reversed(matches[1:]):
        del lines[i]


def refresh(body, run, snapshot, counts, classes, kinds, advances,
            first_part='functions-01.csv', cache_use=None):
    """Update only WK census prose; live-entry and usefulness sections survive."""
    lines = body.splitlines()
    c, b = counts[:2]
    pending = snapshot['counts']['pending']
    total = snapshot['counts']['total']
    link = f'open-image/{run}/delta/'
    state = 'Completed epoch' if not pending else 'Current epoch prefix'
    logic = next(r for r in kinds if r['kind'] == 'scheduler logic and initialization')
    wrappers = next(r for r in kinds if r['kind'] == 'trace-forwarding wrappers')
    summary = (
        f'[P9 epoch delta]({link}analysis.md): **{state}: '
        f'{c["common_functions"]:,}/{total:,};{c["after_compiled"]:,} compiled/'
        f'{c["after_own"]:,} own/{c["after_complete"]:,} complete loads.** '
        f'Matched compiled {c["after_compiled"]-c["before_compiled"]:+};'
        f'own +{c["newly_own_admitted"]}/−{c["own_admission_lost"]},'
        f'complete +{c["newly_complete_admitted"]}/−{c["complete_admission_lost"]};'
        f'{c["first_PC_changed"]} position changes. '
        f'Scheduler logic +{logic["own_gained"]}/−{logic["own_lost"]};'
        f'trace wrappers +{wrappers["own_gained"]}/−{wrappers["own_lost"]}. '
        f'[Losses/stops/owners]({link}regressions.csv). '
        'Recipes differ,not isolated rule effects. Same aa8331 image,4CPU/4GiB,'
        '1M budget;inherited2048 subprogram cap versus upstream256. '
        + (f'{pending:,} pending,excluded from losses.' if pending else
           'Canonical inputs unchanged;next compiler epoch uses P9 unit/verdict reuse.'))
    if cache_use is not None:
        summary += (f' [P9 load use]({link}cache-use.csv):'
                    f'{cache_use["reused_verdicts"]:,} reused/'
                    f'{cache_use["fresh_verdicts"]:,} fresh verdicts;'
                    f'{cache_use["stopped_before_load"]} stop before load.')
    replace_line(lines, ('[P9 full delta]', '[P9 epoch delta]'), summary)
    lines = [line for line in lines if not line.startswith('**Current epoch prefix:**')]

    # The old six leading causes were from a completed historical cohort while
    # the adjacent delta already described a newer prefix. Replace both label
    # and table from these exact comparison rows, including explicit zero rows.
    start = next((i for i, line in enumerate(lines)
                  if line.startswith(('[Normalized complete-object first causes]',
                                      '[Current complete-object first causes]'))), None)
    if start is not None:
        end = start + 1
        while end < len(lines) and (not lines[end] or lines[end].startswith('|')):
            end += 1
        ranked = sorted(classes, key=lambda r: (-r['functions'], r['cause']))
        chosen = {r['cause'] for r in ranked[:6]} | SPECIAL
        table = [f'[Current complete-object first causes]({link}complete-first-causes.csv),'
                 f'{c["common_functions"]-c["after_complete"]:,} measured failures;'
                 'ranked by normalized cause;idioms only a breakdown:', '',
                 '| Cause | Functions | Owner |', '|---|---:|---|']
        table.extend(f'| {LABELS.get(r["cause"],r["cause"]).replace("|", "/")} '
                     f'| {r["functions"]} | {r["owner"]} |'
                     for r in ranked if r['cause'] in chosen)
        lines[start:end] = table + ['']

    crossed = [r for r in advances
               if r['scope'] == 'BusyBox in prefix' and r['verdict'] == 'own']
    breakdown = ','.join(f'{LABELS.get(r["previous_cause"],r["previous_cause"])} '
                         f'{r["now_admitted"]}' for r in crossed) or 'none'
    busy = (f'**BusyBox:** {b["common_functions"]:,}/1,012 measured;'
            f'{b["after_compiled"]} compiled/{b["after_own"]} own/'
            f'{b["after_complete"]} complete loads,declared-native calls satisfied. '
            f'**Own +{b["newly_own_admitted"]}/−{b["own_admission_lost"]};'
            f'complete +{b["newly_complete_admitted"]}/−{b["complete_admission_lost"]}.** '
            f'Past classes: {breakdown};{b["own_cause_changed"]} cause/'
            f'{b["first_PC_changed"]} position changes. '
            f'[Each first stop]({link}{first_part});'
            f'[crossings]({link}admitted-past-class.csv). '
            '80% target810;linked counts above;entry withdrawal remains separate.')
    replace_line(lines, ('**BusyBox:**',), busy)
    return '\n'.join(lines).rstrip() + '\n'
