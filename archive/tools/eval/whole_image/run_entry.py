"""Retired parser/watch entry from tools/eval/whole_image/run.py; historical fragment only."""
import argparse


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel-build', type=Path, help='explicit alternate L1 build for descriptor BTF and stock KVM; fresh runs default to the canonical image, resumes retain their recorded image')
    p.add_argument("--bpf-cpu",choices=("v3","v4"),help="BPF ISA; new L1 builds default to v4, canonical and legacy resumes to v3")
    p.add_argument('--native-set', type=Path, nargs='?', const=ROOT/'kernel/include/linux/ebpfos_native_set.def', help='explicit declared native imports using this list (default shared kernel list); resolve against the selected execution image')
    p.add_argument('--native-registry', type=Path, help='full matching-image registrations for source-aware original ABI choices')
    p.add_argument('--native-preparation-set', type=Path, help='measured baseline imports for global preparation; open imports are marked per function')
    p.add_argument('--preserve-source-bodies',action='store_true',default=None,help='retain original source bodies for backend emission (the current default)')
    p.add_argument('--preparation-linker-map',type=Path,help='replay an explicitly recorded linker-map preparation input')
    p.add_argument('--verifier-scope', action='append', choices=['C', 'D', 'A', 'B', 'E', 'F'], default=[],
                   help='C: field-prototype callx; D: source context records; A: typed reads; B: mandatory source pointer invariants')
    p.add_argument('--field-authority', type=Path, help='compiler --load-table output for the selected L1 descriptor BTF; bound to each final function before load')
    p.add_argument('--compare-stock', type=Path, help='freeze this audited stock run compiler and publish both-arm verdicts after fresh matching-L1 compilation; requires --kernel-build')
    p.add_argument('--component-config', type=Path, help='matching source-image compiler recipe for a fresh component census')
    p.add_argument('--component-catalog', type=Path, help='componentizer catalog override for a fresh census')
    p.add_argument('--component-output', type=Path, help='raw component census directory')
    p.add_argument('--resume-components', type=Path, help='continue the saved component census and its frozen catalog')
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--load-jobs', type=int, help='concurrent whole-image linkers (default --jobs)')
    p.add_argument('--guest-jobs', type=int, help='concurrent four-vCPU KVM guests (default: one per four host CPUs, capped by --jobs)')
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--limit', type=int, default=0, help='diagnostic prefix, never a whole-image result')
    p.add_argument('--functions-file',type=Path,help='diagnostic named roots plus real callee closure; never update the whole-image headline')
    p.add_argument('--compiler-snapshot',type=Path,help='restore retained compiler artifacts and their saved pass recipe')
    p.add_argument('--fresh-preparation',action='store_true',help='rebuild image/recipe-specific inputs with the retained compiler artifacts')
    p.add_argument('--prepared-snapshot',type=Path,help='resume exact generated diagnostic IR after matching compiler, recipe and image/source context')
    p.add_argument('--retain-build', action='store_true', help='retain this owned compiler build for the following whole-image link phase')
    p.add_argument('--watch', action='store_true', help='rerun after tools/componentizer compiler changes')
    p.add_argument('--publish', action='store_true', help='commit and push the completed one-page report; --watch does this automatically')
    p.add_argument('--resume', type=Path, help='recover load preparation from a completed compilation checkpoint after a batch-driver repair')
    p.add_argument('--resume-compilation', type=Path, help='restore the retained compiler and finish only missing compilation rows')
    p.add_argument('--resume-verification', type=Path, help='recover completed KVM loads and retry results lost by interrupted serial transport')
    p.add_argument('--resume-report', type=Path, help='report and audit saved completed KVM work; no compilation or new loads')
    args = p.parse_args()
    if args.jobs < 1 or args.batch_size < 1 or (args.load_jobs is not None and args.load_jobs < 1) or (args.guest_jobs is not None and args.guest_jobs < 1):
        p.error('positive jobs, load jobs and batch size required')
    if args.compare_stock:
        if not args.kernel_build or args.limit or args.resume or args.resume_verification or args.resume_report:
            p.error('--compare-stock requires a fresh complete --kernel-build run')
        args.compare_stock = args.compare_stock.resolve()
        args.compiler_snapshot = args.compare_stock
    os.chdir(ROOT)
    fresh_components = not (args.limit or args.functions_file or args.compiler_snapshot or
                            args.resume or args.resume_compilation or args.resume_verification or args.resume_report)
    if args.resume_components or (not args.watch and
                                  (args.component_config or args.component_catalog or fresh_components)):
        from tools.eval.whole_image.component_census import run_from_args
        run_from_args(args)
        return
    if args.resume_report and args.limit:
        p.error('--resume-report requires a whole-image run')
    # A failed alternate-image attempt must wait on that image's source key,
    # rather than treating configure_image inside run_once as a new change.
    configure_image(args)
    while True:
        # A whole-image preparation crash must not kill the compiler-change
        # watcher. Keep its diagnostics and retry when the owner changes code.
        key = None
        missing_inputs = []
        resume_after_failure = None
        verification_after_failure = None
        try:
            key = source_key()
            key = resume_compilation(args) if args.resume_compilation else resume_report(args) if args.resume_report else resume_verification(args) if args.resume_verification else resume_loads(args) if args.resume else run_once(args)
            args.resume_compilation = None
            args.resume_report = None
            if args.compare_stock:
                # The paired arm freezes one compiler. Subsequent L1 watch
                # rounds must adopt compiler fixes rather than freeze forever.
                args.compare_stock = None
                args.compiler_snapshot = None
        except Exception as error:
            if isinstance(error,PreparationInputsMissing): missing_inputs = error.paths
            elif isinstance(error,FileNotFoundError) and error.filename:
                selected = [image_btf(), image_binary(), libbpf_archive()]
                if NATIVE_SET: selected.append(NATIVE_SET)
                if Path(error.filename) in selected:
                    missing_inputs = [path for path in selected if not path.is_file()]
            resume_after_failure = args.resume
            verification_after_failure = args.resume_verification
            pass
            if not args.watch: raise
            print((f'waiting for required inputs; no new run created: {error}' if missing_inputs
                   else f'batch failed; diagnostics retained: {error}'), flush=True)
        args.resume = resume_after_failure
        args.resume_verification = verification_after_failure
        if not args.watch: break
        print('watching for required input restoration' if missing_inputs else 'watching for compiler changes', flush=True)
        while True:
            try:
                if missing_inputs:
                    if all(path.is_file() for path in missing_inputs): break
                elif source_key() != key: break
            except PreparationInputsMissing as error:
                missing_inputs = error.paths
                print(f'waiting for required input restoration: {error}', flush=True)
            time.sleep(30)
        # Reload pass wiring and orchestration changes as well as C++ sources.
        argv = [*evaluation_command(str(Path(__file__).resolve())), '--jobs', str(args.jobs), '--batch-size', str(args.batch_size), '--watch']
        if args.component_config: argv.extend(['--component-config', str(args.component_config)])
        if args.component_catalog: argv.extend(['--component-catalog', str(args.component_catalog)])
        if args.limit: argv.extend(['--limit', str(args.limit)])
        if args.publish: argv.append('--publish')
        if args.resume_report: argv.extend(['--resume-report', str(args.resume_report)])
        elif args.resume_verification: argv.extend(['--resume-verification', str(args.resume_verification)])
        elif args.resume: argv.extend(['--resume', str(args.resume)])
        if args.load_jobs is not None: argv.extend(['--load-jobs',str(args.load_jobs)])
        if args.guest_jobs is not None: argv.extend(['--guest-jobs',str(args.guest_jobs)])
        if KERNEL_BUILD: argv.extend(['--kernel-build', str(KERNEL_BUILD)])
        if NATIVE_SET: argv.extend(['--native-set', str(NATIVE_SET)])
        if NATIVE_PREPARATION_SET: argv.extend(['--native-preparation-set', str(NATIVE_PREPARATION_SET)])
        if PRESERVE_SOURCE_BODIES:argv.append('--preserve-source-bodies')
        if PREPARATION_LINKER_MAP is not None:argv.extend(['--preparation-linker-map',str(PREPARATION_LINKER_MAP)])
        os.execv(sys.executable, argv)
