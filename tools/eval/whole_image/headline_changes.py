"""Explain named link and witness gains/losses against published headline values."""
from collections import Counter
from functools import lru_cache
import csv
import io
import subprocess


def signature(snapshot):
    rows = snapshot['ledger']
    names = frozenset(r['function'] for r in rows)
    observed = frozenset(r['function'] for r in rows
                         if str(r['observed_compiled_entry']) in {'True', 'true', '1'})
    return names, observed


@lru_cache(maxsize=32)
def published_snapshot(root, revision):
    directory = 'archive/experiments/wk-whole-kernel/linked-coverage/'
    def read(name):
        data = subprocess.check_output(['git', 'show', revision+':'+directory+name], cwd=root)
        return list(csv.DictReader(io.StringIO(data.decode())))
    return dict(reference=revision, ledger=read('functions.csv'), sources=read('sources.csv'))


def published_history(root):
    path = 'experiments/wk-whole-kernel/linked-coverage/functions.csv'
    revisions = subprocess.check_output(
        ['git', 'log', '-20', '--format=%H', '--', path], cwd=root, text=True).splitlines()
    return [published_snapshot(str(root), revision) for revision in revisions]


def differences(before, after, withdrawals):
    old, new = signature(before), signature(after)
    previous = {r['function']: r for r in before['ledger']}
    current = {r['function']: r for r in after['ledger']}
    context = {}
    for row in withdrawals:
        context.setdefault(row['function'], []).append(row)
    result = []
    for index, metric in enumerate(['linked', 'witnessed']):
        for change, names, snapshot, records in [
                ('gained', new[index]-old[index], after, current),
                ('lost', old[index]-new[index], before, previous)]:
            # Published snapshots recorded before the rename store the work stream under the field 'lane'.
            tasks = {r['source_id']: r['lane'] for r in snapshot['sources']}
            for name in sorted(names):
                row = records[name]
                source_ids = row['evidence_sources'].split(';')
                task = ';'.join(sorted({tasks.get(source, source.split('-')[0])
                                        for source in source_ids}))
                category = 'checked evidence'
                reason = 'new checked entry receipt' if metric=='linked' else 'positive compiled-entry observation'
                check_source = ''
                if change=='lost':
                    category = 'recount'
                    reason = 'current checked entry evidence no longer retained' if metric=='linked' else 'no retained compiled-entry witness'
                    affected = [r for r in context.get(name, []) if r['source_id'] in source_ids]
                    if affected:
                        task = 'P/SC'
                        reason = ('historical source receipts withheld after entry-context tightening; '
                                  'fresh entry readmission not established')
                        check_source = ';'.join(sorted({r['withdrawal_source'] for r in affected}))
                result.append(dict(before_reference=before['reference'], after_reference=after['reference'],
                    metric=metric, change=change, function=name, category=category,
                    responsible_task=task, accounting_task='WK', reason=reason,
                    evidence_sources=';'.join(source_ids), check_source=check_source))
    return result


def recent_changes(ledger, sources, withdrawals, history, limit=4):
    current = dict(reference='current checked receipts', ledger=ledger, sources=sources)
    snapshots = [current]
    for old in history:
        if signature(old)==signature(snapshots[-1]):
            # Keep the last distinct value across identical bookkeeping refreshes.
            if len(snapshots)==1 and current['reference']=='current checked receipts':
                current['reference']=old['reference']
            continue
        snapshots.append(old)
        if len(snapshots)==limit+1:
            break
    events, rounds = [], []
    for after, before in zip(snapshots, snapshots[1:]):
        changes = differences(before, after, withdrawals)
        events.extend(changes)
        old, new = signature(before), signature(after)
        counts = Counter((r['metric'], r['change']) for r in changes)
        rounds.append(dict(before_reference=before['reference'], after_reference=after['reference'],
            before_linked=len(old[0]), after_linked=len(new[0]),
            linked_gained=counts['linked', 'gained'], linked_lost=counts['linked', 'lost'],
            before_witnessed=len(old[1]), after_witnessed=len(new[1]),
            witnesses_gained=counts['witnessed', 'gained'], witnesses_lost=counts['witnessed', 'lost']))
    grouped = Counter((r['before_reference'], r['after_reference'], r['metric'], r['category'],
                       r['responsible_task'], r['reason']) for r in events if r['change']=='lost')
    losses = [dict(before_reference=a, after_reference=b, metric=m, category=c,
                   responsible_task=l, reason=r, functions=n, accounting_task='WK')
              for (a,b,m,c,l,r),n in grouped.items()]
    return dict(rounds=rounds, events=events, losses=losses)


def status_line(changes):
    if not changes['rounds']:
        return 'Headline change: initial named baseline; no preceding published value.\n\n'
    r = changes['rounds'][0]
    gain_tasks = Counter(event['responsible_task'] for event in changes['events']
                         if event['after_reference']==r['after_reference']
                         and event['metric']=='linked' and event['change']=='gained')
    owners = ', '.join(f'{task} +{count}' for task,count in gain_tasks.items())
    text = (f"Since the last distinct value **{r['before_linked']:,}→{r['after_linked']:,}: "
            f"+{r['linked_gained']}/−{r['linked_lost']} linked; "
            f"witnesses +{r['witnesses_gained']}/−{r['witnesses_lost']}**")
    if owners:
        text += ' ('+owners+')'
    text += '. [Named changes and loss owners](linked-coverage/headline-rounds.csv).'
    # Keep recent losses visible even after subsequent gains.
    loss = next((r for r in changes['rounds'] if r['linked_lost'] or r['witnesses_lost']), None)
    if loss:
        reasons = [r for r in changes['losses'] if r['after_reference']==loss['after_reference']]
        owners = ', '.join(sorted({r['responsible_task'] for r in reasons}))
        text += (f" Recent withdrawal: {loss['before_linked']:,}→{loss['after_linked']:,}, "
                 f"−{loss['linked_lost']} links/−{loss['witnesses_lost']} witnesses; "
                 f"recount after entry checks ({owners}; WK accounting). "
                 'No runtime unlink or new verifier rejection is inferred.')
    return text+'\n\n'
