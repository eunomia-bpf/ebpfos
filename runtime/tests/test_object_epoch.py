"""Per-object migration runs only at first access and preserves failure tags."""
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def test_object_first_access_and_current_return(tmp_path):
    source=tmp_path/'test.c';source.write_text(r'''
#include <assert.h>
#include "runtime/link/object_epoch.h"
struct context {struct rt_epoch_object *tag;int value,backup,apply,undo,fail,undo_fail,reverse;};
static int action(void *opaque,unsigned int mode){
 struct context *c=opaque;
 assert(!c->tag->version);
 if(mode==RT_EPOCH_UNDO){++c->undo;if(c->undo_fail)return -5;c->value=c->backup;return 0;}
 assert(rt_epoch_object_migrate(c->tag,1,2,action,c)==-116);
 ++c->apply;c->backup=c->value;c->value+=c->reverse?-100:100;return c->fail?-125:0;
}
int main(void){
 struct rt_epoch_object tag;rt_epoch_object_init(&tag,1);
 struct context c={.tag=&tag,.value=7};
 assert(!rt_epoch_object_migrate(&tag,1,2,action,&c));
 assert(tag.version==2&&c.value==107&&c.apply==1&&!c.undo);
 assert(!rt_epoch_object_migrate(&tag,1,2,action,&c)&&c.apply==1);
 /* The inverse sees current state rather than an obsolete undo snapshot. */
 c.value=143;c.reverse=1;assert(!rt_epoch_object_migrate(&tag,2,1,action,&c));
 assert(tag.version==1&&c.value==43&&c.apply==2);
 c.fail=1;c.reverse=0;assert(rt_epoch_object_migrate(&tag,1,2,action,&c)==-125);
 assert(tag.version==1&&c.value==43&&c.undo==1);
 c.undo_fail=1;assert(rt_epoch_object_migrate(&tag,1,2,action,&c)==-5&&!tag.version);
 int calls=c.apply;assert(rt_epoch_object_migrate(&tag,1,2,action,&c)==-116&&c.apply==calls);
 rt_epoch_object_forget(&tag);assert(!tag.version);
 /* Reusing storage starts a new lifetime, with its actual initial layout. */
 rt_epoch_object_init(&tag,2);c.fail=c.undo_fail=0;c.value=119;c.reverse=1;
 assert(!rt_epoch_object_migrate(&tag,2,1,action,&c)&&tag.version==1&&c.value==19);
 assert(!rt_epoch_object_migrate(&tag,1,1,0,&c));
 assert(rt_epoch_object_migrate(&tag,0,2,action,&c)==-22);
 assert(rt_epoch_object_migrate(&tag,1,2,0,&c)==-22);
}
''')
    subprocess.run(['clang-18','-O2','-Wall','-Wextra','-Werror','-I'+str(ROOT),source,'-o',tmp_path/'test'],check=True)
    subprocess.run([tmp_path/'test'],check=True)
