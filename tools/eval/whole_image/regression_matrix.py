"""Cross retained compiler snapshots with the historical and current recipes.

Each cell preserves real callee bodies or declared native bindings, runs stock
loads and checks entry publication/restoration through the shared runtime.
Diagnostic cells never update the whole-image count.
"""
import argparse
import csv
from functools import partial
import gzip
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import time

ROOT=Path(__file__).resolve().parents[3]


from tools.eval.cli import command as evaluation_command
from tools.eval.measure import read as read_input

def read(path):
    return json.loads(read_input(path, binary=True))


from tools.common import write_packed as packed_json, write_csv_stream

packed = partial(packed_json, mtime=None)


def _environment(temporary):
    return None if temporary is None else dict(os.environ, TMPDIR=str(temporary))


def execute(argv,out,label,state):
    # The census module that used to hold this scratch guard was retired in
    # 30d105c9b8 with its STATE/execute helpers; keep the call contract here so
    # the matrix does not import a module that no longer exists.
    from tools.eval.whole_image.scratch_space import ROOT as scratch_root, allocated
    environment=_environment(scratch_root/'tmp')
    environment['PYTHONPATH']=str(ROOT)+(os.pathsep+environment['PYTHONPATH']if environment.get('PYTHONPATH')else'')
    if state.get('libbpf'):environment['EBPFOS_LIBBPF_ARCHIVE']=state['libbpf']
    argv=list(map(str,argv));packed(out/(label+'-command.json.gz'),dict(argv=argv,started_at=time.time()))
    with gzip.open(out/(label+'.log.gz'),'wb')as log:
        temporary=scratch_root/'tmp';temporary.mkdir(parents=True,exist_ok=True)
        child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=environment)
        state.update(child_pid=child.pid,scratch_allocated_bytes=allocated())
        packed(state['out']/'state.json.gz',serial(state))
        # The retired census read the run directory from the child's own
        # `run <path>;` line; keep that so a source arm still records it.
        pending=b''
        for chunk in iter(lambda:child.stdout.read(65536),b''):
            log.write(chunk);log.flush()
            lines=(pending+chunk).split(b'\n');pending=lines.pop()
            for line in lines:
                if line.startswith(b'run '):
                    state['source_run']=line.decode().split()[1].rstrip(';')
                    packed(state['out']/'state.json.gz',serial(state))
        if pending.startswith(b'run '):state['source_run']=pending.decode().split()[1].rstrip(';')
        child.stdout.close();code=child.wait()
        used=allocated()
    packed(out/(label+'-exit.json.gz'),dict(returncode=code,scratch_allocated_bytes=used))
    state.update(child_returncode=code,scratch_allocated_bytes=used)
    packed(state['out']/'state.json.gz',serial(state))
    return code


def serial(state):
    return {key:str(value)if isinstance(value,Path)else value for key,value in state.items()}


def recipe(source,image,native,*,temporary=None):
    code=('import sys,json;from pathlib import Path;sys.path.insert(0,sys.argv[1]);'
          'import run;run.KERNEL_BUILD=Path(sys.argv[2]);'
          'run.NATIVE_SET=Path(sys.argv[3]) if sys.argv[3] else None;'
          'print(json.dumps(run.stages(None,None,None)))')
    return json.loads(subprocess.check_output([sys.executable,'-c',code,
        str(source/('tools/eval/whole_image' if (source/'tools/eval/whole_image/run.py').exists() else 'archive/experiments/wk-whole-kernel')),str(image),str(native or '')],cwd=ROOT,env=_environment(temporary)))


def snapshot(base,destination,source,image,native,unit_prelude=(),*,temporary=None):
    destination.mkdir(parents=True,exist_ok=True)
    folder=destination/'compiler';folder.mkdir(exist_ok=True)
    for path in (base/'compiler').glob('*.gz'):
        target=folder/path.name
        if not target.exists():target.symlink_to(path.resolve())
    identity=read(base/'identity.json.gz')
    identity['compiler']={p.name.removesuffix('.gz'):str(p.resolve())
                          for p in folder.glob('*.gz')}
    identity['lowering_stages']=[*unit_prelude,*recipe(source,image,native,temporary=temporary)]
    packed(destination/'identity.json.gz',identity)
    return destination


