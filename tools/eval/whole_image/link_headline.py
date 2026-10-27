"""Keep the coordinator's link headline independent of application trial counts."""
import csv
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]

def completed_status(text, current_headline, counts, report, status):
    """Replace the completed census paragraph while preserving other lane reports."""
    link=os.path.relpath(report,status.parent)
    paragraph=(f"Latest completed census: {counts['total']:,} originals, "
        f"{counts['compiled']:,} compiled, {counts['source_admitted']:,} own-body admitted, "
        f"{counts['source_closure_complete']:,} source closures complete and "
        f"{counts['verified_linked']:,} verified bindings checked across KVM cuts. "
        "These cuts do not establish simultaneous residency or a call witness for every function. "
        f"[Counts CSV]({link}/results.csv); [tier CSV]({link}/tiers/results.csv). "
        "Missing option records stay unrecorded; no fully proven count is inferred from them.")
    if (report/'tiers/frozen.csv').exists():
        paragraph+=f" [Frozen-name CSV]({link}/tiers/frozen.csv)."
    blocks=text.strip().split('\n\n')if text.strip()else[current_headline]
    position=next((i for i,block in enumerate(blocks) if block.startswith('Whole image:')),None)
    if position is not None:blocks[position]=current_headline
    elif blocks[0].startswith('Source census complete:'):blocks.insert(1,current_headline)
    else:blocks[0]=current_headline
    blocks=[b for b in blocks if not b.startswith(('Latest completed census:','Latest census progress ('))]
    blocks.insert(blocks.index(current_headline)+1,paragraph)
    return '\n\n'.join(blocks)+'\n'

def headline(root=ROOT):
    source=root/'experiments/wk-whole-kernel/link-census/current.csv'
    with source.open()as stream:record=next(csv.DictReader(stream))
    native='unmeasured'
    table=root/record['native_source']
    if table.exists():
        with table.open()as stream:
            for row in csv.DictReader(stream):
                measured=(row.get('metric')=='whole_image_relinkable' or
                    (row.get('section')=='native_coverage' and row.get('cohort')=='canonical-20965'
                     and row.get('metric')=='complete_recorded_entry_sets'))
                if measured and row.get('value','').isdigit():native=row['value']
    suffix=' (regression under attribution)' if record.get('regression_under_attribution')=='1' else ''
    return(f"Whole image: {record['verified_ebpf_running']}/20,965 functions running in place as verified eBPF "
           f"(census {record['census_date']}); {native}/20,965 relinkable with native versions (V)"+suffix)
