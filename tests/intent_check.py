"""Machine feedback and negative controls. Test inputs are data, including examples."""
import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from c1 import EX, OLD, REJECT, ROOT, SPANS, end, literal, pair

sys.path.insert(0, str(ROOT / "tools"))
import intent as tool
import z3 as z

MAX = 2**64 - 1
EQUIV = "equivalent_in_model"


def require(ok, why):
    if not ok:
        raise AssertionError(why)


def expected(x, y, cap, name, maximum=MAX):
    """Unbounded integers, including an independent replay of both faulty rules."""
    total = x + y
    if name == "wrong_priority" and x > cap:
        return 37, None
    if total > maximum:
        return 33, None
    if total > cap or (name == "wrong_boundary" and total == cap):
        return 37, None
    return 0, total


def replay(note, submitted):
    x, y, cap = (int(note["input"][key], 16) for key in ("x", "y", "cap"))
    for key, which in (("expected", "sum_cap"), ("observed", submitted)):
        status, word = expected(x, y, cap, which)
        require(note[key] == {"status": status, "store": None if word is None else f"{word:016x}"},
                (note, key, which))
    require(note["observed"] != note["expected"], note)


def machine(intent, path, rc, verdict):
    proc = subprocess.run([sys.executable, "-B", "-O", ROOT/"tools/intent.py", intent, path],
                          capture_output=True, timeout=30)
    require(proc.returncode == rc, (proc.returncode, proc.stderr))
    note = json.loads(proc.stdout)
    require(note["grammar"] == ("rejected" if rc == 2 else "accepted"), note)
    require(note["result"] == verdict and note["intent"] == intent and note["profile"] == "C1", note)
    return note


def count_faults():
    # Uniform independent bit patterns are a mathematical control only.
    # Direct enumeration is feasible here only at reduced widths.
    for bits in range(1, 7):
        n = 1 << bits
        priority = boundary = 0
        for x, y, c in itertools.product(range(n), repeat=3):
            reference = expected(x, y, c, "sum_cap", n-1)
            priority += reference != expected(x, y, c, "wrong_priority", n-1)
            boundary += reference != expected(x, y, c, "wrong_boundary", n-1)
        require(6 * priority == (n-1) * n * (2*n-1), bits)
        require(2 * boundary == n * (n+1), bits)
    print("Priority and equality mismatch counts matched direct enumeration at widths 1 to 6")


def boundaries():
    values = (0, 1, 2**32-1, 2**32, 2**63-1, 2**63, MAX-1, MAX)
    count = 0
    for name in ("sum_cap", "wrong_priority", "wrong_boundary"):
        status, result = tool.lift((EX / (name+".bin")).read_bytes())
        for args in itertools.product(values, repeat=3):
            subst = [(v, z.BitVecVal(n, 64)) for v, n in zip((tool.X, tool.Y, tool.CAP), args)]
            code, out = (z.simplify(z.substitute(t, *subst)).as_long() for t in (status, result))
            require((code, None if code else out) == expected(*args, name), (name, args))
            count += 1
    print(count, "boundary triples across three spans matched the integer oracle")


def condition_codes(path):
    # Compare x with y and set the output to cap on a conditional move.
    cmp = pair([0x39], 2, 1)
    x, y = tool.X, tool.Y
    for cc, cond in enumerate((z.ULT(x, y), z.UGE(x, y), x == y, x != y, z.ULE(x, y), z.UGT(x, y))):
        for branch in (True, False):
            if branch:
                image = cmp + bytes([0x72+cc, 6]) + end(1) + REJECT
                required = z.If(cond, 37, 0), x
            else:
                image = cmp + pair([15, 0x42+cc], 1, 8) + end(1)
                required = z.IntVal(0), z.If(cond, tool.CAP, x)
            path.write_bytes(image)
            require(tool.review("copy", path)["result"] == "counterexample", image.hex())
            have = tool.lift(image)
            solver = z.Solver()
            solver.set(timeout=5000)
            solver.add(z.Or(*[a != b for a, b in zip(required, have)]))
            require(solver.check() == z.unsat, ("condition", cc, branch))
    print("All six rejection and six conditional move predicates matched")


