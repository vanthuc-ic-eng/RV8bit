"""Read-only validation of an accepted FE package for a future PD project."""
import hashlib
import json
import os
from pathlib import Path
import sys

import fe
from tools import ol

ROOT = fe.ROOT
REQUIRED = (
    "manifest.json", "netlist/riscv_mini.nl.v", "handoff/riscv_mini.h.json",
    "constraints/riscv_mini.sdc", "config/openlane.json",
    "evidence/acceptance.rpt", "evidence/handoff.rpt",
)


def verify(path):
    if not path:
        raise ValueError("Set FE_RELEASE=/absolute/path/to/accepted/release")
    root = Path(path)
    if not root.is_absolute() or root.is_symlink() or not root.is_dir():
        raise ValueError("FE_RELEASE must be an absolute, existing, non-symlink directory")
    root = root.resolve()
    if root.is_relative_to(ROOT/"build"):
        raise ValueError("FE_RELEASE cannot be inside build")
    sums = root/"SHA256SUMS"
    if sums.is_symlink() or not sums.is_file():
        raise ValueError("SHA256SUMS missing or unsafe")
    seen = set()
    for line in sums.read_text().splitlines():
        digest, sep, name = line.partition("  ")
        relative = Path(name)
        if (not sep or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)
                or relative.is_absolute() or not name or ".." in relative.parts
                or name in seen):
            raise ValueError("invalid or duplicate SHA256SUMS entry")
        target = root/relative
        if (target.is_symlink() or not target.is_file()
                or target.resolve().is_relative_to(root) is False
                or hashlib.sha256(target.read_bytes()).hexdigest() != digest):
            raise ValueError(f"FE release hash mismatch: {name}")
        seen.add(name)
    if not set(REQUIRED).issubset(seen):
        raise ValueError("FE release lacks required checksummed files")
    manifest = json.loads((root/"manifest.json").read_text())
    if manifest.get("status") != "FE_RELEASE_ACCEPTED" or manifest.get("top") != "riscv_mini":
        raise ValueError("FE release is not accepted")
    if manifest.get("pdk_revision") != ol.PDK or manifest.get("image") != ol.IMAGE:
        raise ValueError("FE release tool/PDK identity differs from locked environment")
    netlist = root/"netlist/riscv_mini.nl.v"
    if not netlist.stat().st_size or manifest.get("netlist_sha256") != ol.sha(netlist):
        raise ValueError("FE netlist hash invalid")
    if not (root/"evidence/acceptance.rpt").read_text().startswith("FE acceptance: PASS\n"):
        raise ValueError("FE acceptance evidence is not PASS")
    if not (root/"evidence/handoff.rpt").read_text().startswith("FE_RELEASE_ACCEPTED — READY_FOR_PD\n"):
        raise ValueError("FE handoff evidence is not accepted")
    header = json.loads((root/"handoff/riscv_mini.h.json").read_text())
    if set(header.get("modules", {})) != {"riscv_mini"} or not header["modules"]["riscv_mini"].get("cells"):
        raise ValueError("FE netlist header invalid")
    return root


if __name__ == "__main__":
    try:
        if sys.argv[1:] != ["verify"]:
            raise ValueError("Only the read-only verify command is available")
        print("FE release input verified:", verify(os.getenv("FE_RELEASE")))
    except (OSError, ValueError, KeyError) as e:
        raise SystemExit(str(e))
