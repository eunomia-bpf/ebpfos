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
    try:git(repo, 'update-ref', 'HEAD', new, old)
    except subprocess.CalledProcessError:
        if git(repo, 'rev-parse', 'HEAD').strip()==old:raise
        Path(index).unlink(missing_ok=True)
        return commit(repo,edits,title)
    # Apply just our semantic deletion to both the live file and the existing
    # default-index blob. Other tasks' staged/unstaged changes remain in place.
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


def body(text, name, replacement):
    import re
    # C helpers here have braces only in source, never in quoted strings.
    start=re.search(r'\b'+re.escape(name)+r'\s*\([^;]*?\)\s*\{',text,re.S)
    if not start:return text
    opening=text.index('{',start.start());depth=1;end=opening+1
    while depth:
        depth+=(text[end]=='{')-(text[end]=='}');end+=1
    return text[:opening+1]+'\n'+replacement+'\n'+text[end-1:]


def third():
    edits={};rows=[]
    def edit(path,fn,msg,before,after=''):
        prior=edits.get(path,lambda t:t)
        edits[path]=lambda t,p=prior,a=before,b=after:p(t).replace(a,b)
        if before in blob(P,'HEAD:'+path):rows.append((path,fn,msg))
    path='runtime/link/component_epoch.h'
    edit(path,'epoch_components','component epochs refuse operations tables',
         'if(!versions[i]||versions[i]->table_count)', 'if(!versions[i])')
    edit(path,'epoch_components','duplicate member name',
         ' for(size_t i=1;i<total;++i)if(!strcmp(view->members[i-1].name,view->members[i].name))return -EEXIST;\n')
    path='runtime/link/component_version.c'
    edit(path,'rt_component_version_reuse_side','side map must be unopened',
         '  if(bpf_map__fd(map)>=0){close(old);return -EINVAL;}\n')
    start='  const struct btf_type *a=side_scalar(bpf_object__btf(next->object),\n'
    def side_types(t):
        a=t.find(start)
        if a<0:return t
        b=t.index('  char *source=NULL;',a)
        # Keep the existing error local used by source resolution and reuse.
        return t[:a]+'  int error;\n'+t[b:]
    prior_side=edits[path]
    edits[path]=lambda t:side_types(prior_side(t))
    rows.append((path,'rt_component_version_reuse_side','side storage BTF type/size/encoding equality'))
    edit(path,'rt_component_version_reuse_side','side-source identity equality',
         '  if(next->side_source&&strcmp(next->side_source,source)){free(source);close(old);return -EXDEV;}\n')
    edit(path,'rt_component_version_open','side module identity equality',
         ' if (v->side_source&&strcmp(v->side_source,module?module:""))return -EXDEV;\n')
    edit(path,'rt_component_version_open','module already assigned',
         ' if(v->module)return -EALREADY;\n')
    edit(path,'rt_component_version_add_target','duplicate target binding',
         ' for(size_t i=0;i<entry->binding_count;++i)if(!strcmp(entry->bindings[i],target))return -EEXIST;\n')
    edit('runtime/link/component_version.py','ComponentVersion.bind','layout epochs require global binding',
         "        if epoch and scope != 'global':\n            raise OSError(errno.EOPNOTSUPP, 'layout epochs require global binding')\n")
    path='runtime/link/epoch_snapshot.h'
    edit(path,'rt_epoch_snapshot_frame_bytes','reject larger-than-required frame',
         'return bytes==prefix+snapshot->capacity*stride?0:-22;', 'return bytes<prefix+snapshot->capacity*stride?-22:0;')
    edit(path,'rt_epoch_snapshot_add_disjoint','snapshot ready-state requirement',
         'if(snapshot->ready||!snapshot->targets||!snapshot->backup||(previous_count&&!previous))',
         'if(!snapshot->targets||!snapshot->backup||(previous_count&&!previous))')
    edit(path,'rt_epoch_snapshot_add_disjoint','previous population state and identity requirements',
         'if(!other||other==snapshot||!other->ready||other->count>other->capacity||', 'if(!other||other->count>other->capacity||')
    edit(path,'rt_epoch_snapshot_commit','snapshot ready and header count equality',
         ' if(!snapshot->ready||header->count!=snapshot->count)return -22;\n')
    edit(path,'rt_epoch_snapshot_commit','unused header after count refusal removal',
         ' const struct rt_epoch_population_header *header=frame;\n')
    edit(path,'rt_epoch_snapshot_restore','snapshot ready-state requirement',' if(!snapshot->ready)return;\n')
    prior=edits[path]
    edits[path]=lambda t:body(prior(t),'rt_epoch_snapshot_overlaps',' return 0;')
    rows.append((path,'rt_epoch_snapshot_overlaps','payload overlap refusal'))
    path='runtime/link/epoch_capture.h'
    edit(path,'rt_epoch_snapshot_enumerate_add','snapshot ready/enumerated state requirement',
         'if(s->ready||s->enumerated||!s->targets)', 'if(!s->targets)')
    edit(path,'rt_epoch_snapshot_capture_all','population enumeration-state requirement',
         'if(!s||!s->enumerated||s->count>s->capacity||', 'if(!s||s->count>s->capacity||')
    edit(path,'rt_epoch_snapshot_capture_all','duplicate population identity',
         '  for(unsigned int j=0;j<i;++j)if(set[j]==s)return -22;\n')
    edit(path,'rt_epoch_snapshot_capture_all','mixed captured-state refusal',' if(captured)return captured==count?0:-22;\n')
    edit(path,'rt_epoch_snapshot_prepare_captured','capture/frame identity protocol',
         ' if(!s->captured||s->frame!=frame||s->frame_bytes!=bytes)return -22;\n')
    prior_capture=edits[path]
    edits[path]=lambda t:body(body(prior_capture(t),'rt_epoch_capture_overlap',' return 0;'),'rt_epoch_capture_buffer',' return 0;')
    rows.extend([(path,'rt_epoch_capture_overlap','capture buffer overlap refusal'),(path,'rt_epoch_capture_buffer','capture data/control span exclusivity refusals')])
    path='tools/componentizer/migrate/typed_migration.cpp'
    edit(path,'main','reverse migration requires default added-field value',
         '   if(reverse)output<<" if (source->"<<added->name<<"!="<<defaultValue<<"ULL) return -34;\\n";\n')
    edit(path,'main','migration requires null pointer values',
         '   if(guarded)for(auto &leaf:guardedCopies)if(leaf.pointer)\n    output<<" if (source->"<<leaf.path.substr(1)<<") return -34;\\n";\n')
    def generated_assertions(t):
        lines=t.splitlines(True)
        return ''.join(line for line in lines if '_Static_assert' not in line)
    prior_typed=edits[path]
    edits[path]=lambda t:generated_assertions(prior_typed(t))
    rows.append((path,'main','generated BTF size/member/leaf compile-time assertions'))
    path='tools/componentizer/migrate/contained_graph.cpp'
    def graph(t):
        t=generated_assertions(t)
        a=t.find('   // All const values must already match, before the first mutable store.')
        if a>=0:
            b=t.index('   // Capture typed selectors before writing.',a)
            t=t[:a]+t[b:]
        t=''.join(line for line in t.splitlines(True) if not ('if(reverse)output<<' in line and 'return -34;' in line))
        t=t.replace('{"external_references_refuse_before_stores",true},{"inverse_requires_current_default",true}', '{"external_references_refuse_before_stores",true}')
        return t
    edits[path]=graph
    rows.extend([(path,'main','generated BTF size/subobject compile-time assertions'),(path,'main','readonly source/target value equality'),(path,'main','union zero-state precondition'),(path,'main','reverse migration requires default added-field value')])
    path='tools/componentizer/btf/build-btf-tools.sh'
    def build_btf(t):
        a=t.find('clang++ -O2 -I"$root/kernel/tools/lib"',t.find('-o "$work/btf-versions"'))
        return t[:a] if a>=0 else t
    edits[path]=build_btf
    path='tools/componentizer/btf/test_btf_cpp.py'
    def owner_tests(t):
        a=t.find("        version = old['sample'][0]['version']")
        if a>=0:
            b=t.index("    print(",a);t=t[:a]+t[b:]
        return t.replace(', and ownership ambiguity: OK', ': OK')
    edits[path]=owner_tests
    rows.append((path,'main','ownership/type-version refusal-only assertions'))
    rows=[r for r in rows if not r[2].startswith('unused header')]
    code=commit(P,edits,'remove runtime epoch and generated migration policy refusals')
    push(P)
    commit(P,{'experiments/norule/2026-11-04/deleted.csv':lambda t:ledger(t,rows,code)},'record epoch and generated migration refusal deletions')
    push(P)
    source='tools/componentizer/btf/field_ownership.cpp'
    target='verifier/'+source
    original=blob(P,'HEAD:'+source)
    if (P/source).read_text()!=original or git(P,'diff','--cached','--',source).strip():
        raise RuntimeError('Ownership checker has foreign content; preserve it before relocation')
    (P/target).parent.mkdir(parents=True,exist_ok=True)
    (P/target).write_text(original.replace('#include "btf_model.h"','#include "../../../../tools/componentizer/btf/btf_model.h"'))
    (P/source).unlink()
    git(P,'add','--',source,target)
    git(P,'commit','--only',source,target,'-m','NORULE: move standalone field ownership checker into verifier')
    moved=git(P,'rev-parse','HEAD').strip()
    push(P)
    commit(P,{'experiments/norule/2026-11-04/deleted.csv':lambda t:ledger(t,[(source,'main','standalone field ownership/type-version checker disconnected')],moved)},'record disconnected ownership checker')
    push(P)
    (DATA/'third.json').write_text(json.dumps(dict(code=code,move=moved,rows=rows),indent=2)+'\n')


