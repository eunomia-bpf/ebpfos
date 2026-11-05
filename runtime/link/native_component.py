"""Build and install staged native members through the component interface."""
from tools.common import run_logged
import ctypes as C
import errno
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from runtime.link.component_version import ComponentVersion, ROOT, _library, _check, _text


class NativeComponent:
    """A source-built module and its single BPF descriptor object.

    This packages native exceptions; it supplies no verifier or source-contract
    proof. Installation does not select the version. Ordinary program, link and
    operations-map references retain its module until retirement.
    """
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.document = json.loads((self.directory/'native.json').read_text())
        self.module = self.document['module']
        self.object = self.directory/'version.o'

    @classmethod
    def build(cls, component, source, *, work, out):
        """Run the existing source compiler, then the LLVM object packager.

        The source description contains translation_units (source/recipe),
        source_tree, build, module, and optionally native_ir, imports,
        extra_symbols and pahole. Paths are relative to that description.
        """
        source = Path(source).resolve()
        configuration = json.loads(source.read_text())
        work, out = Path(work).resolve(), Path(out).resolve()
        work.mkdir(parents=True, exist_ok=True)
        out.mkdir(parents=True)
        def path(key):
            return str((source.parent/Path(configuration[key])).resolve())
        def run(label, command, **kwargs):
            command = list(map(str, command))
            result = run_logged(command, work / (label + '.log.gz'), check=False, status_key='returncode', **kwargs)
            if result.returncode:
                raise RuntimeError(label+': '+(result.stdout+result.stderr).decode(errors='replace')[-4000:])

        def _legacy_run(label, command, **kwargs):
            command = list(map(str, command))
            result = subprocess.run(command, capture_output=True, **kwargs)
            (work/(label+'.log.gz')).write_bytes(gzip.compress(
                json.dumps(dict(argv=command, returncode=result.returncode)).encode()+
                b'\n'+result.stdout+result.stderr))
            if result.returncode:
                raise RuntimeError(label+': '+(result.stdout+result.stderr).decode(errors='replace')[-4000:])
        roots = work/'roots.txt'
        roots.write_text(''.join(name+'\n' for name in sorted(set(component['members']) | set(component['entry_points']))))
        catalog = work/'component.json'
        catalog.write_text(json.dumps(component)+'\n')
        extractor, packager = work/'native-version', work/'native-component'
        run('extractor-build', [sys.executable, ROOT/'tools/compiler.py', 'component-link',
                                'build-native-version', extractor])
        run('packager-build', [sys.executable, ROOT/'tools/compiler.py', 'component-link',
                               'build-native-component', packager],
            env=dict(os.environ, KERNEL_SRC=path('source_tree')))
        native = work/'native'
        command = [sys.executable, ROOT/'tools/rt.py', 'native-build', '--source-tree', path('source_tree'),
                   '--build', path('build'), '--module', configuration['module'], '--version', source,
                   '--roots', roots, '--extractor', extractor, '--out', native]
        for key in ['native_ir', 'imports', 'extra_symbols']:
            if configuration.get(key):
                command += ['--'+key.replace('_', '-'), path(key)]
        if configuration.get('pahole'):
            value = configuration['pahole']
            command += ['--pahole', str((source.parent/value).resolve()) if '/' in value else value]
        run('native-build', command)
        versions = native/'versions.json'
        run('packager', [packager, catalog, versions, work/'descriptor.bc'])
        from .pipeline import emit, codegen_flags
        backend = configuration.get('codegen', 'llc-18')
        if '/' in backend:
            backend = str((source.parent/backend).resolve())
        emit(work, work/'descriptor.bc', out/'version.o',
             codegen=backend, flags=codegen_flags('v3'), name='object')
        document = json.loads(versions.read_text())
        document.update(component=component['id'], staged=True)
        shutil.copy2(native/(document['module']+'.ko'), out/'native.ko')
        (out/'native.json').write_text(json.dumps(document, indent=2)+'\n')
        return cls(out)

    @staticmethod
    def _function(library, operation):
        lib = _library(library)
        try:
            function = getattr(lib, 'rt_component_module_'+operation)
        except AttributeError as error:
            raise OSError(errno.EOPNOTSUPP, 'component library lacks native module installation') from error
        function.argtypes = [C.c_char_p]
        function.restype = C.c_int
        return function

    def install(self, *, library=None):
        """Use finit_module; a resident module-name collision stays EEXIST."""
        _check(self._function(library, 'load')(_text(self.directory/'native.ko')))

    def uninstall(self, *, library=None, wait=0):
        """Use non-forcing delete_module, optionally waiting for retirement."""
        function = self._function(library, 'unload')
        deadline = time.monotonic()+wait
        while True:
            result = function(_text(self.module))
            if result >= 0:
                return
            if -result not in (errno.EAGAIN, errno.EBUSY) or time.monotonic() >= deadline:
                _check(result)
            time.sleep(min(0.05, max(0, deadline-time.monotonic())))

    def load(self, component, *, library=None, logs=None, module=None, pin=None):
        version = ComponentVersion(component, self.object, library=library)
        installed = False
        try:
            self.install(library=library)
            installed = True
            version.load(logs=logs, module=module)
            if pin is not None:
                version.pin(pin)
            return version
        except BaseException as error:
            version.close()
            if installed:
                try:
                    self.uninstall(library=library, wait=10)
                except OSError as cleanup:
                    error.add_note('native module cleanup failed: '+str(cleanup))
            raise
