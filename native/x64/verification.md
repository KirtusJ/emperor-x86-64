# Verification

Build with [build.cmd](build.cmd). The checks require Windows x64, Python 3.11 or later and LLD. For the optional solver checks install [the tested Python packages](../../tools/requirements.txt) into a trusted environment. Run these commands from the repository root.

```powershell
python -B -O tests/x64_check.py
python -B -O tests/x64_shared_check.py
python -B -O tests/x64_library.py
python -B -O tests/x64_proof.py
python -B -O tests/c1.py
python -B -O tests/intent_check.py
python -B -O bench/footprint.py
python -B -O bench/run.py --summary
python -B -O tests/links.py
```

The first standalone build reproduced the upstream tool SHA-256 `008f09da2dd510ad9f8fb2bc201cc227377f0bc48be3d8c9486f2e322fe86c42` locally. This records an extraction check. Toolchain, later edits and linker choices can change this fingerprint.

## Private functions

The [private checks](../../tests/x64_check.py) ran 616,913 cases at both ends of a readable page, plus length and null cases. No candidate bytes were executed. [Example equivalence](../../tests/x64_proof.py) found no counterexample in a bit-vector model for the four reference functions. Structurally admissible changes to credit and claim produced counterexamples.

## Shared updates

The [shared checks](../../tests/x64_shared_check.py) ran 533,279 cases at both page edges, plus four private cross-checks and length and null checks. They do not model every possible ordering or the surrounding host.

## Core packaging

The five [library tests](../../tests/x64_library.py) include exact PE layout comparisons and loading known fixtures. The portable Core engine and its packaging have a different ABI in the [upstream repository](https://github.com/KirtusJ/emperor-lang/tree/24c37d298cac7a88a478e49da116ea81ca6863ca). No upstream system or application tests are implied here.

## C1 experiment

The [guarded comparison](../../tests/c1.py) loads the checker as native code and treats the proposed spans as data. The [intent tests](../../tests/intent_check.py) use the standalone assembly checker DLL from the same build. They require the solver dependencies. The [footprint test](../../bench/footprint.py) uses Clang and the wrapper. The summary command recomputes statistics from the checked-in 288 samples. See the [timing protocol](../../bench/README.md) for a fresh benchmark with the separate Zig toolchain.

The recorded development environment used 64-bit Windows, LLVM 15.0.1 and CPython 3.14.7. Results and limits are catalogued in the [review](../../review/findings.md). The CLI build does not install any Python dependencies.
