"""Prepare a census-selected publication request; never a loader or safety gate.

Uses the existing retained service-path table and paginated publication
reader. Definition selection, actual loader entry mapping and execution
policy are separate records.
"""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import csv
import json
import os
import shutil
import subprocess
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2] if len(Path(__file__).resolve().parents)>2 else Path('/')
sys.path.insert(0,str(ROOT))

HERE=ROOT/'experiments/case5-verified-view' if len(Path(__file__).resolve().parents)>2 else Path(__file__).resolve().parent
# Official gVisor runsc 20261123.1 (apt index hash match), staged by the coordinator 2026-11-27;
# the native-gvisor arm runs the same untrusted container under it (systrap, host network).
GVISOR=Path('/workspaces/store/gvisor-runsc-20261127/x/usr/bin/runsc')
RUNSC='/usr/bin/runsc --root=/run/runsc --network=host --ignore-cgroups do -force-overlay=false -quiet -- '
STAGES=ROOT/'experiments/measure/rungs/04-isolation/2026-11-20/stages'


def upstream_index(args):
    """Retain upstream patch evidence for the functions actually loaded in 1622."""
    import gzip
    import re
    from urllib.parse import urlencode
    from urllib.request import urlopen
    publication=args.tree/'raw/usecase-applications/20261125-will-case5-mm-aot-view-02/run/publication.json.gz'
    actual=json.loads(gzip.decompress(publication.read_bytes()))['functions']
    definitions={r['function']:r for r in csv.DictReader(
        (HERE/'view-20261123/prepared/publication-definitions.csv').open())}
    rows=[]
    for item in actual:
        row=definitions[item['function']]
        rows.append(dict(function=item['function'],source=row['source'].replace('/ebpfos/source/',''),
            tier=item['tier'],copies=len(item['copies']),
            bound=sum(bool((c['load'].get('publication')or {}).get('published')) for c in item['copies'])))
    paths=args.upstream_path or sorted({r['source'] for r in rows if r['tier']=='verified'})
    until=args.upstream_until
    listing_stamp=until[:10].replace('-','')
    if args.dry_run:
        print(json.dumps(dict(functions=len(rows),source_files=len(paths),until=until,guest=False,build=False)));return
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'publication-1622.csv').open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    names={r['function']for r in rows if r['tier']=='verified'}
    def github(*arguments):
        import time
        for attempt in range(4):
            result=subprocess.run(['gh','api',*arguments],capture_output=True)
            transient=(re.search(rb'HTTP (429|500|502|503|504)\b',result.stderr)
                or any(term in result.stderr.lower() for term in
                    (b'timeout',b'timed out',b'connection reset',b'connection refused',b'tls handshake',b'eof')))
            if not result.returncode or not transient or attempt==3:return result
            time.sleep(2**attempt)
    def listing(path):
        result=[]
        for page in range(1,20):
            url='https://api.github.com/repos/torvalds/linux/commits?'+urlencode(dict(
                path=path,since='2026-08-09T00:00:00Z',until=until,per_page=100,page=page))
            target=args.out/('listing-'+listing_stamp+'-'+path.replace('/','_')+'-'+str(page)+'.json')
            if target.exists():items=json.loads(target.read_text())
            else:
                if shutil.which('gh'):
                    result=github(url);result.check_returncode();body=result.stdout
                else:
                    with urlopen(url,timeout=60)as response:body=response.read()
                target.write_bytes(body);items=json.loads(body)
            result.extend(items)
            if len(items)<100:break
        return result
    with ThreadPoolExecutor(max_workers=min(16,os.cpu_count()or 1))as pool:
        commits={r['sha']:r for items in pool.map(listing,paths)for r in items}
    cached_members={}
    for cached_patch in args.out.glob('*.patch'):
        for member in re.split(r'(?m)(?=^From [0-9a-f]{40} Mon Sep 17 00:00:00 2001$)',
                               cached_patch.read_text(errors='replace')):
            identity=re.match(r'^From ([0-9a-f]{40}) ',member)
            if identity:cached_members.setdefault(identity.group(1),(cached_patch,member))
    def merge_members(commit,record):
        records=[]
        for parent in record['parents'][1:]:
            page=1
            while True:
                target=args.out/('series-'+commit+'-'+parent['sha']+'-'+str(page)+'.json')
                if target.exists():comparison=json.loads(target.read_bytes())
                else:
                    url=('repos/torvalds/linux/compare/'+record['parents'][0]['sha']+
                         '...'+parent['sha']+'?per_page=100&page='+str(page))
                    result=github(url);result.check_returncode();body=result.stdout
                    target.write_bytes(body);comparison=json.loads(body)
                items=comparison['commits']
                for item in items:
                    if len(item.get('parents',[]))!=1:continue
                    for row in patch((item['sha'],item)):
                        row['series_commit']=commit
                        row['merged_date']=record['commit']['committer']['date']
                        records.append(row)
                if len(items)<100:break
                page+=1
        return records
    def patch(item):
        commit,record=item
        target=args.out/(commit+'.patch')
        cached=cached_members.get(commit)
        if cached:target=cached[0]
        if not target.exists():
            if shutil.which('gh'):
                result=github('repos/torvalds/linux/commits/'+commit,
                    '-H','Accept: application/vnd.github.patch')
                if (result.returncode and b'patch is taking too long' in result.stderr
                        and len(record.get('parents',[]))>1):
                    return merge_members(commit,record)
                result.check_returncode();body=result.stdout
            else:
                with urlopen('https://github.com/torvalds/linux/commit/'+commit+'.patch',timeout=60)as response:
                    body=response.read()
            target.write_bytes(body)
        text=cached[1] if cached else target.read_text(errors='replace')
        records=[]
        for member in re.split(r'(?m)(?=^From [0-9a-f]{40} Mon Sep 17 00:00:00 2001$)',text):
            identity=re.match(r'^From ([0-9a-f]{40}) ',member)
            if not identity:continue
            member_commit=identity.group(1)
            message,separator,diff=member.partition('\ndiff --git ')
            sections=('diff --git '+diff).split('\ndiff --git ') if separator else []
            changed_paths=[];functions=set();test_paths=[]
            for section in sections:
                header=section.splitlines()[0].removeprefix('diff --git ')
                path=header.split(' b/',1)[-1]
                changed_paths.append(path)
                if path.startswith('tools/testing/selftests/'):test_paths.append(path)
                for line in section.splitlines():
                    if line.startswith('@@'):
                        functions.update(name for name in re.findall(
                            r'\b([A-Za-z_]\w*)\s*\(',line.split('@@')[-1])
                            if name in names and definitions[name]['source'].replace('/ebpfos/source/','')==path)
            functions=sorted(functions)
            records.append(dict(commit=member_commit,functions=functions,
                changed_paths=changed_paths,userspace_test_paths=test_paths,
                fixes=re.findall(r'^Fixes: ([0-9a-f]+)',message,re.M),
                userspace_code=bool(re.search(r'^\s*#include\s+[<\"]',message,re.M)
                    and re.search(r'\bmain\s*\(',message)),
                merged_date=record['commit']['committer']['date'],patch=str(target),
                source_url='https://github.com/torvalds/linux/commit/'+member_commit,series_commit=commit))
        return records
    previous=args.out/'upstream-index.json'
    retained={r['commit']:r for r in json.loads(previous.read_text())}if previous.exists()else{}
    failures=[]
    try:
        with ThreadPoolExecutor(max_workers=min(16,os.cpu_count()or 1))as pool:
            pending={pool.submit(patch,item):item[0]for item in commits.items()}
            for future in pending:
                try:retained.update((r['commit'],r)for r in future.result())
                except Exception as error:
                    failures.append(error)
                    print(pending[future],'patch_error',type(error).__name__,flush=True)
    finally:
        records=sorted(retained.values(),key=lambda r:(r['merged_date'],r['commit']),reverse=True)
        previous.write_text(json.dumps(records,indent=2)+'\n')
    for record in records:
        if record['functions']:print(record['commit'],','.join(record['functions']),len(record['userspace_test_paths']))
    if failures:raise failures[0]


