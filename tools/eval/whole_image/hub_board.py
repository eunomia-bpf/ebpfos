"""Keep scoped hub measurements beside, and distinct from, full-run totals."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / 'archive/experiments/wk-whole-kernel'
START, END = '<!-- WK HUB BOARD -->', '<!-- END WK HUB BOARD -->'
MEASUREMENT_LABELS = ('Scoped open boundary BusyBox:', 'Pending scoped BusyBox:',
                      'Active BusyBox ', 'Completed BusyBox ', 'Target **', 'VFS core **', 'PX2 paired scheduler', 'BusyBox worklist', 'Cache bound:',
                      '**Verifier limit caveat:**', 'Linking:', 'EV/WK:')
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
    if board['rows'] and all(not row['compiled'] and row['own_body_verdict']=='native'
                             for row in board['rows']):
        return '\n'.join([START,board['note'],END])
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
        for label in ('Active BusyBox ', 'Completed BusyBox ', 'Target **', 'VFS core **', 'PX2 paired scheduler', 'Scoped open boundary BusyBox:',
                      'Cache bound:', '**Verifier limit caveat:**', 'Linking:', 'EV/WK:'):
            if not any(line.startswith(label) for line in text.splitlines()):
                measured = next((line for line in saved if line.startswith(label)), None)
                if measured:
                    text = text.rstrip()+'\n\n'+measured+'\n'
    path = HERE/'hubs.json'
    text = merge(text, json.loads(path.read_text())) if path.is_file() else text
    return execution_columns(text)


def execution_columns(text):
    """Keep measured links, execution and costs distinct from admission."""
    extract = HERE.parents[1]/'archive/history/wk-runs/wk-runtime-progress-20261015/scopes.csv'
    if not extract.is_file():return text
    if EXECUTION_START in text:
        before,rest=text.split(EXECUTION_START,1)
        _,after=rest.split(EXECUTION_END,1)
        text=before.rstrip()+'\n\n'+after.lstrip()
    with extract.open() as stream:rows=list(csv.DictReader(stream))
    lines=[EXECUTION_START,'',
        '| Scope | Linked in place (current accepted cohort) | Running at real entry | Per-call cost against native |',
        '|---|---|---|---|']
    for row in rows:
        linked = row.get('linked_display') or 'unmeasured'
        lines.append(f"| {row['scope']} | {linked} | {row['entry_display']} | {row['per_call_cost_against_native']} |")
    notes = list(dict.fromkeys(row.get('note', '') for row in rows if row.get('note')))
    caption = ' '.join(notes) if notes else 'Admission adds zero real-entry credit; entry observations and timing windows remain cohort-specific.'
    lines += ['', caption+' [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).',EXECUTION_END]
    first,rest=text.split('\n',1)
    return first+'\n\n'+'\n'.join(lines)+'\n\n'+rest.lstrip()
