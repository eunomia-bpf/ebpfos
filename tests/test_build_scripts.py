#!/usr/bin/env python3
"""Build entry-point controls; the direct entry records mock make arguments."""
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]




def test_make_build_roots_share_the_tree_and_honor_environment_overrides(tmp_path, pytestconfig, monkeypatch):
    from unittest.mock import patch
    selected = tmp_path/'case-inputs.json'
    with patch.object(pytestconfig.option, 'guest_config', selected):
        assert pytestconfig.getoption('--guest-config') == selected
        assert pytestconfig.getoption('--compiler-config') == selected
    target = 'print-audit-root:;@echo $(KERNEL_OUT) $(LIBBPF_OUT) $(BPFTOOL_OUT) $(KERNEL_IMAGE)'
    def roots(task, **values):
        return subprocess.check_output(['make', '-s', '--no-print-directory',
            '--eval=' + target, 'print-audit-root', 'TASK=' + task], cwd=ROOT,
            env={**os.environ, **values}, text=True).strip().split()
    first, second = roots('AUDIT'), roots('OTHER')
    assert first == second
    assert first[0] == '/workspaces/store/trees/edit-loop-native/build'
    assert first[3] == '/workspaces/store/trees/edit-loop-native/inputs/native.bzImage'
    override = str(tmp_path / 'supplied')
    assert roots('AUDIT', KERNEL_OUT=override, LIBBPF_OUT=override)[0:2] == [override, override]
    for target in ['kernel-image', 'busybox-kernel']:
        command = subprocess.check_output(['make', '-n', target, 'TASK=AUDIT'], cwd=ROOT, text=True)
        assert 'tools.jobs submit --heavy' in command
        assert 'tools/aot/pipeline_run.sh' in command
        assert 'config boot' in command
    # The LLVM-format adapter and direct helper entry consume the same
    # explicit configuration, including a path that needs shell quoting.
    import json
    import shlex
    import sys
    from tests.compiler import run_case
    from tests.compiler.conftest import compiler_suite
    from lit.TestRunner import applySubstitutions
    row = json.loads((ROOT/'tests/compiler/cases.json').read_text())[0]
    settings = tmp_path/'selected inputs.json'
    settings.write_text(json.dumps({row['path']: ['--supplied-from-config']}))
    with patch.object(run_case, 'run') as execute:
        run_case.main(['--config', str(settings), row['path']])
    assert execute.call_args.args[0] == row['path']
    assert execute.call_args.args[1][0] == '--supplied-from-config'
    dependencies = tmp_path / 'host packages'
    dependencies.mkdir()
    (dependencies / 'compiler_case_dependency.py').touch()
    monkeypatch.setenv('PYTHONPATH', os.path.relpath(dependencies))
    tree = tmp_path / 'selected runtime'
    for configured, runtime in ((str(settings), None), (None, None), (str(settings), tree), (None, tree)):
        with patch('tools.toolchain.path', return_value=tmp_path/'existing-tool'):
            # Keep the placeholder tool paths out of the shared suite cache.
            _, suite = compiler_suite.__wrapped__(configured, runtime)
        config = suite.config
        subprocess.run([sys.executable, '-c', 'import compiler_case_dependency'],
                       cwd=config.test_exec_root, env=config.environment, check=True)
        command, = applySubstitutions(['%compiler_case '+shlex.quote(row['path'])], config.substitutions)
        expected = [sys.executable, '-m', 'tests.compiler.run_case']
        if configured:
            expected += ['--config', str(settings)]
            assert 'case-'+row['path'].removesuffix('.py').replace('/', '__') in config.available_features
        if runtime:
            expected += ['--runtime-tree', str(runtime.resolve())]
        assert shlex.split(command) == [*expected, row['path']]
    # Exercise both existing shell boundaries with a recording make. It
    # starts no build and preserves quotes/dollars in an explicit journal.
    from tools.aot import test_rung
    from tools.eval.function_table import journal_events
    journal = tmp_path/"events with 'quotes' $(literal).jsonl"
    with journal_events(journal), patch.object(test_rung.subprocess, 'run') as launch:
        test_rung.run_tree('04-isolation', tmp_path/'owner-raw', 'boot')
    assert launch.call_args.args[0][-4:] == ['--function-events', str(journal), 'config', 'boot']
    recordings = tmp_path/'make-arguments.jsonl'
    commands = tmp_path/'commands'
    commands.mkdir()
    recorder = commands/'make'
    recorder.symlink_to(Path(__file__).resolve())
    tree = tmp_path/'record-only-tree'
    for selected in (None, journal):
        context = ['--function-events', str(selected)] if selected else []
        with monkeypatch.context() as isolated:
            isolated.setenv('PATH', str(commands)+os.pathsep+os.defpath)
            subprocess.run(['sh', ROOT/'tools/aot/pipeline_run.sh', tree,
                tmp_path/'pipeline-records', *context, 'record-only'], check=True, capture_output=True)
            subprocess.run(['sh', ROOT/'tools/aot/tree_steps.sh', tree,
                tmp_path/'step-records', *context, 'record-only'], check=True, capture_output=True)
        outer, inner = [json.loads(line) for line in recordings.read_text().splitlines()][-2:]
        assignment = 'FUNCTION_EVENTS='+str(selected).replace('$', '$$') if selected else None
        if selected:
            assert assignment in outer
            assert assignment in inner
        else:
            assert not any(argument.startswith('FUNCTION_EVENTS=')
                           for argv in (outer, inner) for argument in argv)
        dry = subprocess.check_output(['make', '-n', '-f', ROOT/'tools/aot/tree.mk',
            '--eval=record-only:;@$(MEASUREMENT_COMMAND) --dry-run',
            'T='+str(tree), 'OUT='+str(tmp_path/'dry-records'), 'IMAGE_TARGETS=record-only',
            *([assignment] if assignment else []), 'image'], cwd=ROOT, text=True)
        arguments = shlex.split(dry)
        if selected:
            assert arguments[arguments.index('--function-events')+1] == str(selected)
        else:
            assert '--function-events' not in arguments
    # The canonical runner has held no tree lease since its removal. Its
    # retired hint must not make the caller claim ownership of a lock.
    dry = subprocess.check_output(['make', '-n', '-f', ROOT/'tools/aot/tree.mk',
        '-f', ROOT/'verifier/tools/componentizer/effects/kops.mk',
        'T='+str(tree), 'KOPS_RUN=record-only', 'PIPELINE_LOCKED_TREE='+str(tree),
        'kops-aot-boot'], cwd=ROOT, text=True)
    def claims_lease(command):
        return any(argument.lstrip('-') == 'tree-lock-held'
                   for argument in shlex.split(command))
    assert not claims_lease(dry)
    # Make treats a leading '-' as a recipe prefix. Exercise the retired
    # expression itself so its rewritten spelling cannot escape this test.
    control = 'record-held-lease:;$(if $(filter $(T),$(PIPELINE_LOCKED_TREE)),--tree-lock-held,)'
    positive = subprocess.check_output(['make', '-n', '-f', ROOT/'tools/aot/tree.mk',
        '--eval='+control, 'T='+str(tree), 'PIPELINE_LOCKED_TREE='+str(tree),
        'record-held-lease'], cwd=ROOT, text=True)
    assert claims_lease(positive)
    _component_tool_arguments(tmp_path, monkeypatch, recorder)
    _encoder_arguments(tmp_path, monkeypatch)
    _btf_tool_arguments(tmp_path, monkeypatch)
    _component_contract_arguments(tmp_path)


