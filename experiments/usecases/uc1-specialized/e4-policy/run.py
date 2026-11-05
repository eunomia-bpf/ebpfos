"""E4 real fio strided-read policy through the existing E7 scoped publisher."""
import argparse, json, os, shutil, subprocess, sys, tarfile, urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT))
HERE=Path(__file__).resolve().parent
CONFIG=json.loads((HERE/'config.json').read_text())
DATA=Path(CONFIG['data']); SCRATCH=Path(CONFIG['scratch'])
RAW=ROOT/'results/uc1-specialized/e4-policy'

def command(label,argv,**kw):
    RAW.mkdir(parents=True,exist_ok=True)
    argv=list(map(str,argv))
    with (RAW/(label+'.log')).open('w') as log:
        log.write(json.dumps(argv)+'\n'); log.flush()
        result=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,**kw)
    result.check_returncode()

def setup():
    from tools.aot.build import build
    DATA.mkdir(parents=True,exist_ok=True);SCRATCH.mkdir(parents=True,exist_ok=True)
    stock=Path(CONFIG['stock_source']); support=Path(CONFIG['support_source'])
    for name,source in [('stock',stock),('support',support)]:
        output=DATA/name;output.mkdir(exist_ok=True)
        work=SCRATCH/('build-'+name);work.mkdir(exist_ok=True)
        config=output/'requested.config'
        shutil.copyfile(CONFIG['stock_config'],config)
        command(name+'-configure',[source/'scripts/config','--file',config,
            '-e','PCI','-e','VIRTIO','-e','VIRTIO_PCI','-e','VIRTIO_BLK'])
        if name=='support':
            command('support-options',[source/'scripts/config','--file',config,
                '-e','EBPFOS','-e','EBPFOS_PTVIEW'])
            command('memory-before-support',['free','-g'])
            with (RAW/'support-build.log').open('w') as log:
                # The normal native producer reserves the existing publication entries.
                with __import__('contextlib').redirect_stdout(log):
                    build(source,work,output,config,jobs=4,
                          pahole=Path(CONFIG['pahole']),native_only=True)
        else:
            make=['make','-C',source,'O='+str(work),'LLVM=-18','-j4',
                  'PAHOLE='+CONFIG['pahole']]
            shutil.copyfile(config,work/'.config')
            command('stock-olddefconfig',[*make,'olddefconfig'])
            command('memory-before-stock',['free','-g'])
            command('stock-build',[*make,'bzImage','vmlinux'])
            shutil.copyfile(work/'arch/x86/boot/bzImage',output/'native.bzImage')
            shutil.copyfile(work/'.config',output/'kernel.config')
        print(name+' kernel ready',flush=True)
    archive=SCRATCH/'fio.tar.gz'
    urllib.request.urlretrieve(CONFIG['fio_url'],archive)
    with tarfile.open(archive) as source:source.extractall(SCRATCH,filter='data')
    fio=SCRATCH/'fio-3.36'
    command('fio-configure',['./configure'],cwd=fio)
    command('fio-build',['make','-j4'],cwd=fio)
    shutil.copyfile(fio/'fio',DATA/'fio')
    tree=SCRATCH/'tree';tree.mkdir(exist_ok=True)
    command('payload',['dd','if=/dev/zero','of='+str(tree/'payload'),'bs=1M',
                       'count='+str(CONFIG['file_mib'])])
    image=DATA/'disk.raw'
    command('disk-size',['truncate','-s','320M',image])
    command('filesystem',['mkfs.ext4','-q','-F','-d',tree,image])
    shutil.rmtree(tree)
    print('E4 setup complete',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase',choices=['setup'])
    args=parser.parse_args()
    {'setup':setup}[args.phase]()
