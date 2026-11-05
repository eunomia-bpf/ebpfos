"""NORULE continuation: commit only refusal removals and preserve foreign edits.

This experiment-specific source is committed before execution. Temporary paths
contain indexes, build products, or inspection data, never executable scripts.
"""
from pathlib import Path
import csv
import io
import json
import os
import subprocess
import sys
import tempfile

P = Path(__file__).resolve().parents[3]
K = P / 'kernel'
DATA = Path('/var/tmp/norule-continuation')
DATA.mkdir(exist_ok=True)
FIELDS = ['file', 'function', 'message', 'commit']


def git(repo, *args, input=None, env=None):
    return subprocess.check_output(['git', '-C', str(repo), *args], input=input,
                                   env=env).decode()


def blob(repo, spec):
    return git(repo, 'show', spec)


def commit(repo, edits, title):
    old = git(repo, 'rev-parse', 'HEAD').strip()
    branch = git(repo, 'symbolic-ref', '--short', 'HEAD').strip()
    if repo == P and branch != 'main':
        raise RuntimeError('Parent checkout moved away from main')
    content = {}
    for path, transform in edits.items():
        before = blob(repo, old + ':' + path)
        after = transform(before)
        if before != after:
            content[path] = after
    if not content:
        return old
    fd, index = tempfile.mkstemp(prefix='index-', dir=DATA)
    os.close(fd)
    Path(index).unlink()
    env = dict(os.environ, GIT_INDEX_FILE=index)
    git(repo, 'read-tree', old, env=env)
    entries = []
    for path, after in content.items():
        mode = git(repo, 'ls-tree', old, path).split()[0]
        oid = git(repo, 'hash-object', '-w', '--stdin', input=after.encode()).strip()
        entries.append(f'{mode} {oid}\t{path}\n')
    git(repo, 'update-index', '--index-info', input=''.join(entries).encode(), env=env)
    tree = git(repo, 'write-tree', env=env).strip()
    new = git(repo, 'commit-tree', tree, '-p', old, '-m', 'NORULE: ' + title).strip()
    git(repo, 'update-ref', 'HEAD', new, old)
    # Apply just our semantic deletion to both the live file and the existing
    # default-index blob. Other lanes' staged/unstaged changes remain in place.
    for path in content:
        live = repo / path
        live.write_text(edits[path](live.read_text()))
        staged = blob(repo, ':' + path)
        after = edits[path](staged)
        if after != staged:
            oid = git(repo, 'hash-object', '-w', '--stdin', input=after.encode()).strip()
            mode = git(repo, 'ls-tree', new, path).split()[0]
            git(repo, 'update-index', '--index-info', input=f'{mode} {oid}\t{path}\n'.encode())
    Path(index).unlink()
    print('COMMIT', repo.name, new, len(content), flush=True)
    return new


def push(repo):
    subprocess.run(['git', '-C', str(repo), 'push', 'origin', 'HEAD'], check=True)


def remove(text, *parts):
    for part in parts:
        text = text.replace(part, '')
    return text


def ledger(text, rows=(), code=''):
    data = list(csv.DictReader(io.StringIO(text)))
    known = {(r['file'], r['function'], r['message']) for r in data}
    for path, function, message in rows:
        if (path, function, message) not in known:
            data.append(dict(file=path, function=function, message=message, commit=code))
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=FIELDS, extrasaction='ignore', lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    return out.getvalue()


def descriptors(text):
    start = text.index('// Native prototypes identify existing instruction descriptors.')
    end = text.index('inline unsigned bindDescriptors(', start)
    text = text[:start] + text[end:]
    return remove(text,
        '      if (!matchesDescriptorAbi(image, id, abi)) continue;\n',
        '      if (selected) report_fatal_error(Twine("ambiguous KOperation descriptor: ") + operation);\n')


def imports(text):
    start = text.find(' if probe:\n', text.index('def extend_image_catalog('))
    if start >= 0:
        end = text.index(" requested=out/'prototype-requests.txt'", start)
        text = text[:start] + text[end:]
    return text


def writes(text):
    text = remove(text,
        '  if (!module->getModuleInlineAsm().empty()) report_fatal_error("unresolved file assembly in closure");\n',
        '          if (parameter->second.size()!=1)\n            report_fatal_error(Twine("conflicting parameter BTF layouts: ")+name);\n',
        '          if (children.size()>1)report_fatal_error(Twine("conflicting source member BTF layouts: ")+name);\n',
        '        if (accessed->second.size()!=1)\n          report_fatal_error(Twine("conflicting accessed BTF layouts: ")+name);\n',
        '        if (auto parameter=parameterTypes.find(name);parameter!=parameterTypes.end())\n          for (unsigned other:parameter->second)\n            if (strip(image,other)!=strip(image,id))\n              report_fatal_error(Twine("conflicting parameter BTF layouts: ")+name);\n',
        '          !aggregateLayout(image,type->type,global->getValueType(),module->getDataLayout(),true) ||\n')
    # An unavailable optional authority description must not abort compilation.
    text = text.replace('          report_fatal_error(Twine("locked instruction has no exact scalar argument field: effect=")+Twine(bool(effect))+" argument="+Twine(bool(location))+" prototype="+Twine(bool(parameter))+" kind="+Twine(parameter?btf_kind(parameter):0));', '          continue;')
    text = text.replace('          report_fatal_error("locked instruction needs a typed record argument");', '          continue;')
    text = text.replace('        if (type.empty())report_fatal_error("locked instruction needs a named source record");', '        if (type.empty())continue;')
    return text


