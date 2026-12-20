# Verification

Build with [build.cmd](build.cmd). The checks require Windows x64, Python 3.11 or later and LLD. The final test also uses Capstone 5 and z3-solver. Run these commands from the repository root.

```powershell
python -B -O tests/x64_check.py
python -B -O tests/x64_shared_check.py
python -B -O tests/x64_library.py
python -B -O tests/x64_proof.py
```

The first standalone build reproduced the upstream tool SHA-256 `008f09da2dd510ad9f8fb2bc201cc227377f0bc48be3d8c9486f2e322fe86c42` locally. This records an extraction check. Toolchain, later edits and linker choices can change this fingerprint.

## Private functions

The [private checks](../../tests/x64_check.py) ran 616,913 cases at both ends of a readable page, plus length and null cases. No candidate bytes were executed. [Example equivalence](../../tests/x64_proof.py) found no counterexample in a bit-vector model for the four reference functions. Structurally admissible changes to credit and claim produced counterexamples.

## Shared updates

The [shared checks](../../tests/x64_shared_check.py) ran 533,279 cases at both page edges, plus four private cross-checks and length and null checks. They do not model every possible ordering or the surrounding host.

## Core packaging

The five [library tests](../../tests/x64_library.py) include exact PE layout comparisons and loading known fixtures. The portable Core engine and its packaging have a different ABI in the [upstream repository](https://github.com/KirtusJ/emperor-lang/tree/24c37d298cac7a88a478e49da116ea81ca6863ca). No upstream system or application tests are implied here.