def _component_contract_arguments(root):
    import json
    import sys
    from unittest.mock import patch
    from runtime.link import image, image_source, image_contracts
    from runtime.link.components import Components

    source = root/'contract-input.bc'
    source.write_bytes(b'configuration fixture; no compiler input is executed')
    recipe = root/'contract recipe.json'
    value = dict(commands=[['contract-pass', '{input}', '{output}']],
                 scope_tool='scope-reader', image_btf='fixture-btf')
    recipe.write_text(json.dumps(value))
    environment = dict(CONTRACT_CASE='fixture', EBPFOS_IMAGE_CONTRACTS=str(root/'retired.json'))
    entry = dict(ir=str(source), function='entry', target='entry')
    scope = dict(function='entry', options=['A'])

    def contract_command(argv, **options):
        assert options['env']['CONTRACT_CASE'] == 'fixture'
        if '--component-records' in argv:
            options['stdout'].write(json.dumps(scope)+'\n')

    for selected in (None, recipe):
        out = root/('contracts-selected' if selected else 'contracts-default')
        with patch.object(image, 'run') as driver, patch.object(image, 'emit') as emit, \
                patch.object(image_contracts.subprocess, 'run', side_effect=contract_command) as commands:
            prepared = image.compile_trusted([entry], out, driver='fixture-driver',
                codegen='fixture-codegen', environment=environment, contracts=selected)
        if selected:
            transformed = out/'component-0.contracts-0.bc'
            assert commands.call_args_list[0].args[0] == ['contract-pass', str(source), str(transformed)]
            assert commands.call_args_list[1].args[0] == ['scope-reader', '--component-records',
                                                        'fixture-btf', str(transformed)]
            assert prepared[0]['scope_records'] == {'entry': scope}
        else:
            transformed = source
            commands.assert_not_called()
            assert 'scope_records' not in prepared[0]
        assert driver.call_args.args[2][2] == str(transformed)
        assert emit.call_args.args[1] == out/'component-0.load.bc'
        assert driver.call_args.kwargs['environment'] is environment

    entries = root/'contract-entries.json'
    entries.write_text(json.dumps([entry]))
    with patch.object(sys, 'argv', ['image', str(entries), '--out', str(root/'cli-contracts'),
            '--driver', 'fixture-driver', '--contracts', str(recipe)]), \
            patch.object(image, 'compile_trusted', return_value=[]) as compile_image, \
            patch.object(image, 'prepare', return_value='fixture result'):
        image.main()
    assert compile_image.call_args.kwargs['contracts'] == recipe

    catalog = Components(dict(components=[dict(id='fixture', members=['entry'], entry_points=['entry'])]))
    units = root/'contract-units.tsv'
    units.write_text('configuration fixture\n')
    with patch.object(image_source, 'run'), \
            patch.object(image_source, 'compile_trusted', return_value=[]) as compile_component, \
            patch.object(image_source, 'prepare_components', return_value=([], [])):
        image_source.compile_components(catalog, None, root/'source-contracts', units=units,
            linker='fixture-linker', driver='fixture-driver', packager='fixture-packager',
            contracts=recipe, jobs=2)
    assert compile_component.call_args.kwargs['contracts'] == recipe

    # Incremental retention reaches the worker and preserves its final load
    # input, while retaining unused compiler IR as compressed data.
    def retained_compose(directory,label,command,**kwargs):
        from pathlib import Path
        Path(command[command.index('--out')+1]).write_bytes(b'unused composed Source')
    def retained_compile(roots,scratch,**kwargs):
        kept=scratch/'kept.bc';kept.write_bytes(b'final load input')
        return [dict(component_id='fixture',function='entry',object=str(scratch/'program.o'),load_ir=str(kept))]
    retained=root/'source-retention'
    with patch.object(image_source,'run',side_effect=retained_compose), \
            patch.object(image_source,'compile_trusted',side_effect=retained_compile), \
            patch.object(image_source,'prepare_components',return_value=([],[])):
        image_source.compile_components(catalog,None,retained,units=units,
            linker='fixture-linker',driver='fixture-driver',packager='fixture-packager',
            retain_intermediates=True,jobs=2)
    assert (retained/'source/component-0/kept.bc').read_bytes()==b'final load input'
    assert (retained/'source/component-0/lowered.bc.zst').exists()
    assert not (retained/'source/component-0/lowered.bc').exists()
    from tools.aot.outputs import compress_retained
    unused=retained/'source/component-0/lowered.bc'
    canonical=unused.with_name(unused.name+'.zst');original=canonical.read_bytes()
    unused.write_bytes(b'unused composed Source')
    compress_retained([unused],retained/'repeat-retention',jobs=2)
    assert list(unused.parent.glob('lowered.bc*.zst'))==[canonical]
    assert canonical.read_bytes()==original

    # A denser retained representation preserves the original decoded data
    # and its hard-link aliases, without materializing another raw copy.
    from tools.aot.outputs import restore_retained,share
    alias=canonical.with_name('alias.bc.zst');share(canonical,alias)
    compress_retained([canonical,alias],retained/'recompressed',jobs=2,level=19,recompress=True)
    assert canonical.stat().st_ino==alias.stat().st_ino
    restored=unused.with_name('alias.bc')
    restore_retained([restored],retained/'decoded',jobs=2)
    assert restored.read_bytes()==b'unused composed Source'
    import gzip
    object_data=retained/'retained-object.o';object_data.write_bytes(b'complete compiler object bytes')
    object_alias=retained/'retained-alias.o';share(object_data,object_alias)
    compress_retained([object_data,object_alias],retained/'gzip-object',jobs=2,
        codec='gzip',level=1,keep_name=True)
    assert gzip.decompress(object_data.read_bytes())==b'complete compiler object bytes'
    assert object_data.stat().st_ino==object_alias.stat().st_ino
    original=canonical.read_bytes()
    unused.write_bytes(b'a different compiler product')
    compress_retained([unused],retained/'changed-retention',jobs=2)
    # The canonical name holds the current bytes; the previous product is archived.
    archived=[path for path in unused.parent.glob('lowered.bc*.zst') if path!=canonical]
    assert len(archived)==1 and archived[0].read_bytes()==original
    assert canonical.read_bytes()!=original

    # A failing producer keeps its own diagnostic, and independent closures
    # still contribute their real output; producer faults are not native.
    import subprocess
    from runtime.link.pipeline import BackendFailure
    catalog = Components(dict(components=[dict(id=name,members=[name],entry_points=[name])
        for name in ('producer-failed','backend-failed','independent')]))
    def compose(directory, label, command, **kwargs):
        name=command[-1]
        if name=='producer-failed':
            raise subprocess.CalledProcessError(2,command,output='source declaration fixture')
        if name=='backend-failed':
            raise BackendFailure(8,command)
    def emitted(roots,*args,**kwargs):
        return [dict(component_id=roots[0]['function'],function=roots[0]['function'],object=str(root/'kept.o'))]
    with patch.object(image_source,'run',side_effect=compose), \
            patch.object(image_source,'compile_trusted',side_effect=emitted), \
            patch.object(image_source,'prepare_components',side_effect=lambda c,e,n,*a,**k:(e,n)):
        entries,native=image_source.compile_components(catalog,None,root/'source-failures',
            units=units,linker='fixture-linker',driver='fixture-driver',packager='fixture-packager',
            jobs=3,continue_failures=True)
    assert [e['function'] for e in entries]==['independent']
    assert [r['component'] for r in native]==['backend-failed']
    failures=json.loads((root/'source-failures/producer-failures.json').read_text())
    assert [r['component'] for r in failures]==['producer-failed']
    assert (root/'source-failures/component-0/compile.pipeline-bug.json').exists()

    config = root/'source-contracts.json'
    config.write_text(json.dumps(dict(catalog='fixture-catalog', contracts=str(recipe))))
    with patch.object(sys, 'argv', ['image-source', '--config', str(config), '--out', str(root/'config-contracts')]), \
            patch.object(image_source.Components, 'open', return_value=catalog), \
            patch.object(image_source, 'compile_components') as configured:
        image_source.main()
    assert configured.call_args.kwargs['contracts'] == str(recipe)


