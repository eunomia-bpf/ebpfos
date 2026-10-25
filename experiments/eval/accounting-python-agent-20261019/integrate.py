"""Put the measured application prices beside the existing bounded loop."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).resolve().parent
MAIN=ROOT/'experiments/eval/usefulness-main'
sys.path.insert(0,str(ROOT)); from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from publication import locked,submit_locked
from owned_rows import publish


def main():
    prices=[r for r in table_rows(HERE,'application-summary') if r['boot'].startswith('priced')]
    assert len(prices)==3, 'retain all three predeclared prices'
    keeps=sum(int(r['keep']) for r in prices)
    gains=[float(r['native_gain_percent']) for r in prices]
    charges=[float(r['charged_seconds']) for r in prices]
    credits=[float(r['projected_credit_seconds']) for r in prices]
    futures=[r for r in table_rows(HERE,'future') if r['group']=='main' and r['boot'].startswith('priced')]
    selected=sum(int(r['actual_proposal_jobs']) for r in futures)
    native=sum(int(r['actual_native_jobs']) for r in futures)
    statement=(f'CPython credential client: native gain {min(gains):.3f}–{max(gains):.3f}%, '
        f'{keeps}/3 keeps; actual future jobs {selected} proposal/{native} native; '
        f'charge {min(charges):.3f}–{max(charges):.3f}s versus credit {min(credits):.3f}–{max(credits):.3f}s.')
    ordinary=[r for r in table_rows(HERE,'ordinary-summary') if r['group']=='main' and r['boot'].startswith('priced')]
    ratios=[float(r['proposal_over_native']) for r in ordinary]
    apis=[r for r in table_rows(HERE,'measurement-command-costs') if r['arm'].startswith('priced') and r['kind']=='resident_compose_select']
    api=[float(r['median_ns'])/1e6 for r in apis]
    study_cost=float(table_rows(HERE,'study-costs')[0]['measured_study_wall_lower_bound_ns'])/1e9
    begin,end='<!-- WK INTERPRETER ACCOUNTING -->','<!-- END WK INTERPRETER ACCOUNTING -->'
    block=begin+'\n\nThe [packaged-interpreter accounting transfer](../accounting-python-agent-20261019/analysis.md) tests the existing eight-GID copy graph on a new application client. **'+statement+'** '
    block+='Unmodified CPython 3.12 runs a provided credential-vector client with256 requests/job and4,097 groups, validating every full ordered vector. This is a purpose-built interpreter client,not a production authorization service,new kernel source proposal ornew linked name. Complete process/application windows include Python allocation,validation,launch andthe shared job protocol. Native Linux,unchanged compiled code andan unselected native sibling remain. All32 matched pairs percopy andfixed5%/24-win/payback gates stay unchanged.\n\n'
    block+='| Copy | Native gain | Conservative gain /5%-wins | Decision | Charged /projected credit |\n|---|---:|---:|---|---:|\n'
    for r in prices:
        block+=(f'|{r["boot"]}|{float(r["native_gain_percent"]):.3f}%|'
            f'{float(r["conservative_gain_percent"]):.3f}% /{r["wins"]}/32|'
            f'{"keep" if r["keep"]=="1" else "rollback"}|'
            f'{float(r["charged_seconds"]):.3f}s /{float(r["projected_credit_seconds"]):.3f}s|\n')
    block+=(f'\nMatched ordinary 512-call loops measure proposal/native {min(ratios):.3f}–{max(ratios):.3f}×; '
        f'warm cooperative selection API {min(api):.3f}–{max(api):.3f}ms. All application,ordinary andAPI prices use CLOCK_MONOTONIC; '
        'none isolates binding-only cost orwhole-machine pause. The one initial counter-open boot executes0 application jobs;its measured host wall andmatching-controller rebuild arecharged. Six subsequent eligible KVM boots retain the short counted preflight,three prices andtwo native-only shams. Both real graph loads freshly verify ineach compiled boot;counted serial-exec deltas check actual versions andzero native/sibling hits. Historical RT source/kernel construction anduntimed work stay excluded/unamortized;this is not net experiment profit. '
        'The same variant can be selected uniformly;this experiment does not establish that process selection isnecessary. '
        '[Prices/decisions](../accounting-python-agent-20261019/application-summary.csv),[actual futures](../accounting-python-agent-20261019/future.csv),'
        '[ordinary loops](../accounting-python-agent-20261019/ordinary-summary.csv),[selection requests](../accounting-python-agent-20261019/measurement-command-costs.csv).\n\n'+end+'\n')
    block=block.replace(end,f'Measured setup plus all complete KVM/control/future/export rounds totals {study_cost:.3f}s as a lower bound; [study costs](../accounting-python-agent-20261019/study-costs.csv) separate this from guest qualification and decision charge. Untimed authoring/reader repairs and historical construction remain excluded.\n\n'+end)
    row_edits={}
    with locked(ROOT) as phase:
        path=MAIN/'RESULTS.md'; text=path.read_text()
        if begin in text:
            before,rest=text.split(begin,1);_,after=rest.split(end,1);text=before.rstrip()+'\n\n'+block+after
        else:text=text.rstrip()+'\n\n'+block
        path.write_text(text)
        source='experiments/eval/accounting-python-agent-20261019/application-summary.csv'
        existing=[r for r in table_rows(MAIN,'results') if r['source']!=source]
        for r in prices:
            existing.append(dict(component='__x64_sys_getgroups',application='provided CPython credential client '+r['boot'],
                proposal='reuse eight-GID batch-copy graph',gain_percent=r['conservative_gain_percent'],
                qualifying_wins=r['wins'],matched_samples=32,decision='keep' if r['keep']=='1' else 'rollback',
                future_jobs=1024,charged_seconds=r['charged_seconds'],projected_credit_seconds=r['projected_credit_seconds'],
                scope='full packaged-interpreter provided-client job;native gain '+r['native_gain_percent']+'%;failed counter bootstrap charged;not new source target/name ornet profit',source=source))
        table(MAIN,'results',existing)
        questions=table_rows(MAIN,'research-questions')
        tag=' CPython accounting transfer:'
        for row in questions:
            if row['question'] in {'usefulness without hooks','agent evolution'}:
                row['answer']=row['answer'].split(tag)[0]+tag+statement
                limitation=' Provided interpreter client; existing source variant/name; no profitable keep or per-process necessity claim.'
                row['limit']=row['limit'].split(limitation)[0]+limitation
        table(MAIN,'research-questions',questions)
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md'; lines=status.read_text().splitlines()
        for i,line in enumerate(lines):
            if line.startswith('**Main usefulness:**'):
                tag=' [Interpreter transfer]('; line=line.split(tag)[0]
                lines[i]=line+f' [Interpreter transfer](../eval/accounting-python-agent-20261019/analysis.md):native{min(gains):.1f}–{max(gains):.1f}%,{keeps}/3 keeps;costs and{selected}/{native} future choices retained;provided client.'
        status.write_text('\n'.join(lines)+'\n')
        for name,prefix in [('implementation.md','| WK |'),('acceptance-pocs.md','| 8 |')]:
            path=ROOT/'docs'/name; lines=path.read_text().splitlines()
            i=next(i for i,line in enumerate(lines) if line.startswith(prefix));tag=' Interpreter transfer:'
            line=lines[i].split(tag)[0]
            if not line.endswith(' |'):line+=' |'
            line=line[:-2]+tag+statement+' [Data](../experiments/eval/accounting-python-agent-20261019/analysis.md). |'
            lines[i]=line;path.write_text('\n'.join(lines)+'\n');row_edits[str(path.relative_to(ROOT))]=(prefix,line)
        paths=[MAIN/'RESULTS.md',MAIN/'results.csv',MAIN/'research-questions.csv',status,Path(__file__)]+[
            p for p in HERE.rglob('*') if p.is_file() and p.suffix in {'.py','.csv','.md','.json'}]
        submit_locked(ROOT,phase,paths,note='WK completes measured interpreter accounting transfer. '+statement+' Fixed gates/negative controls retained;provided client,0newsource targets/names;ordinary/API scope distinct.')
    if '--publish' in sys.argv:
        commit=publish(ROOT,[],row_edits,statement+' Seven actual boots includingone initial failed control;three predeclared prices,actual futures andcosts retained. Existing native-entry/kernel checks unchanged.',coalesce_pending=True)
        print(commit,flush=True)
    else:print(statement,flush=True)


if __name__=='__main__':main()