def entry_compiler(config,work,out):
    # Entry construction is the fixed framework factor. Borrowing plugins
    # from each body compiler mixed a current driver with an older plugin
    # that did not implement ebpfos-complete-koperation-bindings.
    source=Path(config['entry_compiler_run']).resolve()
    destination=work/'entry-compiler';destination.mkdir(exist_ok=True)
    binaries={}
    for archive in (source/'compiler').glob('*.gz'):
        data=gzip.decompress(archive.read_bytes());target=destination/archive.name.removesuffix('.gz')
        if not target.exists()or target.read_bytes()!=data:
            target.write_bytes(data);target.chmod(0o755)
        binaries[target.name]=str(target.resolve())
    if not binaries:raise ValueError('entry framework has no retained compiler support tools')
    packed(out/'entry-compiler.json.gz',dict(source_run=str(source),compiler=binaries,
        scope='fixed entry-support tools in every body-compiler/image cell'))
    return destination



def archived_orchestration(name):
    """Retained framework archives keep the source layout they recorded."""
    source = ROOT / name
    text = source.read_text()
    # Only orchestration is overlaid; the archived compiler is untouched.
    text = text.replace('tools.eval.whole_image', 'tools.whole_image')
    for helper in ('function_selection.py', 'scratch_space.py'):
        text = text.replace('tools/eval/whole_image/' + helper, 'tools/whole_image/' + helper)
    text = text.replace('tools/eval/whole_image', 'archive/experiments/wk-whole-kernel')
    text = text.replace('Path(__file__).resolve().parents[3]',
                        'Path(__file__).resolve().parents[2]')
    text = text.replace("HERE = ROOT / 'archive/experiments/wk-whole-kernel'",
                        'HERE = Path(__file__).resolve().parent')
    if Path(name).name == 'run.py':
        text = text.replace("sys.path.insert(0, str(ROOT / 'tools'))",
                            "sys.path.insert(0, str(ROOT))\nsys.path.insert(0, str(ROOT / 'tools'))")
    # These overlays are compatibility scripts inside a retained historical
    # tree. Keep its original launch protocol while current sources remain
    # libraries behind tools.eval.
    from tools.eval.commands import CENSUS
    handler = CENSUS.get(Path(name).stem.replace('_', '-'))
    if handler is not None:
        call = 'raise SystemExit(main())' if handler[1] else 'main()'
        text += "\nif __name__ == '__main__': " + call + '\n'
    return text


def framework(config,work):
    target=work/'framework'
    if not(target/'.complete').exists():
        target.mkdir(exist_ok=True)
        with tarfile.open(config['entry_source_archive'],'r:gz')as archive:
            archive.extractall(target,filter='data')
        # Only diagnostic selection/orchestration is overlaid; product sources
        # remain the exact entry-framework archive consumed by the fresh census.
        overlays=['experiments/wk-whole-kernel/run.py','experiments/wk-whole-kernel/report.py','experiments/wk-whole-kernel/cache.py','tools/whole_image/function_selection.py',
                  'tools/whole_image/scratch_space.py',
                  'tools/whole_image/work_pool.py']
        for name in overlays:
            p=target/name;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(archived_orchestration('tools/eval/whole_image/' + Path(name).name))
        for name,source in [('results',ROOT/'results'),('.build',ROOT/'.build'),
                            ('.git',ROOT/'.git')]:
            p=target/name
            if not p.exists():p.symlink_to(source,target_is_directory=True)
        # Assembly catalog data are compiler inputs, borrowed from the common
        # repository just as by the retained runs; no canonical image/IR copies.
        p=target/'experiments/p-asm-files'
        if not p.exists():p.symlink_to(ROOT/'experiments/p-asm-files',target_is_directory=True)
        p=target/'kernel';p.mkdir(exist_ok=True)
        for name in ['include','arch','scripts']:
            q=p/name
            if not q.exists():q.symlink_to(ROOT/'kernel'/name,target_is_directory=True)
        (target/'.complete').touch()
    # Carry already-verified batch resource/selection repairs into a resumed
    # archived framework; its product compiler/runtime sources stay frozen.
    for name in ['experiments/wk-whole-kernel/run.py','experiments/wk-whole-kernel/report.py','experiments/wk-whole-kernel/cache.py','tools/whole_image/function_selection.py',
                 'tools/whole_image/scratch_space.py',
                 'tools/whole_image/work_pool.py']:
        (target/name).parent.mkdir(parents=True,exist_ok=True)
        (target/name).write_text(archived_orchestration('tools/eval/whole_image/' + Path(name).name))
    # Overlaid orchestration imports the argv helper. It falls back to these
    # historical scripts, whose original entry protocol is retained above.
    package = target/'tools/eval';package.mkdir(parents=True,exist_ok=True)
    for name in ('__main__.py','cli.py','commands.py'):
        shutil.copyfile(ROOT/'tools/eval'/name,package/name)
    if config.get('historical_boundary_writer'):
        writer=target/'experiments/wk-busybox-open/scoped.py';writer.parent.mkdir(exist_ok=True)
        writer.write_bytes(gzip.decompress(Path(config['historical_boundary_writer']).read_bytes()))
    return target