def _component_tool_arguments(root, monkeypatch, recorder):
    import json
    from types import SimpleNamespace
    from unittest.mock import patch
    import pytest
    from tools.componentizer import driver
    from runtime.link import native_component

    selected = root/'selected kernel source'
    with monkeypatch.context() as isolated:
        isolated.setenv('PYTHON', str(recorder))
        isolated.setenv('KERNEL_SRC', 'foreign-kernel-source')
        isolated.setenv('CXX', 'selected-cxx')
        isolated.setenv('LLVM_CONFIG', 'selected-llvm-config')
        for override in (None, selected):
            output = root/('native-packager-selected' if override else 'native-packager-default')
            options = ['--kernel-source', str(override)] if override else []
            assert driver.main(['component-link', 'build-native-component', str(output), *options]) == 0
            command = json.loads((output.parent/'tool-arguments.jsonl').read_text().splitlines()[-1])
            assert command[:3] == ['-m', 'tools.toolchain', 'native-component']
            sources = [command[index+1] for index, word in enumerate(command)
                       if word == '--kernel-source']
            assert sources[-1] == str(override or ROOT/'kernel')
            assert 'foreign-kernel-source' not in sources
            assert command[command.index('--cxx')+1] == 'selected-cxx'
            assert command[command.index('--llvm-config')+1] == 'selected-llvm-config'

    configuration = root/'native-inputs.json'
    configuration.write_text(json.dumps(dict(source_tree=str(selected))))
    commands = []
    class PackagerReached(Exception):
        pass
    def record(command, *args, **kwargs):
        commands.append((command, kwargs))
        if 'build-native-component' in command:
            raise PackagerReached
        return SimpleNamespace(returncode=0, stdout=b'', stderr=b'')
    with patch.object(native_component, 'run_logged', side_effect=record), \
         pytest.raises(PackagerReached):
        native_component.NativeComponent.build(
            dict(members=['entry'], entry_points=['entry']), configuration,
            work=root/'native-work', out=root/'native-output')
    command, options = commands[-1]
    assert command[-2:] == ['--kernel-source', str(selected)]
    assert 'env' not in options


