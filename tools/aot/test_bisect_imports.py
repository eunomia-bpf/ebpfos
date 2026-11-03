"""An open missing-callee defect retains complete native caller bodies."""
import subprocess

from tools.aot.bisect_imports import diagnose


def test_missing_import_closure_stops_at_real_native_bodies(tmp_path):
    def compile(name, text):
        source, obj = tmp_path/(name+'.c'), tmp_path/(name+'.o')
        source.write_text(text)
        subprocess.run(['clang-18', '-c', str(source), '-o', str(obj)], check=True)
        return obj
    native = compile('native', 'extern int missing(void); int needs_import(void) { return missing(); } '
                     'int kept(void) { return 1; } '
                     'int native_caller(void) { return 2; } int other(void) { return 3; }')
    entries = []
    for name, callee in [('native_caller', 'missing'), ('outlined', 'missing'),
                         ('kept', 'outlined'), ('other', 'native_caller')]:
        obj = compile(name, f'extern int {callee}(void); int {name}(void) {{ return {callee}(); }}')
        entries.append(dict(function=name, object=str(obj)))
    selected, defects = diagnose(entries, native)
    assert [e['function'] for e in selected] == ['other']
    assert defects == [
        dict(function='native_caller', missing=['missing'], native_body=True),
        dict(function='outlined', missing=['missing'], native_body=False),
        dict(function='kept', missing=['outlined'], native_body=True),
    ]
