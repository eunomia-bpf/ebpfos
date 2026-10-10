#define CASES_2(X) X(0) X(1)
#define CASES_8(X) CASES_2(X) X(2) X(3) X(4) X(5) X(6) X(7)
#define CASES_32(X) CASES_8(X) \
  X(8) X(9) X(10) X(11) X(12) X(13) X(14) X(15) \
  X(16) X(17) X(18) X(19) X(20) X(21) X(22) X(23) \
  X(24) X(25) X(26) X(27) X(28) X(29) X(30) X(31)
#if PATHS == 2
#define CASES(X) CASES_2(X)
#elif PATHS == 8
#define CASES(X) CASES_8(X)
#elif PATHS == 32
#define CASES(X) CASES_32(X)
#endif
