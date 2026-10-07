/* Original fixture storage is allocated by the linker, not by a C array. */
SECTIONS {
  .fixture_region ALIGN(8) : {
    fixture_begin = .;
    . = . + 16;
    fixture_mid = fixture_begin + 8;
    fixture_end = .;
  }
} INSERT AFTER .data;
