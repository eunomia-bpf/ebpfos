"""Count scope compiler deltas over the complete baseline, not selected pairs."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
from tools.common import json_lines

from report import normalize_cause_label


from scope_report import table as write


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',type=Path,required=True)
    p.add_argument('--comparison',action='append',default=[],metavar='OPTION=PAIRS.csv')
    p.add_argument('--unchanged',action='append',default=[],help='Explicit unchanged-input option, such as D')
    p.add_argument('--report',type=Path,required=True)
    a=p.parse_args();config=json.loads(a.config.read_text());source=Path(config['source_run'])
    baseline={r['function']:r for r in json_lines(source/'compilation-only.jsonl.gz') if r}
    with gzip.open(source/'source-names.gz','rt')as stream:
        originals={line.split('\t',1)[0]for line in stream if'\t'in line}
    cohorts={'originals':originals,'helpers':set(baseline)-originals}
    comparisons={option:{}for option in a.unchanged}
    for specification in a.comparison:
        option,path=specification.split('=',1)
        with Path(path).open()as stream:comparisons[option]={r['function']:r for r in csv.DictReader(stream)}
    unmatched=set().union(*(set(pairs) for pairs in comparisons.values()))-baseline.keys()-originals
    if unmatched:cohorts['unclassified']=unmatched
    rows=[]
    for option,pairs in sorted(comparisons.items()):
        disagreement=sum((pair['before_compiled']=='True')!=baseline[name]['compiled']
                         for name,pair in pairs.items() if name in baseline)
        for scope,names in cohorts.items():
            before={name:baseline.get(name,{}).get('compiled') for name in names}
            after={name:pairs[name][option+'_compiled']=='True' if name in pairs else before[name] for name in names}
            gain=sum(after[n] is True and before[n] is False for n in names)
            loss=sum(before[n] is True and after[n] is False for n in names)
            rows.append(dict(option=option,scope=scope,functions=len(names),
                before_observed=sum(v is not None for v in before.values()),after_observed=sum(v is not None for v in after.values()),
                before_compiled=sum(v is True for v in before.values()),compiled=sum(v is True for v in after.values()),
                compiler_gains=gain,compiler_losses=loss,net_compiler_gain=gain-loss,
                before_label_disagreements=disagreement,additional_pair_names=len(set(pairs)-baseline.keys()),
                admission_gain=0 if option in a.unchanged else'',admission_gain_measured=False,
                admission_delta_method='identical verifier inputs'if option in a.unchanged else'pending KVM comparison',
                default_enabled=False))
    a.report.mkdir(parents=True,exist_ok=True);write(a.report/'compiler-whole-image.csv',rows)
    counts={scope:Counter(normalize_cause_label(baseline[n].get('compiler_cause') or baseline[n].get('compiler_stage','unknown'))for n in names
                         if n in baseline and baseline[n]['compiled'] is False)for scope,names in cohorts.items()}
    total=counts['originals']+counts['helpers']
    write(a.report/'baseline-compiler-classes.csv',[dict(rank=i+1,failure_class=c,functions=n,
        originals=counts['originals'][c],helpers=counts['helpers'][c])for i,(c,n)in enumerate(total.most_common())],
          ['rank','failure_class','functions','originals','helpers'])
    print(json.dumps(rows),flush=True)
