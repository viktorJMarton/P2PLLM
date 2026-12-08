# UTF-8 and marker fragmentation at the local answer boundary

WORK-0015, iteration 95, run `goal-native-answer-fragments-20261208`.
Parent `f74404834da66e7e56016369115782d16e4d4985`.
REQ-001/005/009. The production native/Kotlin contract, model, template,
output limit and JNI code are unchanged. Only the existing native test
has been extended. This is separate from measuring the actual app's
first-token latency, and does not change model quality.

The existing test now exercises every ordered pair of split positions in a
fixed multilingual UTF-8 response followed by each supported stop marker
and trailing bytes (2,027 fragmentations). The Chinese characters, accented
Hungarian characters and four-byte emoji can all be split inside a code
point. Compare the full converted UTF-16 answer and confirm that the EOS
stops all later bytes. A separate exact 16,384-byte answer ends in a split
emoji; the case must pass as an answer of 16,382 UTF-16 code units, proving
the test is checking bytes rather than character count. An extra byte is
rejected at finalization and a truncated emoji fails conversion rather than
being returned as replacement text.

## Observed independently from handset and JNI-runtime checks

- CMake host release build and CTest boundary target exited 0 with GCC 14.2.0
  on Linux x86-64.
- Combined GCC AddressSanitizer and UndefinedBehaviorSanitizer run passed with
  `ASAN_OPTIONS=detect_leaks=0`. The initial combined run's LeakSanitizer
  did not work under this environment's tracing constraints. No leak result
  was obtained and no system tracing permission was changed.
- Existing Android NDK 27.0.12077973, API-26 AArch64 clang 18.0.1, built and
  linked the same `boundary_test.cpp` source with
  `-std=c++17 -O2 -Wall -Wextra -Werror -pthread -static-libstdc++`.
  ELF header and interpreter were AArch64 and `/system/bin/linker64`;
  604,672 bytes, SHA-256
  `25d698480746bb69592caeec11731aa6541b41882570a454c8b32eb21e2ccfe4`.
  This target was not executed under Android or on a handset. It is not
  the app or a JNI/ExecuTorch link.

No app rebuild, deployment, actual local model execution, performance
comparison, transport, or independent review result is claimed.
