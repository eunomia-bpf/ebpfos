"""Result codecs keep copied bytes or the actual native allocation."""
import json
import subprocess

import pytest

from tests.toolchain import build


@pytest.mark.parametrize('copyable', [True, False])
def test_result_constants_survive_encoder_dce(tmp_path, copyable):
    source = tmp_path/'source.c'
    source.write_text('''
const char named[]="original source";
__attribute__((noinline)) const char *chosen(void) { return '''+
        ('"original source"' if copyable else 'named')+'; }\n')
    original, encoded, lost, recovered, native = [tmp_path/(n+'.bc')
        for n in ('original', 'encoded', 'lost', 'recovered', 'native')]
    subprocess.run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source,
                    '-o', original], check=True)
    subprocess.run([build('../aot/test_symbol_driver.cpp'), original, encoded], check=True)
    # Real LLVM DCE drops a private constant referenced only by codec text.
    subprocess.run(['opt-18', '-passes=globaldce', encoded, '-o', lost], check=True)
    if not copyable:
        subprocess.run(['llvm-extract-18', '--delete', '--glob=named', lost,
                        '-o', tmp_path/'deleted.bc'], check=True)
        lost = tmp_path/'deleted.bc'
    requests = tmp_path/'requests.json'
    requests.write_text(json.dumps([dict(input=str(lost), output=str(recovered))]))
    subprocess.run([build('../aot/recover_constants.cpp'), original, requests], check=True)
    command = [build('../aot/census_unit.cpp'), recovered, 'chosen', native]
    subprocess.run(command, check=True)
    main = tmp_path/'main.c'
    main.write_text('''
#include <string.h>
extern const char *chosen(void);
extern const char named[];
int main(void) {return strcmp(chosen(),"original source")!=0'''+
        ('' if copyable else ' || chosen()!=named')+';}\n')
    extra = []
    if not copyable:
        native_storage = tmp_path/'storage.c'
        native_storage.write_text('const char named[]="original source";\n')
        extra.append(native_storage)
    subprocess.run(['clang-18', '-Wno-override-module', main, native,
                    *extra, '-o', tmp_path/'check'], check=True)
    subprocess.run([tmp_path/'check'], check=True)
