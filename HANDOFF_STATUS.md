# Front-end handoff status — 2026-12-18

**FE_RELEASE_CANDIDATE — BLOCKED.** This is an inspection package, not `FE_RELEASE_ACCEPTED — READY_FOR_PD`. No physical implementation was run after the scope was stopped. No RTL, ISA, handshake, FE12 lock, SDC, 100 MHz target, Docker digest, PDK revision or synthesis strategy was changed. No commit, push or tag was made.

## Last clean run

`make verify-fe JOBS=4` started at 08:08:40 UTC and ended at 08:09:53 UTC with the expected acceptance exit code 2. It used one clean `build/`, source fingerprint `346cdceee53e836e84f3f0d5765801d769f82eb8444dde5a3f89a2b243c88497`, FE12 with exactly 12 OpenLane steps, the locked SKY130 HD PDK revision `0fe599b2afb6708d281543108caf8310912f54af`, and the pinned image in `release/fe-candidate-0.1.1/manifest.json`. See `build/run.log` and `build/acceptance.rpt` for the complete gate list. The policy is still **DRAFT** and has no owner approval.

| Check | Result | Evidence / remaining work |
| --- | --- | --- |
| FE input lock and audit | PASS | `make audit`: locked 10 ns / AREA 0 / SKY130 HD / FE12; locked source files unchanged. |
| RTL DV and ALU exhaustive | PASS | 40/40 DV cases, 17,580 retired instructions; 524,288 ALU combinations. `build/dv/regress.log`. |
| FE12 synthesis, basic STA, electrical | PASS under draft limits | 615 cells; 7,567.2576 µm² mapped area; SS setup +2.48434 ns; FF hold +0.07618 ns; TNS, timing violations, max slew/cap/fanout violations all zero. Pre-PnR ideal-clock results. `build/fe/criteria.rpt`. |
| CPI, power, energy | PASS under draft limits | CPI 1.366333; weighted TT power 0.82392075 mW; energy 11.257504 pJ/instruction. Gate-level VCD estimate, without memory and interconnect RC. `build/power/summary.rpt`. |
| Constraint and extended STA queries | PARTIAL PASS / BLOCKED | 43/43 implemented lock, port, timing and reset recovery/removal queries met at TT/SS/FF. Full async arc and pulse-width inventory and all bit-level unconstrained endpoint/path-group checks remain to be completed. `build/fe/checks/summary.rpt`. |
| Code coverage | BLOCKED | Verilator line 23/25 = 92% versus proposed 95%; branch 12/12; toggle 465/466. ALU and extend default arms are not reachable through this top-level decoder, and `unused_ok` is tied low. Review source-level exclusions; none has been granted. `build/coverage/summary.rpt`, `build/coverage/holes.rpt`. |
| Functional coverage | BLOCKED | All 16 opcodes and 37 additional scoreboard/retire bins observed across 40 instrumented cases. Required control/reset/payload cross bins still lack instrumentation or evidence. No waiver. `build/coverage/functional.rpt`. |
| Full RTL-to-mapped LEC | FAIL / BLOCKED | EQY exit 2: 13 partitions proven, 50 reported failed or unresolved under internal cutpoints and SAT depth 12. These are **not** established functional mismatches. A monolithic bind reached its induction limit, and a bounded PDR attempt timed out. No full proof; no negative mutation control run. `build/lec/summary.rpt`, `build/lec/proof.log`, `build/lec/proof/`. Next: inspect partition witnesses and cutpoint correspondence, then run a bounded full-design proof with a sound mapping; prove all required points before testing a functional mutation. |
| Integration contract and policy approval | NOT_RUN / BLOCKED | Owner decisions remain on memory timing/budget, reset release, DFT profile, and the proposed acceptance limits/exclusions. See `doc/acceptance_policy_review.md` and `spec/release_policy.json`. |
| Physical design and physical sign-off | NOT_RUN in this FE run | Floorplan, PDN, placement, CTS, routing, extraction, DRC and LVS are outside this task. |

## Candidate package

`release/fe-candidate-0.1.1/` contains the mapped `netlist/riscv_mini.nl.v`, locked `constraints/riscv_mini.sdc`, RTL, `spec/fe.lock.json`, configuration, original evidence logs/reports, `manifest.json`, and `SHA256SUMS`. Manifest status is `FE_RELEASE_CANDIDATE` with `ready_for_pd: false`; it records PDK revision, Docker digest, and absolute host paths plus SHA-256 for technology LEF, standard-cell LEF and TT/SS/FF Liberty. The package's 33 checksum entries all passed `sha256sum --check SHA256SUMS` when run **inside the package directory**. Netlist SHA-256: `bbeae6aa21fce7fef2daa6bb6b556ad990f4cecaf7850e6c1e10362a2d5d9a67`. Use `doc/openroad_gui_handoff.md` to inspect it manually in OpenROAD GUI. Physical decisions remain with the PD phase.

`make release` is gated on complete FE acceptance and therefore has **not** published an accepted release. The candidate package must not be presented as an approved PD input.

## Scope cleanup and Git

Removed only agent-created Backend configuration, executor, documentation and generated Backend outputs: `pd/config.json`, `pd/policy.json`, `doc/physical_design.md`, the old Backend `scripts/pd.py` implementation, `build/pd*`, and the obsolete `release/fe-handoff-0.1.1`. `scripts/pd.py` now only verifies an already accepted FE package. User source was preserved. The pre-existing tracked deletion of `AGENT_IMPORT.md` and untracked `RV8bit_AGENT_FE_RELEASE_PD.md` were left untouched. `git diff --check` and `make audit` passed; `git status` is dirty by design, with no commit/push.

FE changes this session: `.gitignore`, `Makefile`, `README.md`, `doc/frontend.md`, `doc/verification.md`, `dv/driver.cpp`, `scripts/activity.py`, `scripts/compile_dv.sh`, `scripts/regress.py`, `scripts/run.py`; new `scripts/acceptance.py`, `scripts/candidate.py`, `scripts/coverage.py`, `scripts/lec.py`, `scripts/pd.py`, `scripts/release.py`, `scripts/sta_audit.py`, `syn/release_checks.tcl`, `spec/coverage_review.json`, `spec/release_policy.json`, `doc/acceptance_policy_review.md`, `doc/openroad_gui_handoff.md`, and this file. Generated `build/` and candidate package are ignored by Git.

## Continue next session

1. Inspect `build/lec/proof/` and `build/lec/proof.log`, resolve partition/cutpoint correspondence, and obtain a complete RTL-to-mapped proof; then run the negative mutation control.
2. Add evidence for the remaining functional crosses without editing RTL, review the two unreachable line points and tied-low toggle with the owner, and do not add an exclusion without approval.
3. Complete full async arc/pulse-width and endpoint/path-group STA inventory; settle the integration contract and have the owner approve or revise `doc/acceptance_policy_review.md`.
4. Re-run `make verify-fe JOBS=4` on a clean build, inspect `build/acceptance.rpt`, and only after every gate is PASS run `make release VERSION=fe-v1.0.0 JOBS=4`. To inspect the current candidate now: `(cd release/fe-candidate-0.1.1 && sha256sum --check SHA256SUMS)` and follow `doc/openroad_gui_handoff.md`.
