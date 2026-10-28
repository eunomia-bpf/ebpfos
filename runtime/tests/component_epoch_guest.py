"""Component API/command epochs over the existing native scalar fixture."""
import csv
import errno
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

from runtime.link.component_version import ComponentVersion, ComponentLink
from runtime.link.components import Components

OUTPUT = Path('/output')
PARAMETERS = Path('/sys/module/owned_epoch_fixture/parameters')
COMPONENT = 'fixture:owned-epoch'
CALLBACKS = 'fixture:owned-epoch-callbacks'


def main(mode):
    checks, observations, snapshots, listings = [], [], [], []
    def check(name, condition):
        checks.append(dict(check=name, passed=int(bool(condition))))
        if not condition:
            raise AssertionError(name)
    def parameter(name):
        return int((PARAMETERS/name).read_text())
    def put(name, value):
        (PARAMETERS/name).write_text(str(value))
    def observe(phase, expected):
        value = int(Path('/proc/owned_epoch_observe').read_text())
        observations.append(dict(phase=phase, actual=value, expected=expected))
        check(phase, value == expected)
    def snapshot(phase, wide, a, b=7, last_b=None):
        data = Path('/proc/owned_epoch_population').read_bytes()
        (OUTPUT/(phase+'.bin')).write_bytes(data)
        expected = b''.join(struct.pack('<QQ', a, last_b if last_b is not None and i == 255 else b)
                            if wide else struct.pack('<IIQ', a, b, 0) for i in range(256))
        check(phase+'_population', data == expected)
        snapshots.append(dict(phase=phase, layout='wide' if wide else 'original', objects=256,
                              bytes=len(data), a=a, b=b, last_b=last_b if last_b is not None else b, passed=int(data==expected)))
    def refused(name, expected, function):
        try:
            function()
        except OSError as error:
            check(name, error.errno == expected)
        else:
            raise AssertionError(name+' unexpectedly succeeded')
    def command(*args, expected=0):
        process = subprocess.run([sys.executable, '/repo/tools/rt.py', 'components', *map(str,args)],
                                 text=True, capture_output=True)
        with (OUTPUT/'commands.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(argv=list(map(str,args)), returncode=process.returncode,
                                         stdout=process.stdout, stderr=process.stderr))+'\n')
        check('command_status', process.returncode == (1 if expected else 0))
        document = json.loads(process.stderr if expected else process.stdout)
        if expected:
            check('command_errno', document['errno'] == expected)
        return document
    common = ['--catalog','/inputs/catalog.json.gz','--component',COMPONENT]
    first_pin, second_pin, link_pin = [Path('/sys/fs/bpf')/('epoch_'+x) for x in ['first','second','link']]
    callbacks_first_pin, callbacks_second_pin = [Path('/sys/fs/bpf')/('epoch_callbacks_'+x) for x in ['first','second']]
    component = Components.open('/inputs/catalog.json.gz').get(COMPONENT)
    callback_component = Components.open('/inputs/catalog.json.gz').get(CALLBACKS)
    callback_common = ['--catalog','/inputs/catalog.json.gz','--component',CALLBACKS]
    def link_info(link, phase):
        value = link.info()
        listings.append(dict(phase=phase, **value))
        return value
    try:
        observe('initial', 2560)
        snapshot('initial', False, 3)
        if mode == 'oracle':
            put('add', 5);observe('oracle-first',3840);snapshot('oracle-first',False,8)
            put('add', 2);observe('oracle-second',4352);snapshot('oracle-second',False,10)
            check('oracle_no_migration',parameter('applies') == parameter('undoes') == 0)
            return
        if mode == 'cli':
            for name,pin in [('first',first_pin),('second',second_pin)]:
                value=command('load',*common,'--object','/inputs/'+name+'.o','--pin',pin)
                check('command_staged',value['staged_native'] == 2)
            for name,pin in [('first',callbacks_first_pin),('second',callbacks_second_pin)]:
                value=command('load',*callback_common,'--object','/inputs/callbacks-'+name+'.o','--pin',pin)
                check('callback_command_staged',value['staged_native']==2)
        with ComponentVersion(component, first_pin if mode=='cli' else '/inputs/first.o', pinned=mode=='cli') as first, \
             ComponentVersion(component, second_pin if mode=='cli' else '/inputs/second.o', pinned=mode=='cli') as second, \
             ComponentVersion(callback_component, callbacks_first_pin if mode=='cli' else '/inputs/callbacks-first.o', pinned=mode=='cli') as callbacks_first, \
             ComponentVersion(callback_component, callbacks_second_pin if mode=='cli' else '/inputs/callbacks-second.o', pinned=mode=='cli') as callbacks_second:
            if mode == 'api':
                first.load().pin(first_pin);second.load().pin(second_pin)
                callbacks_first.load().pin(callbacks_first_pin);callbacks_second.load().pin(callbacks_second_pin)
            for version in [first,second,callbacks_first,callbacks_second]:
                check('complete_members',len(version.programs()) == 2)
                check('staged_native',all(p['staged'] and p['type_name']=='native' for p in version.programs()))
                check('no_static_fallback',version.verification()['static_members']==0)
            ids={p['member']:p['id'] for p in callbacks_second.programs()}
            forward,reverse = callbacks_second.program_fd('v_epoch_forward'),callbacks_second.program_fd('v_epoch_reverse')
            with first.link(module='owned_epoch_fixture') as plain:
                refused('plain_epoch_refused',errno.EOPNOTSUPP,
                        lambda:plain.update(second,expected=first,migration=forward,reverse=reverse))
                check('plain_mode',plain.info()['epoch_flags']==0)
                plain.unlink()
            observe('plain_unchanged',2560)
            if mode == 'cli':
                document=command('link',*common,'--version-pin',first_pin,'--module','owned_epoch_fixture','--epoch','--pin',link_pin)
                check('command_epoch_create',document['epoch_flags']==1)
                link=ComponentLink.open(link_pin)
            else:
                link=first.link(module='owned_epoch_fixture',epoch=True).pin(link_pin)
            try:
                check('epoch_mode',link_info(link,'create')['epoch_flags']==1)
                check('logical_entry_count',link.info()['count']==2)
                refused('bad_callback',errno.EPROTOTYPE,
                        lambda:link.update(second,expected=first,migration=second.program_fd('v_epoch_sum'),reverse=reverse))
                refused('half_callback_pair',errno.EINVAL,
                        lambda:link.update(second,expected=first,migration=forward))
                put('hold',1)
                child=subprocess.Popen(['/bin/busybox','cat','/proc/owned_epoch_observe'],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                try:
                    for _ in range(300):
                        if parameter('ready'):break
                        time.sleep(.01)
                    check('old_frame_ready',parameter('ready')==1)
                    refused('old_frame_refused',errno.EADDRINUSE,
                            lambda:link.update(second,expected=first,migration=forward,reverse=reverse))
                    check('no_callback_while_held',parameter('applies')==0)
                finally:
                    put('hold',0)
                text,error=child.communicate(timeout=5)
                check('old_frame_return',child.returncode==0 and text.strip()==b'2560' and not error)
                put('fail_after',1)
                refused('partial_write_undone',errno.ECANCELED,
                        lambda:link.update(second,expected=first,migration=forward,reverse=reverse))
                put('fail_after',0);snapshot('after-cancellation',False,3)
                if mode=='cli':
                    before=link.info()
                    command('update',*common,'--version-pin',second_pin,'--link-pin',link_pin,
                            '--expected-version-pin',first_pin,'--migration-version-pin',callbacks_second_pin,
                            '--migration-member','v_epoch_forward','--reverse-member','v_epoch_reverse',expected=errno.ENOENT)
                    check('wrong_component_unchanged',link.info()==before)
                    command('update',*common,'--version-pin',second_pin,'--link-pin',link_pin,
                            '--expected-version-pin',first_pin,'--migration-component',CALLBACKS,'--migration-version-pin',callbacks_second_pin,
                            '--migration-member','v_epoch_forward','--reverse-member','v_epoch_reverse')
                else:link.update(second,expected=first,migration=forward,reverse=reverse)
                observe('forward',2560);snapshot('forward',True,3)
                info=link_info(link,'forward')
                check('retained_callback_ids',info['migration_prog_id']==ids['v_epoch_forward'] and info['reverse_prog_id']==ids['v_epoch_reverse'])
                # An ordinary code update leaves the outstanding inverse intact.
                link.update(second,expected=second)
                check('ordinary_update_keeps_inverse',link.info()['reverse_prog_id']==ids['v_epoch_reverse'])
                check('ordinary_update_no_migration',parameter('applies')==2)
                put('add',5);observe('new-mutated',3840);snapshot('new-mutated',True,8)
                refused('stale_expected',errno.EPERM,
                        lambda:link.update(first,expected=first,migration=reverse,reverse=forward))
                refused('different_callback_objects',errno.EBUSY,
                        lambda:link.update(first,expected=second,migration=callbacks_first.program_fd('v_epoch_reverse'),reverse=callbacks_first.program_fd('v_epoch_forward')))
                link.close();link=ComponentLink.open(link_pin)
                check('reopen_callback_ids',link.info()['reverse_prog_id']==ids['v_epoch_reverse'])
                if mode=='cli':
                    command('update',*common,'--version-pin',first_pin,'--link-pin',link_pin,
                            '--expected-version-pin',second_pin,'--migration-component',CALLBACKS,'--migration-version-pin',callbacks_first_pin,
                            '--migration-member','v_epoch_reverse','--reverse-member','v_epoch_forward',expected=errno.EBUSY)
                    command('update',*common,'--version-pin',first_pin,'--link-pin',link_pin,
                            '--expected-version-pin',second_pin,'--migration-component',CALLBACKS,'--migration-version-pin',callbacks_second_pin,
                            '--migration-member','v_epoch_reverse','--reverse-member','v_epoch_forward')
                else:link.update(first,expected=second,migration=reverse,reverse=forward)
                snapshot('reverse-current',False,8);observe('reverse_current',3840)
                check('inverse_cleared',link.info()['migration_prog_id']==link.info()['reverse_prog_id']==0)
                link.update(second,expected=first,migration=forward,reverse=reverse)
                put('overflow',1);snapshot('before-range-refusal',True,8,last_b=1<<40)
                if mode=='cli':command('unlink','--link-pin',link_pin,expected=errno.EINVAL)
                else:refused('detach_overflow',errno.EINVAL,lambda:link.unlink(pin=link_pin))
                snapshot('after-range-refusal',True,8,last_b=1<<40)
                check('failed_detach_keeps_pin',link_pin.exists() and not link.info()['detached'])
                put('repair',1)
                if mode=='cli':command('unlink','--link-pin',link_pin)
                else:link.unlink(pin=link_pin)
                check('detached',link_info(link,'detach')['detached'])
                snapshot('detach-current',False,8);observe('detach_current',3840)
            finally:link.close()
            with first.link(module='owned_epoch_fixture',epoch=True) as last:
                last.update(second,expected=first,migration=forward,reverse=reverse)
                put('add',2);observe('last_close_wide',4352)
            for _ in range(300):
                if parameter('layout')==0:break
                time.sleep(.01)
            check('last_close_inverse',parameter('layout')==0)
            snapshot('last-close-current',False,10);observe('last_close_current',4352)
            check('apply_count',parameter('applies')==8);check('undo_count',parameter('undoes')==2)
            for version,pin in [(first,first_pin),(second,second_pin)]:version.unpin(pin)
            for version,pin in [(callbacks_first,callbacks_first_pin),(callbacks_second,callbacks_second_pin)]:version.unpin(pin)
        check('callback_pins_removed',not any(pin.exists() for pin in [callbacks_first_pin,callbacks_second_pin]))
        check('all_pins_removed',not any(pin.exists() for pin in [first_pin,second_pin,link_pin]))
        for command_name in ['prog','link']:
            p=subprocess.run(['/bpftool','-j',command_name,'show'],capture_output=True,text=True)
            (OUTPUT/('final-'+command_name+'.json')).write_text(p.stdout);check('bpftool_'+command_name,p.returncode==0)
    finally:
        for name,rows,fields in [('checks',checks,['check','passed']),('observations',observations,['phase','actual','expected']),
            ('snapshots',snapshots,['phase','layout','objects','bytes','a','b','last_b','passed'])]:
            with(OUTPUT/(name+'.csv')).open('w')as stream:
                writer=csv.DictWriter(stream,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
        (OUTPUT/'links.json').write_text(json.dumps(listings,indent=2)+'\n')
        (OUTPUT/'stats.json').write_text(json.dumps(dict(mode=mode,checks=len(checks),objects=256,applies=parameter('applies'),undoes=parameter('undoes'),layout=parameter('layout')),indent=2)+'\n')


if __name__=='__main__':main(sys.argv[1])