def fourth():
    edits={};rows=[]
    def edit(path,fn,msg,before,after=''):
        prior=edits.get(path,lambda t:t)
        edits[path]=lambda t,p=prior,a=before,b=after:p(t).replace(a,b)
        if before in blob(P,'HEAD:'+path):rows.append((path,fn,msg))
    p='runtime/link/component_version.c'
    edit(p,'member_types','native member cannot be entry member','if (!member || member->entry) return -EINVAL;', 'if (!member) return -EINVAL;')
    edit(p,'rt_component_version_create','duplicate member name',
         ' for (size_t i = 1; i < count; ++i)\n  if (!strcmp(v->members[i-1].name, v->members[i].name)) {rt_component_version_close(v);return -EEXIST;}\n')
    edit(p,'rt_component_version_create','duplicate entry member',
         'if (!member || member->entry) {rt_component_version_close(v);return -EINVAL;}',
         'if (!member) {rt_component_version_close(v);return -EINVAL;}')
    edit(p,'rt_component_version_add_target','target member must be entry',
         'if(!entry||!entry->entry)return -EINVAL;', 'if(!entry)return -EINVAL;')
    edit('runtime/link/component_version.py','ComponentVersion._open','nested operations table path refusal',
         "                if table.get('path'):\n                    raise OSError(errno.EOPNOTSUPP, 'nested operations tables require native BTF support')\n")
    p='runtime/link/btf_slots.h'
    edit(p,'rt_btf_storage_variable','duplicate named variable',
         '   if (found > 0 && found != (int)id) return -ENOTUNIQ;\n')
    edit(p,'rt_btf_storage_variable','duplicate section variable',
         '   if (found > 0 && found != (int)vars[i].type) return -ENOTUNIQ;\n')
    edit(p,'rt_btf_storage_variable','duplicate global variable',
         '    if (global > 0 && global != (int)vars[i].type) global = -ENOTUNIQ;\n    else if (global != -ENOTUNIQ) global = vars[i].type;', '    global = vars[i].type;')
    edit(p,'rt_btf_storage_variable','same-name local/base-image allocation refusal',
         ' for (uint32_t id = 1; id < btf__type_cnt(btf); ++id) {\n  const struct btf_type *type = btf__type_by_id(btf, id);\n  if (type && btf_is_var(type) && (int)id != global &&\n      btf_var(type)->linkage != BTF_VAR_GLOBAL_EXTERN &&\n      !strcmp(name, btf__name_by_offset(btf, type->name_off))) return -ENOTUNIQ;\n }\n')
    p='tools/componentizer/native_set/record_adapters.cpp'
    edit(p,'main','generated BTF value-size static assertion',
         '    source<<"_Static_assert(sizeof("<<name<<") == "<<size<<", \\"BTF value size\\");\\n";\n')
    # The source spelling above is also selected by its unique diagnostic.
    prior_adapters=edits[p]
    edits[p]=lambda t:''.join(l for l in prior_adapters(t).splitlines(True) if '_Static_assert' not in l)
    rows.append((p,'main','generated BTF value-size static assertion'))
    p='tools/componentizer/plan/ops_bindings.cpp'
    def assertions(t):
        t=t.replace('  out<<"static_assert(sizeof(struct "<<record<<")=="<<table->size<<");\\n";\n','')
        a=t.find('    out<<"static_assert(offsetof(struct ')
        if a>=0:
            b=t.index('    // Also check',a);t=t[:a]+t[b:]
        a=t.find('    out<<"typedef "<<declaration<<";\\nstatic_assert')
        if a>=0:
            b=t.index('    rows.push_back(',a);t=t[:a]+'    out<<"typedef "<<declaration<<";\\n";\n'+t[b:]
        a=t.find('       <<"static_assert(__builtin_types_compatible_p(')
        if a>=0:
            b=t.index('       <<"static inline int ebpfos_prepare_owned_operations',a);t=t[:a]+t[b:]
        return t
    edits[p]=assertions
    rows.extend([(p,'main','generated operations record/field size and offset assertions'),(p,'main','generated operations prototype compatibility assertion'),(p,'main','generated owner table/view type and overlap assertions')])
    p='tools/componentizer/migrate/typed_migration.cpp'
    edit(p,'main','stale refusal report fields','{"inverse_requires_current_default",true}', '{"inverse_requires_current_default",false}')
    edit(p,'main','stale null-pointer report field','report["requires_null_pointers"]=true;', 'report["requires_null_pointers"]=false;')
    p='tools/componentizer/migrate/contained_graph.cpp'
    edit(p,'walk','empty-union option admission gate',
         'if(!emptyUnionPolicy)throw std::runtime_error("union storage contains pointers or unsupported representation");')
    p='tools/componentizer/migrate/test_contained_graph.py'
    def graph_tests(t):
        lines=[]
        for l in t.splitlines(True):
            if any(s in l for s in ['struct old_record saved=a;z.reserved=1;', 'a.nodes[0].done=callback;assert(',
                   'struct new_record bad={.reserved=9,','unsigned char before[sizeof(bad)]',
                   'assert(rt_migrate_forward(&a,&bad)==-34','struct old_record bad_old=',
                   'unsigned char saved[sizeof(bad_old)]','assert(rt_migrate_reverse(&z,&bad_old)==-34']):continue
            lines.append(l)
        t=''.join(lines).replace('successful_copies=160,pre_store_refusals=320','successful_copies=160,pre_store_refusals=160')
        return t.replace('const_copies=128,const_pre_store_refusals=128','const_copies=128,const_pre_store_refusals=0')
    edits[p]=graph_tests
    rows.append((p,'main','refusal assertions for default state, pointer zero, and const equality'))
    p='tools/componentizer/migrate/test_empty_union_graph.py'
    def empty_tests(t):
        lines=[]
        for l in t.splitlines(True):
            if any(s in l for s in ['a.state.value.pointer=&outside;assert(', 'a.state.value.numeric=1;assert(',
                'a.state.value.callback=done;assert(', 'a.state.count=1;assert(', 'struct new_record bad={.state=',
                'struct old_record named={.state=', 'static void done(void){}']):continue
            lines.append(l)
        return ''.join(lines).replace('successful_copies=128,pre_store_refusals=512','successful_copies=128,pre_store_refusals=128')
    edits[p]=empty_tests
    rows.append((p,'main','refusal assertions for union zero and const equality'))
    rows=[r for r in rows if not r[2].startswith('stale ')]
    code=commit(P,edits,'remove remaining binding gates and generated compile-time assertions')
    push(P)
    commit(P,{'experiments/norule/2026-11-04/deleted.csv':lambda t:ledger(t,rows,code)},'record binding and generated assertion deletions')
    push(P)
    (DATA/'fourth.json').write_text(json.dumps(dict(code=code,rows=rows),indent=2)+'\n')


