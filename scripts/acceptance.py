"""Evaluate measured FE outputs against the explicitly draft release policy."""
import json
import math
from pathlib import Path
import re
import sys
import fe

ROOT = fe.ROOT
BUILD = ROOT/"build"
POLICY = ROOT/"spec/release_policy.json"


def number(pattern, text, label):
    m = re.search(pattern, text, re.M)
    if not m:
        raise ValueError(f"missing {label}")
    value = float(m.group(1))
    if not math.isfinite(value):
        raise ValueError(f"nonfinite {label}")
    return value


def main():
    policy = json.loads(POLICY.read_text())
    limits = policy["limits"]
    rows = []
    def add(id, actual, unit, limit, ok, source, reason=""):
        rows.append(dict(id=id, actual=actual, unit=unit, limit=limit,
                         status="PASS" if ok else "FAIL", source=source, reason=reason))
    def blocked(id, why, source="-"):
        rows.append(dict(id=id, actual="-", unit="-", limit="required",
                         status="BLOCKED", source=source, reason=why))
    try:
        corners, _ = fe.read_run(fe.BUILD)
        if len(corners) != 3:
            raise ValueError("three PVT required")
        for c in corners:
            name = c["corner"]
            src = "build/fe/12-openroad-staprepnr/" + name
            for key, bound in (("setup_ws_ns", limits["setup_ws_min_ns"]),
                               ("hold_ws_ns", limits["hold_ws_min_ns"])):
                value = c[key]
                add(f"{name}.{key}", value, "ns", f">={bound}", value >= bound, src)
            for key in ("setup_tns_ns", "hold_tns_ns"):
                value = c[key]
                add(f"{name}.{key}", value, "ns", "=0", value == 0, src)
            for key in ("setup_vios", "hold_vios", "cap", "slew", "fanout",
                        "structural_errors", "check_warnings"):
                value = c[key]
                add(f"{name}.{key}", value, "count", "=0", value == 0, src)
        area = corners[0]["area_um2"]
        add("mapped_area", area, "um2", f"<={limits['area_max_um2']}",
            area <= limits["area_max_um2"], "build/fe/criteria.rpt")
    except (OSError, ValueError, KeyError) as e:
        blocked("FE12.metrics", str(e), "build/fe/criteria.rpt")
    try:
        p = json.loads((BUILD/"power/summary.json").read_text())
        cycles = p["mixed_cycles"]
        inst = p["mixed_instructions"]
        if inst != 3000 or cycles <= 0:
            raise ValueError("expected three 1000 instruction mixed cases")
        cpi = cycles/inst
        power = p["weighted_power_mw"]
        energy = p["energy_pj_instruction"]
        if not all(math.isfinite(v) and v >= 0 for v in (cpi, power, energy)):
            raise ValueError("nonfinite or negative PPA value")
        for id, actual, unit, bound in (
            ("mixed_cpi", cpi, "cycle/instruction", limits["mixed_cpi_max"]),
            ("weighted_power", power, "mW", limits["weighted_power_max_mw"]),
            ("mixed_energy", energy, "pJ/instruction", limits["energy_max_pj_instruction"])):
            add(id, actual, unit, f"<={bound}", actual <= bound, "build/power/summary.rpt")
    except (OSError, ValueError, ZeroDivisionError) as e:
        blocked("PPA.metrics", str(e), "build/power/summary.rpt")
    if not (BUILD/"dv/regress.log").exists():
        blocked("DV.40", "no regression log", "build/dv/regress.log")
    else:
        dv = (BUILD/"dv/regress.log").read_text()
        add("DV.40", "40 cases" if "PASS 40 cases" in dv else "incomplete", "cases",
            "40", "PASS 40 cases" in dv, "build/dv/regress.log")
    if not (BUILD/"coverage/summary.json").exists():
        blocked("coverage", "instrumented suite not run", "build/coverage/summary.rpt")
    else:
        cov = json.loads((BUILD/"coverage/summary.json").read_text())
        add("coverage.40", cov["files"], "cases", "40", cov["files"] == 40,
            "build/coverage/summary.rpt")
        for kind, bound in (("v_line", 0.95), ("v_branch", 0.90), ("v_toggle", 0.90)):
            hit = sum(v.get(kind, {}).get("hit", 0) for v in cov["dut"].values())
            total = sum(v.get(kind, {}).get("total", 0) for v in cov["dut"].values())
            if not total:
                blocked("coverage."+kind, "tool did not report this category", "build/coverage/summary.rpt")
            else:
                add("coverage."+kind, hit/total, "fraction", f">={bound} (DRAFT)",
                    hit/total >= bound, "build/coverage/summary.rpt")
                if hit/total < bound and policy["approval"] != "APPROVED":
                    rows[-1]["status"] = "BLOCKED"
                    rows[-1]["reason"] = "below proposed threshold; draft has no approved gate"
        blocked("coverage.functional", f"{len(cov.get('functional_bins', {}))} observed bins; mandatory control/reset/payload crosses remain uninstrumented",
                "build/coverage/holes.rpt")
    lec_path=BUILD/"lec/summary.rpt"
    blocked("LEC.full", (lec_path.read_text().splitlines()[2] if lec_path.is_file() else
            "full sequential equivalence and mutation control not proven"), "build/lec/summary.rpt")
    audit_path=BUILD/"fe/checks/summary.json"
    if audit_path.is_file():
        audit=json.loads(audit_path.read_text())
        checks=audit["static_and_query_checks"]
        add("STA.constraint_queries",f"{sum(s=='MET' for _,s in checks)}/{len(checks)}",
            "checks", "all MET", all(s=="MET" for _,s in checks), "build/fe/checks/summary.rpt")
        if not audit["complete"]:
            blocked("STA.extended",audit["reason"],"build/fe/checks/summary.rpt")
    else:
        blocked("STA.extended","extended audit not run","build/fe/checks/summary.rpt")
    blocked("integration", "memory budget, reset release, DFT profile and owner contract pending")
    if policy["approval"] != "APPROVED":
        blocked("policy.approval", "owner has not approved draft thresholds", "spec/release_policy.json")
    status = "FAIL" if any(r["status"] == "FAIL" for r in rows) else (
        "BLOCKED" if any(r["status"] == "BLOCKED" for r in rows) else "PASS")
    (BUILD/"acceptance.rpt").write_text("FE acceptance: " + status + "\n" +
        "Policy: " + policy["version"] + " / " + policy["approval"] + "\n" +
        "ID | actual | unit | limit | status | evidence | reason\n" +
        "\n".join(" | ".join(str(r[k]) for k in ("id", "actual", "unit", "limit", "status", "source", "reason"))
                  for r in rows) + "\n")
    (BUILD/"acceptance.json").write_text(json.dumps(rows, indent=2) + "\n")
    print((BUILD/"acceptance.rpt").read_text())
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
