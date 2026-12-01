"""Prepare one page-io version with per-request decision retention only."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from runtime.link.source_proposal import prepare
from tools.aot.outputs import point
from tools.componentizer.native_set.compile_original_unit import frontend_command
from runtime.native.native_entries import source_type_command

FUNCTIONS = ['ext4_init_io_end', 'ext4_put_io_end', 'ext4_put_io_end_defer',
             'ext4_end_io_rsv_work']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, default=Path('/workspaces/store/trees/edit-loop-native'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    original = ROOT/'kernel/fs/ext4/page-io.c'
    text = original.read_text()
    # The component has one constructor return and one common final free.
    # Preserve the existing refcount, completed-I/O lists and bio release body.
    def declaration(path, name):
        contents = path.read_text()
        start = contents.index('struct '+name+' {')
        return contents[start:contents.index('\n};',start)+3]
    declarations = [declaration(ROOT/'kernel/kernel/ebpfos/ptview.c','ptview_mm'),
                    declaration(ROOT/'kernel/kernel/ebpfos/rule_tasks.c','ebpfos_task_rule')]
    include = '#include "ext4_jbd2.h"'
    prefix = '\n'.join(['#include <linux/mm.h>','#include <linux/kthread.h>',
        '#include <linux/ebpfos_ptview.h>','#include <asm/syscall.h>',*declarations])
    text = text.replace(include, include+'\n'+prefix+'\n#include "'+str(BASE/'origin.inc')+'"', 1)
    release = '\tkmem_cache_free(io_end_cachep, io_end);'
    text = text.replace(release, '\tio_origin_release(io_end);\n'+release, 1)
    constructor = '\treturn io_end;\n}\n\nvoid ext4_put_io_end_defer'
    text = text.replace(constructor,
        '\tif (io_end && io_origin_capture(io_end)) {\n'
        '\t\tkmem_cache_free(io_end_cachep, io_end);\n'
        '\t\treturn NULL;\n\t}\n'+constructor, 1)
    text = text.replace('\text4_io_end_t *io_end;\n\tstruct list_head unwritten;',
        '\text4_io_end_t *io_end;\n\tstruct io_origin_context origin_context;\n\tstruct list_head unwritten;',1)
    conversion = '\t\terr = ext4_end_io_end(io_end);'
    text = text.replace(conversion,
        '\t\terr = io_origin_enter(io_end, &origin_context);\n'
        '\t\tif (err) {\n'
        '\t\t\t/* Keep the original request and its origin for retry. */\n'
        '\t\t\tspin_lock_irqsave(&ei->i_completed_io_lock, flags);\n'
        '\t\t\tlist_add(&io_end->list, &unwritten);\n'
        '\t\t\tlist_splice_init(&unwritten, head);\n'
        '\t\t\tqueue_work(EXT4_SB(inode->i_sb)->rsv_conversion_wq,\n'
        '\t\t\t\t   &ei->i_rsv_conversion_work);\n'
        '\t\t\tspin_unlock_irqrestore(&ei->i_completed_io_lock, flags);\n'
        '\t\t\treturn ret ? ret : err;\n\t\t}\n'+conversion+
        '\n\t\tio_origin_leave(&origin_context);',1)
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out/'page-io.c'
    source.write_text(text)
    diff = ''.join(difflib.unified_diff(original.read_text().splitlines(True),
        text.splitlines(True), fromfile='image/fs/ext4/page-io.c', tofile=str(source)))
    (args.out/'source.diff').write_text(diff)
    recipe = Path('fs/ext4/.page-io.o.cmd')
    plugin = Path('/workspaces/.agent-state/toolchain/01b19c42b89e91ad/bin/source-declarations.so')
    producer = args.out/'producer'
    frontend = frontend_command(args.tree/'build', recipe, producer/'source.new.bc', source=source)
    frontend += ['-MD','-MF',str(producer/'source.d'),'-MT',str(producer/'source.bc')]
    frontend = source_type_command(frontend, FUNCTIONS,
        args.tree/'compiler/source-declarations.so', producer, pass_plugin=False)
    plan = dict(functions=FUNCTIONS, source=str(source), image_source=str(original),
        image_source_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        fragment_sha256=hashlib.sha256((BASE/'origin.inc').read_bytes()).hexdigest(),
        recipe=str(recipe), frontend=list(map(str,frontend)), plugin=str(plugin),
        plugin_present=plugin.is_file(), new_component_frontend=True,
        source_declarations_pass=False,
        image_build=False, native_build=False, tool_build=False,
        capture_hook_present='if (io_end && io_origin_capture(io_end))' in text,
        release_hook_present='io_origin_release(io_end);' in text,
        completion_context_hook_present='io_origin_enter(io_end, &origin_context);' in text,
        private_type_declarations=declarations,
        include_hook_present=str(BASE/'origin.inc') in text,
        scope='Prepared per-io_end decision/view and sleepable deferred-conversion context; no runtime, global code lease, or rollback/retirement claim')
    (args.out/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    if args.dry_run:
        print(json.dumps({k:v for k,v in plan.items() if k!='frontend'}))
        return
    # Restore only the missing name for the already-built shared plugin.
    # point() creates an alias; no plugin/tool build or second product occurs.
    point(args.tree/'compiler/source-declarations.so', plugin)
    entries = prepare(args.tree, recipe, FUNCTIONS, args.out/'producer',
        source=source, direct_call_closure=True, native_entry_abi=True,
        source_declarations_pass=False)
    (args.out/'entries.json').write_text(json.dumps(entries,indent=2)+'\n')
    print(json.dumps(dict(entries=len(entries), functions=FUNCTIONS, image_build=False,
        source=str(source), callback_context_source=True, callback_context_executed=False)))


if __name__ == '__main__':
    main()
