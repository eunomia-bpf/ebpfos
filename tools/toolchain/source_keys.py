"""Content keys for the sources and flags actually linked into a tool.

Ninja owns the build graph. Clang owns C/C++ lexing; comment/position changes
therefore do not invalidate compiler units. Binary bytes are not code keys.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

from tools import toolchain


class SourceKeys:
    def __init__(self, source_root, cache, work=None):
        self.root, self.cache = Path(source_root).resolve(), cache
        if work is None:
            with toolchain.configured(source_root=self.root) as configured:
                self.work = configured
        else:
            self.work = Path(work)
        self.version = subprocess.check_output(['llvm-config-18', '--version'], text=True).strip()
        self.commands = None
        self.tools = {}
        self.files = {}
        self.environments = {}
        self.recipe_key = None

    def normalized(self, value):
        value = re.sub(r'/workspaces/store/toolchain/[0-9a-f]+/', '$TOOLCHAIN/', value)
        value = re.sub(r'/native-BPF-[0-9a-f]+/', '/native-BPF/', value)
        for prefix, label in [(self.work/'source', '$SOURCE'),
                              (self.root, '$SOURCE'), (self.work, '$BUILD')]:
            value = value.replace(str(prefix), label)
        return value

    def tokens(self, path):
        path = Path(path)
        stamp = (str(path), path.stat().st_mtime_ns, path.stat().st_size)
        if stamp in self.files:
            return self.files[stamp]
        from tools.eval.whole_image.cache import key
        identity = key(dict(kind='clang-raw-source-tokens-v4', input=self.cache.file(path),
                            llvm=self.version))
        saved = self.cache.read(identity)
        if saved is not None and 'environment' in saved[0]:
            result = saved[0]['tokens']
            environment = saved[0]['environment']
        else:
            digest = hashlib.sha256()
            environment = set()
            process = subprocess.Popen(
                ['clang-18', '-cc1', '-std=c++17', '-dump-raw-tokens', '-x', 'c++', str(path)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            buffer = b''
            directive, spaced = None, False
            def add(token):
                digest.update(len(token).to_bytes(8, 'little'))
                digest.update(token)
            for line in process.stdout:
                buffer += line
                if b'\tLoc=<' not in line:
                    continue
                body = buffer.rsplit(b'\tLoc=<', 1)[0]
                ending = body.rfind(b"'\t")
                token = body[:ending+1]
                kind = token.split(b' ', 1)[0]
                spelling = token[token.find(b"'")+1:-1]
                if kind == b'comment':
                    spaced = True
                elif kind == b'unknown' and spelling.isspace():
                    if b'\n' in spelling and directive is not None:
                        add(b'directive-end')
                        directive = None
                    spaced = True
                else:
                    if kind == b'hash' and b'[StartOfLine]' in body:
                        directive = []
                        add(b'directive-start')
                    elif directive is not None:
                        # Whitespace before a macro's '(' changes its meaning.
                        if directive[:1] == [b'define'] and len(directive) == 2 and kind == b'l_paren':
                            add(b'object-macro' if spaced else b'function-macro')
                        directive.append(spelling)
                    add(token)
                    environment.update(value.decode() for value in re.findall(
                        rb'\b(?:EBPFOS_|P_X86_)[A-Z0-9_]+\b', token))
                    spaced = False
                buffer = b''
            process.stdout.close()
            if process.wait():
                raise RuntimeError('Clang could not tokenize '+str(path))
            result = digest.hexdigest()
            environment = sorted(environment)
            self.cache.put(identity, dict(kind='clang-raw-source-tokens-v4',
                                          tokens=result, environment=environment))
        self.environments[str(path)] = environment
        self.files[stamp] = result
        return result

    def tool(self, name):
        if name in self.tools:
            return self.tools[name]
        if name in ('opt-18', 'llc-18', 'llvm-objcopy-18'):
            result = dict(upstream=name, version=self.version, environment=[])
            self.tools[name] = result
            return result
        from tools.eval.whole_image.cache import key
        if self.recipe_key is None:
            self.recipe_key = key(dict(source=toolchain.key(source_root=self.root),
                recipe=self.normalized((self.work/'build.ninja').read_text())))
        identity = key(dict(kind='tool-source-descriptor-v2', recipe=self.recipe_key, tool=name))
        saved = self.cache.read(identity)
        if saved is not None:
            self.tools[name] = saved[0]
            return saved[0]
        # A reused executable may leave this snapshot with no generated headers.
        # Ninja owns those prerequisites; materialize headers, never the tool.
        targets = subprocess.check_output(
            ['ninja', '-C', str(self.work), '-t', 'targets', 'all'], text=True)
        headers = []
        for line in targets.splitlines():
            target, separator, rule = line.rpartition(': ')
            path = Path(target)
            if separator and rule == 'CUSTOM_COMMAND' and not path.is_absolute() and (
                    path.suffix in ('.h', '.inc')) and not (self.work/path).exists():
                headers.append(target)
        if headers:
            subprocess.run(['cmake', '--build', str(self.work), '--target', *headers], check=True)
        if self.commands is None:
            # Ninja supplies archive outputs and expands its response files.
            # Parsing only "-o" misses the backend's static-library sources.
            database = json.loads(subprocess.check_output(
                ['ninja', '-C', str(self.work), '-t', 'compdb', '-x'], text=True))
            self.commands = {os.path.relpath(self.work / row['output'], self.work):
                             shlex.split(row['command']) for row in database}
            for argv in self.commands.values():
                while argv and argv[0] in (':', '&&'):
                    argv.pop(0)
                while argv and argv[-1] in (':', '&&'):
                    argv.pop()
        outputs = self.commands
        selected, pending, visited = [], ['bin/'+name], set()
        while pending:
            output = pending.pop()
            if output in visited:
                continue
            visited.add(output)
            argv = outputs.get(output)
            if argv is None:
                continue
            selected.append(argv)
            dependencies = (os.path.relpath(self.work / arg, self.work)
                            for arg in argv if arg.endswith(('.o', '.a', '.so')))
            pending.extend(arg for arg in dependencies if arg in outputs and arg != output)
        if not selected:
            raise RuntimeError('No Ninja compilation recipe for '+name)
        files, flags = {}, []
        environment = set()
        for argv in selected:
            overlays = {}
            for index, arg in enumerate(argv[:-1]):
                if arg == '-ivfsoverlay':
                    for entry in json.loads(Path(argv[index+1]).read_text())['roots']:
                        if entry.get('type') == 'file':
                            overlays[entry['name']] = Path(entry['external-contents'])
            normalized = []
            skip = False
            for arg in argv:
                if skip:
                    skip = False
                    continue
                if arg in ('-o', '-MF', '-MT', '-ivfsoverlay'):
                    skip = True
                    continue
                normalized.append(self.normalized(arg))
            normalized[0] = Path(normalized[0]).name
            flags.append(normalized)
            if '-c' not in argv:
                continue
            source = Path(argv[argv.index('-c')+1])
            target = argv[argv.index('-o')+1]
            dependencies = subprocess.check_output(
                ['ninja', '-C', str(self.work), '-t', 'deps', target], text=True)
            headers = [Path(line.strip()) for line in dependencies.splitlines() if line.startswith('    /')]
            if not headers:
                # Dependency discovery only; this never builds the tool.
                command = argv[:]
                for option in ('-o', '-MF', '-MT'):
                    if option in command:
                        index = command.index(option)
                        del command[index:index+2]
                command = [arg for arg in command if arg not in ('-c', '-MD')]
                dependency_file = subprocess.check_output([*command, '-M'], cwd=self.work, text=True)
                headers = [Path(value) for value in shlex.split(
                    dependency_file.replace('\\\n', ' ')).copy()[1:]]
            for path in set([source, *headers]):
                if not path.is_absolute():
                    path = self.work/path
                if not path.is_file():
                    continue
                actual = overlays.get(str(path), path)
                files[self.normalized(str(path))] = self.tokens(actual)
                environment.update(self.environments[str(actual)])
        if any('libbpf.a' in arg for argv in selected for arg in argv):
            library = self.root/'kernel/tools/lib/bpf'
            for path in sorted(library.rglob('*')):
                if path.is_file() and path.suffix in ('.c', '.h'):
                    files[self.normalized(str(path))] = self.tokens(path)
        result = dict(source=files, flags=flags, llvm=self.version,
                      environment=sorted(environment))
        self.tools[name] = result
        self.cache.put(identity, result)
        return result