def _encoder_arguments(root, monkeypatch):
    import importlib
    import json
    import shlex
    import sys
    from types import SimpleNamespace
    from unittest.mock import patch
    import pytest
    from tools.aot import build

    selected = root/'selected encoder'
    work, inputs = root/'record-only-work', root/'encoder-records'
    work.mkdir()
    config = work/'.config'
    config.write_text('CONFIG_LTO_CLANG_FULL=y\n')
    arguments = ['build', '--kernel-source', str(root/'source-path'), '--work', str(work),
                 '--inputs', str(inputs), '--config', str(config), '--pahole-binary', str(selected)]
    with patch.object(sys, 'argv', arguments), patch.object(build, 'build', return_value={}) as launch:
        build.main()
    assert launch.call_args.kwargs['pahole_binary'] == selected

    class MakeReached(Exception):
        pass
    def record_make(command, **options):
        if command[-1] == 'olddefconfig':
            return SimpleNamespace(returncode=0)
        raise MakeReached
    with monkeypatch.context() as isolated:
        isolated.setenv('PAHOLE_BINARY', 'legacy-encoder')
        for explicit in (None, selected):
            with patch.object(build.toolchain, 'install'), \
                 patch.object(build, 'compiler_flags', return_value='record-only'), \
                 patch.object(build, '_link_mode', return_value='native'), \
                 patch.object(build, '_link_tools') as dependencies, \
                 patch.object(build.subprocess, 'run', side_effect=record_make) as make, \
                 pytest.raises(MakeReached):
                build._build(root/'source-path', work, inputs, config,
                             pahole_binary=explicit, native_only=True)
            chosen = str(explicit) if explicit else 'legacy-encoder'
            assert make.call_args.kwargs['env']['PAHOLE_BINARY'] == chosen
            assert chosen in [str(path) for path in dependencies.call_args.args[1]]
            assert 'bzImage' in make.call_args.args[0]
        bisect = importlib.import_module('tools.aot.boot_bisect')
        with patch.object(bisect.subprocess, 'run', return_value=SimpleNamespace(returncode=7)) as run:
            assert bisect.link(root/'tree-path', [], root/'bisect-records') == 7
        command = run.call_args.args[0]
        assert command[command.index('--pahole-binary')+1] == str(root/'tree-path/pahole')
        assert 'env' not in run.call_args.kwargs

        storage = importlib.import_module('tools.eval.module_storage')
        out = root/'storage-records'
        out.mkdir()
        (out/'producer.json').write_text(json.dumps(dict(state=dict(encoder=str(selected)),
            sdk=dict(work=str(work), products=str(inputs)))))
        with patch.object(sys, 'argv', ['prepare', '--tree', str(root/'tree-path'),
                                      '--out', str(out), '--check-only']), \
             patch.object(storage.toolchain, 'path', return_value=root/'sdk/libbpf.a'), \
             patch.object(storage, 'run') as controller, patch.object(storage, 'check', return_value=0):
            assert storage.main() == 0
        assert controller.call_args.args[1] == 'controller'
        assert os.environ['PAHOLE_BINARY'] == 'legacy-encoder'

    command = subprocess.check_output(['make', '-n', '-f', ROOT/'tools/aot/tree.mk',
        'T='+str(root/'tree-path'), '-o', 'sync', '-o', str(root/'tree-path/pahole'), 'native'],
        cwd=ROOT, text=True)
    arguments = shlex.split(command)
    assert arguments[arguments.index('--pahole-binary')+1] == str(root/'tree-path/pahole')
    assert not any(argument.startswith('PAHOLE_BINARY=') for argument in arguments)


