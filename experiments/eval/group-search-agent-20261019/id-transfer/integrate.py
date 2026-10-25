"""Publish the completed CLI transfer without changing any measured decision."""
from pathlib import Path
import csv,difflib,json,statistics,sys
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
from owned_rows import replace_row,publish


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/accounting-gnu-id-current.json').read_text());assert state['phase'].startswith('complete:')and state['rc']==0
    prices=[r for r in table_rows(HERE,'application-summary')if r['boot'].startswith('priced')];assert len(prices)==3
    futures=[r for r in table_rows(HERE,'future')if r['group']=='main'and r['boot'].startswith('priced')]
    assert len(futures)==3 and sum(int(r['jobs'])for r in futures)==3072
    gains=[float(r['native_gain_percent'])for r in prices];costs=[float(r['charged_seconds'])for r in prices];credits=[float(r['projected_credit_seconds'])for r in prices]
    kept=sum(int(r['keep'])for r in prices);selected=sum(int(r['actual_proposal_jobs'])for r in futures);native=sum(int(r['actual_native_jobs'])for r in futures)
    brief=f'GNU id -G: native benefit {min(gains):.3f}–{max(gains):.3f}%, {kept}/3 keeps; future {selected} proposal/{native} native jobs; charge {min(costs):.3f}–{max(costs):.3f}s versus credit {min(credits):.3f}–{max(credits):.3f}s.'
    main_dir=ROOT/'experiments/eval/usefulness-main';source=str(HERE.relative_to(ROOT))+'/application-summary.csv'
    table(HERE,'main-intake',prices)
    rows=table_rows(main_dir,'results');fields=list(rows[0]);rows=[r for r in rows if r['application']not in ['GNU coreutils id -G','GNU tar permission paths (zero engagement)']]
    for p in prices:
        rows.append(dict(component='__x64_sys_getgroups',application='GNU coreutils id -G',proposal='existing eight-GID copy; '+p['boot'],
            gain_percent=p['native_gain_percent'],qualifying_wins=p['wins'],matched_samples=p['samples'],decision='keep'if p['keep']=='1'else'rollback',future_jobs=1024,
            charged_seconds=p['charged_seconds'],projected_credit_seconds=p['projected_credit_seconds'],scope='unmodified CLI;whole job/native+unchanged+native sibling;earlier unsuccessful target exploration charged;existing variant/name',source=source))
    rows.append(dict(component='groups_search',application='GNU tar permission paths (zero engagement)',proposal='first-group hit before original search',gain_percent='',qualifying_wins='',matched_samples='',decision='stopped: no compiled engagement',future_jobs=8,
        charged_seconds=124.961928146,projected_credit_seconds='',scope='two KVM boots;both versions load/link;38valid jobs;0compiled calls;no application/ordinary price credited',source='experiments/eval/group-search-agent-20261019/analysis.md'))
    paragraph='\n<!-- WK GNU ID TRANSFER -->\n\nThe next accounting exploration adds an unmodified GNU coreutils CLI. **'+brief+'** '
    paragraph+='All three copies retain32 matched samples,5% gain,24 qualifying wins andthe1024-job payback horizon. '
    paragraph+='Native-only shams,unchanged compiled code andunselected native siblings remain;every4097-GID stdout vector matches exactly. '
    paragraph+='The counted preflight records two actual compiled calls per selected CLI job andzero native/peer hits through the common serial-job reader. '
    paragraph+='The ordinary512-call syscall loop andcooperative selection API use the same MONOTONIC clock in separate scopes;neither isolates binding orwhole-machine pause. '
    paragraph+='[All prices/decisions](../group-search-agent-20261019/id-transfer/application-summary.csv), [actual future choices](../group-search-agent-20261019/id-transfer/future.csv), [ordinary ratios](../group-search-agent-20261019/id-transfer/ordinary-summary.csv).\n\n'
    paragraph+='An attempted first-group fast path in the already-linked groups_search loads andlinks,but38 GNU tar/permission jobs recordzero compiled entries:the native callers contain the search inline. It stops before pricing,withno benefit ornew runnable source target credited. '
    paragraph+='[Caller/counter evidence](../group-search-agent-20261019/analysis.md). The GNU id decisions carry124.962s ofthis unsuccessful exploration pluscurrent preparation/counting;the first54s is an explicitly labeled conservative filesystem bound,not an instrumented round timer. '
    paragraph+='Historical construction anduntimed authoring remain excluded/unamortized. This transfer reuses an existing getgroups proposal andadds0 linked names;it isnot evidence ofprofitable general deployment orprivate inner-helper selection necessity.\n\n<!-- END WK GNU ID TRANSFER -->\n'
    shared='experiments/eval/usefulness-main/RESULTS.md'
    import subprocess
    base=subprocess.check_output(['git','show','HEAD:'+shared],cwd=ROOT).decode();a,b='<!-- WK GNU ID TRANSFER -->','<!-- END WK GNU ID TRANSFER -->'
    def update(text):
        if a in text:
            before,rest=text.split(a,1);_,after=rest.split(b,1);return before.rstrip()+paragraph+after
        return text.rstrip()+paragraph
    target=update(base)
    # The separate published-cost intake owns only its marked section. Include
    # that owned change while preserving any unrelated live RT prose.
    live=(ROOT/shared).read_text();ca,cb='<!-- WK BROAD COST INTAKE -->','<!-- END WK BROAD COST INTAKE -->'
    if ca in base and ca in live:
        old=base[base.index(ca):base.index(cb)+len(cb)]
        new=live[live.index(ca):live.index(cb)+len(cb)]
        target=target.replace(old,new,1)
    patch=''.join(difflib.unified_diff(base.splitlines(keepends=True),target.splitlines(keepends=True),fromfile='a/'+shared,tofile='b/'+shared)).encode()
    with locked(ROOT)as phase:
        table(main_dir,'results',rows,fields)
        rq=table_rows(main_dir,'research-questions')
        for row in rq:
            if row['question']in ['agent evolution','usefulness without hooks']:
                row['answer']=row['answer'].split(' GNU coreutils transfer:',1)[0]+' GNU coreutils transfer:'+brief
                row['limit']=row['limit'].split(' Group-search limit:',1)[0]+' Group-search limit:linked symbol haszero application entries;stopped before prices;four runnable source targets unchanged. Existing GNUid variant;earlier exploration charge retained;no net profit orprivate-helper necessity claim.'
        table(main_dir,'research-questions',rq)
        path=ROOT/shared;path.write_text(update(path.read_text()))
        status=ROOT/'experiments/wk-whole-kernel/STATUS.md';text=status.read_text()
        text=text.replace('pipe caller still refuses typed mutex atPC23.','current44-root pipe cut has2closures/0newlinks.')
        anchor='**Costs and limits:**'
        sentence=f'**Latest packaged CLI:** [GNU id](../eval/group-search-agent-20261019/id-transfer/analysis.md) native {min(gains):.1f}–{max(gains):.1f}%;{kept}/3 keeps,{native} actual future jobs native. [Search target](../eval/group-search-agent-20261019/analysis.md):both versions link,0compiled calls;stopped before prices.\n\n'
        if '**Latest packaged CLI:**'in text:
            before,rest=text.split('**Latest packaged CLI:**',1);_,after=rest.split(anchor,1);text=before+sentence+anchor+after
        else:text=text.replace(anchor,sentence+anchor)
        start=text.index('**Main usefulness:**');end=text.index('**Latest packaged CLI:**',start)
        text=text[:start]+('**Main usefulness:** [Loop and all applications](../eval/usefulness-main/RESULTS.md): global memory policy35.817%,48/48 wins,kept5000;14.697s current charge/32.008s credit,61.844s bootstrap unrepaid. '
            'Packaged SQLite process loop6.754–9.213%,0/3keeps;30000 future pairs native;248.446–251.041s charge/21.673–28.905s credit. '
            'CPython accounting12.6–15.8%,0/3keeps;3072 future jobs native. Private inner-helper process selection andbroad profitable deployment remain open.\n\n')+text[end:]
        text=text.replace('latest two full corpora and one active census build <3 GB.','latest two full corpora and two owned builds <3 GB each.')
        status.write_text(text)
        submit_locked(ROOT,phase,[main_dir/'results.csv',main_dir/'research-questions.csv',status,*[p for p in HERE.rglob('*')if p.is_file()and p.suffix in {'.py','.c','.md','.csv','.json'}]],
            note='WK integrates all3 unmodifiedGNUid prices/actualfuture choices andzero-engagement search negative into main RQs/STATUS;fixed decisions/costs retained;four runnable targets/0newnames. Currentpipe cut supersedes stalePC23 line.')
    row_edits={}
    for path,prefix in [('docs/implementation.md','| WK |'),('docs/acceptance-pocs.md','| 8 |')]:
        current=(ROOT/path).read_bytes();row=next(l for l in current.decode().splitlines()if l.startswith(prefix))
        if ' GNU id transfer:'in row:row=row.split(' GNU id transfer:',1)[0].rstrip().removesuffix('|').rstrip()+' |'
        row=row.rstrip().removesuffix('|').rstrip()+' GNU id transfer:'+brief+' Search proposal:0entryhits/stopped before prices;0newtargets/names. [Data](../experiments/eval/group-search-agent-20261019/id-transfer/analysis.md). |'
        (ROOT/path).write_bytes(replace_row(current,prefix,row));row_edits[path]=(prefix,row)
    patch_path=ROOT/'.build/wk-whole-kernel/gnu-id-main.patch';patch_path.write_bytes(patch)
    (ROOT/'.build/wk-whole-kernel/gnu-id-owned-rows.json').write_text(json.dumps(row_edits))
    print(brief,flush=True)
    if '--publish'in sys.argv:
        paths=[str(p.relative_to(ROOT))for p in [main_dir/'results.csv',main_dir/'research-questions.csv']]
        patches={shared:patch}
        lesson_patch=ROOT/'.build/wk-whole-kernel/gnu-id-cost-intake-lesson.patch'
        if lesson_patch.exists():patches['docs/lessons/measurement-identity-drift.md']=lesson_patch.read_bytes()
        print(publish(ROOT,paths,row_edits,'WK completes all3 GNUid accounting prices andhonest agent decisions;0newnames. groups_search fails application engagement despite real links;folded-caller lesson/source data retained. All earlier failed target costs charged. Existing30min publication phase/foreign rows preserved.',patch_edits=patches,coalesce_pending=True),flush=True)


if __name__=='__main__':main()