def fifth():
    edits={};rows=[]
    def edit(p,fn,msg,a,b=''):
        prior=edits.get(p,lambda t:t)
        edits[p]=lambda t,f=prior,x=a,y=b:f(t).replace(x,y)
        if a in step_text(p):rows.append((p,fn,msg))
    def step_text(p):return blob(P,'HEAD:'+p)
    edit('runtime/link/btf_slots.h','rt_btf_operations_path','duplicate member name',
         '     if (index != btf_vlen(type)) return -ENOTUNIQ;\n')
    edit('runtime/link/component_version.c','pinned_side_map','multiple pinned map identity refusal',
         '   if(found>=0&&found_id!=map.id){close(fd);error=-EXDEV;break;}\n')
    edit('runtime/link/image_link.c','create_link','duplicate method offset with different fd',
         '    if (methods[j].offset == offset && methods[j].fd != table->methods[i].entry->fd) {error = -ENOTUNIQ;break;}\n')
    edit('runtime/tests/side_fields_check.c','main','wrong module refusal-only assertion',
         ' check("wrong_module",rt_component_version_load(next,"/output/wrong-module","wrong_module")==-EXDEV);\n')
    edit('runtime/tests/side_fields_check.c','main','changed width refusal-only assertion',
         ' check("changed_width_refused",rt_component_version_reuse_side_fields(bad,first)==-EXDEV);\n')
    edit('tools/componentizer/migrate/test_layout_metadata.py','main','incompatible logical source prototype refusal-only case',
         "   for argument,valid in [(target,True),('record',False)]:", "   for argument,valid in [(target,True)]:")
    edit('tools/componentizer/migrate/test_layout_metadata.py','main','wrong logical source refusal diagnostic assertion',
         "    if not valid and b'incompatible logical source prototype: body' not in result.stderr:raise RuntimeError('wrong refusal')\n")
    edit('tools/componentizer/migrate/test_empty_union_graph.py','main','empty union default-policy refusal assertion',
         '  refused=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert refused.returncode\n')
    edit('tools/componentizer/migrate/test_empty_union_graph.py','main','stale default-policy claim',
         'default_policy_refuses=True,','')
    rows=[r for r in rows if not r[2].startswith('stale ')]
    code=commit(P,edits,'remove last storage identity gates and obsolete refusal assertions')
    push(P)
    commit(P,{'experiments/norule/2026-11-04/deleted.csv':lambda t:ledger(t,rows,code)},'record final storage gate and refusal test deletions')
    push(P)
    (DATA/'fifth.json').write_text(json.dumps(dict(code=code,rows=rows),indent=2)+'\n')


