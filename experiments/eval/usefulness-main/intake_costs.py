"""Bring published U cost measurements into the five-question synthesis."""
from pathlib import Path
import csv, io, re, subprocess, sys

ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent


def main():
    pin=subprocess.check_output(['git','rev-parse',sys.argv[1]if len(sys.argv)==2 else'HEAD'],cwd=ROOT,text=True).strip()
    def source(path):
        return subprocess.check_output(['git','show',pin+':'+path],cwd=ROOT,text=True)
    def rows(path):
        return list(csv.DictReader(io.StringIO(source(path))))
    base='experiments/eval/overhead/'
    coverage=rows(base+'scale-coverage.csv')
    summary=rows(base+'scale-coverage-summary.csv')[0]
    for field,column in [('active','active'),('compiled_sampled','compiled_sampled'),('input_matched','input_matched')]:
        assert sum(int(r[column])for r in coverage)==int(summary[field])
    assert len(coverage)==int(summary['requested'])
    current=rows(base+'scale-current-coverage-summary.csv')[0]
    study=re.search(r'\*\*([\d,]+) real KVM boots and\s+([\d,]+) passing workload windows',source(base+'scale-analysis.md'))
    assert study
    boots,windows=(value.replace(',','')for value in study.groups())
    output=[dict(kind='coverage',metric=k,value=v,repeat='',native_ns='',compiled_ns='',
                 scope='source-scoped union;observed spans exclude binding jump;not all names concurrent',
                 source=base+'scale-coverage-summary.csv')for k,v in summary.items()]
    plain=[]
    for row in rows(base+'scale-arrivals/scale-workload-ratios.csv'):
        if row['observation']!='plain':continue
        plain.append(row)
        output.append(dict(kind='ordinary workload',metric=row['job'],value=row['ratio'],repeat=row['repeat'],
            native_ns=row['native_median_ns'],compiled_ns=row['compiled_median_ns'],
            scope='unobserved full workload;separate boot/copy;not body orbinding price',
            source=base+'scale-arrivals/scale-workload-ratios.csv'))
    output.extend(dict(kind='published study',metric=metric,value=value,repeat='',native_ns='',compiled_ns='',
        scope='U primary and helper diagnostics;pilots/admissions/refusals excluded;not new WK execution',
        source=base+'scale-analysis.md')for metric,value in [('KVM boots',boots),('passing windows',windows)])
    output.extend(dict(kind='current cohort',metric=k,value=v,repeat='',native_ns='',compiled_ns='',
        scope='published current cohort; separate from frozen common classes; not new WK execution',
        source=base+'scale-current-coverage-summary.csv')for k,v in current.items())
    output.append(dict(kind='published source',metric='commit',value=pin,repeat='',native_ns='',compiled_ns='',
        scope='all intake rows read from this one committed tree; live uncommitted U edits excluded',source='git commit'))
    with(HERE/'overhead-intake.csv').open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(output[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(output)
    n,d=summary['input_matched'],summary['requested']
    def span(job):
        values=[float(r['ratio'])for r in plain if r['job']==job]
        return f'{min(values):.3f}–{max(values):.3f}×'
    text=f'''<!-- WK BROAD COST INTAKE -->

U's [published broad cost study](../overhead/scale-analysis.md) answers a wider part of RQ2: **{n}/{d} functions have common observed body classes without suspension**, with {summary['compiled_sampled']} functions sampled and {summary['active']} active bindings across separate images/sets. {summary['suspended_only_matched']} additional functions have matched suspended wall spans, kept separate. Its {boots} primary/diagnostic KVM boots pass {windows} workload windows; these are U's executions, not additional WK runs or new linked names. The newest probe-free workload ratios are files {span('files')}, pipes {span('pipes')}, process creation {span('processes')} and BusyBox {span('busybox')} native. [Intake of coverage and each ordinary workload/copy](overhead-intake.csv).

The published current cohort has **{current['input_matched']}/{current['requested']} body comparisons**, {current['compiled_sampled']} sampled and {current['active']} active bindings; {current['suspended_only_matched']} suspended-only comparisons stay separate. This intake reads one committed tree `{pin[:12]}`, not the live lane's drafts.

Observed body spans exclude the entry binding jump and include tracing disturbance; ordinary workload ratios include complete application/kernel work. Joins match scalar inputs and pointer NULL state, not all mutable object contents or allocation histories. These are descriptive prices,not a causal compiler tax,isolated binding cost or application optimization. They do not replace the memory/accounting matched loop costs or the agent keep/rollback decisions. RQ2 remains incomplete.

<!-- END WK BROAD COST INTAKE -->'''
    sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
    from publication import locked,submit_locked
    with locked(ROOT)as phase:
        target=HERE/'RESULTS.md';old=target.read_text()
        start='<!-- WK BROAD COST INTAKE -->';end='<!-- END WK BROAD COST INTAKE -->'
        if start in old:
            first,last=old.index(start),old.index(end)+len(end)
            target.write_text(old[:first]+text+old[last:])
        else:
            anchor='A new [matched ordinary mprotect-path study]'
            assert anchor in old;target.write_text(old.replace(anchor,text+'\n\n'+anchor,1))
        question=HERE/'research-questions.csv'
        with question.open()as stream:reader=csv.DictReader(stream);fields=reader.fieldnames;questions=list(reader)
        item=next(r for r in questions if r['question']=='ordinary-call overhead')
        marker=';U broad published costs:'
        cost_answer=marker+f'{n}/{d} frozen common non-suspended body classes;current{current["input_matched"]}/{current["requested"]} body comparisons/{current["compiled_sampled"]} sampled/{current["active"]} active;ordinary application ratios retained separately'
        if marker in item['answer']:
            item['answer'],changed=re.subn(re.escape(marker)+r'.*?;ordinary application ratios retained separately',lambda match:cost_answer,item['answer'],count=1)
            assert changed==1,'unrecognized cost paragraph; preserve later application results'
        else:item['answer']+=cost_answer
        evidence=';experiments/eval/overhead/scale-analysis.md'
        if evidence not in item['evidence']:item['evidence']+=evidence
        limit=';observed spans exclude binding jump;mutable objects/history not equated;scoped image/set union'
        if limit not in item['limit']:item['limit']+=limit
        with question.open('w')as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(questions)
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';page=status.read_text()
        headline=f'[U body costs](../eval/overhead/scale-analysis.md):{current["input_matched"]}/{current["requested"]} current comparisons,scoped images/sets;binding unmeasured. '
        page=re.sub(r'\[U broad cost study\]\(\.\./eval/overhead/scale-analysis.md\):[^\n]*?binding unmeasured\. ', '',page)
        page=re.sub(r'\[U body costs\]\(\.\./eval/overhead/scale-analysis.md\):[^\n]*?scoped images/sets(?:;binding unmeasured)?\. ', '',page)
        assert '**Costs and limits:** 'in page
        status.write_text(page.replace('**Costs and limits:** ','**Costs and limits:** '+headline,1))
        submit_locked(ROOT,phase,[HERE/'intake_costs.py',HERE/'overhead-intake.csv',target,question,status],
            note=f'WK folds published U broad call/application prices into the five-question main result:{n}/{d}common non-suspended body classes,{summary["active"]}active across scoped sets;{boots}KVM/{windows}windows remain U executions,not additionalWKruns ornewlinks. Application/body/binding scopes andlosing ratios remain separate.')
    print(pin,summary,flush=True)


if __name__=='__main__':main()
