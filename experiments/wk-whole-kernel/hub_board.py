"""Keep scoped hub measurements beside, and distinct from, full-run totals."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
START, END = '<!-- WK HUB BOARD -->', '<!-- END WK HUB BOARD -->'
MEASUREMENT_LABELS = ('Scoped open boundary BusyBox:', 'Pending scoped BusyBox:',
                      'Active BusyBox ', 'Completed BusyBox ', 'Target **', 'BusyBox worklist', 'Cache bound:')
EXECUTION_START, EXECUTION_END = '<!-- WK REAL ENTRY -->', '<!-- END WK REAL ENTRY -->'
HUBS = {
    '_copy_from_user': 'P',
    'copy_from_kernel_nofault': 'V (U storage)',
    '__ebpfos_bound_apic_call_read': 'SC',
    '__ebpfos_bound_apic_call_write': 'SC',
    '__mod_zone_page_state': 'U',
    '_prb_read_valid': 'U',
}


def render(board):
    lines = [START, '| Hub | Compiled | Own body | Current blocking reason | Owner |',
             '|---|---|---|---|---|']
    for row in board['rows']:
        reason = row['reason'].replace('|', '/').replace('\n', ' ')
        lines.append(f"| `{row['function']}` | {'yes' if row['compiled'] else 'no'} | "
                     f"{row['own_body_verdict']} | {reason} | {HUBS[row['function']]} |")
    lines.extend([board['note'], END])
    return '\n'.join(lines)


def merge(text, board):
    if START in text:
        before, rest = text.split(START, 1)
        _, after = rest.split(END, 1)
        text = before.rstrip()+'\n\n'+after.lstrip()
    # The full table remains in the committed extracts and compressed summary.
    # Bound this one-page view by cause alone, retaining the mandatory categories, including explicit zero rows.
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('| Normalized cause |'):
            end = i+2
            while end < len(lines) and lines[end].startswith('|'): end += 1
            rows = lines[i+2:end]
            kept = rows[:9]
            kept += [row for row in rows[9:] if
                     row.startswith(('| dependency not compiled |', '| inline assembly: '))
                     or 'unimplemented opcode' in row]
            lines[i+2:end] = kept
            break
    text = '\n'.join(lines).rstrip()+'\n'
    first, rest = text.split('\n', 1)
    lines = (first+'\n\n'+render(board)+'\n\n'+rest.lstrip()).splitlines()
    # Join adjacent prose paragraphs if needed; keep table separation intact.
    while len(lines) > 40:
        for i in range(1, len(lines)-1):
            if (not lines[i] and lines[i-1] and lines[i+1]
                    and not lines[i-1].startswith(('#', '|', '<'))
                    and not lines[i+1].startswith(('#', '|', '<'))
                    and not lines[i-1].startswith(MEASUREMENT_LABELS)
                    and not lines[i+1].startswith(MEASUREMENT_LABELS)):
                lines[i-1:i+2] = [lines[i-1]+' '+lines[i+1]]
                break
        else: break
    return '\n'.join(lines).rstrip()+'\n'


def preserve(text):
    # A scoped BusyBox boundary is measured before full adoption. Keep its
    # separately labelled result when the unchanged full watcher reports.
    status = HERE/'STATUS.md'
    if status.exists():
        saved = status.read_text().splitlines()
        for label in ('Active BusyBox ', 'Completed BusyBox ', 'Target **', 'Scoped open boundary BusyBox:', 'Cache bound:'):
            if not any(line.startswith(label) for line in text.splitlines()):
                measured = next((line for line in saved if line.startswith(label)), None)
                if measured:
                    text = text.rstrip()+'\n\n'+measured+'\n'
    path = HERE/'hubs.json'
    text = merge(text, json.loads(path.read_text())) if path.is_file() else text
    return execution_columns(text)


def execution_columns(text):
    """Keep published RT execution and PX2 cost scope ahead of admission."""
    extract = HERE.parents[1]/'docs/history/wk-runs/wk-runtime-progress-20261015/scopes.csv'
    if not extract.is_file():return text
    if EXECUTION_START in text:
        before,rest=text.split(EXECUTION_START,1)
        _,after=rest.split(EXECUTION_END,1)
        text=before.rstrip()+'\n\n'+after.lstrip()
    with extract.open() as stream:rows=list(csv.DictReader(stream))
    lines=[EXECUTION_START,'',
        '| Scope | Running at real entry | Per-call cost against native |',
        '|---|---|---|']
    for row in rows:
        lines.append(f"| {row['scope']} | {row['entry_display']} | {row['per_call_cost_against_native']} |")
    lines += ['', 'RT: isolated replacements, peak one, separate image/cohort; instrumented graph observations, not isolated activation cost. RT full135-body set remains unadmitted:842-write transport now passes controls, but changed per-CPU layout requires source storage rebinding; earlier132 checked bodies are old-image results. Separate63 scalar fixture bodies execute together through test callers. Whole64-site patches cost10.57–11.21ms outside calls; PELT table recovery separately saves0.61–1.82ns in paired body medians. PX2 fixtures add zero real-entry credit; simultaneous scheduler replacement and plain direct-call activation remain open. [Execution/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [body costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-scheduler-cost.md), [linked-set counts/costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-linked-set.md), [latest set frontier](../../docs/history/wk-runs/wk-runtime-progress-20261015/rt-transport-progress.md).',EXECUTION_END]
    first,rest=text.split('\n',1)
    return first+'\n\n'+'\n'.join(lines)+'\n\n'+rest.lstrip()
