"""Build, compare exact COFF spans, and time the linked Windows x64 fixtures."""

import csv
import statistics
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
VARIANTS = ("previous", "candidate", "hand", "clang")


def spans(path):
    """Read the one-function .text$ sections emitted by this build."""
    obj = path.read_bytes()
    arch, count, _, symbols, n, opt = struct.unpack_from("<HHIIIH", obj)
    if arch != 0x8664 or opt:
        raise ValueError(f"Expected AMD64 COFF in {path}")
    strings = symbols + n * 18
    for i in range(count):
        pos = 20 + i * 40
        name = obj[pos:pos + 8].rstrip(b"\0")
        if name.startswith(b"/"):
            start = strings + int(name[1:])
            name = obj[start:obj.index(b"\0", start)]
        if name.startswith(b".text$"):
            size, start, _, _, relocs = struct.unpack_from("<IIIIH", obj, pos + 16)
            if not size or relocs or start + size > len(obj):
                raise ValueError(f"Invalid or relocatable fixture {name}")
            yield name[6:].decode("ascii"), obj[start:start + size]


def verify(objects):
    actual = dict(pair for path in objects for pair in spans(path))
    names = [f"{v}_{op}" for op in ("copy", "inc") for v in VARIANTS]
    if set(actual) != set(names):
        raise ValueError(f"Unexpected fixture sections: {sorted(actual)}")
    with (BUILD / "spans.h").open("w", encoding="ascii") as header:
        for name in names:
            data = actual[name]
            if data != (ROOT / "spans" / f"{name}.bin").read_bytes():
                raise ValueError(f"Bytes changed for {name}. Inspect the compiler output.")
            values = ", ".join(f"0x{x:02x}" for x in data)
            print(f"static const unsigned char bytes_{name}[] = {{{values}}};", file=header)
            print(f"{name:<16} {len(data):2d} bytes  {data.hex(' ')}")


def summary(path):
    with path.open(newline="", encoding="ascii") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 24 * 3 * len(VARIANTS):
        raise ValueError("Expected 24 complete rounds")
    print("Median ns/call [lower quartile, upper quartile]")
    for test in ("copy", "increment", "overflow"):
        paired = {}
        for variant in VARIANTS:
            times = {int(r["round"]): 1e9 * int(r["ticks"]) / int(r["qpc_hz"]) / int(r["calls"])
                     for r in rows if r["case"] == test and r["variant"] == variant}
            if set(times) != set(range(1, 25)):
                raise ValueError(f"Incomplete rounds for {test} {variant}")
            paired[variant] = times
            lo, mid, hi = statistics.quantiles(times.values(), method="inclusive")
            print(f"{test:<10} {variant:<10} {mid:.3f} [{lo:.3f}, {hi:.3f}]")
        lower = sum(t < paired["previous"][r] for r, t in paired["candidate"].items())
        print(f"Candidate below previous in {lower}/24 rounds")


def main():
    if sys.argv[1:] == ["--summary"]:
        summary(ROOT / "timings.csv")
        return
    BUILD.mkdir(exist_ok=True)
    zig = sys.argv[1] if len(sys.argv) > 1 else "zig"
    cc = [zig, "cc", "-march=x86_64", "-O3", "-g0", "-fno-sanitize=all",
          "-ffunction-sections", "-Wall", "-Wextra", "-Werror"]
    subprocess.run([zig, "version"], check=True)
    subprocess.run([zig, "cc", "--version"], check=True)
    objects = [BUILD / "fixtures.obj", BUILD / "reference.obj"]
    subprocess.run([zig, "cc", "-Wno-unused-command-line-argument", "-c",
                    ROOT / "fixtures.s", "-o", objects[0]], check=True)
    subprocess.run([*cc, "-c", ROOT / "reference.c", "-o", objects[1]], check=True)
    verify(objects)
    exe = BUILD / "bench.exe"
    subprocess.run([*cc, "-I", BUILD, ROOT / "driver.c", *objects, "-o", exe], check=True)
    raw = BUILD / "timings.csv"
    data = subprocess.run([exe], stdout=subprocess.PIPE, check=True).stdout
    raw.write_bytes(data.replace(b"\r\n", b"\n"))
    summary(raw)


if __name__ == "__main__":
    main()
