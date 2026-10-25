"""Keep the coordinator's link headline independent of application trial counts."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
def headline(root=ROOT):
    source=root/'experiments/wk-whole-kernel/link-census/current.csv'
    with source.open()as stream:record=next(csv.DictReader(stream))
    native='unmeasured'
    table=root/record['native_source']
    if table.exists():
        with table.open()as stream:
            for row in csv.DictReader(stream):
                if row.get('metric')=='whole_image_relinkable'and row.get('value','').isdigit():native=row['value']
    suffix=' (regression under attribution)' if record.get('regression_under_attribution')=='1' else ''
    return(f"Whole image: {record['verified_ebpf_running']}/20,965 functions running in place as verified eBPF "
           f"(census {record['census_date']}); {native}/20,965 relinkable with native versions (V)"+suffix)
