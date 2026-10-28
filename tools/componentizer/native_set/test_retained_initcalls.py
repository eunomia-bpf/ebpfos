"""The retained native order must cover every actual ordinary initializer."""

import importlib.util

from pathlib import Path

old="SECTIONS { .initcall7.init : { *(.initcall7.init..kmod_a__1_3_first) ; *(.initcall7.init..kmod_b__2_4_second) ; } }"

symbols="---- t __initcall__kmod_a__1_3_first7\n---- t __initcall__kmod_b__5_9_second7\n---- t __initcall__kmod_console__6_10_consolecon\n"


def main():
    global audit, bad_script, bad_symbols, m, new, spec
    spec=importlib.util.spec_from_file_location("retained",Path(__file__).with_name("retained_initcalls.py"))
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    new,audit=m.retained_order(old,symbols)
    assert "kmod_b__5_9_second" in new and audit['initcalls']==2 and len(audit['refreshed'])==1 and audit['console_initcalls']==1
    for bad_script,bad_symbols in [(old,symbols.splitlines()[0]),(old,symbols+"---- t __initcall__kmod_b__7_11_second7\n"),(old,symbols+"---- t __initcall__kmod_c__8_12_added7\n"),(old.replace('kmod_b__2_4_second','kmod_a__1_3_first'),symbols)]:
     try:m.retained_order(bad_script,bad_symbols)
     except ValueError:pass
     else:raise AssertionError("incomplete, ambiguous or duplicated initcall order accepted")
    print("retained native initcall order: 5 controls pass")