def _btf_tool_arguments(root, monkeypatch):
    import importlib
    import json
    from concurrent.futures import ThreadPoolExecutor
    from unittest.mock import patch
    import pytest
    from tools.aot import elf
    diagnostic = importlib.import_module('tools.aot.percpu_compare')
    class Parsed(Exception):
        pass
    for inherited in (None, '', '/record-only/parent-bin'):
        with monkeypatch.context() as isolated:
            if inherited is None:
                isolated.delenv('PATH', raising=False)
            else:
                isolated.setenv('PATH', inherited)
            def unchanged():
                if inherited is None:
                    assert 'PATH' not in os.environ
                else:
                    assert os.environ['PATH'] == inherited
            def dump(command):
                unchanged()
                return json.dumps(dict(types=[])).encode()
            trees = [root/'first-reader', root/'second-reader']
            def read(tree):
                with pytest.raises(Parsed):
                    diagnostic.btf_order_difference(tree, root/'left.o', root/'right.o')
            with patch.object(elf.shutil, 'which', return_value='selected-bpftool') as lookup, \
                 patch.object(elf.subprocess, 'check_output', side_effect=dump), \
                 patch.object(diagnostic, 'ELF', side_effect=Parsed):
                with ThreadPoolExecutor(max_workers=2) as workers:
                    list(workers.map(read, trees))
            expected = {str(tree/'features.capture/bpftool')+os.pathsep+(inherited or '')
                        for tree in trees}
            assert len(lookup.call_args_list) == 4
            assert {call.kwargs['path'] for call in lookup.call_args_list} == expected
            unchanged()
    with patch.object(elf.shutil, 'which', return_value=None) as lookup, \
         patch.object(elf.subprocess, 'check_output', return_value=b'{"types":[]}') as dump:
        assert elf.btf_dump(root/'object', base=root/'base', search_path='selected-search') == []
        lookup.assert_called_once_with('bpftool', path='selected-search')
        assert dump.call_args.args[0][:4] == [str(ROOT/'kernel/tools/bpf/bpftool/bpftool'),
                                             '-j', '-B', str(root/'base')]
        lookup.reset_mock()
        elf.btf_dump(root/'object')
        lookup.assert_called_once_with('bpftool')


if __name__ == '__main__':
    import json
    import sys
    if sys.argv[1:3] == ['-m', 'tools.toolchain']:
        output = Path(sys.argv[sys.argv.index('--output')+1])
        destination = output.parent/'tool-arguments.jsonl'
    else:
        tree = next(argument[2:] for argument in sys.argv[1:] if argument.startswith('T='))
        destination = Path(tree).parent/'make-arguments.jsonl'
    with destination.open('a') as stream:
        stream.write(json.dumps(sys.argv[1:])+'\n')
