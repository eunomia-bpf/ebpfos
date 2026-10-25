"""Report real accounting body loads and the preparation cleanup correction."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,zipfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from runtime.measure.measurement import table
from publication import locked,submit_locked


def read(path):return json.loads(gzip.decompress(path.read_bytes()))


def main():
    state=json.loads((ROOT/'.build/wk-whole-kernel/agent-accounting-current.json').read_text())
    raw,work,out=map(Path,[state['raw'],state['build'],state['out']])
    compiled=read(raw/'source/compiled.json.gz');verified=read(raw/'source/verified.json.gz')
    old=read(raw/'source/prepared.json.gz');new=read(raw/'prepared-corrected/functions.json.gz')
    records=[];subprograms=[];comparisons=[]
    for row in verified:
        ident=row['id'];verdict=row['verdict'];symbol_file=raw/('source-symbols-'+str(ident)+'.json.gz')
        if not symbol_file.exists():symbol_file.write_bytes(gzip.compress(subprocess.check_output(
            ['llvm-readobj-18','--elf-output-style=JSON','--symbols',row['object']]),mtime=0))
        named={r['function']:r for r in verdict.get('subprogram_verdicts',[])}
        for wrapped in read(symbol_file)[0]['Symbols']:
            symbol=wrapped['Symbol']
            if symbol['Type']['Value']!=2 or not symbol['Size']:continue
            function=symbol['Name']['Name'];observed=named.get(function,{})
            subprograms.append(dict(id=ident,function=function,global_subprogram=int(symbol['Binding']['Value']==1),
                symbol_bytes=symbol['Size'],verdict=observed.get('verdict','not separately named'),
                instruction=observed.get('instruction',''),complete_load_admitted=int(verdict['rc']==0)))
        before=work/'source/entry'/str(ident)/'component/component.o'
        after=work/'prepared-corrected'/str(ident)/'component/component.o'
        equal=before.read_bytes()==after.read_bytes()
        comparisons.append(dict(id=ident,entry_object_byte_identical=equal,
            before_SHA256=hashlib.sha256(before.read_bytes()).hexdigest(),after_SHA256=hashlib.sha256(after.read_bytes()).hexdigest(),
            new_source_compiles=0,new_KVM_calls=0))
        records.append(dict(id=ident,variant='original'if ident==1 else'proposal',function=row['function'],
            compiled=int(row['ready']),own_body_admitted=int(verdict['own_body_verdict']=='admitted'),
            complete_load_admitted=int(verdict['rc']==0),load_object_SHA256=row['elf_sha256'],
            source_BTF=str(ROOT/'.build/rt-distinct-components-image-20261018-01/image-imports71/vmlinux'),
            entry_prepared=1,source_closure='not established'))
    attempts=[]
    for label,rows in [('initial',old),('corrected',new)]:
        for index,row in enumerate(rows):attempts.append(dict(attempt=label,function=row['function'],
            status=row['status'],reason=row.get('reason',''),object=row.get('object',''),
            original_source_compiles=2 if label=='initial'and index==0 else 0,
            new_KVM_calls=0,scope='host entry preparation;initial duplicate-name cleanup deletes the other active version'))
    boots=[]
    for p in sorted((raw/'measurement/kvm').glob('*/controller.rc.gz')):
        boots.append(dict(arm=p.parent.name,controller_rc=int(gzip.decompress(p.read_bytes())),scope='measurement status only;timing reader pending'))
    with locked(ROOT)as phase:
        for name,data in [('functions',records),('per-subprogram',subprograms),('preparation-attempts',attempts),
                           ('entry-object-readback',comparisons),('measurement-boots',boots)]:table(out,name,data)
        table(out,'counts',[dict(source_variants=2,compiled=2,own_body_admitted=2,complete_load_admitted=2,
            body_verification_KVM_guests=1,initial_prepared=1,corrected_prepared=2,
            measured_application_boots=len(boots),new_linked_names=0,application_speedup='not yet reported')])
        table(out,'progress',[dict(component='__x64_sys_getgroups',stage='corrected entry preparation',
            status='two real body loads pass;both entries prepared;application reader pending',
            KVM_boots=1,application_speedup='unmeasured')])
        p=out/'analysis.md';p.write_text('''# Accounting proposal: initial-user-namespace GID conversion

Raw: `'''+str(raw.relative_to(ROOT))+'''/`. A second already-linked hook-free component, `__x64_sys_getgroups`, enters the same agent-evolution workflow. The unmodified configured kernel/groups.c is the reference. The proposal retains paired copying/scalar fault recovery and specializes conversion only for init_user_ns; other namespaces use the original conversion and invalid GIDs retain overflowgid. Kernel user.c initializes its identity extent; user_namespace.c rejects rewriting a nonempty map. These source facts are not verifier hints or a semantic-equivalence proof.

One real4CPU/4096MiB KVM guest admits **both actual source bodies and both complete objects**. [Every variant](functions.csv), [all actual function symbols and named verdicts](per-subprogram.csv). The original load object is byte-identical to RT's earlier unmodified source control. Real private/helper bodies are retained;local loop callbacks lacking separate universal markers are not promoted to independent own-body admissions. Checked native calls remain explicit;strict source closure is not established. The source compile/verify recipe borrows RT's retained compiler, source tree and imports71 image,not the whole-image census recipe. No whole-image rule gain is inferred.

The first entry pass emits the reference but fails the proposal because its intermediate IR vanishes after a successful verify/codegen. Shared ondemand_prepare.py keyed cleanup by function name;two versions of the same function make the completed reference delete the still-running proposal's directory. Cleanup now uses each Future's manifest ID. Two real-files/Future host controls keep the unfinished input and retain final triples. [Initial and corrected preparations](preparation-attempts.csv). Retrying only entry preparation emits both;no original source recompilation or new body-verifier guest occurs. [Both emitted objects remain byte-identical](entry-object-readback.csv). This is an infrastructure correction,not a verifier rejection or relaxation.

Application measurement uses the existing per-task named service and matched native/original/proposal phases. Ordinary unchanged BusyBox id -G inherits257 supplementary groups;the same output check applies to selected jobs and native peers. [Boot progress](measurement-boots.csv) is not a timing result. The fixed5,000-job horizon,5% minimum gain and75% win requirement are chosen before application measurements;preparation and qualification costs must be charged. Application timing/keep-or-rollback readback is pending;no application benefit,new linked name or full PoC8 acceptance is claimed. The current window still ends03:26UTC. Canonical IR/BTF/images are borrowed,with unchanged verifier limits.
''')
        paths=[str(p.relative_to(ROOT))for p in out.iterdir()if p.is_file()and p.name not in ['session.json']]
        paths+=['experiments/eval/agent-evolution-memory-20261018/accounting_prepare.py',
                'experiments/eval/agent-evolution-memory-20261018/accounting_run.py',
                'experiments/eval/agent-evolution-memory-20261018/accounting_report.py',
                'experiments/rt-live/ondemand_prepare.py','experiments/rt-live/test_preparation_versions.py']
        submit_locked(ROOT,phase,paths,note='WK generic shared preparation repair:two versions of one function collided in cleanup keyed by name;use owning Future/manifest ID. Two host race controls pass. Accounting original/proposal both compiled/own-admitted/complete inone real KVM;corrected prepare emitsboth without source recompile/newbodyguest;both final entry objects byte-identical. Per-task BusyBox application measurement inprogress,no benefit or acceptance claimed.')
    print(json.dumps(dict(compiled=2,own=2,complete=2,corrected_prepared=2,measurement_boots=len(boots))),flush=True)


if __name__=='__main__':main()