def main():
    for name, file in (("copy", SPANS/"candidate_copy.bin"), ("inc", SPANS/"candidate_inc.bin"),
                       ("sum_cap", EX/"sum_cap.bin"), ("check_first", EX/"check_first.bin"),
                       ("step4096", EX/"step4096.bin"), ("credit", OLD/"credit.bin")):
        note = tool.review(name, file)
        require(note["result"] == EQUIV, note)
    print("Six positive contract checks passed")
    for name, weak in (("wrong_priority", EQUIV), ("wrong_boundary", "different")):
        note = machine("sum_cap", EX/(name+".bin"), 1, "counterexample")
        require(note["ignoring_failure_codes"] == weak, note)
        replay(note, name)
        print(name, "witness matches integer replay, ignoring failure codes:", weak)
    machine("sum_cap", EX/"sum_cap.bin", 0, EQUIV)
    machine("inc", SPANS/"hand_inc.bin", 2, "rejected")
    with tempfile.TemporaryDirectory() as folder:
        path = EX/"sum_cap.bin"
        with patch.object(tool.z, "Solver") as fake:
            fake.return_value.check.return_value = z.unknown
            fake.return_value.reason_unknown.return_value = "forced"
            require(tool.review("sum_cap", path)["result"] == "unknown", "solver fallback")
        with patch.object(tool, "CHECKER", ROOT / "missing.dll"):
            try:
                tool.review("sum_cap", path)
            except FileNotFoundError:
                pass
            else:
                raise AssertionError("missing checker did not fail")
        p = Path(folder) / "control.bin"
        # Substitute the *path* after admission and before disassembly.
        # The exact same immutable byte object must reach the second reader.
        p.write_bytes(path.read_bytes())
        original = tool.admission
        prior = []

        def replace_after_check(code):
            outcome = original(code)
            p.write_bytes((EX / "wrong_priority.bin").read_bytes())
            prior.append(code)
            return outcome

        with patch.object(tool, "admission", side_effect=replace_after_check), \
                patch.object(tool, "lift", wraps=tool.lift) as lifter:
            note = tool.review("sum_cap", p)
            require(note["result"] == EQUIV and lifter.call_args[0][0] is prior[0], note)
        require(tool.review("sum_cap", p)["result"] == "counterexample", "path changed")
        p.write_bytes(bytes(129))
        require(tool.review("copy", p)["result"] == "rejected", "overlong")
        condition_codes(p)
        for n in (2**31, 2**32-1, 2**32, 2**63, MAX):
            p.write_bytes(literal(11, n, n >= 2**32) + end(11))
            reply = tool.review("copy", p)
            require(reply["result"] == "counterexample" and
                    int(reply["observed"]["store"], 16) == n, ("width", n, reply))
        # AND with all ones, OR/XOR with zero and a checked subtract.
        p.write_bytes(literal(0, MAX, True) + pair([0x21], 0, 1) + literal(10, 0)
                      + pair([9], 10, 1) + pair([0x31], 10, 1) + end(1))
        require(tool.review("copy", p)["result"] == EQUIV, "bitwise")
        p.write_bytes(bytes.fromhex("4883e9017206") + end(1) + bytes.fromhex("b821000000c3"))
        require(tool.review("copy", p)["result"] == "counterexample", "subtract")
        status, value = tool.lift(p.read_bytes())
        solver = z.Solver()
        solver.set(timeout=5000)
        solver.add(z.Or(status != z.If(tool.X == 0, 33, 0), value != tool.X - 1))
        require(solver.check() == z.unsat, "subtract borrow")
    boundaries()
    count_faults()
    print("Machine verdicts, width, logic, borrow and failure controls passed")


if __name__ == "__main__":
    main()
