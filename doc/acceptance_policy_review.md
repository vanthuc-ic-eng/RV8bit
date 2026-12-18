# RV8bit FE acceptance policy — DRAFT for owner review

This profile is proposed for the IF/X pipeline, SKY130 HD, 100 MHz. It is
separate from the locked FE12 measurement profile. No threshold has been
lowered to make the current design pass. Approval remains `DRAFT` in
`spec/release_policy.json`.

| Criterion | Proposed release limit | Last measured pipeline result | Review |
|---|---:|---:|---|
| DV | 40 required cases pass | 40 pass, 17,580 retire | Measured |
| ALU | exhaustive 8 × 256 × 256 | 524,288 combinations pass | Measured |
| Setup WS at SS/TT/FF | ≥ +2.0 ns each | +2.484 / +4.969 / +5.244 ns | Measured |
| Hold WS | ≥ 0 ns each | +0.756 / +0.253 / +0.076 ns | FF margin is under 0.10 ns warning |
| Setup/hold TNS and violations | 0 | 0 | Measured pre-PnR |
| Slew/cap/fanout violations | 0 | 0 | Measured pre-PnR |
| Mapped cell area | ≤ 7,613.24 µm² | 7,567.2576 µm² | Measured |
| Mixed CPI | ≤ 1.50 | 1.366333 | 3 × 1,000 instructions, zero wait |
| Weighted TT power | ≤ 0.8307 mW | 0.82392075 mW | VCD gate estimate; no memory/RC |
| Energy | ≤ 17.16 pJ/instruction | 11.257504 | Same workload and model |
| RTL line coverage | ≥ 95% proposed | 23/25 = 92% | Two default arms not reached through current top |
| RTL branch/toggle | ≥ 90% proposed | 12/12; 465/466 | Tool-native point counts |
| Functional coverage | All required bins, or approved exclusions | Some cross and control bins remain uninstrumented | BLOCKED |
| Full RTL-to-mapped LEC | Every required point proven; mutation control fails for functional reason | 13 partitions proven, remaining partitions unresolved in prior EQY run | BLOCKED |
| Extended STA/constraints | Complete port, reset, arc and endpoint audit | Additional queries run; full pulse-width/endpoint inventory pending | BLOCKED |
| Integration/DFT contract | Owner-approved scope | Memory timing, reset release and DFT profile not settled | BLOCKED |

Requested owner decisions after evidence is complete: approve or revise the
proposed area/power/CPI margins; decide whether the two unreachable RTL line
points may have documented, version-limited exclusions; confirm the memory,
reset and DFT integration contract. No waiver is recorded in this draft.

The candidate package is for inspection and manual PD research only. The
`FE_RELEASE_ACCEPTED — READY_FOR_PD` marker must remain unavailable until
the mandatory proof, coverage, STA and policy gates genuinely pass.
