"""Read the actual initcall table, including console and PREL32 entries."""
import subprocess

from tools.aot.boot_scope import inventory, scopes


def test_initcall_tables_and_boot_lifetime(tmp_path):
    source, native = tmp_path/'boot.c', tmp_path/'boot.o'
    source.write_text('''
extern int helper(void);
__attribute__((section(".init.text.driver")))
int driver(void) { return helper(); }
__attribute__((section(".init.text.helper")))
int helper(void) { return 7; }
__attribute__((section(".init.text.setup")))
int setup(void) { return 3; }
__attribute__((section(".head.text")))
int first_c(void) { return setup(); }
int permanent_console(void) { return 0; }
int __pi_startup_load_idt(void) { return 0; }
__attribute__((section(".ref.text"))) int init_boundary(void) { return setup(); }
asm(".section .initcall6.init,\\"a\\"\\n.long driver - .\\n.previous\\n");
__attribute__((section(".con_initcall.init"), used))
void *console = permanent_console;
''')
    subprocess.run(['clang-18', '-O0', '-ffunction-sections', '-fno-asynchronous-unwind-tables',
                    '-c', str(source), '-o', str(native)], check=True)
    sections, stages, roots = scopes(native, {'outlined_init': '.init.text'})
    assert roots == {'driver', 'permanent_console'}
    assert stages['initcalls'] == {'driver', 'helper', 'permanent_console'}
    assert stages['inittext'] == stages['initcalls'] | {'setup', 'outlined_init'}
    assert stages['early'] == stages['inittext'] | {'first_c', '__pi_startup_load_idt', 'init_boundary'}
    assert sections['driver'] == '.init.text.driver'


def test_inventory_keeps_open_load_defects_separate_from_compiler_failures(tmp_path):
    scope, tiers = tmp_path/'scope.csv', tmp_path/'tiers.csv'
    scope.write_text('function,source_section,initcall_entry,milestone,tier,reason\n'
                     'boot,.init.text.boot,0,early,trusted,\n'
                     'later,.init.text.later,0,inittext,trusted,\n'
                     'missing,.init.text.missing,0,early,native,\n'
                     'refused,.init.text.refused,0,early,native,\n')
    tiers.write_text('function,tier,native_section\nboot,trusted,.init.text.boot\n'
                     'later,native,.init.text.later\nmissing,native,.init.text.missing\n'
                     'refused,native,.init.text.refused\noutlined,trusted,.text.outlined\n')
    rows = inventory(scope, tiers,
                     [dict(function='missing', compiled=False, compiler_stage='kernel-globals',
                           compiler_message='missing real storage')],
                     {'refused': 'open export defect: load errno -22'}, tmp_path/'installed.csv')
    rows = {row['function']: row for row in rows}
    assert rows['boot']['tier'] == 'trusted'
    assert rows['later']['reason'] == 'emitted body outside this milestone'
    assert rows['missing']['reason'] == 'compiler kernel-globals: missing real storage'
    assert rows['refused']['reason'] == 'open export defect: load errno -22'
    assert rows['outlined']['tier'] == 'trusted'
    assert rows['outlined']['milestone'] == 'boot-dependency'
