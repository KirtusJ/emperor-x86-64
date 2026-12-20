# Windows x64 leaf calls

The candidate saves 15 bytes on both operations relative to the previous encoding. The timing run shows no consistent speed advantage. Even three identical copies at different addresses have median times spanning 0.058 ns per call.

| Implementation | Copy bytes | Increment bytes | Copy ns | Increment ns | Overflow ns |
|---|---:|---:|---:|---:|---:|
| Previous | 21 | 33 | 1.348 | 1.352 | 2.131 |
| Candidate | 6 | 18 | 1.317 | 1.371 | 2.144 |
| Unrestricted assembly | 6 | 14 | 1.375 | 1.314 | 2.154 |
| Clang C at `-O3` | 6 | 22 | 1.327 | 1.355 | 2.150 |

Times are medians of 24 batches per cell. Increment and overflow use the same function. The candidate took less time than the previous version in 13 of 24 paired copy rounds, 12 increment rounds and 9 overflow rounds. The unrestricted increment uses `inc`, a zero test and a partial-register write on failure.

## Reproduce

On Windows x64 with Python 3.8+ and Zig 0.13.0 on PATH, run these commands from this directory.

```powershell
python run.py --summary
python run.py
```

The first prints medians and inclusive quartiles from [timings.csv](timings.csv). The second builds [fixtures.s](fixtures.s), [reference.c](reference.c) and [driver.c](driver.c), then writes a fresh run to `build/timings.csv`. An optional argument replaces the path to Zig.

The runner compares each relocation-free COFF function section against [spans](spans/). Counts include all exits and exclude alignment gaps, headers and caller code. The driver checks that all eight linked entries are distinct, 64-byte aligned and byte-identical to their spans. It calls only the statically linked functions. Before timing, it tests eight inputs per entry including unsigned maximum, checking status 33 and preservation of a distinct output sentinel on overflow.

## Measurement

The recorded machine had an Intel Core i5-10210U running Windows build 10.0.26300. Zig 0.13.0 supplied Clang 18.1.6 targeting x86-64 Windows GNU with `-march=x86_64`. The benchmark pinned one thread to logical CPU 0. Each batch warmed up for 16,384 calls, reset the private output word and timed 1,000,000 indirect calls using QueryPerformanceCounter at 10 MHz. The CSV includes every batch in execution order. Cases rotate and each four-round block reverses the variant order in pairs, placing each variant once in every position.

Each call reads the preceding output as its first input. Copy and increment start at 17. Overflow starts at the unsigned maximum and leaves it unchanged. The driver checks the status sum and final word outside the timer. Times include the loop, indirect call, data access and status accumulation. This single run used predictable branches on one machine with uncontrolled CPU frequency and OS activity. It cannot establish isolated instruction latency, mixed-input performance or a general speed ranking.

## Object size and admission

After the main build, run `python bench/footprint.py` from the repository root with Clang on PATH. The command assembles the six assembly sections with Clang, checks them against the recorded spans and submits all eight spans plus a control to both private checkers. It wraps accepted functions in fresh objects without calling them. A dash denotes rejection.

| Function | Native bytes | Original private COFF | C1 COFF |
|---|---:|---:|---:|
| Previous copy | 21 | 103 | – |
| Candidate, hand or Clang copy | 6 | – | 88 |
| Previous increment | 33 | 115 | – |
| Candidate increment | 18 | – | 100 |
| Hand increment | 14 | – | – |
| Clang increment | 22 | – | – |
| [Credit](../native/x64/examples/credit.bin) | 43 | 125 | 125 |

The object wrapper adds 82 bytes in every accepted case. On the LLVM 15.0.1 build the C1 checker contributes an additional 856 bytes of .text in its object. The inherited private and shared checks together occupy 756 bytes in a different object. Both remain linked. The optional standalone checker DLL occupies 2,560 bytes on disk. These numbers measure different artifacts. They cannot be added to infer application size or runtime cost. A conventional assembler emitted every assembly sequence, including both accepted C1 candidates.
