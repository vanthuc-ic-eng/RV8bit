"""Check the current RTL with an independent ISA scoreboard."""
import hashlib
import os
from pathlib import Path
import subprocess

FIELDS = ("cycles instructions wait_i wait_d loads stores taken not_taken "
          "opcodes resets overlap controls").split()
TESTS = {"smoke": [1], "directed": [42], "hazards": [42], "boundary": [1], "offsets": [42],
         "alu": [1], "mixed": [1, 42, 72953], "reset": [42]}
MODES = {"zero": 0, "one": 1, "random": None, "long": 31}
ROOT = Path(os.getenv("RV8_CASE_DIR", "build/dv/cases"))


def require(condition, why):
    if not condition:
        raise SystemExit(why)


def run(exe, folder, test, mode, seed):
    prefix = folder / f"hs-{test}-{mode}-{seed}"
    env=os.environ.copy()
    if env.get("RV8_COVERAGE") == "1":
        env["RV8_COVERAGE_FILE"] = str(prefix.with_suffix(".coverage.dat"))
    p = subprocess.run([exe, test, mode, str(seed), str(prefix)],
                       text=True, capture_output=True, timeout=45, env=env)
    prefix.with_suffix(".log").write_text(p.stdout+p.stderr)
    require(not p.returncode, f"FAIL {prefix}: {p.stdout}{p.stderr}")
    if env.get("RV8_COVERAGE") == "1":
        require(prefix.with_suffix(".coverage.dat").stat().st_size > 0,
                f"missing instrumented coverage: {prefix}")
    line, = [line for line in p.stdout.splitlines() if line.startswith("RESULT ")]
    counts = dict(zip(FIELDS, map(int, line.split()[1:]), strict=True))
    trace = prefix.with_suffix(".retire").read_bytes()
    events = [list(map(int,line.split())) for line in trace.splitlines()]
    ops = [e[1] >> 12 for e in events]
    n = len(ops)
    require(n == counts["instructions"] and n, f"incomplete trace {prefix}")
    row = dict(test=test, mode=mode, seed=seed, **counts, cpi=round(counts["cycles"]/n, 6),
               trace_sha256=hashlib.sha256(trace).hexdigest())
    if test == "reset":
        require((row["resets"], row["loads"], row["stores"]) == (5, 1, 1), "reset coverage")
        return row
    mem = ops.count(8) + ops.count(9)
    ctrl = ops.count(10) + ops.count(11)
    require(mem == row["loads"]+row["stores"] and ctrl == row["controls"], "event counts")
    # Each stream fills IF once. Last blocked X has no following refill.
    streams = 64 if test == "offsets" else 1
    require(row["resets"] == streams, "stream count")
    # Read operands from the architectural RF before BEQ. Offset +2 can
    # produce the fall-through PC even on a taken branch.
    last = events[-1][1]
    prev = events[-2][3] if n > 1 else 0
    a = (prev >> (8*((last>>6)&7))) & 255
    b = (prev >> (8*((last>>3)&7))) & 255
    terminal = streams if ops[-1] in (8,9,11) or (ops[-1]==10 and a==b) else 0
    blocking = mem + ops.count(11) + row["taken"]
    nominal = n + streams + blocking - terminal
    if mode == "zero":
        require(row["overlap"] == n-streams-blocking+terminal, f"IF overlap {prefix}")
    require(row["cycles"] == nominal+row["wait_i"]+row["wait_d"], f"cycle mismatch {prefix}")
    k = MODES[mode]
    if k is not None:
        require((row["wait_i"], row["wait_d"]) == (k*n, k*mem), f"latency mismatch {prefix}")
    if test == "directed":
        require(row["opcodes"] == 65535 and min(row["taken"], row["not_taken"],
                row["loads"], row["stores"]) > 0, "missing directed bins")
    if test == "mixed":
        require(row["opcodes"] == 0xf3f, "missing ISA opcode in mixed")
    return row


def suite(exe, folder):
    rows = []
    for test, seeds in TESTS.items():
        for seed in seeds:
            for mode in MODES:
                row = run(exe, folder, test, mode, seed)
                if mode == "zero":
                    expected = row["trace_sha256"]
                require(row["trace_sha256"] == expected, f"trace mismatch {test} {mode}")
                rows.append(row)
                print(f"PASS {test:9} {seed:5} {mode:6} {row['instructions']:4} inst "
                      f"{row['cycles']:6} cycles CPI={row['cpi']:.6f}")
    return rows


if __name__ == "__main__":
    ROOT.mkdir(parents=True, exist_ok=False)
    rows = suite(os.getenv("RV8_DV_EXE", "build/dv/obj/Vtb"), ROOT)
    print(f"PASS {len(rows)} cases, {sum(r['instructions'] for r in rows)} instructions, "
          f"{sum(r['cycles'] for r in rows)} cycles")
    print("Mandatory bins: 16 opcodes, RAW, control, wrap, offsets, IF overlap, IF/LB/SB reset")
