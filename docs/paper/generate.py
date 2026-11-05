#!/usr/bin/env python3
"""Author-support figures/tables from pinned committed records; no experiments."""
import csv
import io
import json
import re
import statistics
import subprocess
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).with_name('figures')
SNAPSHOT = 'ac191b6b54f2a4c124c7a49f73415146b20ae9ea'
MINIMAL = '5e5f4d082562f5e44739e3fec47c65e6b1e66455'
NETWORK = '9c095139d4a1cb008ce951779da48d75d66cb21d'
PERF = '6887b1da5c612702ccbfd6721894b70385de0711'
APPS = '6fb1370c62c1e4b4ad8e376c982103802436f0bb'
EXTENDED = '1661a86f6ae5f3a6f5b739d0cd04da260f900594'
NETPERF = '03f8ee2539cbe1494a3d5b5013b13c896fbd8532'
FORMAL = '79e6557723b7e0907d94d03063bd001dc7b78d22'
UC1 = '434615cd48fbe50ec8697253f8d9889e3b28e760'
UC1_LATEST = '74b39094f87815c4ef007327081f421fb38b47ca'
UC1_RESULTS = '156285c28b0c0b26455d486e25133d24e03a34a0'
REPAIRED = '2db948562082fd9dee6def9a5a60bdb6a45f9826'
RUNG3_SOURCE = '3d07fff25f846afa3c0296da8ea644f3a3f608bb'
REPLAYS = '4c7e3149861b36da8bb74416eafa8f6036aa0e74'
UC2 = 'c1834a50fe66ce4c7aa5d48aeba44fddbc9f2e16'
SOURCES = set()
plt.rcParams.update({'font.size': 10, 'svg.fonttype': 'none',
                     'svg.hashsalt': 'paper-author-support'})


def committed(revision, path):
    SOURCES.add((revision, path))
    return subprocess.check_output(['git', 'show', f'{revision}:{path}'],
                                   cwd=ROOT, text=True)


def records(revision, path):
    return list(csv.DictReader(io.StringIO(committed(revision, path))))


