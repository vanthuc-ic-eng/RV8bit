"""Publish an immutable FE package only after full acceptance succeeds."""
import json
import hashlib
import re
from pathlib import Path
import subprocess
import tempfile
import shutil
import fe
from tools import ol

ROOT = fe.ROOT


def preflight(version):
    if not version or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", version) or ".." in version:
        raise ValueError("Use a safe VERSION, for example VERSION=fe-v1.0.0")
    dest = ROOT/"release"/version
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"Release already exists: {dest}")
    return dest


def publish(version, check_identity=lambda: None):
    dest = preflight(version)
    build = ROOT/"build"
    if not (build/"acceptance.rpt").read_text().startswith("FE acceptance: PASS\n"):
        raise ValueError("FE release blocked: acceptance is not PASS")
    if not (build/"fe/criteria.rpt").read_text().startswith("FE12 criteria: PASS\n"):
        raise ValueError("FE release blocked: FE12 criteria not PASS")
    if "PASS 40 cases, 17580 instructions" not in (build/"dv/regress.log").read_text():
        raise ValueError("FE release blocked: DV regression incomplete")
    if "SAT proof finished - no model found: SUCCESS!" not in (build/"formal/runner.log").read_text():
        raise ValueError("FE release blocked: bounded protocol SAT incomplete")
    if "PASS gate replay and pin annotation" not in (build/"power/summary.rpt").read_text():
        raise ValueError("FE release blocked: mapped power replay incomplete")
    measured, _ = fe.read_run(fe.BUILD)
    fe.verify_ports(measured)
    package_root = ROOT/"release"
    package_root.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".stage-", dir=package_root))
    try:
        sources = {name: ROOT/name for name in fe.names()}
        sources.update({
            "flist/rtl_synth.f": ROOT/"flist/rtl_synth.f",
            "spec/isa.md": ROOT/"spec/isa.md",
            "spec/protocol.md": ROOT/"spec/protocol.md",
            "spec/targets.json": ROOT/"spec/targets.json",
            "spec/fe.lock.json": ROOT/"spec/fe.lock.json",
            "spec/release_policy.json": ROOT/"spec/release_policy.json",
            "spec/coverage_review.json": ROOT/"spec/coverage_review.json",
            "constraints/riscv_mini.sdc": ROOT/"constraints/riscv_mini.sdc",
            "config/openlane.json": ROOT/"openlane/config.json",
            "config/fe-resolved.json": build/"fe/resolved.json",
            "netlist/riscv_mini.nl.v": build/"fe/06-yosys-synthesis/riscv_mini.nl.v",
            "evidence/acceptance.rpt": build/"acceptance.rpt",
            "evidence/dv-regress.log": build/"dv/regress.log",
            "evidence/formal-runner.log": build/"formal/runner.log",
            "evidence/formal-protocol.log": build/"formal/protocol.log",
            "evidence/coverage-summary.rpt": build/"coverage/summary.rpt",
            "evidence/coverage-holes.rpt": build/"coverage/holes.rpt",
            "evidence/coverage-functional.rpt": build/"coverage/functional.rpt",
            "evidence/lec-summary.rpt": build/"lec/summary.rpt",
            "evidence/lec-proof.log": build/"lec/proof.log",
            "evidence/synth-stat.rpt": build/"fe/06-yosys-synthesis/reports/stat.rpt",
            "evidence/fe-criteria.rpt": build/"fe/criteria.rpt",
            "evidence/power-summary.rpt": build/"power/summary.rpt",
            "evidence/power-summary.json": build/"power/summary.json",
        })
        for name, source in sorted(sources.items()):
            if source.is_symlink() or not source.is_file() or source.stat().st_size == 0:
                raise ValueError(f"missing or unsafe release input: {source}")
            target = stage/name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        pdk, _ = ol.prepare()
        lib = pdk/"sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
        header = stage/"handoff/riscv_mini.h.json"
        header.parent.mkdir(parents=True, exist_ok=True)
        # Yosys only parses the frozen mapped netlist and emits its JSON
        # structure. This does not remap or synthesize logic.
        command = (f"read_liberty -lib {lib}; read_verilog {stage/'netlist/riscv_mini.nl.v'}; "
                   f"hierarchy -check -top riscv_mini; write_json {header}")
        with (build/"handoff_header.log").open("w") as log:
            subprocess.run(["yosys", "-Q", "-T", "-p", command],
                           cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        parsed = json.loads(header.read_text())
        if len(parsed["modules"]["riscv_mini"]["cells"]) != fe.read_run(fe.BUILD)[0][0]["cells"]:
            raise ValueError("handoff header cell count differs from mapped netlist")
        # The header is for top-level ports and cell connections. Keeping
        # Liberty cell modules in it makes OpenLane mistake standard cells
        # for nested design macros during SetPowerConnections.
        parsed["modules"] = {"riscv_mini": parsed["modules"]["riscv_mini"]}
        header.write_text(json.dumps(parsed, indent=2)+"\n")
        (stage/"evidence/run.log").write_text((build/"run.log").read_text() +
            "STATUS: FE_RELEASE_ACCEPTED — READY_FOR_PD\n")
        (stage/"evidence/handoff.rpt").write_text(
            "FE_RELEASE_ACCEPTED — READY_FOR_PD\n"
            "All mandatory FE gates: PASS; see evidence/acceptance.rpt.\n"
            "Physical implementation and signoff: NOT_RUN in this package.\n")
        net_hash = ol.sha(stage/"netlist/riscv_mini.nl.v")
        manifest = {"schema": 1, "version": version, "status": "FE_RELEASE_ACCEPTED",
                    "top": "riscv_mini", "commit": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                    "branch": subprocess.check_output(
                    ["git", "symbolic-ref", "--short", "HEAD"], cwd=ROOT, text=True).strip(),
                    "netlist_sha256": net_hash, "pdk_revision": ol.PDK,
                    "image": ol.IMAGE, "policy_sha256": ol.sha(ROOT/"spec/release_policy.json"),
                    "source_sha256": (build/"run.log").read_text().split("Source SHA256: ",1)[1].splitlines()[0],
                    "dirty_source": (build/"run.log").read_text().split("Dirty: ",1)[1].splitlines()[0] == "True",
                    "verification_scope": "full FE acceptance; physical implementation pending"}
        (stage/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
        (stage/"RELEASE.md").write_text(
            f"# RV8bit FE {version}\n\nTop: riscv_mini. Netlist: {net_hash}.\n"
            "FE_RELEASE_ACCEPTED — READY_FOR_PD. Physical implementation is pending.\n"
            "See evidence/acceptance.rpt for all FE gates.\n"
            "Verify with `sha256sum --check SHA256SUMS` in this directory.\n")
        files = sorted(p for p in stage.rglob("*") if p.is_file())
        (stage/"SHA256SUMS").write_text("".join(
            f"{ol.sha(p)}  {p.relative_to(stage)}\n" for p in files))
        for line in (stage/"SHA256SUMS").read_text().splitlines():
            digest, name = line.split("  ", 1)
            if ol.sha(stage/name) != digest:
                raise ValueError("release staging verification failed")
        check_identity()
        if dest.exists() or dest.is_symlink():
            raise ValueError("release version appeared during staging")
        stage.rename(dest)
        return ol.sha(dest/"manifest.json")
    finally:
        if stage.exists():
            shutil.rmtree(stage)
