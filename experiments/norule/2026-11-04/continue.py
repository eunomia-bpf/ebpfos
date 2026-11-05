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


def kernel_checkpoint(edits, rows):
    code = commit(K, edits, 'remove added kernel-origin detach type refusal')
    push(K)
    old = git(P, 'rev-parse', 'HEAD').strip()
    path = 'experiments/norule/2026-11-04/deleted.csv'
    before = blob(P, old + ':' + path)
    after = ledger(before, rows, code)
    fd, index = tempfile.mkstemp(prefix='gitlink-index-', dir=DATA)
    os.close(fd)
    Path(index).unlink()
    env = dict(os.environ, GIT_INDEX_FILE=index)
    git(P, 'read-tree', old, env=env)
    oid = git(P, 'hash-object', '-w', '--stdin', input=after.encode()).strip()
    entries = f'160000 {code}\tkernel\n100644 {oid}\t{path}\n'.encode()
    git(P, 'update-index', '--index-info', input=entries, env=env)
    tree = git(P, 'write-tree', env=env).strip()
    new = git(P, 'commit-tree', tree, '-p', old, '-m', 'NORULE: record detach refusal deletion and advance kernel').strip()
    git(P, 'update-ref', 'HEAD', new, old)
    (P / path).write_text(after)
    git(P, 'update-index', '--index-info', input=entries)
    Path(index).unlink()
    push(P)
    print('KERNEL_CHECKPOINT', code, new, flush=True)