def write_csv(name, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with (OUT / (name + '.csv')).open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def tex(value):
    return str(value).translate(str.maketrans({
        '\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$',
        '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}',
        '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}))


def write_table(name, rows, columns, specification=None):
    lines = ['% Generated author-support data table; not manuscript prose.',
             '% Required packages: booktabs, longtable.',
             r'\providecommand{\todo}[1]{\textbf{TODO: #1}}',
             r'\begin{longtable}{' + (specification or 'l' * len(columns)) + '}',
             r'\toprule', ' & '.join(tex(label) for key, label in columns) + r' \\',
             r'\midrule']
    for row in rows:
        lines.append('% source commit ' + row['commit'] + ': ' + row['evidence_path'])
        values = []
        for key, label in columns:
            value = row.get(key, 'unknown')
            if value in ['', 'unknown']:
                values.append(r'\todo{' + tex(row.get('milestone', 'M4/M5')) + ': unmeasured}')
            else:
                values.append(tex(value))
        lines.append(' & '.join(values) + r' \\')
    lines += [r'\bottomrule', r'\end{longtable}']
    (OUT / (name + '.tex')).write_text('\n'.join(lines) + '\n')


def save(fig, name):
    fig.savefig(OUT / (name + '.svg'), bbox_inches='tight', metadata={'Date': None})
    svg = OUT / (name + '.svg')
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    fig.savefig(OUT / (name + '.pdf'), bbox_inches='tight',
                metadata={'Creator': 'Matplotlib author-support data display',
                          'CreationDate': None, 'ModDate': None})
    fig.savefig(OUT / (name + '.png'), bbox_inches='tight', dpi=150)
    plt.close(fig)


def table_plot(name, rows, columns, title, widths, footer='', wrap=None):
    wrap = wrap or [24] * len(columns)
    cells = [[textwrap.fill(str(r.get(k, 'unknown')), w,
                            break_on_hyphens=False) for (k, _), w in zip(columns, wrap)]
             for r in rows]
    counts = [max(x.count('\n') + 1 for x in row) for row in cells]
    height = max(3.0, 1.6 + sum(n * .17 + .12 for n in counts))
    fig, ax = plt.subplots(figsize=(13, height))
    ax.axis('off')
    tab = ax.table(cellText=cells, colLabels=[v for k, v in columns],
                   colWidths=widths, loc='center', cellLoc='left')
    tab.auto_set_font_size(False)
    tab.set_fontsize(8)
    for (i, j), cell in tab.get_celld().items():
        cell.set_height(.35 / height if i == 0 else (counts[i - 1] * .17 + .12) / height)
        cell.set_edgecolor('#888888')
        if i == 0:
            cell.set_facecolor('#eeeeee')
            cell.set_text_props(weight='bold')
    ax.set_title(title, pad=16)
    fig.text(.03, .01, footer, fontsize=8, wrap=True)
    save(fig, name)


def rung_data():
    result = []
    metrics = ['definitions', 'compiled', 'running_ebpf_from_boot', 'verified',
               'live_replaceable', 'native']
    for number, name, revision, path in [
        (1, 'minimal', MINIMAL, 'experiments/measure/rungs/01-minimal/2026-11-02-02.csv'),
        (2, 'network', NETWORK, 'experiments/measure/rungs/02-network/2026-11-03.csv')]:
        values = {r['metric']: r['value'] or 'unknown' for r in records(revision, path)
                  if r['record'] == 'summary' and r['path'] == 'aot'}
        row = dict(rung=number, configuration=name, **{k: values.get(k, 'unknown') for k in metrics})
        row.update(status='partial', milestone='M4', commit=revision, evidence_path=path,
                   limit='Retained matched cohort; C-definition denominator excludes assembly/aliases; shared source drafts; live count unknown.')
        result.append(row)
    for n, directory, name in [(3, '03-filesystems', 'filesystems'),
                               (4, '04-isolation', 'containers'),
                               (5, '05-bpf', 'BPF subsystem (optional)'),
                               (6, '06-full', 'full configuration (stretch)')]:
        path = 'experiments/measure/rungs/' + directory + '/config.json'
        revision=SNAPSHOT
        limit='Recipe only; no completed matching running-tier cohort selected; older build totals not promoted.'
        if n==3:
            revision=RUNG3_SOURCE
            path='experiments/aot/a3d/rung3/results.csv'
            records(revision,path)
            limit='Usable Source stage completed; backend decisions retained; preparation pending at this record. No matching AOT boot/tier/live cohort or complete compiled-function count promoted.'
        else:
            json.loads(committed(revision, path))
        result.append(dict(rung=n, configuration=name, **{k: 'unknown' for k in metrics},
                           status='open', milestone='M3' if n < 5 else 'M6',
                           commit=revision, evidence_path=path,limit=limit))
    return result


def performance_data():
    result = []
    sources = [
        ('rung1-initial', PERF, 'experiments/perf/2026-11-02-rung1/results.csv', {'baseline', 'boot'}),
        ('rung1-application-repeat', APPS, 'experiments/perf/2026-11-02-rung1/applications/results.csv', None),
        ('rung1-application-extension', EXTENDED, 'experiments/perf/2026-11-02-rung1/applications/extended-results.csv', None),
        ('rung2-network', NETPERF, 'experiments/perf/2026-11-03-rung2/results.csv', {'comparison'})]
    for cohort, revision, path, phases in sources:
        groups = {}
        for r in records(revision, path):
            if phases is not None and r.get('phase') not in phases:
                continue
            if r['image'] in ['native', 'aot']:
                groups.setdefault((r['workload'], r['image']), []).append(r)
        for workload in sorted({w for w, arm in groups}):
            native = groups.get((workload, 'native'), [])
            aot = groups.get((workload, 'aot'), [])
            n = [float(r['seconds']) for r in native]
            a = [float(r['seconds']) for r in aot]
            if not n or not a:
                continue
            ns = {r['repetition']: float(r['seconds']) for r in native}
            pairs = [float(r['seconds']) / ns[r['repetition']] for r in aot
                     if r['repetition'] in ns and ns[r['repetition']] > 0]
            nm, am = statistics.median(n), statistics.median(a)
            row = dict(cohort=cohort, workload=workload, native_n=len(n), aot_n=len(a),
                       native_median_s=f'{nm:.6g}', native_min_s=f'{min(n):.6g}', native_max_s=f'{max(n):.6g}',
                       aot_median_s=f'{am:.6g}', aot_min_s=f'{min(a):.6g}', aot_max_s=f'{max(a):.6g}',
                       ratio_of_medians=f'{am / nm:.6g}' if nm else 'unknown',
                       median_paired_ratio=f'{statistics.median(pairs):.6g}' if pairs else 'unknown',
                       nonzero_rc=sum(r['rc'] != '0' for r in native + aot),
                       commit=revision, evidence_path=path, milestone='M5',
                       limit='Full workflow wall time; separate retained cohort; shared load; min/max not confidence interval; short jobs quantized.')
            result.append(row)
    return result


def formal_data():
    path = 'formal/mapping.md'
    text = committed(FORMAL, path)
    table = text[text.index('| guarantee |'):].split('\n\n', 1)[0].splitlines()
    result = []
    for line in table[2:]:
        cells = [x.strip() for x in line.strip('|').split('|')]
        if len(cells) != 5:
            raise ValueError('Unexpected formal summary row: ' + line)
        result.append(dict(zip(['guarantee', 'theorem', 'implementation', 'test', 'gap'], cells),
                           commit=FORMAL, evidence_path=path, milestone='M7', status='partial'))
    return result


def usecase_data():
    path = 'experiments/usecases/uc1-specialized/preflight.csv'
    result = []
    for r in records(UC1, path):
        result.append(dict(usecase='UC1', operation=r['operation'], mode=r['mode'], stage='scoped preflight', rc=r['rc'],
                           executed_tier=r['tier'], verifier_errno=r['verified_error'],
                           selected_diagnostic=r['selected_witness'], peer_diagnostic=r['peer_witness'],
                           control=r['control'], publish_ns=r['publish_ns'], restore_ns=r['restore_ns'],
                           status='partial', milestone='M8', commit=UC1, evidence_path=path,
                           limit='Trusted execution only; engagement diagnostics violate specialization promise and are excluded from correctness/timing; sync engagement unproven; not final benefit.'))
    path='experiments/usecases/uc1-specialized/functional.csv'
    for r in records(UC1_RESULTS,path):
        row=dict(r)
        row.update(usecase='UC1',stage='independent functional check',executed_tier=r['tier'],
                   verifier_errno=r['verified_error'],status='partial',milestone='M8',
                   commit=UC1_RESULTS,evidence_path=path,
                   limit='Finite trusted-tier real-KVM error/effect/restore checks; selected write visible to peer; sync identity checked but selected sync engagement unproven; no final performance or proof of promises.')
        result.append(row)
    path='experiments/usecases/uc1-specialized/retirement.csv'
    for r in records(UC1_RESULTS,path):
        row=dict(r)
        row.update(usecase='UC1',operation='code retirement: '+r['observation'],mode='not-applicable',
                   stage='retirement observation',executed_tier='not-applicable',verifier_errno='not-applicable',
                   status='partial',milestone='M8',commit=UC1_RESULTS,evidence_path=path,
                   limit='Reported object-set observations; empty lists mean no reported objects in this extract; disappearance by observation is a bound, not exact retirement latency; no whole-image count.')
        result.append(row)
    path='experiments/usecases/uc2-agent-self-change/admission.csv'
    for r in records(UC2,path):
        row=dict(r)
        row.update(usecase='UC2',operation=r['target'],mode='proposal '+r['id'],stage='scoped admission',
                   executed_tier=r['tier'],status='measured',milestone='M9',commit=UC2,evidence_path=path,
                   limit='Dedicated partial image; normal load and differential-effects outcomes separate; privileged controller; admitted semantic mistakes included; partial scope isolation; no malicious-author protection or stable benefit. Unpublished timing zeros are placeholders, not latency measurements.')
        result.append(row)
    for name, revision, directory, milestone in [('UC1', UC1_LATEST, 'uc1-specialized', 'M8'),
                                                ('UC2', UC2, 'uc2-agent-self-change', 'M9')]:
        path = 'experiments/usecases/' + directory + '/plan.md'
        committed(revision, path)
        result.append(dict(usecase=name, operation='stable benefit across independent boots', mode='unknown', stage='open', rc='unknown',
                           executed_tier='unknown', verifier_errno='unknown', selected_diagnostic='unknown',
                           peer_diagnostic='unknown', control='unknown', publish_ns='unknown', restore_ns='unknown',
                           status='open', milestone=milestone, commit=revision, evidence_path=path,
                           limit='Stable beneficial optimization across independent boots not established here; finite scoped checks and UC2 admission/semantic counterexamples recorded separately; no general safety or malicious-author claim.'))
    return result


def main():
    OUT.mkdir(exist_ok=True)
    rungs = rung_data()
    write_csv('rungs', rungs)
    columns = [('rung','Rung'), ('configuration','Configuration'), ('definitions','C definitions'),
               ('compiled','Compiled'), ('running_ebpf_from_boot','Boot-image eBPF'),
               ('verified','Verified'), ('native','Native'), ('live_replaceable','Live replaceable')]
    write_table('rungs', rungs, columns)
    table_plot('rungs', rungs, columns, 'Retained AOT cohorts; unknown is not zero',
               [.04,.19,.12,.12,.14,.12,.10,.17],
               'C definitions exclude assembly and aliases. Installed image bodies are not a dynamic function-invocation count.',
               [4,23,12,12,14,12,10,17])
    path='experiments/measure/rungs/01-minimal/2026-11-03.csv'
    vals={r['metric']:r['value'] or 'unknown' for r in records(REPAIRED,path)
          if r['record']=='summary' and r['path']=='build'}
    repaired=[dict(cohort='minimal repaired Native2 compilation',**vals,commit=REPAIRED,evidence_path=path,
                   milestone='M1/M4',limit='Compilation stage only; separate source/image cohort; later AOT/export/boot/live counts unaccepted.')]
    write_csv('rung1-repaired-compilation',repaired)
    write_table('rung1-repaired-compilation',repaired,
                [('cohort','Cohort')]+[(k,k) for k in ['definitions','compiled','running_ebpf_from_boot','verified','live_replaceable','native']])
    tiers=[]
    for r in rungs[:2]:
        total=int(r['running_ebpf_from_boot']); verified=int(r['verified'])
        for tier,count in [('verified',verified),('trusted',total-verified),('native',int(r['native']))]:
            tiers.append(dict(rung=r['rung'],tier=tier,count=count,commit=r['commit'],evidence_path=r['evidence_path'],
                              limit='Safety proof covers verified tier only; trusted derived by subtraction; native C-definition count excludes assembly.'))
    write_csv('tiers',tiers)
    write_table('tiers',tiers,[('rung','Rung'),('tier','Execution tier'),('count','C definitions')])
    fig,ax=plt.subplots(figsize=(7,3.4))
    for i,r in enumerate(rungs[:2]):
        v=int(r['verified']); t=int(r['running_ebpf_from_boot'])-v
        ax.barh(i,v,color='.3',label='Verified' if i==0 else None)
        ax.barh(i,t,left=v,color='.85',hatch='///',label='Trusted' if i==0 else None)
        ax.text(v/2,i,str(v),ha='center',va='center',color='white')
        ax.text(v+t/2,i,str(t),ha='center',va='center')
    ax.set_yticks([0,1],['Minimal','Network']); ax.set_xlabel('Installed C-function definitions');ax.legend()
    ax.set_title('Safety claim restricted to verified bodies; native C bodies: zero')
    save(fig,'tiers')
    path='experiments/verifier/2026-11-02/results.csv'
    rejects=[]
    for r in records(SNAPSHOT,path):
        rejects.append(dict(rejection_class=r['class'],count=int(r['count']),commit=SNAPSHOT,evidence_path=path,
                            limit='Original Native49/AOT51 trusted cohort; not post-remediation gains; diagnostic classes not independent root causes.'))
    assert sum(r['count'] for r in rejects)==19194
    write_csv('rejections',rejects)
    write_table('rejections',rejects,[('rejection_class','Recorded rejection class'),('count','Bodies')])
    fig,ax=plt.subplots(figsize=(9,7.5))
    ax.barh([r['rejection_class'] for r in rejects][::-1],[r['count'] for r in rejects][::-1],color='.5')
    ax.set_xlabel('Trusted C-function definitions');ax.set_title('Original minimal-image rejection distribution')
    save(fig,'rejections')
    path='experiments/verifier/2026-11-02/class-results.csv'
    replays=[]
    for r in records(REPLAYS,path):
        row=dict(r)
        row.update(commit=REPLAYS,evidence_path=path,milestone='M2',
                   limit='Separate identity-matched version-transition cohorts; roots and original functions distinct; source/runtime changed; not an updated whole-image denominator or isolated patch credit.')
        replays.append(row)
    write_csv('verifier-replays',replays)
    write_table('verifier-replays',replays,[('class','Replay class'),('before_function_count','Function identities'),
                ('before_verified','Before verified'),('after_verified','After verified'),('after_trusted','After trusted'),
                ('root_count','Roots'),('after_verified_roots','Verified roots')])
    perf=performance_data();write_csv('performance',perf)
    pcols=[('cohort','Cohort'),('workload','Workload'),('native_n','Native n'),('aot_n','AOT n'),
           ('native_median_s','Native median s'),('aot_median_s','AOT median s'),
           ('ratio_of_medians','Median ratio'),('median_paired_ratio','Paired ratio')]
    write_table('performance',perf,pcols)
    selected=[r for r in perf if
              (r['cohort']=='rung1-initial' and r['workload'] in ['busybox-batch256','virtio-batch256']) or
              (r['cohort']=='rung1-application-repeat' and r['workload'] in ['busybox-batch256','virtio-batch256']) or
              (r['cohort']=='rung1-application-extension' and r['workload'] not in ['busybox-batch256','virtio-batch256']) or
              (r['cohort']=='rung2-network' and r['workload'] in ['http-bulk','http-small-batch'])]
    fig,ax=plt.subplots(figsize=(10,max(4,len(selected)*.48)))
    labels=[r['cohort']+' / '+r['workload'] for r in selected]
    ax.barh(labels[::-1],[float(r['ratio_of_medians']) for r in selected][::-1],color='.6')
    ax.axvline(1,color='black',linestyle='--');ax.set_xlabel('AOT/native ratio of median workflow wall times')
    ax.set_title('Selected workloads; cohorts kept separate; complete data in performance.csv')
    save(fig,'performance')
    path='experiments/perf/2026-11-02-rung1/view-summary.csv'
    views=[]
    for r in records(PERF,path):
        row=dict(r)
        row.update(ns_per_iteration=r['ns_per_iteration'] or 'unknown',
                   iterations=r['iterations'] or 'unknown',commit=PERF,evidence_path=path,milestone='M4/M5',
                   limit=('Separate L8b guest; selected-global-selected micro iteration includes calls/loads; modes/boots differ; no PCID or isolated-switch result.'
                          if r['kind']=='micro' else
                          'Separate read workload; one recorded read iteration, not a switch; container/control identities retained; modes/boots differ; no causal PTI inference.'))
        views.append(row)
    write_csv('view-switch',views)
    write_table('view-switch',views,[('run','Run'),('kind','Kind'),('mode','Mode'),('arm','Arm'),('container','Container'),('verdict','Verdict'),
                                     ('ns_per_iteration','ns/iteration'),('iterations','Iterations')])
    measured=[r for r in views if r['kind']=='micro' and r['ns_per_iteration']!='unknown']
    fig,ax=plt.subplots(figsize=(10,4.8))
    ax.barh([r['run']+' / '+r['mode']+' / '+r['arm'] for r in measured][::-1],
            [float(r['ns_per_iteration']) for r in measured][::-1],color='.6')
    ax.set_xscale('log');ax.set_xlabel('Median ns per recorded iteration (log scale)')
    ax.set_title('Microbenchmarks only; not isolated switch latency; PCID disabled')
    save(fig,'view-switch')
    formal=formal_data();write_csv('formal-mapping',formal)
    fcols=[('guarantee','Modeled property'),('theorem','Lean statement'),('gap','Correspondence gap')]
    write_table('formal-mapping',formal,fcols,'p{.18\\textwidth}p{.30\\textwidth}p{.45\\textwidth}')
    table_plot('formal-mapping',formal,fcols,'Conditional model guarantees and implementation gaps',
               [.20,.30,.50],'Source: formal/mapping.md; no end-to-end Linux implementation proof.',[28,42,72])
    usecases=usecase_data();write_csv('usecases',usecases)
    ucols=[('usecase','Case'),('operation','Operation'),('mode','Mode'),('executed_tier','Tier'),
           ('errno_oracles','Errno checks'),('changed_write_peer_readback','Write/peer'),
           ('actual_sync_identity','Sync identity'),('restoration_and_transfer','Restore/transfer')]
    selected=[r for r in usecases if r['stage'] in ['independent functional check','open']]
    write_table('usecases',selected,ucols)
    table_plot('usecases',selected,ucols,'Finite trusted UC1 checks; benefit outcomes still open',
               [.05,.22,.10,.08,.13,.13,.13,.16],
               'Trusted execution after verifier rejection. Sync identity is not selected-body engagement. UC2 admission/cost/bug tables separate; stable benefit open.',
               [6,30,12,10,16,16,16,18])
    uc2_tables=[
        ('uc2-admission','admission.csv',
         [('id','Case'),('target','Target'),('verify_rc','Verifier rc'),('effects_allowed','Effects allowed'),
          ('published','Published'),('tier','Tier'),('semantic_counterexample','Semantic counterexample')],
         'Dedicated partial image; privileged caller; changed body and binding rule only. Wrong-return and stale-credential mistakes admitted. Unpublished timings not measurements; no malicious-author protection.'),
        ('uc2-costs','results.csv',
         [('target','Target'),('original_median_ns','Original ns/call'),('selected_median_ns','Selected ns/call'),
          ('median_paired_ratio','Median paired ratio'),('switch_median_ns','Update ns'),
          ('proposal_active_ns','Prepared proposal-to-active ns'),('stable_speedup_established','Stable speedup')],
         'Paired repetitions within one guest, not independent boots. Prepared pipeline excludes model generation and initial setup; update surrounds actual BPF_LINK_UPDATE, separate from old L8b composite benchmark; no stable benefit established.'),
        ('uc2-bug-kinds','real-bugs/bug-kinds.csv',
         [('bug_kind','Bug/change kind'),('preserved_fixes','Preserved fixes'),('function_pairs','Function pairs'),
          ('both_sides_instruction_pairs','Both reach instructions/admit'),
          ('old_refused_new_admitted','Old refused/new admitted'),('bug_attributed_verifier_catches','Defect-attributed catches')],
         'Configured preserved snapshots; most fixed/buggy pairs share contract/import stops. No defect-selective catch established; no bug-detection rate or malice defense. No buggy body published or invoked.'),
        ('uc2-bug-boundaries','boundaries.csv',
         [('case','Existing test'),('program_type','Context'),('verifier','Verdict'),('diagnostic','Actual diagnostic'),('published','Published')],
         'Existing socket-context register/stack tests; historical scalar-load record not replayed. Refusal before publication is a bounded modeled-defect result, not arbitrary patch or malicious-author protection.')]
    cohort_tables=[(name,UC2,'experiments/usecases/uc2-agent-self-change/'+suffix,columns,limit,'M9')
                   for name,suffix,columns,limit in uc2_tables]
    for name,suffix in [('uc1-stock-summary','summary.csv'),('uc1-support-summary','support-summary.csv')]:
        cohort_tables.append((name,UC1_LATEST,'experiments/usecases/uc1-specialized/'+suffix,
                              [('operation','Operation'),('arm','Arm'),('worker','Worker'),('boots','Boots'),
                               ('median_ns','Median ns/op'),('min_ns','Minimum'),('max_ns','Maximum')],
                              'Trusted generated bodies; stock and support cohorts distinct. Boot-median summaries, not whole-kernel native/AOT coverage or a causal speedup; matched optimization baseline/assumptions remain limits.','M8'))
    cohort_tables.append(('uc1-stock-comparisons',UC1_LATEST,'experiments/usecases/uc1-specialized/comparisons.csv',
                          [('operation','Operation'),('comparison','Comparison'),('median_ratio','Median paired ratio'),
                           ('min_ratio','Minimum'),('max_ratio','Maximum'),('faster_pairs','Faster pairs'),('pairs','Pairs')],
                          'Pristine-stock cohort only; paired ratios differ from ratios of marginal medians; shared-host/order/preparation confounding. No consistent end-to-end or preparation-amortized win established.','M8'))
    for name,revision,path,columns,limit,milestone in cohort_tables:
        rows=[dict(r,commit=revision,evidence_path=path,milestone=milestone,limit=limit) for r in records(revision,path)]
        write_csv(name,rows)
        write_table(name,rows,columns)
    lines=['# Generated author-support displays','',
           '- Rebuild: `make PYTHON=/path/to/python`; requires pinned matplotlib in ../requirements.txt.',
           '- Source: committed CSVs and formal mapping, read with git show; no measurements launched.',
           '- Every numeric TeX row has a source-commit/path comment; CSVs carry the same provenance.',
           '- Unknown cells remain visible milestone TODOs; no missing value becomes zero.',
           '- Performance: separate cohorts; all raw observations retained in source; medians/min/max and paired ratios have distinct columns.',
           '- Views: micro composite iterations and separate read iterations distinguished by kind/container; chart micro only; failed preflight retained; no isolated-switch, PCID, or causal PTI claim.',
           '- Formal mapping: conditional properties; scope isolation partial; equal visible input/permitted access premises; shared interactions remain; no blanket isolation theorem or whole-kernel proof.',
           '- Use cases: UC1 trusted functional/preflight/retirement and distinct stock/support comparisons; UC2 verified admission/cost/bug tables; admitted logic mistakes retained; stable benefit not established.',
           '- PDFs/SVGs/PNGs are data displays for human review; TeX tables require author selection and typesetting.',
           '- Internal paths, commit IDs and project-specific names can identify authors: review before anonymous submission.',
           '- Supplements: repaired minimal compilation and verifier replays kept apart from running-image coverage; UC2 update costs kept apart from L8b composite iterations.',
           '- Bug model: admission checks modeled programming defects, not malicious authors; real-fix import/contract refusals are not defect-selective catches.', '', '## Pinned inputs','']
    lines += ['- `'+rev+'` — `'+path+'`' for rev,path in sorted(SOURCES)]
    (OUT/'README.md').write_text('\n'.join(lines)+'\n')
    print(f'Generated seven display families and supplementary cohort/UC2 tables; {len(perf)} performance rows; {len(formal)} formal rows; {len(usecases)} use-case rows.')


if __name__=='__main__':
    main()
