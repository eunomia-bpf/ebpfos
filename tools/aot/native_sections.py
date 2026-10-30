"""Place unmatched allocated inputs inside Linux's existing memory ranges.

Inline assembly may emit section names absent from the native linker script.
Leaving those as orphans can put storage beyond the kernel reservation or BSS
clear range. Keep the native script's matched records and add only its missing
input selectors, classified by ELF flags. Bytes and relocations stay untouched.
"""
from fnmatch import fnmatchcase
from pathlib import Path
import re

from tools.aot.elf import ELF


def closing(text, begin, left, right):
    depth, quoted, escaped = 0, False, False
    for index in range(begin, len(text)):
        char = text[index]
        if quoted:
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == '"':
                quoted = False
            continue
        if char == '"':
            quoted = True
        elif char == left:
            depth += 1
        elif char == right:
            depth -= 1
            if not depth:
                return index
    raise ValueError('unterminated native linker script expression')


def input_patterns(script):
    # Kernel input selectors use wildcard objects. Include patterns nested in
    # SORT/KEEP expressions; expression wrapper names cannot match a section
    # unless they are also literal input patterns.
    patterns = []
    for match in re.finditer(r'\*\s*\(', script):
        begin = match.end() - 1
        end = closing(script, begin, '(', ')')
        body = script[begin + 1:end]
        for token in re.finditer(r'"[^"\n]*"|[^\s(),]+', body):
            if body[token.end():].lstrip().startswith('('):
                continue
            patterns.append(token.group())
    return [pattern.strip('"') for pattern in patterns]


def complete_script(script, sections):
    patterns = input_patterns(script)
    additions = {}
    for section in sections:
        flags = section.header[2]
        if not flags & 2 or any(fnmatchcase(section.name, pattern) for pattern in patterns):
            continue
        target = '.text' if flags & 4 else '.bss' if section.header[1] == 8 and flags & 1 else \
                 '.data' if flags & 1 else '.rodata'
        rows = additions.setdefault(target, {})
        rows[section.name] = max(rows.get(section.name, 1), section.header[8], 1)
    edits = []
    for target, rows in additions.items():
        match = re.search(r'(?<![\w.])' + re.escape(target) + r'\s*:[^{]*\{', script)
        if not match:
            raise ValueError('native linker script lacks output section ' + target)
        begin = match.end() - 1
        end = closing(script, begin, '{', '}')
        boundary = {'.data': '_edata', '.bss': '__bss_stop'}.get(target)
        if boundary:
            marker = re.search(r'\b' + boundary + r'\s*=', script[begin:end])
            if not marker:
                raise ValueError('native linker script lacks boundary ' + boundary)
            end = begin + marker.start()
        text = '\n /* Allocated inputs without a native script selector. */\n'
        for name, alignment in sorted(rows.items()):
            quoted = '"' + name.replace('\\', '\\\\').replace('"', '\\"') + '"'
            text += f' . = ALIGN({alignment});\n'
            # Preserve the linker's automatic start/stop interface for input
            # names that are valid C identifiers, including its alignment.
            identifier = re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name)
            if identifier:
                text += f' PROVIDE(__start_{name} = .);\n'
            text += f' KEEP(*({quoted}))\n'
            if identifier:
                text += f' PROVIDE(__stop_{name} = .);\n'
        if target == '.bss':
            # The native script rounds the ordinary BSS before its stop
            # marker; extend that same clear range over the new inputs.
            text += ' . = ALIGN(4096);\n'
        edits.append((end, text))
    for position, text in sorted(edits, reverse=True):
        script = script[:position] + text + script[position:]
    return script


def link_arguments(arguments, work):
    arguments = list(arguments)
    if '-r' in arguments:
        return arguments
    for index, argument in enumerate(arguments):
        separate = argument in ('-T', '--script')
        prefix = '--script=' if argument.startswith('--script=') else '-T'
        if not separate and not argument.startswith(prefix):
            continue
        path = Path(arguments[index + 1] if separate else argument[len(prefix):])
        if not path.is_file():
            continue
        script = path.read_text()
        # The decompressor has a separate script and memory layout.
        if not all(marker in script for marker in ('_etext', '_edata', '__bss_stop')):
            continue
        sections = []
        for at, value in enumerate(arguments):
            if at and arguments[at - 1] == '-o':
                continue
            candidate = Path(value)
            if candidate.suffix == '.o' and candidate.is_file():
                # Kbuild also links generated LLVM bitcode here (export and
                # timestamp objects). Its native linker still compiles those;
                # assembly sections already emitted to ELF need placement.
                with candidate.open('rb') as stream:
                    if stream.read(4) != b'\x7fELF':
                        continue
                sections.extend(ELF(candidate, load_symbols=False).sections)
        completed = complete_script(script, sections)
        if completed != script:
            output = Path(work) / 'native-sections.lds'
            output.write_text(completed)
            arguments[index + 1 if separate else index] = str(output) if separate else prefix + str(output)
        break
    return arguments