def compile_cleanup():
    edits={
      'runtime/link/component_version.c':lambda t:t.replace('int found=-ENOENT;uint32_t found_id=0;','int found=-ENOENT;').replace('found=fd;found_id=map.id;','found=fd;'),
      'runtime/link/image_link.c':lambda t:t.replace('   for (size_t j = 0; j < loaded; ++j)\n   if (error) break;\n',''),
      'runtime/link/epoch_capture.h':lambda t:t.replace(' unsigned int captured=0;\n','').replace('  captured+=!!s->captured;\n',''),
      'tools/componentizer/migrate/test_contained_graph.py':lambda t:t.replace('static void callback(struct node *p){(void)p;}\n',''),
    }
    commit(P,edits,'remove unused locals and empty loops left by refusal deletions')
    push(P)


def dead_side_check():
    def erase(t):
        start=t.find('static const struct btf_type *side_scalar(')
        if start<0:return t
        opening=t.index('{',start);depth=1;end=opening+1
        while depth:
            depth+=(t[end]=='{')-(t[end]=='}');end+=1
        return t[:start]+t[end:]
    commit(P,{'runtime/link/component_version.c':erase},'remove now-unused side-storage scalar checker after compile failure')
    push(P)


if __name__ == '__main__':
    dead_side_check()
