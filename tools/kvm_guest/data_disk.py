"""Assemble an installed userland and tracked workload sources as guest data.

No boot image, kernel, host application or compiler is built here. The ext4
volume is an extra guest data device, mounted below the existing initramfs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import urllib.request


ROOT=Path(__file__).resolve().parents[2]
PACKAGES=['gcc','make','python3','libc6-dev','libelf-dev','zlib1g-dev','libzstd-dev',
          'pkg-config','coreutils','dash','sed','grep','findutils','diffutils','gdb','util-linux']
SOURCES=['tools/lib/bpf','tools/include','tools/build','tools/scripts','tools/arch/x86/include','scripts/bpf_doc.py']


def packages(extra=()):
    found={};pending=set(PACKAGES)|set(extra)
    def read(package):
        result=subprocess.run(['dpkg-query','-W','-f=${db:Status-Status}\t${binary:Package}\t${Version}\t${Depends}, ${Pre-Depends}',package],
                              capture_output=True,text=True)
        return package,result
    with ThreadPoolExecutor() as pool:
        while pending:
            current=pending;pending=set()
            for package,result in pool.map(read,sorted(current)):
                if result.returncode:
                    found[package]=dict(status='absent');continue
                fields=result.stdout.split('\t',3)
                if len(fields)!=4 or fields[0]!='installed':
                    found[package]=dict(status='absent');continue
                found[package]=dict(version=fields[2],status='installed')
                for dependency in fields[3].split(','):
                    choices=[re.split(r'\s|\(',item.strip())[0] for item in dependency.split('|')]
                    for name in choices:
                        if not name or name in found:continue
                        check=subprocess.run(['dpkg-query','-W','-f=${db:Status-Status}',name],capture_output=True,text=True)
                        if check.returncode==0 and check.stdout=='installed':pending.add(name);break
    return found


def agent_sources(root,out):
    """Pinned public application sources; guest builds, never host builds."""
    archives=out/'source-archives';archives.mkdir(exist_ok=True)
    sources=[dict(name='llvm',version='18.1.8',
        url='https://github.com/llvm/llvm-project/releases/download/llvmorg-18.1.8/llvm-project-18.1.8.src.tar.xz',
        archive='llvm-project-18.1.8.src.tar.xz',prefix='llvm-project-18.1.8.src',members=['llvm','cmake']),
        dict(name='npm',version='9.2.0',
        url='https://codeload.github.com/npm/cli/tar.gz/refs/tags/v9.2.0',
        archive='npm-cli-9.2.0.tar.gz',prefix='cli-9.2.0',members=[])]
    def prepare(record):
        archive=archives/record['archive'];destination=root/'src'/record['name']
        if not archive.exists():
            partial=archive.with_name(archive.name+'.partial')
            with urllib.request.urlopen(record['url']) as response,partial.open('wb') as stream:
                shutil.copyfileobj(response,stream)
            partial.replace(archive)
        destination.mkdir(parents=True,exist_ok=True)
        command=['tar','-xf',str(archive),'-C',str(destination),'--strip-components=1']
        if archive.name.endswith('.xz'):command[1:1]=['--use-compress-program=xz -T0']
        command += [record['prefix']+'/'+name for name in record['members']]
        with (out/(record['name']+'-extract.log')).open('a') as log:
            subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
        if record['name']=='npm':
            # Dependency payload only. Disable lifecycle scripts so no host
            # compiler, application build, tests or repository hooks run.
            userconfig=out/'npm-empty-userconfig';userconfig.write_text('')
            with (out/'npm-dependencies.log').open('a') as log:
                subprocess.run(['npm','install','--ignore-scripts','--no-audit','--no-fund'],
                    cwd=destination,stdout=log,stderr=subprocess.STDOUT,check=True,
                    env=dict(PATH=os.defpath,npm_config_cache=str(out/'npm-cache'),
                             npm_config_userconfig=str(userconfig),npm_config_globalconfig='/dev/null'))
        return dict(record,path=str(destination),archive_bytes=archive.stat().st_size)
    with ThreadPoolExecutor(max_workers=len(sources)) as pool:return list(pool.map(prepare,sources))


def assemble(out, wine=False, agent=False,estimate=None,linux_tools=False):
    out.mkdir(parents=True,exist_ok=True)
    volume_before=shutil.disk_usage(out)
    root=out/'root';root.mkdir(exist_ok=True)
    previous=out/'manifest.json'
    if previous.exists():shutil.copyfile(previous,out/('manifest-before-'+str(time.time_ns())+'.json'))
    selected=packages(['g++','cmake','ninja-build','nodejs','npm','node-tape'] if agent else [])
    def listing(package):
        return subprocess.check_output(['dpkg-query','-L',package],text=True).splitlines()
    files=set()
    with ThreadPoolExecutor() as pool:
        for names in pool.map(listing,[p for p,r in selected.items() if r['status']=='installed']):
            for name in names:
                path=Path(name)
                if path.is_file() or path.is_symlink():files.add(path)
    # Alternatives and usr-merge aliases are installed state outside dpkg's
    # file list. Retain the actual chain so gcc, sh and their helpers resolve.
    pending=list(files)
    while pending:
        path=pending.pop()
        if path.is_symlink():
            link=Path(os.readlink(path));target=link if link.is_absolute() else path.parent/link
            target=Path(os.path.normpath(target))
            if target not in files and (target.is_file() or target.is_symlink()):files.add(target);pending.append(target)
    mapped={Path(os.path.realpath(p.parent))/p.name:p for p in files}
    def copy(item):
        logical,source=item;target=root/str(logical).lstrip('/');target.parent.mkdir(parents=True,exist_ok=True)
        if source.is_symlink():
            if not target.exists() and not target.is_symlink():target.symlink_to(os.readlink(source))
        else:shutil.copy2(source,target)
    with ThreadPoolExecutor() as pool:list(pool.map(copy,mapped.items()))
    for name,target in [('bin','usr/bin'),('sbin','usr/sbin'),('lib','usr/lib'),('lib64','usr/lib64')]:
        path=root/name
        if not path.exists() and not path.is_symlink():path.symlink_to(target)
    archive=out/'wine-packages';archive.mkdir(exist_ok=True)
    if wine or agent:
        with (out/'wine-download.log').open('a') as log:
            command=['apt-get','--download-only','--yes','--no-install-recommends',
                '-o','Dir::Cache::archives='+str(archive.resolve()),'install',
                *(['wine64'] if wine else []),*(['linux-tools-generic'] if agent else [])]
            result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
            if result.returncode:
                subprocess.run(['apt-get','update'],stdout=log,stderr=subprocess.STDOUT,check=True)
                subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)
        for deb in sorted(archive.glob('*.deb')):
            subprocess.run(['dpkg-deb','-x',str(deb),str(root)],check=True)
        # Apt downloads only packages absent on the host. Their already
        # installed dependencies still need to be copied into the data root.
        dependencies=set()
        for deb in sorted(archive.glob('*.deb')):
            fields=subprocess.check_output(['dpkg-deb','-f',str(deb),'Depends','Pre-Depends'],text=True)
            for dependency in fields.replace('\n',',').split(','):
                for alternative in dependency.split('|'):
                    name=re.split(r'\s|\(',alternative.strip())[0]
                    if ':' in name and not name.endswith((':amd64',':any')):continue
                    status=subprocess.run(['dpkg-query','-W','-f=${db:Status-Status}',name],capture_output=True,text=True)
                    if status.returncode==0 and status.stdout=='installed':dependencies.add(name);break
        installed=packages(dependencies)
        additional=set()
        with ThreadPoolExecutor() as pool:
            for names in pool.map(listing,[p for p,r in installed.items() if r['status']=='installed' and p not in selected]):
                additional.update(Path(name) for name in names if Path(name).is_file() or Path(name).is_symlink())
        pending=list(additional)
        while pending:
            path=pending.pop()
            if path.is_symlink():
                target=Path(os.readlink(path));target=target if target.is_absolute() else path.parent/target
                target=Path(os.path.normpath(target))
                if target not in additional and (target.is_file() or target.is_symlink()):
                    additional.add(target);pending.append(target)
        more={Path(os.path.realpath(p.parent))/p.name:p for p in additional}
        with ThreadPoolExecutor() as pool:list(pool.map(copy,more.items()))
        mapped.update(more);selected.update(installed)
        # libwine's distribution postinst installs the prebuilt MinGW zlib
        # DLL with Wine's DOS-stub header. Extraction alone omits that file.
        # Apply the package's file-copy operation inside the DATA root only.
        for source in sorted((root/'usr').glob('*-w64-mingw32/lib/zlib*.dll')):
            architecture=source.parents[1].name.split('-')[0]
            architecture='i386' if architecture=='i686' else architecture
            destination=root/'usr/lib/x86_64-linux-gnu/wine'/(architecture+'-windows')/source.name
            destination.parent.mkdir(parents=True,exist_ok=True)
            data=source.read_bytes()
            destination.write_bytes(data[:64]+b'Wine builtin DLL'+bytes(16)+data[96:])
    source=root/'src/kernel-tools'
    paths=SOURCES+(['tools/lib/api','tools/lib/subcmd'] if agent or linux_tools else [])
    names=subprocess.check_output(['git','-C',str(ROOT/'kernel'),'ls-files','--',*paths],text=True).splitlines()
    def source_copy(name):
        target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(ROOT/'kernel'/name,target,follow_symlinks=True)
    with ThreadPoolExecutor() as pool:list(pool.map(source_copy,names))
    additional_sources=agent_sources(root,out) if agent else []
    for name in ['tmp','proc','dev','sys','output','etc','build']:(root/name).mkdir(exist_ok=True)
    (root/'tmp').chmod(0o1777)
    (root/'etc/passwd').write_text('root:x:0:0:root:/root:/bin/sh\nnobody:x:65534:65534:nobody:/tmp:/bin/sh\n')
    (root/'etc/group').write_text('root:x:0:\nnogroup:x:65534:\n')
    (root/'etc/hosts').write_text('127.0.0.1 localhost\n')
    (root/'etc/nsswitch.conf').write_text('passwd: files\ngroup: files\nhosts: files dns\n')
    image=out/'workload-data.ext4'
    with (out/'format.log').open('a') as log:
        subprocess.run(['/usr/sbin/mke2fs','-q','-t','ext4','-F','-d',str(root),str(image),'8G' if agent else '4G'],stdout=log,stderr=subprocess.STDOUT,check=True)
    result=dict(disk=str(image),packages=selected,installed_files=len(mapped),source_files=len(names),
        source='tracked userland libbpf and tools build/include support only; no kernel boot/source checkout',
        wine=wine,agent=agent,linux_tools=linux_tools,additional_sources=additional_sources,host_compilation=False,kernel_build=False,
        disk_observation=dict(estimated_additional_gib=estimate,before=volume_before._asdict(),after=shutil.disk_usage(out)._asdict()))
    (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(disk=str(image),installed_files=len(mapped),source_files=len(names),wine=wine)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--wine',action='store_true')
    parser.add_argument('--agent-workloads',action='store_true')
    parser.add_argument('--linux-tools',action='store_true',help='include the tracked Linux userland subtree without LLVM/npm downloads')
    parser.add_argument('--estimated-additional-gib',type=float)
    parser.add_argument('--dry-run',action='store_true')
    args=parser.parse_args()
    if args.dry_run:print(json.dumps(dict(packages=PACKAGES,source_paths=SOURCES,wine=args.wine,
        agent=args.agent_workloads,linux_tools=args.linux_tools,estimated_additional_gib=args.estimated_additional_gib,
        workload_sources=['LLVM 18.1.8','npm CLI 9.2.0'] if args.agent_workloads else [],
        dependency_lifecycle_scripts=False,host_compilation=False,boot_image_build=False)))
    else:assemble(args.out,args.wine,args.agent_workloads,args.estimated_additional_gib,args.linux_tools)
