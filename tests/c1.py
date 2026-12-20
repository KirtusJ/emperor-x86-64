"""Differential test of C1 admission. Candidate bytes are never executed."""
import itertools as it
import subprocess
import tempfile
from pathlib import Path

from x64_check import ROOT, main as guarded_main

EX = ROOT / "examples"
OLD = ROOT / "native/x64/examples"
SPANS = ROOT / "bench/spans"
ARGS = {1, 2, 8}
ALL = sorted(ARGS | {0, 10, 11})
FAIL = bytes.fromhex("b821000000c3")
REJECT = bytes.fromhex("b825000000c3")


def pair(op, reg, rm):
    rex = 0x48 + 4 * (reg // 8) + rm // 8
    return bytes([rex, *op, 0xc0 + 8 * (reg % 8) + rm % 8])


def literal(r, n, wide=False):
    b = bytes([0xb8 + r % 8])
    if wide:
        return bytes([0x48 + r // 8]) + b + n.to_bytes(8, "little")
    return (b"\x41" if r >= 8 else b"") + b + n.to_bytes(4, "little")


def end(r):
    return bytes([0x49 + 4 * (r // 8), 0x89, 1 + 8 * (r % 8), 0x31, 0xc0, 0xc3])


# Generate exact legal spellings from the register set. This oracle collects
# absolute target addresses and resolves them after parsing, unlike check.s.
PAIRS = {pair([op], s, d): (op, s, d)
         for op in (0x89, 0x01, 0x29, 0x39, 0x09, 0x21, 0x31)
         for s, d in it.product(ALL, repeat=2)}
SELECT = {pair([15, cc], d, s): (d, s)
          for cc in range(0x42, 0x48) for s, d in it.product(ALL, repeat=2)}
SMALL = {pair([0x83], ext, r): r for ext in (0, 5) for r in ALL}
END = {end(r): r for r in ALL}
LITS = {literal(r, 0, w)[:(-8 if w else -4)]: (r, 8 if w else 4)
        for r in ALL for w in (False, True)}


def accepts(b):
    if not 6 <= len(b) <= 128:
        return False
    defined, carry, reject = ARGS.copy(), set(), set()
    pc = 0
    while pc + 6 <= len(b):
        store = END.get(b[pc:pc+6])
        if store is not None:
            pc += 6
            if store not in defined or carry - {pc}:
                return False
            dest = pc + (6 if carry else 0)
            return not (reject - {dest}) and b[pc:] == FAIL * bool(carry) + REJECT * bool(reject)
        lit = LITS.get(b[pc:pc+1]) or LITS.get(b[pc:pc+2])
        if lit:
            r, n = lit
            pc += 1 + int(r >= 8 or n == 8)
            if n == 8 and int.from_bytes(b[pc:pc+8], "little") < 2**32:
                return False
            defined.add(r)
            pc += n
            continue
        key = b[pc:pc+3]
        if key in SMALL:
            if SMALL[key] not in defined or not 1 <= b[pc+3] <= 127:
                return False
            pc += 4
        elif key in PAIRS:
            op, s, d = PAIRS[key]
            if s not in defined or (op != 0x89 and d not in defined):
                return False
            defined.add(d)
            pc += 3
            if op == 0x39:
                if 0x72 <= b[pc] <= 0x77:
                    reject.add(pc + 2 + b[pc+1])
                    pc += 2
                else:
                    regs = SELECT.get(b[pc:pc+4])
                    if regs is None or not set(regs) <= defined:
                        return False
                    pc += 4
                continue
            if op not in (1, 0x29):
                continue
        else:
            return False
        if b[pc] != 0x72:
            return False
        carry.add(pc + 2 + b[pc+1])
        pc += 2
    return False


def controls():
    good = (EX / "sum_cap.bin").read_bytes()
    yield good, True
    yield bytes.fromhex("4801d17210") + good, True
    # A real boundary, but a carry would return the wrong status. Keep
    # both correct targets referenced elsewhere to defeat a set-only test.
    yield bytes.fromhex("4801d17216") + good, False
    yield good.replace(b"\x4c\x39", b"\x44\x39"), False
    yield good[:-12] + REJECT + FAIL, False
    yield good[:-6], False
    yield good + REJECT, False
    yield good[5:9] + b"\x06" + good[10:-12] + REJECT, True
    yield end(1) + FAIL, False
    yield literal(0, 0) + pair([0x89], 1, 1) * 39 + end(1), True  # 128
    yield literal(10, 0) + pair([0x89], 1, 1) * 39 + end(1), False
    for r in range(16):
        yield end(r), r in ARGS
        for n in (0, 2**31, 2**32-1, 2**32, 2**64-1):
            yield literal(r, n, True) + end(r), r in ALL and n >= 2**32
            if n < 2**32:
                yield literal(r, n) + end(r), r in ALL
    for r, ext, v in it.product(range(16), (0, 5), range(256)):
        yield literal(r, 1) + pair([0x83], ext, r) + bytes([v, 0x72, 6]) + end(r) + FAIL, (
            r in ALL and 1 <= v <= 127)
    for sel, (d, s) in SELECT.items():
        for setup in (b"", literal(d, 1) + literal(s, 2)):
            yield setup + pair([0x39], 1, 8) + sel + end(d), bool(setup) or {d, s} <= ARGS


def images():
    for data, expected in controls():
        if accepts(data) != expected:
            raise ValueError(("control disagrees with oracle", data.hex()))
        yield data, expected
    for op, reg, rm in it.product((1, 9, 0x21, 0x29, 0x31, 0x39, 0x89), range(16), range(16)):
        carry, cmp = op in (1, 0x29), op == 0x39
        for prep in (b"", literal(reg, 3) + literal(rm, 4)):
            for branch in (range(0x72, 0x78) if cmp else [0x72]):
                unit = pair([op], reg, rm) + bytes([branch, 6]) * (carry or cmp)
                b = prep + unit + end(rm) + FAIL * carry + REJECT * cmp
                yield b, accepts(b)
    for rex, modrm in it.product(range(256), repeat=2):
        b = bytes([rex, 0x89, modrm]) + end(1)
        yield b, accepts(b)
    for fixture in (*sorted(EX.glob("*.bin")), OLD / "credit.bin",
                    SPANS / "candidate_inc.bin", SPANS / "candidate_copy.bin",
                    OLD / "claim.bin", OLD / "reserve.bin"):
        b = fixture.read_bytes()
        for i in range(len(b)):
            yield b[:i], accepts(b[:i])
            for k in range(256):
                trial = b[:i] + bytes([k]) + b[i+1:]
                yield trial, accepts(trial)


def cli():
    def call(status, *args):
        result = subprocess.run([ROOT / "out/emx.exe", *args], capture_output=True)
        if result.returncode != status:
            raise ValueError(args, status, result.returncode, result.stderr)
    with tempfile.TemporaryDirectory() as d:
        obj = Path(d) / "out.obj"
        for file in (*sorted(EX.glob("*.bin")), *sorted(SPANS.glob("candidate*.bin")), OLD/"credit.bin"):
            call(0, "--c1", "check", file)
            call(0, "--c1", "wrap", "leaf", file, obj)
            data, blob = file.read_bytes(), obj.read_bytes()
            if len(blob) != len(data)+82 or blob[60:-22] != data:
                raise ValueError("COFF span mismatch")
            call(2, "--c1", "wrap", "leaf", OLD/"credit.bin", obj)
            if obj.read_bytes() != blob:
                raise ValueError("replaced an existing object")
            obj.unlink()
        call(1, "--c1", "wrap", "bad", OLD/"claim.bin", obj)
        call(1, "check", EX/"sum_cap.bin")
        call(0, "check", OLD/"credit.bin")
        call(1, "--c1", "check", SPANS/"hand_inc.bin")
        call(2, "--c1", "--shared", "check", OLD/"claim.bin")
        call(2, "--shared", "--c1", "check", EX/"sum_cap.bin")
        for cmd in ("pack", "library", "verify", "--raw", "--obj"):
            call(2, "--c1", cmd, EX/"sum_cap.bin", obj)
        if obj.exists():
            raise ValueError("published rejected input")
    print("C1 CLI profile isolation, private credit overlap and COFF spans passed")


if __name__ == "__main__":
    guarded_main("emx_check_c1", images, 6, "out/emx-c1.obj")
    cli()
