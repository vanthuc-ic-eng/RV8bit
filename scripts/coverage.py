"""Merge instrumented DUT coverage without claiming unsupported branch bins."""
import json
from pathlib import Path
import re
import subprocess
from regress import FIELDS

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "build/coverage/cases"
OUT = ROOT / "build/coverage"


def main():
    files = sorted(CASES.glob("*.coverage.dat"))
    if len(files) != 40 or any(p.stat().st_size == 0 for p in files):
        raise ValueError(f"expected 40 nonempty coverage files, found {len(files)}")
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["verilator_coverage", "--write", str(OUT/"merged.dat"),
                    *map(str, files)], check=True, cwd=ROOT,
                   stdout=(OUT/"merge.log").open("w"), stderr=subprocess.STDOUT)
    subprocess.run(["verilator_coverage", "--write-info", str(OUT/"merged.info"),
                    str(OUT/"merged.dat")], check=True, cwd=ROOT,
                   stdout=(OUT/"info.log").open("w"), stderr=subprocess.STDOUT)
    # Retain LCOV for external tools, but count native points from the raw
    # merged data so line, branch, and toggle do not get mislabeled.
    dut = {}
    misses = []
    for line in (OUT/"merged.dat").read_text().splitlines():
        m = re.match(r"C '([^']+)' (\d+)$", line)
        if not m:
            continue
        meta, hits = m.group(1), int(m.group(2))
        attrs = dict(re.findall(r"\x01([^\x02]+)\x02([^\x01]+)", meta))
        source = attrs.get("f", "")
        if not source.startswith("rtl/"):
            continue
        kind = attrs.get("page", "unknown").split("/", 1)[0]
        entry = dut.setdefault(source, {}).setdefault(kind, {"hit": 0, "total": 0})
        entry["total"] += 1
        entry["hit"] += int(hits > 0)
        if not hits:
            misses.append((source, kind, attrs.get("l", "?"), attrs.get("o", "?")))
    traces = sorted(CASES.glob("*.retire"))
    if len(traces) != 40:
        raise ValueError("missing retire traces for coverage")
    normal = ROOT/"build/dv/cases"
    if normal.exists():
        for trace in traces:
            original = normal/trace.name
            if not original.exists() or original.read_bytes() != trace.read_bytes():
                raise ValueError(f"instrumentation changed retire trace: {trace.name}")
    bins = {f"opcode_{n:X}": [0, None] for n in range(16)}
    functional = {}
    def hit(key, count, trace):
        if count <= 0:
            return
        entry=functional.setdefault(key, [0, None])
        entry[0]+=count
        entry[1]=entry[1] or str(trace.relative_to(ROOT))
    for trace in traces:
        case=re.fullmatch(r"hs-(.+)-(zero|one|random|long)-(\d+)\.retire",trace.name)
        if not case:
            raise ValueError(f"invalid case name: {trace.name}")
        test, mode, seed=case.groups()
        log=trace.with_suffix(".log").read_text()
        result=[x for x in log.splitlines() if x.startswith("RESULT ")]
        if len(result)!=1:
            raise ValueError(f"missing scoreboard counts: {trace.name}")
        counts=dict(zip(FIELDS,map(int,result[0].split()[1:]),strict=True))
        for key, value in (("if_overlap",counts["overlap"]),("imem_wait",counts["wait_i"]),
                           ("dmem_wait",counts["wait_d"]),("beq_taken",counts["taken"]),
                           ("beq_not_taken",counts["not_taken"])):
            hit(key,value,trace)
        if test=="reset": hit("reset_observed",counts["resets"],trace)
        for opcode, label in ((8,"load"),(9,"store")):
            hit(label+"_x_"+mode,counts["loads" if opcode==8 else "stores"],trace)
        for name,key in (("beq_taken","taken"),("beq_not_taken","not_taken")):
            hit(name+"_x_"+mode,counts[key],trace)
        rows=[]
        for row in trace.read_text().splitlines():
            fields = row.split()
            if len(fields) != 8:
                raise ValueError(f"invalid trace {trace}")
            key = f"opcode_{(int(fields[1]) >> 12) & 15:X}"
            bins[key][0] += 1
            bins[key][1] = bins[key][1] or str(trace.relative_to(ROOT))
            rows.append(list(map(int,fields)))
        for i,row in enumerate(rows):
            pc,word,next_pc,rf,loads,stores,addr,data=row
            op=word>>12
            rd=(word>>9)&7
            if op in (0,1,2,3,4,5,8):
                hit("rf_write_r"+str(rd),1,trace)
            if pc==254 and next_pc==0 and op not in (10,11): hit("pc_plus2_wrap",1,trace)
            if op==11 and next_pc==255: hit("jump_to_ff",1,trace)
            if op in (6,7,12,13,14,15):
                hit("reserved_no_store" if i==0 or stores==rows[i-1][5] else "reserved_store_change",1,trace)
            if i and test!="offsets":
                prev=rows[i-1][1]>>12
                for a,b,label in ((8,0,"load_to_alu"),(8,9,"load_to_store"),(9,8,"store_to_load")):
                    if prev==a and op==b: hit(label,1,trace)
        if test=="offsets":
            immediates=set()
            for row in rows:
                word=row[1]
                if word>>12 in (3,8): immediates.add(word&63)
            hit("offsets_distinct_"+str(len(immediates)),1,trace)
    (OUT/"functional.rpt").write_text("Observed retire opcode bins (count; first trace)\n" +
        "\n".join(f"{k} {v[0]} {v[1] or '-'}" for k, v in bins.items()) + "\n"
        "Observed scoreboard/retire bins (count; first trace)\n"+
        "\n".join(f"{k} {v[0]} {v[1] or '-'}" for k,v in sorted(functional.items()))+"\n")
    holes = [f"{k}: no retired example" for k, v in bins.items() if not v[0]]
    review = json.loads((ROOT/"spec/coverage_review.json").read_text())
    for src, kind, line, point in misses:
        key = f"{src}:{line}:{kind}"
        reason = review["classifications"].get(key, "UNCLASSIFIED: investigate stimulus/tool")
        holes.append(f"{src}:{line} {kind} {point} | {reason}")
    holes += ["Other mandatory control/reset/payload cross bins: not instrumented; no waiver"]
    (OUT/"holes.rpt").write_text("\n".join(holes) + "\n")
    (OUT/"summary.rpt").write_text(
        f"Verilator coverage: {len(files)} cases; RTL files: {len(dut)}\n"
        "LCOV categories are tool native; no independent branch claim.\n"
        "Preprocessor/SCL variant: default flist/rtl_synth.f simulation branch.\n"
        "Toggle directional semantics: see raw merged.dat; not normalized.\n"
        + "\n".join(f"{k}: {v}" for k, v in sorted(dut.items())) + "\n"
        "Functional completion: BLOCKED (mandatory cross bins remain uninstrumented).\n")
    (OUT/"summary.json").write_text(json.dumps({"files": len(files), "dut": dut,
        "opcode_bins": bins, "functional_bins": functional,
        "functional_complete": False}, indent=2) + "\n")


if __name__ == "__main__":
    main()
