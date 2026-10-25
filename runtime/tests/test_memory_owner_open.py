"""Exercise the actual memory-open dispatcher’s resource-error protocol."""
import argparse,csv,gzip,json,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();w=a.work.resolve();out=a.out.resolve();w.mkdir();out.mkdir(parents=True)
 root=Path(__file__).resolve().parents[2]
 source=(root/'kernel/drivers/char/mem.c').read_text()
 body=source[source.index('static int memory_open('):source.index('static const struct file_operations memory_fops')]
 harness=r'''
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define iminor(i) ((i)->minor)
struct inode {unsigned minor;};struct file;
struct file_operations {int (*open)(struct inode *,struct file *);int (*release)(struct inode *,struct file *);};
struct file {const struct file_operations *f_op;unsigned f_mode;int alive;};
struct memdev {const struct file_operations *fops;unsigned fmode;};
static struct memdev devlist[2];
static struct file_operations initial,final;
static const struct file_operations *expected;
static int open_error,bind_error,opens,bindings,releases,wrong_releases;
static int release_driver(struct inode *i,struct file *f){(void)i;++releases;assert(f->alive);f->alive=0;return -EIO;}
static int release_wrong(struct inode *i,struct file *f){(void)i;(void)f;++wrong_releases;return 0;}
static int open_driver(struct inode *i,struct file *f){(void)i;++opens;f->f_op=&final;f->alive=!open_error;return open_error;}
static int ebpfos_file_view_open(struct file *f){++bindings;assert(f->f_op==expected);return bind_error;}
'''+body+r'''
static void reset(struct inode *i,struct file *f){
 *i=(struct inode){0};*f=(struct file){.f_mode=1};
 initial=(struct file_operations){open_driver,release_wrong};final=(struct file_operations){0,release_driver};
 devlist[0]=(struct memdev){&initial,2};devlist[1]=(struct memdev){0};expected=&final;
 open_error=bind_error=opens=bindings=releases=wrong_releases=0;
}
static void passed(const char *name){assert(!wrong_releases);printf("%s,1,%d,%d,%d\n",name,opens,bindings,releases);}
int main(void){
 struct inode i;struct file f;puts("case,passed,driver_opens,bind_calls,releases");
 reset(&i,&f);assert(!memory_open(&i,&f)&&f.f_mode==3&&f.alive&&bindings==1&&!releases);
 assert(f.f_op->release(&i,&f)==-EIO&&!f.alive&&releases==1);passed("normal_final_operations_then_close");
 reset(&i,&f);bind_error=-ENOMEM;assert(memory_open(&i,&f)==-ENOMEM&&!f.alive&&releases==1&&opens==1&&bindings==1);passed("binding_failure_releases_final_owner");
 reset(&i,&f);open_error=-EACCES;assert(memory_open(&i,&f)==-EACCES&&!f.alive&&opens==1&&!bindings&&!releases);passed("driver_failure_never_binds_or_releases_twice");
 reset(&i,&f);i.minor=2;assert(memory_open(&i,&f)==-ENXIO&&!opens&&!bindings&&!releases);passed("unknown_minor_stays_unopened");
 reset(&i,&f);i.minor=1;assert(memory_open(&i,&f)==-ENXIO&&!opens&&!bindings&&!releases);passed("missing_operations_stay_unopened");
 reset(&i,&f);initial.open=0;initial.release=0;expected=&initial;bind_error=-ENOMEM;assert(memory_open(&i,&f)==-ENOMEM&&!opens&&bindings==1&&!releases);passed("binding_failure_without_release_callback");
}
'''
 code=w/'owner.c';code.write_text(harness);commands=[]
 for argv in [['cc','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-sign-compare',code,'-o',w/'owner'],[w/'owner']]:
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True);commands.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode()));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));q.check_returncode()
 (out/'owner.c.gz').write_bytes(gzip.compress(code.read_bytes()));(out/'memory_open.c.gz').write_bytes(gzip.compress(body.encode()));(out/'results.csv').write_bytes(q.stdout)
 print(json.dumps(dict(controls=len(list(csv.DictReader(q.stdout.decode().splitlines()))),kvm_runs=0)))


if __name__=='__main__':main()
