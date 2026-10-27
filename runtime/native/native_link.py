"""Link and roll back one image-resident native set through the RT framework."""
import argparse
import gzip
import json
import shlex
import subprocess
from pathlib import Path
from runtime.link.pipeline import ROOT, guest


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['manifest', 'sdk', 'libbpf', 'image', 'work', 'out', 'workload']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--generation-workload', type=Path, help='Optional ready-acknowledged workload held across module retirement')
    parser.add_argument('--generations', type=Path, help='Native module and manifest pairs; one complete generation per row')
    parser.add_argument('--setup', type=Path)
    parser.add_argument('--initial-module', type=Path, help='Ordinary module supplying the first two native versions (one source entry)')
    parser.add_argument('--background-workload', type=Path, help='Optional ready-acknowledged workload, stopped through /tmp/rt-native-stop')
    parser.add_argument('--file', action='append', default=[], help='Guest basename=host file')
    parser.add_argument('--rounds', type=int, default=4)
    parser.add_argument('--paired-stop-rounds',type=int,default=0,help='Additional alternating rounds with/without the extra stop_machine')
    parser.add_argument('--module-stop-rounds',type=int,default=24,help='Paired control rounds across appended module generations')
    parser.add_argument('--timeout-seconds', type=int, default=1800)
    parser.add_argument('--units', type=Path, help='Require the complete computed source unit before loading native code')
    parser.add_argument('--functions', type=Path, help='Changed source functions selected from --units')
    parser.add_argument('--controller-source', type=Path, help='Optional frozen C++ controller source for replay in a shared checkout')
    parser.add_argument('--mapped-control',action='store_true',
                        help='Use a stock memory-mapped array for cold request/response transport')
    parser.add_argument('--check-direct-targets',action='store_true',
                        help='Exercise the native-view refusal for direct-only body targets before publication')
    parser.add_argument('--require-system-running',action='store_true',
                        help='Check the kernel lifecycle at cold journal preparation for source units excluding freed init code')
    parser.add_argument('--kernel-types',type=Path,
                        help='Target ELF/BTF for the cold lifecycle observer variable and enum declarations')
    parser.add_argument('--view-refusals',type=Path,
                        help='Source/native-provider triples whose direct-only prototype domain must refuse an indirect view')
    parser.add_argument('--mode', choices=['protected','native-comparison'], default='protected',
                        help='native-comparison is a trusted-code diagnostic; native bodies have no changed-function verifier guarantee')
    args = parser.parse_args(arguments)
    if args.mode == 'protected':
        parser.error('native replacement bodies have no verifier proof; use verified process binding, or --mode native-comparison for diagnostics')
    if args.rounds < 1 or args.paired_stop_rounds < 0 or args.module_stop_rounds < 1:
        parser.error('positive switch rounds and nonnegative paired stop rounds required')
    if args.timeout_seconds < 1:
        parser.error('positive guest timeout required')
    if bool(args.units) != bool(args.functions):
        parser.error('--units and --functions must be supplied together')
    rows = [line for line in args.manifest.read_text().splitlines() if line.strip() and not line.lstrip().startswith('#')]
    if not rows:
        parser.error('empty native manifest')
    plan = None
    if args.units:
        from runtime.link.link_units import selection, check_manifest
        plan = selection(args.units, args.functions)
        check_manifest(plan, rows)
        if args.generations:
            for line in args.generations.read_text().splitlines():
                if line.strip() and not line.lstrip().startswith('#'):
                    fields = line.split()
                    if len(fields) != 2:
                        raise ValueError('module generation needs module and manifest paths')
                    manifest = Path(fields[1])
                    if manifest.is_absolute():
                        manifest = manifest.relative_to('/')
                    candidates = dict(item.split('=', 1) for item in args.file)
                    if str(manifest) not in candidates:
                        raise ValueError('source unit generation manifest needs a --file mapping: '+str(manifest))
                    check_manifest(plan, Path(candidates[str(manifest)]).read_text().splitlines())
    running = args.require_system_running or bool(plan and plan.get('requires_system_running'))
    if running and not args.kernel_types:
        parser.error('post-init source units require --kernel-types for their cold lifecycle observer')
    args.work.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    work, out = args.work.resolve(), args.out.resolve()
    if plan:
        from runtime.link.link_units import write
        write(out/'unit.json.gz', plan)
    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        if result.returncode:
            raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-2000:])
        return result.stdout
    from runtime.link.sdk import sdk_includes
    includes = sdk_includes(args.sdk.resolve(), work, run)
    define = '-DRT_NATIVE_CAPACITY='+str(max(len(rows), 1))
    defines=[define,*(['-DRT_NATIVE_DIRECT_TARGETS']if args.check_direct_targets or args.view_refusals else[]),
             *(['-DRT_NATIVE_REQUIRE_RUNNING']if running else[]),
             *(['-DRT_NATIVE_MAPPED_CONTROL']if args.mapped_control else[])]
    if running:
        reader=work/'kernel-lifecycle-types'
        run('lifecycle-type-tool',['clang++-18','-std=c++17','-O2',*includes,
            ROOT/'runtime/link/host/kernel_lifecycle_types.cpp',args.libbpf.resolve(),
            '-lelf','-lz','-lzstd','-o',reader])
        (work/'kernel-lifecycle-types.h').write_bytes(run('lifecycle-types',[reader,args.kernel_types.resolve()]))
        defines.append('-I'+str(work))
    run('native-manager-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *defines,
        *includes, '-I/usr/include/x86_64-linux-gnu', '-c', ROOT/'runtime/link/host/native_entries.bpf.c', '-o', work/'manager.o'])
    libraries = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
    run('native-controller-build', ['clang++-18', '-static', '-O2', '-std=c++17', *defines,
        *includes, '-I/usr/lib/llvm-18/include', '-I'+str(ROOT/'runtime/link/host'),
        args.controller_source.resolve() if args.controller_source else ROOT/'runtime/link/host/native_link.cpp', args.libbpf.resolve(),
        *libraries, '-lelf', '-lz', '-lzstd', '-o', work/'controller'])
    files = dict(controller=work/'controller', **{'manager.o':work/'manager.o',
        'manifest.tsv':args.manifest.resolve(), 'workload':args.workload.resolve()})
    if args.view_refusals:
        files['view-refusals.tsv']=args.view_refusals.resolve()
    if args.initial_module:
        files[args.initial_module.name] = args.initial_module.resolve()
    if args.generation_workload:
        files['generation-workload'] = args.generation_workload.resolve()
    if args.generations:
        files['generations.tsv'] = args.generations.resolve()
    if args.setup:
        files['setup.tsv'] = args.setup.resolve()
    if args.background_workload:
        files['background'] = args.background_workload.resolve()
    for item in args.file:
        name, path = item.split('=', 1)
        if not name or '/' in name or name in files:
            parser.error('guest file basename is empty, contains a slash or is duplicated')
        files[name] = Path(path).resolve()
    launch = ('/bin/busybox --install -s /bin\n'
              +('RT_NATIVE_VIEW_REFUSALS=/view-refusals.tsv 'if args.view_refusals else'')+
              'RT_NATIVE_PAIRED_STOP_ROUNDS='+str(args.paired_stop_rounds)+' RT_NATIVE_MODULE_STOP_ROUNDS='+str(args.module_stop_rounds)+' /bin/busybox taskset -c 0 /controller /manager.o /manifest.tsv '+str(args.rounds)+
              (' /setup.tsv' if args.setup else ' -')+' /workload'+
              (' /background' if args.background_workload else ' -')+
              (' /generations.tsv' if args.generations else ' -')+
              (' /generation-workload' if args.generation_workload else ' -')+
              (' /'+shlex.quote(args.initial_module.name) if args.initial_module else ' -')+' > /output/controller.log 2>&1\n'
              'echo $? > /output/controller.rc\n')
    (out/'launch.sh.gz').write_bytes(gzip.compress(launch.encode()))
    guest(work, out, args.image.resolve(), files, launch, 'native-link', memory_mib=2048,
          timeout_seconds=args.timeout_seconds)
    rc = int(gzip.decompress((out/'native-link/controller.rc.gz').read_bytes()))
    if rc:
        raise RuntimeError('native link controller failed: '+str(rc)+'; retain raw output')
    print(json.dumps(dict(native_functions=len(rows), switch_rounds=args.rounds,
                          mode=args.mode, changed_function_verification=False, trust='trusted native modules and image code' if args.generations or args.initial_module else 'image-resident native code', admission_required=False)))


if __name__ == '__main__':
    main()