def selection(rows):
    counts=Counter(row['function'] for row in rows)
    selected=[];excluded=[]
    for row in rows:
        accepted=(counts[row['function']]==1 and row['match']=='exact' and
                  row['published_verified']=='1' and row['published_tier']=='verified')
        (selected if accepted else excluded).append(dict(row,
            selection='requested' if accepted else 'excluded',
            reason='unique exact census-accepted definition' if accepted else
                'duplicate retained name' if counts[row['function']]!=1 else
                'unmatched/ambiguous name' if row['match']!='exact' else
                'census definition is '+(row.get('published_tier') or 'unknown')))
    return selected,excluded


def prepare(args):
    from tools.aot.link import read_tiers
    with args.paths.open() as stream:rows=list(csv.DictReader(stream))
    selected,excluded=selection(rows)
    with ThreadPoolExecutor(max_workers=2) as pool:
        verification,compilation=list(pool.map(read_tiers,(args.verification,args.compilation)))
    verified=defaultdict(list);compiled=defaultdict(list)
    for row in verification:
        if row['record']=='function':verified[row['function']].append(row)
    for row in compilation:
        if row['record']=='function':compiled[row['function']].append(row)
    names=sorted(row['function'] for row in selected)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,records in (('publication-definitions',selected),('excluded-definitions',excluded)):
        keys=list(records[0]) if records else ['function']
        with (args.out/(name+'.csv')).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=keys);writer.writeheader();writer.writerows(records)
    (args.out/'functions.json').write_text(json.dumps(names,indent=2)+'\n')
    requests=[dict(id='case5-census1802-view',family='case5',files=str(args.files),functions=names)]
    (args.out/'requests.json').write_text(json.dumps(requests,indent=2)+'\n')
    candidates=json.loads(args.reproducers.read_text())
    records=[]
    for candidate in candidates:
        functions=[]
        for name in candidate['functions']:
            source=compiled[name][0] if len(compiled[name])==1 else {}
            verdict=verified[name][0] if len(verified[name])==1 else {}
            functions.append(dict(function=name,exact_compiled=len(compiled[name])==1 and source.get('compiled')=='1',
                source=source.get('source'),verified=verdict.get('verified'),tier=verdict.get('tier'),
                requested_in_view=name in names))
        records.append(dict(candidate,functions_in_image=functions,
            image_functions_present=all(f['exact_compiled'] for f in functions),
            actual_guest_reproducer='unmeasured; use only retained executable inputs'))
    (args.out/'reproducers.json').write_text(json.dumps(records,indent=2)+'\n')
    flat=[dict(id=r['id'],function=f['function'],image_functions_present=r['image_functions_present'],
        source_url=r['url'],kind=r['kind'],expected=r['expected'],**{k:v for k,v in f.items() if k!='function'})
          for r in records for f in r['functions_in_image']]
    with (args.out/'reproducer-functions.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(flat[0]));writer.writeheader();writer.writerows(flat)
    counts=Counter(r.get('published_tier') or 'unmatched' for r in rows if r['match']=='exact')
    summary=dict(report_only=True,retained=len(rows),exact_matches=sum(r['match']=='exact' for r in rows),
        requested_verified_definitions=len(names),matched_tiers=dict(counts),
        unmatched=sum(r['match']!='exact' for r in rows),reproducer_candidates=len(records),
        candidates_with_image_functions=sum(r['image_functions_present'] for r in records),
        actual_published_entries=None,actual_verified_execution=None,
        kernel='c6426300d83284b1a41d6fc039ca20944912e017',census_job=1802,
        source_paths=str(args.paths),publication=str(args.verification),
        limits=['static retained paths have indirect-transfer gaps','requested definitions are not necessarily independently bindable entries',
            'unreplaced callees retain the image baseline','image-link --verified-only is compatibility spelling, not a tier gate',
            'publication uses trusted loading; historical accepted labels and actual runtime flags stay separate'],
        build=False,producer=False,guest=False)
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    return summary


def file_operations():
    import mmap,os
    path=Path('/service-data/nginx/lower-before')
    expected=b'case5 retained lower bytes\n'
    with path.open('r+b') as stream:
        before=stream.read();stream.seek(0);stream.write(expected);stream.truncate();stream.flush();os.fsync(stream.fileno())
        with mmap.mmap(stream.fileno(),0) as mapped:
            mapped[:5]=b'VIEW!';mapped.flush()
    expected=b'VIEW!'+expected[5:]
    os.chmod(path,0o600)
    result=dict(before=before.decode(),expected=expected.decode(),actual=path.read_text(),
        bytes_equal=path.read_bytes()==expected,mode=path.stat().st_mode&0o777,
        access=os.access(path,os.R_OK|os.W_OK),namespaces={name:os.readlink('/proc/self/ns/'+name)for name in ('mnt','uts','ipc')})
    print(json.dumps(result))
    return 0 if result['bytes_equal'] and result['mode']==0o600 and result['access'] else 1


def retained_cases(args):
    import importlib
    kst=importlib.import_module('tools.eval.correctness.kselftest')
    archive=args.tree/'raw/kselftest-20261111b/work-native/run-guest/fast-initramfs.gz'
    available=kst.retained_archive(archive) if archive.is_file() else []
    wanted=('filesystems__overlayfs__dev_in_maps','filesystems__overlayfs__set_layers_via_fds','x86__test_mremap_vdso_64')
    selected=[name for name in available if any(name.endswith(w)for w in wanted)]
    if args.dry_run:
        print(json.dumps(dict(archive=str(archive),selected=selected,build=False)))
        return
    destination=args.tree/'raw/case5-view-20261123/retained';destination.mkdir(parents=True,exist_ok=True)
    if selected:kst.retained_archive(archive,destination,names=selected)
    records=[dict(case=name,available=any(path.endswith(name)for path in selected),archive=str(archive),
        archive_available=archive.is_file())for name in wanted]
    for name in ('CVE-2023-0386','CVE-2022-0847','CVE-2016-5195'):
        path=args.tree/('inputs/correctness/case5/'+name)
        records.append(dict(case=name,available=path.is_file(),checked_path=str(path)))
    (destination/'availability.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(dict(selected=selected,destination=str(destination),build=False)))


def build_reproducers(args):
    """Build upstream userland selftests in their one canonical output set."""
    import subprocess
    def describe(name,source,binary,returncode):
        validation=subprocess.run(['readelf','-h',str(binary)],capture_output=True,text=True)
        (args.out/(name+'.elf.txt')).write_text(validation.stdout+validation.stderr)
        return dict(case=name,source=str(source),binary=str(binary),
            build_returncode=returncode,elf_returncode=validation.returncode,
            bytes=binary.stat().st_size if binary.is_file() else None)
    if args.selftest_group in ('tstamp','btf') or (args.selftest_group=='mount'
            and args.selftest_case==['mntns_unbindable_test']):
        name={'tstamp':'tstamp_test','btf':'btf_names'}.get(args.selftest_group,'mntns_unbindable_test')
        destination=args.tree/'inputs/correctness/case5'/args.selftest_group
        source=HERE/{'tstamp':'tstamp/tstamp_test.c','btf':'post718-20261128/btf_names.c',
            'mount':'mount/mntns_unbindable_test.c'}[args.selftest_group]
        command=['cc','-O2','-Wall',str(source),'-o',str(destination/name)]
        if args.selftest_group=='mount':
            command[1:1]=['-I',str(ROOT/'kernel/tools/testing/selftests/filesystems/overlayfs')]
        if args.dry_run:
            print(json.dumps(dict(command=command,kernel_build=False,guest=False)));return 0
        destination.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
        with (args.out/(name+'.build.txt')).open('w')as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        record=dict(describe(name,source,destination/name,result.returncode),command=command)
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,records=[record]),indent=2)+'\n')
        print(json.dumps(record));return int(record['build_returncode']or record['elf_returncode'])
    if args.selftest_group=='post718':
        destination=args.tree/'inputs/correctness/case5/post718'
        source=HERE/'post718-20261128/memfd_pos.c'
        command=['cc','-O2','-Wall','-pthread','-I',str(ROOT/'kernel/tools/testing/selftests/memfd'),str(source),'-o',str(destination/'memfd_pos')]
        if args.dry_run:
            print(json.dumps(dict(command=command,kernel_build=False,guest=False)));return 0
        destination.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
        with (args.out/'memfd_pos.build.txt').open('w')as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        record=dict(describe('memfd_pos',source,destination/'memfd_pos',result.returncode),command=command)
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,records=[record]),indent=2)+'\n')
        print(json.dumps(record));return int(record['build_returncode']or record['elf_returncode'])
    if args.selftest_group=='mount':
        destination=args.tree/'inputs/correctness/case5/mount'
        cc=['cc','-O2','-Wall',str(HERE/'mount/unbindable_copy.c'),'-o',str(destination/'unbindable_copy')]
        if args.dry_run:
            print(json.dumps(dict(command=cc,script=str(HERE/'mount/loop_cycle.sh'),
                mkfs=str(args.mkfs), mkfs_ext4=str(args.mkfs_ext4), kernel_build=False,guest=False)));return 0
        destination.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
        with (args.out/'unbindable_copy.build.txt').open('w')as log:
            result=subprocess.run(cc,stdout=log,stderr=subprocess.STDOUT)
        (destination/'loop_cycle.sh').write_bytes((HERE/'mount/loop_cycle.sh').read_bytes())
        (destination/'loop_cycle.sh').chmod(0o755)
        records=[dict(describe('unbindable_copy',HERE/'mount/unbindable_copy.c',
            destination/'unbindable_copy',result.returncode),command=cc)]
        # The guest's busybox has no ext4 formatter; -F forces mkfs on a file.
        for name,source in (('mke2fs',args.mkfs),('mkfs.ext4',args.mkfs_ext4)):
            if source is None or not Path(source).is_file():
                records.append(dict(case=name,source=str(source),missing=True));continue
            import shutil
            target=destination/name
            shutil.copyfile(source,target);target.chmod(0o755)
            records.append(dict(case=name,source=str(source),binary=str(target),
                build_returncode=0,bytes=target.stat().st_size))
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,records=records),indent=2)+'\n')
        print(json.dumps(records));return 0 if all(r.get('build_returncode') in (0,None) and not r.get('missing') for r in records) else 1
    if args.selftest_group=='mm':
        destination=args.tree/'inputs/correctness/case5/mm'
        uapi=ROOT/'kernel/tools/include/uapi'
        selftests=ROOT/'kernel/tools/testing/selftests'
        mm=selftests/'mm'
        x86=selftests/'x86'
        # Upstream source plus the two shared mm support files it needs; the
        # pinned headers replace the host's, which lack procmap_query.
        plans=[('test_mremap_vdso',[x86/'test_mremap_vdso.c'],[]),
            ('mremap_dontunmap',[mm/'mremap_dontunmap.c'],[]),
            ('map_populate',[mm/'map_populate.c'],[]),
            ('mseal_test',[mm/'mseal_test.c'],[]),
            ('mrelease_test',[mm/'mrelease_test.c',mm/'vm_util.c',mm/'thp_settings.c'],[]),
            ('madv_populate',[mm/'madv_populate.c',mm/'vm_util.c',mm/'thp_settings.c'],[]),
            ('file_stressor',[selftests/'filesystems/file_stressor.c'],[]),
            ('mlock-random-test',[mm/'mlock-random-test.c'],['-lcap']),
            # Added: plain mm-syscall programs that need no hugepage, uffd or
            # ksm setup, so they run in the frozen image. pagemap_ioctl and
            # mkdirty need the shared vm_util helpers; the others are single
            # files.
            ('mremap_test',[mm/'mremap_test.c'],[]),
            ('map_fixed_noreplace',[mm/'map_fixed_noreplace.c'],[]),
            ('mdwe_test',[mm/'mdwe_test.c'],[]),
            ('pagemap_ioctl',[mm/'pagemap_ioctl.c',mm/'vm_util.c'],[]),
            ('mkdirty',[mm/'mkdirty.c',mm/'vm_util.c'],[])]
        commands=[(name,('cc','-O2','-Wall','-isystem',str(uapi),'-I',str(selftests),'-I',str(mm),
                *[str(p)for p in sources],'-lrt','-lpthread','-lm',*extra,'-o',str(destination/name)),
            sources[0])for name,sources,extra in plans]
        if args.dry_run:
            print(json.dumps(dict(commands=[c for _,c,_ in commands],kernel_build=False,guest=False)))
            return 0
        destination.mkdir(parents=True,exist_ok=True)
        args.out.mkdir(parents=True,exist_ok=True)
        def build(spec):
            name,command,source=spec
            with (args.out/(name+'.build.log')).open('a') as log:
                result=subprocess.run(command,cwd=source.parent,stdout=log,stderr=subprocess.STDOUT)
            return dict(describe(name,source,destination/name,result.returncode),command=list(command),cwd=str(source.parent))
        with ThreadPoolExecutor(max_workers=4)as pool:records=list(pool.map(build,commands))
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,
            headers='pinned kernel/tools/include/uapi',records=records),indent=2)+'\n')
        print(json.dumps(records))
        return int(any(r['build_returncode'] or r['elf_returncode']for r in records))
    if args.selftest_group=='memory-splice':
        destination=args.tree/'inputs/correctness/case5/memory-splice'
        optional=subprocess.run(['pkg-config','--cflags','--libs','liburing'],capture_output=True,text=True)
        import shlex
        uring=shlex.split(optional.stdout) if optional.returncode==0 else []
        commands=[]
        for name in ('splice_read','cow','gup_longterm'):
            source=ROOT/'kernel/tools/testing/selftests'/('splice' if name=='splice_read' else 'mm')
            command=['cc','-Wall','-O2','-Wunreachable-code','-U_FORTIFY_SOURCE',
                '-I'+str(destination),'-I'+str(source.parent),
                '-I'+str(ROOT/'kernel/tools/include/uapi'),
                name+'.c']
            if name!='splice_read':
                command += ['vm_util.c','thp_settings.c','-lrt','-lpthread','-lm',*uring]
            commands.append((name,source/(name+'.c'),command+['-o',str(destination/name)]))
        if args.dry_run:
            print(json.dumps(dict(commands=[c for _,_,c in commands],kernel_build=False,guest=False)))
            return 0
        destination.mkdir(parents=True,exist_ok=True)
        # Same optional-library state as upstream check_config.sh on this host.
        # No probe files or generated headers are written into the kernel tree.
        (destination/'local_config.h').write_text('#define LOCAL_CONFIG_HAVE_LIBURING 1\n'
            if optional.returncode==0 else '/* liburing is unavailable on this host. */\n')
        args.out.mkdir(parents=True,exist_ok=True)
        def build(spec):
            name,source,command=spec
            with (args.out/(name+'.build.log')).open('a') as log:
                result=subprocess.run(command,cwd=source.parent,stdout=log,stderr=subprocess.STDOUT)
            return dict(describe(name,source,destination/name,result.returncode),command=command,cwd=str(source.parent))
        with ThreadPoolExecutor(max_workers=3) as pool:records=list(pool.map(build,commands))
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,
            optional_liburing=optional.returncode==0,records=records),indent=2)+'\n')
        print(json.dumps(records))
        return int(any(r['build_returncode'] or r['elf_returncode'] for r in records))
    source=ROOT/'kernel/tools/testing/selftests/filesystems/overlayfs'
    destination=args.tree/'inputs/correctness/case5/overlayfs'
    if args.selftest_case==['idmapped_mounts']:
        retained=next((HERE/'view-selection-20261128').glob('aaed66fadba2*.patch'))
        section=retained.read_text().split('diff --git a/tools/testing/selftests/filesystems/overlayfs/idmapped_mounts.c',1)[1].split('\ndiff --git ',1)[0]
        body=''.join(line[1:]+'\n' for line in section.splitlines()
                     if line.startswith('+')and not line.startswith('+++'))
        proposed=destination/'idmapped_mounts.c'
        command=['cc','-O2','-Wall','-isystem',str(ROOT/'kernel/tools/include/uapi'),
            '-I',str(source.parent.parent),'-I',str(source),str(proposed),
            str(source.parent/'utils.c'),'-lcap','-o',str(destination/'idmapped_mounts')]
        if args.dry_run:
            print(json.dumps(dict(command=command,retained_patch=str(retained),kernel_build=False,guest=False)));return 0
        destination.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
        proposed.write_text(body)
        with (args.out/'idmapped_mounts.build.log').open('a')as log:
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        record=dict(describe('idmapped_mounts',proposed,destination/'idmapped_mounts',result.returncode),
                    command=command,upstream_commit='1ec284f38b9f',retained_patch=str(retained))
        (args.out/'build.json').write_text(json.dumps(dict(kernel_build=False,guest=False,records=[record]),indent=2)+'\n')
        print(json.dumps(record));return int(record['build_returncode']or record['elf_returncode'])
    destination.mkdir(parents=True,exist_ok=True)
    command=['make','--output-sync=target','-j2','-C',str(source),
        'OUTPUT='+str(destination),
        'KHDR_INCLUDES=-isystem '+str(ROOT/'kernel/tools/include/uapi'),
        'all']
    if args.dry_run:
        return subprocess.run(command[:1]+['-n']+command[1:]).returncode
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'build.log').open('a') as log:
        result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    records=[]
    for name in ('dev_in_maps','set_layers_via_fds'):
        records.append(describe(name,source/(name+'.c'),destination/name,result.returncode))
    receipt=dict(command=command,kernel_build=False,guest=False,records=records)
    (args.out/'build.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
    return result.returncode


def prepare_view(args):
    """Request normal admission for the already census-selected definitions."""
    from tools.aot.prepare import combine_load_files
    requests=json.loads((HERE/'view-20261123/prepared/requests.json').read_text())
    output=args.view_package or args.tree/'raw/case5-view-20261123/prepared'
    plans=combine_load_files(requests,output,dry_run=args.dry_run)
    if not args.dry_run:
        for plan in plans:
            path=Path(json.loads(Path(plan['files']).read_text())['image.tsv'])
            rows=[line.split('\t') for line in path.read_text().splitlines()]
            for row in rows:row[3]='verified'
            path.write_text(''.join('\t'.join(row)+'\n' for row in rows))
    print(json.dumps(dict(plans=plans,requested_tier='verified',compile=False,
        source='view-20261123/prepared/requests.json; exact census1802 accepted definitions',
        execution='pending normal loader verdicts; no automatic trusted retry requested')))


def default_service_data_disk(tree):
    """The e4 service-data disk every completed arm actually used.

    `inputs/workloads/e4/disk.raw` was the earlier default and no longer
    exists; three arms queued on 2026-11-25 died at QEMU startup because of
    it ("Could not open ... disk.raw: No such file or directory") and wrote no
    run output. The surviving disk is the prepared one every arm that did
    complete booted from, so prefer it and fail loudly rather than passing a
    path that does not exist.
    """
    for candidate in (tree/'raw/will-run-preparation-20261124/service-data/e4/disk.raw',
                      tree/'inputs/workloads/e4/disk.raw'):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError('no e4 service-data disk under '+str(tree))


CAPABILITIES=['CAP_CHOWN','CAP_DAC_OVERRIDE','CAP_DAC_READ_SEARCH','CAP_FOWNER','CAP_FSETID','CAP_KILL',
    'CAP_SETGID','CAP_SETUID','CAP_SETPCAP','CAP_LINUX_IMMUTABLE','CAP_NET_BIND_SERVICE','CAP_NET_BROADCAST',
    'CAP_NET_ADMIN','CAP_NET_RAW','CAP_IPC_LOCK','CAP_IPC_OWNER','CAP_SYS_MODULE','CAP_SYS_RAWIO','CAP_SYS_CHROOT',
    'CAP_SYS_PTRACE','CAP_SYS_PACCT','CAP_SYS_ADMIN','CAP_SYS_BOOT','CAP_SYS_NICE','CAP_SYS_RESOURCE','CAP_SYS_TIME',
    'CAP_SYS_TTY_CONFIG','CAP_MKNOD','CAP_LEASE','CAP_AUDIT_WRITE','CAP_AUDIT_CONTROL','CAP_SETFCAP',
    'CAP_MAC_OVERRIDE','CAP_MAC_ADMIN','CAP_SYSLOG','CAP_WAKE_ALARM','CAP_BLOCK_SUSPEND','CAP_AUDIT_READ']


def gvisor_bundle(path):
    """Edit the spec `runsc spec` wrote: the sandbox stays in the guest network namespace, so
    host networking binds the guest loopback the clients use (runsc do made its own namespace,
    job 2006: bind() to 127.0.0.1:8080 failed, 99); the guest root and the service-data mount
    are writable as for the native server, which runs as root with every capability."""
    file=Path(path)/'config.json';spec=json.loads(file.read_text())
    spec['root']={'path':'/','readonly':False}
    spec['linux']['namespaces']=[n for n in spec['linux']['namespaces'] if n['type']!='network']
    spec['mounts'].append({'destination':'/service-data','type':'bind','source':'/service-data','options':['rbind','rw']})
    spec['process']['terminal']=False
    spec['process']['capabilities']={key:CAPABILITIES for key in ('bounding','effective','inheritable','permitted','ambient')}
    file.write_text(json.dumps(spec,indent=1)+'\n')
    print(json.dumps(dict(namespaces=[n['type'] for n in spec['linux']['namespaces']],
        mounts=[m['destination'] for m in spec['mounts']],args=spec['process']['args'])))
    return 0


def application_arm(args):
    import importlib,subprocess
    from tools.eval.workloads.applications import runtime_dependencies
    case=importlib.import_module('tools.eval.workloads.application_cases')
    image='native' if args.arm in ('native-out','native-gvisor') else 'aot'
    gvisor=args.arm=='native-gvisor'
    run=args.run or 'case5-view-'+args.arm
    output=args.tree/'raw/usecase-applications'/run;output.mkdir(parents=True,exist_ok=True)
    retained=args.tree/'raw/case5-view-20261123/retained'
    files={'case5-view.py':Path(__file__).resolve()}
    files['case5-availability.json']=retained/'availability.json'
    cases=sorted((retained/'kst').glob('*'))
    for binary in cases:
        if binary.is_file():files['kst/'+binary.name]=binary
    for binary in sorted((args.tree/'inputs/correctness/case5/overlayfs').glob('*')):
        if binary.name in ('dev_in_maps','set_layers_via_fds','idmapped_mounts') and binary.is_file():
            name='filesystems__overlayfs__'+binary.name
            files['kst/'+name]=binary
    for name in ('splice_read','cow','gup_longterm'):
        binary=args.tree/'inputs/correctness/case5/memory-splice'/name
        if binary.is_file():files['kst/'+name]=binary
    # Upstream mm/x86 userspace programs compiled by the same action; a missing
    # binary stays missing rather than being substituted.
    # Every program the build step produced, discovered rather than listed: a
    # hardcoded list silently leaves a newly built program out of the guest.
    for binary in sorted((args.tree/'inputs/correctness/case5/mm').glob('*')):
        if binary.is_file() and os.access(binary,os.X_OK):
            files['kst/'+binary.name]=binary
    if args.selftest_group in ('tstamp','btf'):
        name='tstamp_test' if args.selftest_group=='tstamp' else 'btf_names'
        files={'case5-view.py':Path(__file__).resolve(),
            'kst/'+name:args.tree/'inputs/correctness/case5'/args.selftest_group/name}
    if args.selftest_group=='post718':
        files={'case5-view.py':Path(__file__).resolve(),
            'kst/memfd_pos':args.tree/'inputs/correctness/case5/post718/memfd_pos'}
    if args.selftest_group=='mount':
        built=args.tree/'inputs/correctness/case5/mount'
        files={'case5-view.py':Path(__file__).resolve(),
            'kst/unbindable_copy':built/'unbindable_copy',
            'kst/mntns_unbindable_test':built/'mntns_unbindable_test',
            'kst/loop_cycle.sh':built/'loop_cycle.sh',
            'kst/mkfs.ext4':built/'mkfs.ext4'}
        files={k:v for k,v in files.items() if v.is_file() or k=='case5-view.py'}
    files.update(runtime_dependencies({k:v for k,v in files.items()if k.startswith('kst/')},()))
    if gvisor:
        files['usr/bin/runsc']=GVISOR
        # runsc starts its sandbox through these sidecars; job 2005 stopped on the missing gvisor_sentry.
        for helper in sorted((GVISOR.parent/'gvisor-bin').iterdir()):files['usr/bin/gvisor-bin/'+helper.name]=helper
    tests=''
    # A helper a program calls is staged under kst/ too; only these names are
    # tests to run. Without the list the loop runs the formatter bare.
    runnable=(['unbindable_copy','loop_cycle.sh'] if args.selftest_group=='mount'
        else sorted(Path(key).name for key in files if key.startswith('kst/')))
    runnable=args.selftest_case or runnable
    for binary in sorted(runnable):
        name='kst/'+binary
        command=('/bin/busybox sh -o pipefail -c "/'+name+' /service-data/nginx/lower-before | /bin/busybox cat"'
            if binary=='splice_read' else '/'+name+' /service-data' if binary=='tstamp_test' else '/'+name)
        if binary=='loop_cycle.sh':command='/bin/busybox sh /kst/loop_cycle.sh'
        if gvisor:command=RUNSC+command
        tests+=('echo CASE5_TEST '+binary+' > /dev/console\n'
            '/bin/busybox timeout 40 '+command+' > /output/'+binary+'.out 2>&1\n'
            'test_rc=$?\necho "$test_rc" > /output/'+binary+'.rc\n'
            'echo CASE5_TEST_DONE '+binary+' "$test_rc" > /dev/console\n')
    hook='''set +e
bb=/bin/busybox
# Staged formatter (the guest's busybox has no ext4 one); /bin precedes /sbin.
export PATH=/bin:/usr/bin:/usr/local/bin:/sbin:/usr/sbin
$bb mount --make-rprivate /
echo case5-lower-original > /service-data/nginx/lower-before
$bb mkdir -p /service-data/container-upper /service-data/container-work /service-data/container-merged
$bb mount -t overlay overlay -o lowerdir=/service-data/nginx,upperdir=/service-data/container-upper,workdir=/service-data/container-work /service-data/container-merged
echo $? > /output/container-overlay.rc
$bb mount --bind /service-data/container-merged /service-data/nginx
echo $? > /output/container-root.rc
$bb cat /proc/self/cgroup > /output/container.cgroup
$bb cat /proc/self/mountinfo > /output/container.mountinfo
@SERVER@
echo "$server" > /output/container-server.rc
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs > /output/container.procs
$bb cat /sys/fs/cgroup/case4-nginx/cgroup.threads > /output/container.threads
for pid in $($bb cat /sys/fs/cgroup/case4-nginx/cgroup.procs); do
 $bb cat /proc/$pid/stat >> /output/container-descendants
 $bb cat /proc/$pid/task/$pid/children >> /output/container-descendants
done
/usr/bin/python3.12 /case5-view.py --guest-file-operations > /output/container-files.json 2> /output/container-files.stderr
echo $? > /output/container-files.rc
'''+tests+'exit "$server"\n'
    # --overlay2=none as runsc do -force-overlay=false: the default self-backed root overlay
    # cannot place its file store under the guest root (job 2007).
    server=('$bb mkdir -p /run/runsc /run/gvisor-bundle\n'
        '(cd /run/gvisor-bundle && /usr/bin/runsc spec -- /bin/busybox sh -c \'"$@"; echo $? > /output/gvisor-server.rc; while :; do /bin/busybox sleep 3600; done\' sh "$@") > /output/gvisor-spec.out 2>&1\n'
        '/usr/bin/python3.12 /case5-view.py --gvisor-bundle /run/gvisor-bundle > /output/gvisor-bundle.out 2>&1\n'
        '/usr/bin/runsc --root=/run/runsc --network=host --ignore-cgroups --overlay2=none run --bundle /run/gvisor-bundle case5-nginx > /output/gvisor.out 2>&1 &\n'
        'echo $! > /output/gvisor.pid\ni=0\n'
        'while [ $i -lt 600 ] && [ ! -s /output/gvisor-server.rc ]; do $bb sleep 0.1; i=$((i+1)); done\n'
        'echo $i > /output/gvisor-start.ticks\n'
        'server=$($bb cat /output/gvisor-server.rc 2>/dev/null || echo 124)\n') if gvisor else '"$@"\nserver=$?\n'
    hook=hook.replace('@SERVER@\n',server)
    path=output/'container.sh';path.write_text(hook);subprocess.run(['sh','-n',path],check=True)
    mapping=output/'container-files.json';mapping.write_text(json.dumps({k:str(v) for k,v in files.items()},indent=2)+'\n')
    argv=['--tree',str(args.tree),'--image',image,'--run',run,'--peer-services',
        '--guest-memory-mib',str(args.guest_memory_mib),
        '--service-data-disk',str(args.service_data_disk or default_service_data_disk(args.tree)),
        '--container-hook',str(path),'--workload-files',str(mapping)]
    if args.arm=='aot-census-view':argv+=['--switch-package',str(args.view_package or args.tree/'raw/case5-view-20261123/prepared/plan-000'),
        '--scope-from-start','--load-verified-tiers']
    argv+=['switch-run']
    return case.switch_workload(case.argument_parser().parse_args(argv),execute=not args.dry_run)


def main():
    parser=argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--paths',type=Path,default=HERE/'census1802-all-paths-definitions.csv')
    parser.add_argument('--verification',type=Path,default=STAGES/'verification.csv')
    parser.add_argument('--compilation',type=Path,default=STAGES/'compilation.csv')
    parser.add_argument('--files',type=Path,default=Path('/workspaces/store/trees/edit-loop-native/inputs/prepared/export/files.json'))
    parser.add_argument('--reproducers',type=Path,default=HERE/'view-20261123/reproducers.json')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--upstream-index',action='store_true')
    parser.add_argument('--upstream-path',action='append')
    parser.add_argument('--upstream-until',default=datetime.now(timezone.utc).strftime('%Y-%m-%dT23:59:59Z'),
        help='upstream listing cutoff in UTC; default is today')
    parser.add_argument('--dry-run',action='store_true')
    parser.add_argument('--tree',type=Path,default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--prepare-runtime',action='store_true')
    parser.add_argument('--prepare-view',action='store_true',help='prepare retained census-selected objects with explicit verified requests')
    parser.add_argument('--build-reproducers',action='store_true',help='compile upstream userland overlayfs selftests only')
    parser.add_argument('--selftest-group',choices=('overlayfs','memory-splice','mm','post718','tstamp','mount','btf'),default='overlayfs')
    parser.add_argument('--selftest-case',action='append',help='run only these programs from the selected selftest group')
    parser.add_argument('--service-data-disk',type=Path)
    parser.add_argument('--view-package',type=Path)
    parser.add_argument('--guest-file-operations',action='store_true')
    parser.add_argument('--gvisor-bundle',type=Path,help='guest side: edit the runsc spec in this bundle')
    parser.add_argument('--arm',choices=('native-out','native-gvisor','aot-out','aot-census-view'))
    parser.add_argument('--mkfs',type=Path,default=Path('/sbin/mke2fs'))
    parser.add_argument('--mkfs-ext4',type=Path,default=Path('/sbin/mkfs.ext4'))
    parser.add_argument('--guest-memory-mib',type=int,default=2048,
        help='guest memory for this arm; the 2 GiB plan value is the default')

    parser.add_argument('--run')
    args=parser.parse_args()
    if args.upstream_index:upstream_index(args);return
    if args.guest_file_operations:raise SystemExit(file_operations())
    if args.gvisor_bundle:raise SystemExit(gvisor_bundle(args.gvisor_bundle))
    if args.build_reproducers:raise SystemExit(build_reproducers(args))
    if args.prepare_runtime:retained_cases(args);return
    if args.prepare_view:prepare_view(args);return
    if args.arm:application_arm(args);return
    if args.dry_run:
        print(json.dumps(dict(paths=str(args.paths),verification=str(args.verification),files=str(args.files),
            output=str(args.out),build=False,producer=False,guest=False)))
    else:print(json.dumps(prepare(args)))


if __name__=='__main__':main()