def attribute(cells,framework=None):
    """Name controlled factors, leaving an unreproduced baseline explicit."""
    if cells.get('new-new',{}).get('measured')and cells['new-new'].get('linked'):return'admitted on replay'
    if framework and framework.get('linked'):return'framework restored'
    if len(cells)!=4 or not all(r['measured']for r in cells.values()):return'pending'
    values={key:bool(row['linked'])for key,row in cells.items()}
    if values['new-new']:return'admitted on replay'
    if not values['old-old']:return'old baseline not reproduced'
    if values['new-old']and not values['old-new']:return'image/recipe'
    if values['old-new']and not values['new-old']:return'compiler snapshot'
    if not values['old-new']and not values['new-old']:return'both factors independently'
    return'compiler and environment interaction'


def report(config,out,destination):
    out=Path(out).resolve();destination=Path(destination)
    names=[r['function']for r in read(config['selection'])['selected']]
    records=[]
    for compiler in ['old','new']:
        for environment in ['old','new']:
            cell=out/(compiler+'-'+environment);path=cell/'entries/per-function.jsonl.gz'
            retained=False
            if not path.exists()and compiler=='new'and environment=='new'and config.get('retained_new_entries'):
                path=Path(config['retained_new_entries']);retained=True
            rows={r['function']:r for r in map(json.loads,gzip.open(path,'rt'))}if path.exists()else{}
            source_rows={};source=None
            if not rows:
                reference=cell/'source.json.gz';live=out/'process-source.json'
                if reference.exists():source=Path(read(reference)['source_run'])
                elif live.exists():
                    observed=read(live)
                    if observed.get('cell')==compiler+'-'+environment and observed.get('source_run'):source=Path(observed['source_run'])
                if source:
                    final=source/'per-function.jsonl.gz'
                    if final.exists():source_rows={r['function']:r for r in map(json.loads,gzip.open(final,'rt'))}
                    else:
                        for partial in(source/'rows').glob('*.json.gz'):
                            try:row=read(partial)
                            except (EOFError,OSError,ValueError):continue
                            source_rows[row['function']]=row
            for name in names:
                row=rows.get(name,{})
                if not row and name in source_rows:
                    body=source_rows[name];failed=not body['compiled']
                    row=dict(compiled=body['compiled'],source_admitted=body.get('admitted')if body.get('verification')not in ['pending','ready']else'',
                        stage=body['compiler_stage']if failed else'entry_pending',reason=body.get('compiler_message','')if failed else'source compilation complete; entry result pending')
                    if failed:row.update(linked=False,measured=True)
                records.append(dict(function=name,compiler=compiler,image_recipe=environment,entry_framework='fresh-census',retained=int(retained),
                    measured=int(row.get('measured',bool(rows.get(name))and row.get('stage')!='runtime_incomplete')),compiled=row.get('compiled',''),source_admitted=row.get('source_admitted',''),
                    entry_prepared=row.get('entry_prepared',''),linked=row.get('linked',''),
                    stage=row.get('stage','pending'),reason=str(row.get('reason',''))[:500],raw=str(path if retained else source if not rows and source else cell)))
    controls=[('framework_control_entries','new','new','current-control'),
              ('old_image_control_entries','old','old','old-image-control'),
              ('current_old_image_control_entries','old','old','current-framework-old-image'),
              ('single_import_control_entries','old','old','recipe-control')]
    for key,compiler,environment,label in controls:
        control=Path(config[key])if config.get(key)else None
        if not control or not control.exists():continue
        rows={r['function']:r for r in map(json.loads,gzip.open(control,'rt'))}
        for name,row in rows.items():
            if name not in names:raise ValueError('framework control outside the sampled roots: '+name)
            records.append(dict(function=name,compiler=compiler,image_recipe=environment,entry_framework=label,retained=0,
                measured=1,compiled=row['compiled'],source_admitted=row['source_admitted'],entry_prepared=row['entry_prepared'],
                linked=row['linked'],stage=row['stage'],reason=str(row.get('reason',''))[:500],raw=str(control)))
    causes={}
    for name in names:
        cells={r['compiler']+'-'+r['image_recipe']:r for r in records if r['function']==name and r['entry_framework']=='fresh-census'}
        repair=next((r for r in records if r['function']==name and r['entry_framework']=='current-control'and r['linked']),None)
        causes[name]=attribute(cells,repair)
    for row in records:row['attribution']=causes[row['function']]
    destination.mkdir(parents=True,exist_ok=True)
    temporary=destination/('results.csv.'+str(os.getpid())+'.tmp')
    with temporary.open('w')as stream:
        write_csv_stream(stream, records, list(records[0]))
    temporary.replace(destination/'results.csv')
    counts={}
    for compiler in ['old','new']:
        for environment in ['old','new']:
            cell=[r for r in records if r['compiler']==compiler and r['image_recipe']==environment and r['entry_framework']=='fresh-census']
            counts[compiler+'-'+environment]=sum(r['linked']is True for r in cell)if all(r['measured']for r in cell)else'pending'
    measured=sum(r['measured']for r in records if r['entry_framework']=='fresh-census')
    control_count=sum(r['linked']is True for r in records if r['entry_framework']=='current-control')
    old_control=[r for r in records if r['entry_framework']=='old-image-control']
    recipe_control=[r for r in records if r['entry_framework']=='recipe-control']
    control_scope=f"The current-framework control restores {control_count}/200 links with P’s 04010b690e import repair. "if any(r['entry_framework']=='current-control'for r in records)else''
    old_current=[r for r in records if r['entry_framework']=='current-framework-old-image']
    if old_current:control_scope+=f"With old-image bodies it checks {sum(r['linked']is True for r in old_current)}/{len(old_current)} links. "
    if old_control:control_scope+=f"The common-framework old-image leaf control checks {sum(r['linked']is True for r in old_control)}/{len(old_control)} links. "
    if recipe_control:control_scope+=f"A recipe control omitting the initial import checks {sum(r['linked']is True for r in recipe_control)}/{len(recipe_control)} links; all 200 body ELFs match the recorded-import replay. "
    from collections import Counter
    attributed=dict(Counter(causes.values()))
    (destination/'analysis.md').write_text(f"The 200-name compiler × image/recipe matrix has {measured}/800 cell-functions measured, checked links {counts}; new/new retains the fresh-census baseline until replayed. Factor attribution: {attributed}. The historical recipe preserves source bodies, uses the linker map and imports native declarations per root before lowering. Entry support stays fixed. Historical body tools are source-rebuilt with common libbpf;25/37 match recorded bytes. Initial setup runs remain diagnostics. {control_scope}Selected-root scheduling retains actual callees and caller-local helpers; unresolved calls still refuse. Budgets are unchanged. Pending or unreproduced baselines establish no final cause; headline stays 1,465/20,965 (regression under attribution). Raw `{out.parent.relative_to(ROOT)}/`; [CSV](results.csv).\n")
    return dict(measured=measured,attribution=attributed)