def second():
    kernel_checkpoint({'kernel/bpf/syscall.c': lambda t: t.replace(
        '\t/* Other link operations can wait for the helper\'s own Tasks Trace reader. */\n\tif (from_kernel && link->ops != &bpf_tracing_link_lops)\n\t\tret = -EOPNOTSUPP;\n\telse if (link->ops->detach)',
        '\tif (link->ops->detach)')},
        [('kernel/bpf/syscall.c','link_detach','kernel-origin detach requires tracing link type')])
    edits = {}
    rows = []
    def edit(path, function, message, before, after=''):
        prior = edits.get(path, lambda t: t)
        edits[path] = lambda t, p=prior, a=before, b=after: p(t).replace(a,b)
        if before in blob(P, 'HEAD:' + path):
            rows.append((path,function,message))
    edit('tools/componentizer/idioms/koperation_bindings.cpp','Bind::run',
         'CPU instance inference requires descriptor ABI type',
         ' && koperation_data::matchesDescriptorType(image, bound->type, "u64")')
    edit('tools/componentizer/component_link/task_routes.cpp','main','private caller path refused',
         'if(!plan.failures.empty())throw std::runtime_error("private caller path refused: "+*plan.failures.begin());')
    edit('tools/componentizer/component_link/task_routes.cpp','main','routing caller is not a read-only forwarder',
         '  if(!changes.count(name)&&!forwarder(*function,members))throw std::runtime_error("routing caller is not a read-only forwarder: "+name);\n')
    edit('tools/componentizer/component_link/task_routes.cpp','main','original import type equality',
         'if(!original||!sameType(global->getValueType(),original->getValueType()))', 'if(!original)')
    edit('tools/componentizer/migrate/native_epoch.cpp','users','optimized object population refused',
         'if(!records||records->empty()||population.getInteger("ir_candidates")!=int64_t(records->size()))', 'if(!records)')
    edit('tools/componentizer/migrate/native_epoch.cpp','main','native data binding type equality',
         'if(!original||!component_link::sameUnitType(global.getValueType(),original->getValueType(),seen))', 'if(!original)')
    edit('tools/componentizer/migrate/native_epoch.cpp','main','native callee binding changed',
         'if(!original||!component_link::sameUnitType(function.getFunctionType(),original->getFunctionType(),seen)||function.getCallingConv()!=original->getCallingConv())', 'if(!original)')
    edit('tools/componentizer/migrate/native_epoch.cpp','main','source ABI must be retained before optimization',
         'if(!original||!candidate||original->isDeclaration()||candidate->isDeclaration()||original->getCallingConv()!=CallingConv::C||original->isVarArg()||\n     original->hasFnAttribute(Attribute::AlwaysInline))',
         'if(!original||!candidate||original->isDeclaration()||candidate->isDeclaration())')
    edit('tools/componentizer/native_set/append_function_types.cpp','main','conflicting retained record graph',
         '    throw std::runtime_error(std::string("conflicting retained record graph: ")+\n                            btf__name_by_offset(source,t->name_off));\n')
    edit('tools/componentizer/native_set/append_function_types.cpp','main','existing interface collision',
         '  if(btf__find_by_name_kind(target,argv[i],BTF_KIND_FUNC)>0)throw std::runtime_error("existing interface collision");\n')
    def nominal(t):
        start=t.find(' // A changed nominal graph must not introduce a second CO-RE candidate')
        if start<0:return t
        end=t.index(' for(unsigned id=before_count;id<btf__type_cnt(extension);++id)\n  if(btf__add_type',start)
        return t[:start]+t[end:]
    path='tools/componentizer/native_set/append_function_types.cpp'
    prior=edits[path]
    edits[path]=lambda t:nominal(prior(t))
    rows.extend([(path,'main','conflicting retained nominal type'),(path,'main','new annotation on retained type')])
    edit('tools/componentizer/native_set/source_boundary_calls.h','selectSourceBoundaries','opaque source call has a conflicting native selection',
         '    if (!inserted.second && inserted.first->second != selected->second)\n      report_fatal_error("opaque source call has a conflicting native selection");\n')
    edit('tools/componentizer/native_set/source_boundary_calls.h','selectSourceBoundaries','opaque source call declaration restriction',
         'if (!function.isDeclaration() || selected == list.sources.end())', 'if (selected == list.sources.end())')
    for p,fn,msg,needle in [
      ('tools/componentizer/btf/btf_c_layouts.h','retainSourceCLayouts','conflicting source bitfield allocation units','    if(barrier->second.size()!=1)report_fatal_error("conflicting source bitfield allocation units");\n'),
      ('tools/componentizer/btf/btf_c_layouts.h','retainSourceCLayouts','conflicting source zero/flexible array bounds','   if(found->second.size()!=1)report_fatal_error("conflicting source zero/flexible array bounds");\n'),
      ('tools/componentizer/migrate/append_layout.cpp','main','ambiguous source field access','if(field)throw std::runtime_error("ambiguous source field access");'),
      ('tools/componentizer/migrate/append_layout.cpp','main','ambiguous source record','if(before && before!=record)throw std::runtime_error("ambiguous source record");'),
      ('tools/componentizer/migrate/epoch_metadata.cpp','main','ambiguous migration field','if(match)throw std::runtime_error("ambiguous migration field");'),
      ('tools/componentizer/migrate/object_fields.cpp','main','conflicting side fields','     if(auto found=additions.find(name);found!=additions.end()&&!sameFieldType(found->second,field))throw std::runtime_error("conflicting side fields");\n'),
      ('tools/componentizer/migrate/object_roots.h','description','ambiguous source record','   if(result&&result!=record)throw std::runtime_error("ambiguous source record");\n'),
      ('tools/componentizer/migrate/object_roots.h','rootShape','ambiguous cached record shape','    if(result&&result!=type)throw std::runtime_error("ambiguous cached record shape");\n'),
      ('tools/componentizer/migrate/object_roots.h','rootRecord','ambiguous cached source pointer type','  if(result&&result!=record)throw std::runtime_error("ambiguous cached source pointer type");\n'),
      ('tools/componentizer/migrate/object_roots.h','main','ambiguous original opaque record','    if(old&&old!=record)throw std::runtime_error("ambiguous original opaque record");\n'),
      ('tools/componentizer/migrate/pointer_core.h','main','ambiguous record argument shape','    if(shape&&shape!=type)throw std::runtime_error("ambiguous record argument shape");\n'),
      ('tools/componentizer/migrate/static_roots.cpp','main','ambiguous original static storage','    if(root&&root!=&global)throw std::runtime_error("ambiguous original static storage: "+identity);\n'),
      ('tools/componentizer/migrate/value_relayout.cpp','main','ambiguous source record','if(source.count(id) && source[id]!=record)throw std::runtime_error("ambiguous source record");'),
      ('tools/componentizer/migrate/layout_types.cpp','sourceRecord','ambiguous source layout',' for(auto *record:found->second)if(!same(result,record))\n  throw std::runtime_error("ambiguous source layout: "+name.str());\n'),
    ]:edit(p,fn,msg,needle)
    edit('tools/componentizer/migrate/field_records.h','recordFields','ambiguous field name',
         'if(!result.emplace(field.name,field).second)throw std::runtime_error("ambiguous field name");', 'result.emplace(field.name,field);')
    edit('tools/componentizer/migrate/value_layout.h','match','ambiguous record correspondence',
         'auto found=plan.records.emplace(a,z);if(!found.second && found.first->second!=z)throw std::runtime_error("ambiguous record correspondence");', 'plan.records.emplace(a,z);')
    edit('tools/componentizer/migrate/object_roots.h','opaqueSlots','ambiguous opaque owner slot',
         'if(pointerField(field,layout)&&!result.emplace(field.name,field).second)\n   throw std::runtime_error("ambiguous opaque owner slot");', 'if(pointerField(field,layout))result.emplace(field.name,field);')
    edit('tools/componentizer/migrate/enum_migration.h','mapping','enum mapping must cover every named value in both layouts',
         ' if(usedBefore.size()!=before.size()||usedAfter.size()!=after.size())\n  throw std::runtime_error("enum mapping must cover every named value in both layouts: "+a.name);\n')
    edit('tools/componentizer/migrate/enum_migration.h','mapping','enum values require a reversible correspondence',
         '  for(auto &previous:result) {\n   if((previous.before==from->second)!=(previous.after==to->second))\n    throw std::runtime_error("enum values require a reversible correspondence: "+a.name);\n  }\n')
    edit('tools/componentizer/migrate/enum_migration.h','mapping','enum mapping requires unique names',
         'if(from==before.end()||to==after.end()||!usedBefore.insert(from->first).second||\n     !usedAfter.insert(to->first).second)', 'if(from==before.end()||to==after.end())')
    edit('tools/componentizer/migrate/enum_migration.h','mapping','unused mapping coverage bookkeeping',
         ' std::set<std::string> usedBefore,usedAfter;std::vector<Value> result;', ' std::vector<Value> result;')
    # The bookkeeping deletion is not an additional rule.
    rows=[r for r in rows if r[2]!='unused mapping coverage bookkeeping']
    edit('tools/componentizer/plan/btf_set8_membership.py','main','conflicting same-image FUNC IDs',
         '            if name in providers and providers[name] != func_id:\n                raise ValueError(f"conflicting same-image FUNC IDs for {name}")\n')
    edit('tools/componentizer/plan/module_machine_frontier.py','main','conflicting initial targets',
         '            if len(observed) != 1:\n                raise ValueError(f"conflicting initial targets for {symbol}")\n')
    code=commit(P,edits,'remove type-version and routing policy refusals')
    push(P)
    commit(P,{'experiments/norule/2026-11-04/deleted.csv':lambda t:ledger(t,rows,code)},'record routing and type-version refusal deletions')
    push(P)
    (DATA/'second.json').write_text(json.dumps(dict(code=code,rows=rows,kernel=git(K,'rev-parse','HEAD').strip()),indent=2)+'\n')


def push(repo):
    while True:
        result=subprocess.run(['git','-C',str(repo),'push','origin','HEAD'])
        if not result.returncode:return
        branch=git(repo,'symbolic-ref','--short','HEAD').strip()
        git(repo,'fetch','origin',branch)
        old=git(repo,'rev-parse','HEAD').strip()
        remote=git(repo,'rev-parse','origin/'+branch).strip()
        if subprocess.run(['git','-C',str(repo),'merge-base','--is-ancestor',remote,old]).returncode:
            tree=git(repo,'merge-tree','--write-tree',old,remote).splitlines()[0]
            new=git(repo,'commit-tree',tree,'-p',old,'-p',remote,'-m','NORULE: integrate concurrent updates without changing foreign work').strip()
            git(repo,'update-ref','HEAD',new,old)


if __name__ == '__main__':
    second()