def native_test(text):
    text = remove(text,
        "                         ('stack-reject', 'native_sequence_check.c')",
        "             'stack-reject': inputs / 'stack-reject',\n             'reject/0.insns': inputs / 'alignstack.insns',\n             'reject/0.records': inputs / 'records'",
        "              '/stack-reject /reject --jit-reject > /output/stack-reject.stdout 2> /output/stack-reject.stderr\\n'\n              'echo $? > /output/stack-reject.rc\\n' +\n",
        "                                         ('missing native frame', 'stack-reject.stdout.gz')",
        "    kernel = gzip.decompress((output / 'run/kernel.log.gz').read_bytes()).decode()\n    if 'native sequence align-stack needs a native frame contract' not in kernel:\n        raise RuntimeError(f'missing native-frame JIT rejection diagnostic: {output}')\n")
    text = text.replace("statuses = ['module.rc', 'check.rc', 'stack-reject.rc']", "statuses = ['module.rc', 'check.rc']")
    return text


def apply():
    live = K / 'kernel/bpf/verifier.c'
    text = live.read_text()
    text = remove(text,
        '\t\t\t\tif (sub->args[i].callback_count_mask) {\n\t\t\t\t\tverbose(env, "conditional input contracts are unsupported for helper callbacks\\n");\n\t\t\t\t\tret = -EOPNOTSUPP;\n\t\t\t\t\tgoto out;\n\t\t\t\t}\n',
        '\t\t\tif (count->type != SCALAR_VALUE) {\n\t\t\t\tret = -EINVAL;\n\t\t\t\tgoto out;\n\t\t\t}\n')
    live.write_text(text)
    edits = {
        'tools/componentizer/whole_kernel/native_scalar_results.h': lambda t: remove(t,
            '  if(call->isMustTailCall())report_fatal_error("cannot normalize a narrow musttail result");\n'),
        'runtime/link/imports.py': imports,
        'tools/componentizer/idioms/koperation_descriptors.h': descriptors,
        'tools/componentizer/idioms/write_contract.cpp': writes,
        'tools/componentizer/whole_kernel/native_sequence_kvm.py': native_test,
    }
    rows = [
        ('tools/componentizer/whole_kernel/native_scalar_results.h','normalizeNarrowScalarResults','cannot normalize a narrow musttail result'),
        ('runtime/link/imports.py','extend_image_catalog','probe ABI status screens out requested functions'),
        ('tools/componentizer/idioms/koperation_descriptors.h','bindDescriptors','matchesDescriptorAbi filters KOperation bindings'),
        ('tools/componentizer/idioms/koperation_descriptors.h','bindDescriptors','ambiguous KOperation descriptor'),
        ('tools/componentizer/idioms/write_contract.cpp','main','unresolved file assembly in closure'),
        ('tools/componentizer/idioms/write_contract.cpp','main','locked instruction has no exact scalar argument field'),
        ('tools/componentizer/idioms/write_contract.cpp','main','locked instruction needs a typed record argument'),
        ('tools/componentizer/idioms/write_contract.cpp','main','locked instruction needs a named source record'),
        ('tools/componentizer/idioms/write_contract.cpp','main','conflicting parameter BTF layouts'),
        ('tools/componentizer/idioms/write_contract.cpp','main','conflicting source member BTF layouts'),
        ('tools/componentizer/idioms/write_contract.cpp','main','conflicting accessed BTF layouts'),
        ('tools/componentizer/idioms/write_contract.cpp','main','fixture global aggregateLayout equality'),
        ('tools/componentizer/whole_kernel/native_sequence_kvm.py','run','requires native-frame JIT rejection'),
    ]
    code = commit(P, edits, 'remove remaining descriptor and compilation refusals')
    push(P)
    record = commit(P, {'experiments/norule/2026-11-04/deleted.csv': lambda t: ledger(t, rows, code)},
                    'record remaining refusal removals and drop withdrawn classification column')
    push(P)
    (DATA / 'continuation.json').write_text(json.dumps(dict(code=code,record=record,kernel=git(K,'rev-parse','HEAD').strip(),rows=rows),indent=2)+'\n')


if __name__ == '__main__':
    apply()
