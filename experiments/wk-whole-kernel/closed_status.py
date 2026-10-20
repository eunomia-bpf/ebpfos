"""One-page report for compiled callees on the canonical stock image."""
from pathlib import Path


def page(summary, identity, limit=False):
    def cell(value):
        return str(value).replace('|', '/').replace('\n', ' ')

    run = Path(summary['raw']).name
    text = '# Whole-image compiler batch\n\n'
    if limit:
        text += f'**Diagnostic only: {summary["measured"]}/20,965 measured; full census pending.**\n\n'
    text += (f'Compiled **{summary["compiled"]}/20,965**; own-body admitted '
             f'**{summary["admitted"]}/20,965**; closure-complete '
             f'**{summary["closure_complete"]}/20,965**. '
             'All-eBPF boot/BusyBox untested.\n\n')
    inputs = identity['input']
    text += (f'Canonical LLVM 18.1.3 IR `{inputs["linked-ir.bc"][:12]}`, '
             f'source BTF `{inputs["vmlinux.btf"][:12]}`; canonical Linux '
             f'`2d3e88d9f` KVM image `{inputs["image.bzImage"][:12]}`, '
             'batch leaves limits unchanged. Its pinned source has a 2,048-subprogram '
             'cap versus upstream v7.1.8\'s 256; these are canonical-image '
             'measurements, not upstream-stock admission. Callees retain compiled global bodies and BTF '
             'prototypes; compiler-kept static helpers are checked in caller context. '
             'Load-only entries are never executed.\n\n')
    changes = summary.get('gradient_delta')
    if changes:
        text += 'Delta versus `' + Path(summary['previous']).name + '`: ' + '; '.join(
            f'{name} {change["net"]:+d} ({change["gained"]} gained/{change["lost"]} lost)'
            for name, change in changes.items()) + '. Combined compiler changes.\n\n'
    else:
        text += 'No matched completed-run delta available.\n\n'
    text += '| First failure cause | Functions | Owner | Up to three examples |\n|---|---:|---|---|\n'
    # The input is the complete cause ranking. Do not reserve slots for zero
    # categories or move a smaller cluster ahead of a larger measured one.
    for cluster in summary['clusters'][:20]:
        examples = ', '.join('`' + cell(name) + '`' for name in cluster['examples'][:3])
        text += f'| {cell(cluster["cause"])} | {cluster["functions"]} | {cell(cluster["owner"])} | {examples} |\n'
    text += (f'\nClosure-complete is the conjunction of admission over every recorded '
             f'callee, including auxiliary bodies; unavailable bodies and unresolved calls '
             f'block closure. Compiler/link stops and missing body verdicts remain distinct '
             f'from verifier rejections. M2 idiom crossings, instruction counts, raw messages '
             f'and first failing instructions: `{summary["raw"]}/per-function.jsonl.gz`. '
             f'[Analysis/CSV](../../docs/history/wk-runs/{run}.md).\n\n'
             'Rerun and follow compiler changes: '
             '`python3 experiments/wk-whole-kernel/run.py --jobs 16 --load-jobs 8 '
             '--guest-jobs 4 --batch-size 32 --watch`.\n')
    return text