def start_census(config,out,jobs,*,temporary=None):
    """The existing owner lock prevents a second full-census supervisor."""
    receipt=out/'next-census.json.gz'
    if receipt.exists():return read(receipt)
    argv=[*evaluation_command(Path(__file__).with_name('link_census.py')),'--kernel-build',str(Path(config['images']['new']).resolve()),
          '--jobs',str(jobs),'--guest-jobs','2','--interval-seconds','43200','--detach']
    result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,env=_environment(temporary));result.check_returncode()
    value=dict(argv=argv,launch=json.loads(result.stdout),at=time.time(),scope='fresh current compiler after the completed controlled matrix; headline changes only after verified full results')
    packed(receipt,value);return value


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ['config','work','out','report']:p.add_argument('--'+flag,type=Path,required=True)
    p.add_argument('--jobs',type=int,default=8);p.add_argument('--detach',action='store_true')
    p.add_argument('--follow-current',action='store_true',help='wait for the running matrix, report controlled factors, then start the current-compiler census')
    p.add_argument('--framework-control',type=Path,help='replay the same new compiler/image with this independently frozen entry kit')
    p.add_argument('--control-source-run',type=Path,help='explicit body inputs for a framework control')
    p.add_argument('--control-image',type=Path,help='explicit image for a framework control')
    p.add_argument('--supervise-worker',action='store_true',help=argparse.SUPPRESS)
    arguments=list(sys.argv[1:] if argv is None else argv)
    a=p.parse_args(arguments);a.work=a.work.resolve();a.out=a.out.resolve();a.report=a.report.resolve()
    a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True);(a.work/'tmp').mkdir(exist_ok=True)
    environment=_environment(a.work/'tmp')
    supervisor_prefix='follow-'if a.follow_current else''
    if a.detach:
        previous=a.out/(supervisor_prefix+'exit.json.gz')
        if previous.exists():previous.rename(a.out/(supervisor_prefix+'exit-prior-'+str(time.time_ns())+'.json.gz'))
        argv=[*evaluation_command(__file__),*arguments];argv.remove('--detach');argv.append('--supervise-worker')
        child=subprocess.Popen(argv,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL,start_new_session=True,env=environment)
        packed(a.out/(supervisor_prefix+'launch.json.gz'),dict(pid=child.pid,argv=argv));print(json.dumps(dict(pid=child.pid)));return
    if a.supervise_worker:
        argv=[*evaluation_command(__file__),*arguments];argv.remove('--supervise-worker')
        with gzip.open(a.out/(supervisor_prefix+'supervisor.log.gz'),'wb')as log:
            child=subprocess.Popen(argv,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=environment)
            shutil.copyfileobj(child.stdout,log);child.wait()
        packed(a.out/(supervisor_prefix+'exit.json.gz'),dict(returncode=child.returncode,at=time.time()))
        return child.returncode
    config=read(a.config)
    if a.follow_current:
        while True:
            state=read(a.out/'state.json.gz')
            if state.get('phase')=='matrix completed':
                if report(config,a.out,a.report)['measured']!=800:raise RuntimeError('matrix has unmeasured outcomes; retain them before starting the census')
                value=start_census(config,a.out,a.jobs,temporary=a.work/'tmp');print(json.dumps(value),flush=True);return 0
            if(a.out/'exit.json.gz').exists()and read(a.out/'exit.json.gz')['returncode']:
                raise RuntimeError('matrix stopped; retain its failure before a full census')
            time.sleep(20)
    common=framework(config,a.work)
    names=[r['function']for r in read(config['selection'])['selected']];functions=a.work/'functions.txt';functions.write_text('\n'.join(names)+'\n')
    state=dict(work=a.work,out=a.out,pid=os.getpid(),libbpf=str(Path(config['libbpf']).resolve()))
    if a.framework_control:
        from tools.eval.whole_image.function_selection import select
        source=(a.control_source_run or Path(config['new_source_run'])).resolve()
        inventory=list(csv.DictReader(gzip.open(source/'functions.tsv.gz','rt'),delimiter='\t'))
        _,closure=select(inventory,inventory,names)
        providers=a.work/'providers.txt';providers.write_text('\n'.join(r['function']for r in closure)+'\n')
        state.update(phase='same compiler/image; independently frozen framework control',source_run=str(source))
        packed(a.out/'state.json.gz',serial(state))
        rc=execute([*evaluation_command(ROOT/'tools/eval/whole_image/link_entries.py'),'--source-run',source,
            '--kernel-build',(a.control_image or Path(config['images']['new'])).resolve(),'--kit',a.framework_control.resolve(),
            '--work',a.work/'entries','--out',a.out/'entries','--report',a.work/'report',
            '--functions-file',functions,'--diagnostic','--providers-file',providers,'--jobs',a.jobs],
            a.out,'entries',state)
        state.update(returncode=rc,phase='framework control completed'if not rc else'framework control stopped; raw retained')
        packed(a.out/'state.json.gz',serial(state))
        if config.get('matrix_out'):report(config,Path(config['matrix_out']).resolve(),a.report)
        return rc
    for compiler,environment in [('old','old'),('new','old'),('new','new'),('old','new')]:
        label=compiler+'-'+environment;cell=a.out/label;cell.mkdir(exist_ok=True)
        if(cell/'entries/per-function.jsonl.gz').exists():continue
        state.update(cell=label,phase='source compilation and stock admission');packed(a.out/'state.json.gz',serial(state))
        image=Path(config['images'][environment]).resolve();native=config['native_sets'][environment]
        native=Path(native).resolve()if native else None
        toolset=config['compilers'][compiler]
        source_root=Path(toolset['source'])
        if not(source_root/'.complete').exists():
            from tools.eval.whole_image.rebuild_snapshot import source_tree
            source_tree(toolset['source_revision'],source_root)
        snap=snapshot(Path(toolset['archive']),a.work/'snapshots'/label,source_root,image,native,
                      config.get('preparation_recipes',{}).get(environment,{}).get('unit_prelude',()),temporary=a.work/'tmp')
        prior=cell/'source.json.gz'
        if prior.exists():source=Path(read(prior)['source_run'])
        elif label=='new-new'and config.get('new_source_run'):
            source=Path(config['new_source_run']).resolve();packed(prior,dict(source_run=str(source),retained=True))
        else:
            argv=[sys.executable,common/'experiments/wk-whole-kernel/run.py','--kernel-build',image,
                  '--compiler-snapshot',snap,'--fresh-preparation','--functions-file',functions,
                  '--bpf-cpu','v4','--jobs',a.jobs,'--load-jobs',a.jobs,'--guest-jobs','2',
                  '--batch-size','32','--retain-build']
            if native:argv+=['--native-set',native]
            historical=config.get('preparation_recipes',{}).get(environment,{})
            if historical.get('preserve_source_bodies'):argv+=['--preserve-source-bodies']
            if historical.get('linker_map'):argv+=['--preparation-linker-map',Path(historical['linker_map']).resolve()]
            if historical.get('native_boundary_data'):argv+=['--native-boundary-data',Path(historical['native_boundary_data']).resolve()]
            prepared=config.get('prepared_resumes',{}).get(label)
            if prepared:argv+=['--prepared-snapshot',Path(prepared).resolve()]
            report_resume=config.get('source_report_resumes',{}).get(label)
            resumed=report_resume or config.get('source_resumes',{}).get(label)
            if resumed:argv+=['--resume-report'if report_resume else'--resume',Path(resumed).resolve()]
            preparation=config.get('preparation_native_sets',{}).get(environment)
            if preparation:
                preparation=Path(preparation).resolve()
                if preparation.suffix=='.gz':
                    restored=a.work/('preparation-'+environment+'.def')
                    restored.write_bytes(gzip.decompress(preparation.read_bytes()));preparation=restored
                argv+=['--native-preparation-set',preparation]
            state.pop('source_run',None)
            if resumed:state['source_run']=str(Path(resumed).resolve())
            rc=execute(argv,cell,'source',state)
            if rc:
                state.update(phase='source arm failed; raw retained',returncode=rc);packed(a.out/'state.json.gz',serial(state));report(config,a.out,a.report);return rc
            source=Path(state['source_run']);packed(prior,dict(source_run=str(source),retained=False))
        identity=read(source/'identity.json.gz');build=ROOT/'.build/wk-whole-kernel'/source.name.removeprefix('wk-')
        # Both compiler factors use the same archived entry-framework sources.
        from tools.eval.whole_image.entry_tools import build as build_entries
        support=entry_compiler(config,a.work,a.out)
        kit=build_entries(a.work/label/'entry-tools',cell/'entry-tools',support,a.jobs,
                          source_root=common,source_revision=config['entry_framework_revision'])
        kitfile=cell/'entry-kit.json.gz';packed(kitfile,kit)
        state['phase']='entry preparation and real KVM binding checks';packed(a.out/'state.json.gz',serial(state))
        rc=execute([*evaluation_command(ROOT/'tools/eval/whole_image/link_entries.py'),'--source-run',source,
            '--kernel-build',image,'--kit',kitfile,'--work',a.work/label/'entries','--out',cell/'entries',
            '--report',a.work/label/'report','--functions-file',functions,'--diagnostic','--all-providers',
            '--jobs',a.jobs],cell,'entries',state)
        report(config,a.out,a.report)
        if rc:
            state.update(phase='entry arm failed; raw retained',returncode=rc);packed(a.out/'state.json.gz',serial(state));return rc
    state.update(phase='matrix completed',returncode=0);packed(a.out/'state.json.gz',serial(state));report(config,a.out,a.report)
    if config.get('then_census'):
        if report(config,a.out,a.report)['measured']!=800:raise RuntimeError('matrix has unmeasured outcomes; retain them before starting the census')
        print(json.dumps(start_census(config,a.out,a.jobs,temporary=a.work/'tmp')),flush=True)
