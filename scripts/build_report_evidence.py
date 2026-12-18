#!/usr/bin/env python3
"""Stage the RV8bit evidence report without changing hardware results."""
from __future__ import annotations

import hashlib
import html as html_escape
import shutil
from pathlib import Path

from lxml import html

ROOT = Path('/workspace/projects/RV8bit')
HS = Path('/workspace/.Trash-1000/files/RV8bit-baseline-run-20261218/build')
WEB = Path('/home/nguyen-van-thuc/website-public/public/rv8bit-report')
OUT = Path('/tmp/rv8-evidence-stage2')
SOURCE = OUT / 'sources'
inventory = []


def copy(src: Path, dst: str, variant: str, stage: str, corner: str = '—') -> str:
    assert src.is_file(), src
    data = src.read_bytes()
    assert data and len(data) < 2_000_000, src
    assert not any(x in data for x in (b'BEGIN PRIVATE KEY', b'github_pat_', b'ghp_'))
    path = SOURCE / dst
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    inventory.append((variant, str(src), f'public/rv8bit-report/sources/{dst}', stage, corner,
                      src.suffix.lstrip('.') or 'text', 'original', hashlib.sha256(data).hexdigest()))
    return 'sources/' + dst


hs = lambda path, dst, stage, corner='—': copy(HS / path, 'baseline-hs/' + dst, 'Baseline HS', stage, corner)
v = lambda path, dst, stage, corner='—': copy(ROOT / path, 'v010/' + dst, 'v0.1.0', stage, corner)
pd = lambda path, dst, stage, corner='—': copy(ROOT / path, 'pd/' + dst, 'PD candidate', stage, corner)

# Original, bounded source set. Large databases, PDK files and traces are excluded.
for name in ('compile.log', 'lint.log', 'regress.log', 'alu.log', 'memory.log'):
    hs('dv/' + name, 'dv/' + name, 'RTL verification')
for case in ('hs-smoke-zero-1.log', 'hs-directed-zero-42.log', 'hs-hazards-zero-42.log',
             'hs-offsets-zero-42.log', 'hs-alu-zero-1.log', 'hs-mixed-zero-1.log',
             'hs-mixed-one-1.log', 'hs-mixed-random-1.log', 'hs-mixed-long-1.log',
             'hs-reset-zero-42.log'):
    hs('dv/cases/' + case, 'dv/cases/' + case, 'RTL verification')
for name in ('protocol.log', 'runner.log'):
    hs('formal/' + name, 'formal/' + name, 'bounded formal')
for name, src in {'stat.rpt': '06-yosys-synthesis/reports/stat.rpt',
                  'chk.rpt': '06-yosys-synthesis/reports/chk.rpt',
                  'latch.rpt': '06-yosys-synthesis/reports/latch.rpt',
                  'yosys-synthesis.log': '06-yosys-synthesis/yosys-synthesis.log',
                  'criteria.rpt': 'criteria.rpt', 'summary.rpt': '12-openroad-staprepnr/summary.rpt'}.items():
    hs('fe/' + src, 'fe/' + name, 'FE12 synthesis/STA')
for corner in ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95'):
    for name in ('max.rpt', 'min.rpt', 'checks.rpt'):
        hs(f'fe/12-openroad-staprepnr/nom_{corner}/{name}', f'fe/{corner}/{name}', 'FE12 STA', corner)
    for name in ('global.max.rpt', 'global.min.rpt', 'imem_ready_i.max.rpt',
                 'imem_ready_i.min.rpt', 'dmem_ready_i.max.rpt', 'dmem_ready_i.min.rpt',
                 'imem_valid_o.max.rpt', 'dmem_valid_o.max.rpt'):
        hs(f'fe/ports/{corner}/{name}', f'ports/{corner}/{name}', 'FE12 per-port STA', corner)
for name in ('summary.rpt', 'alu-1.rpt', 'mixed-1.rpt', 'mixed-42.rpt', 'mixed-72953.rpt'):
    hs('power/' + name, 'power/' + name, 'RTL VCD power', 'TT')

for name in ('compile.log', 'lint.log', 'regress.log', 'alu.log', 'memory.log'):
    v('build/dv/' + name, 'dv/' + name, 'RTL verification')
for name in ('summary.rpt', 'holes.rpt'):
    v('build/coverage/' + name, 'coverage/' + name, 'coverage')
v('build/lec/summary.rpt', 'lec/summary.rpt', 'full LEC')
v('build/acceptance.rpt', 'fe/acceptance.rpt', 'frontend acceptance')
v('build/fe/checks/summary.rpt', 'fe/checks-summary.rpt', 'constraint checks')
for name, src in {'stat.rpt': '06-yosys-synthesis/reports/stat.rpt',
                  'chk.rpt': '06-yosys-synthesis/reports/chk.rpt',
                  'latch.rpt': '06-yosys-synthesis/reports/latch.rpt',
                  'criteria.rpt': 'criteria.rpt'}.items():
    v('build/fe/' + src, 'fe/' + name, 'FE12 synthesis/STA')
for corner in ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95'):
    for name in ('max.rpt', 'min.rpt', 'checks.rpt'):
        v(f'build/fe/12-openroad-staprepnr/nom_{corner}/{name}', f'fe/{corner}/{name}', 'FE12 STA', corner)
for name in ('summary.rpt', 'alu-1.rpt', 'mixed-1.rpt', 'mixed-42.rpt', 'mixed-72953.rpt'):
    v('build/power/' + name, 'power/' + name, 'RTL VCD power', 'TT')
for name in ('targets.json', 'release_policy.json'):
    v('spec/' + name, 'policy/' + name, 'policy')
v('release/fe-candidate-0.1.1/manifest.json', 'release/manifest.json', 'candidate handoff')
v('release/fe-candidate-0.1.1/constraints/riscv_mini.sdc', 'release/riscv_mini.sdc', 'candidate handoff')
for name in ('floorplan.log', 'pins.log', 'tapcell.log', 'pdn.log', 'global_place.log',
             'placement.log', 'post_place_sta.log', 'cts.log', 'global_route.log',
             'detailed_route.log', 'post_route_sta.log', 'ir_drop.log'):
    pd('pd/build/' + name, name, 'manual physical design')
for name in ('floorplan.def', 'pins.def'):
    pd('pd/build/' + name, name, 'floorplan DEF')
for name in ('floorplan.tcl', 'pins.tcl', 'tapcell.tcl', 'pdn.tcl', 'groups.tcl',
             'post_route_sta.tcl', 'ir_drop.tcl'):
    pd('pd/' + name, name, 'manual PD configuration')
# congestion.rpt and drt_drc.rpt are zero-byte placeholders in this run.
for corner in ('TT', 'SS', 'FF'):
    for typ in ('setup', 'hold'):
        name = f'route_{corner}_{typ}.rpt'
        pd('pd/build/' + name, name, 'extracted-RC STA', corner)
for name in ('place_TT_setup.rpt', 'place_TT_hold.rpt', 'place_SS_setup.rpt',
             'place_SS_hold.rpt', 'place_FF_setup.rpt', 'place_FF_hold.rpt'):
    pd('pd/build/' + name, name, 'post-placement STA', name.split('_')[1])


def cell(value, *links):
    if value is None:
        return '—'
    value = html_escape.escape(str(value))
    return '<span>' + value + '</span>' + ''.join(
        f'<a class="rv8-source" href="sources/{html_escape.escape(path)}">{html_escape.escape(Path(path).name)}</a>'
        for path in links)


def table(headers, rows):
    h = '<div class="table-wrap rv8-results"><table><thead><tr>' + ''.join(
        f'<th scope="col">{html_escape.escape(str(x))}</th>' for x in headers) + '</tr></thead><tbody>'
    for row in rows:
        h += '<tr><th scope="row">' + html_escape.escape(str(row[0])) + '</th>'
        for x in row[1:]:
            h += '<td>' + (x if isinstance(x, str) and x.startswith('<span>') else html_escape.escape(str(x))) + '</td>'
        h += '</tr>'
    return h + '</tbody></table></div>'


def replace_table(section, index, headers, rows):
    old = section.xpath('.//div[contains(concat(" ", normalize-space(@class), " "), " table-wrap ")]')[index]
    new = html.fragment_fromstring(table(headers, rows))
    old.getparent().replace(old, new)


def add_after(element, headers, rows):
    element.addnext(html.fragment_fromstring(table(headers, rows)))


doc = html.parse(str(WEB / 'index.html'))
b = doc.getroot().get_element_by_id('baseline')
p = doc.getroot().get_element_by_id('v010')
d = doc.getroot().get_element_by_id('manual-pd')

# Section 04: replace historical v0 numbers with the archived handshake run.
b.xpath('./p[@class="lead"]')[0].text = ('The baseline handshake (HS) multicycle implementation is the FE12 comparison point. '
    'The drawings document the original design intent; historical routed v0 results are kept separately in later sections.')
replace_table(b, 0, ['Test / mode', 'Result', 'Cycles', 'Retired', 'CPI'], [
    ('RTL compile / lint', cell('PASS / 0 reported warnings', 'baseline-hs/dv/compile.log', 'baseline-hs/dv/lint.log'), '—', '—', '—'),
    ('40-case regression', cell('40 / 40 PASS; 0 model mismatches', 'baseline-hs/dv/regress.log'), cell('258,664', 'baseline-hs/dv/regress.log'), cell('17,580', 'baseline-hs/dv/regress.log'), '—'),
    ('Directed / zero wait', cell('PASS', 'baseline-hs/dv/cases/hs-directed-zero-42.log'), cell('66', 'baseline-hs/dv/cases/hs-directed-zero-42.log'), cell('20', 'baseline-hs/dv/cases/hs-directed-zero-42.log'), cell('3.300', 'baseline-hs/dv/cases/hs-directed-zero-42.log')),
    ('Hazards / zero wait', cell('PASS', 'baseline-hs/dv/cases/hs-hazards-zero-42.log'), cell('43', 'baseline-hs/dv/cases/hs-hazards-zero-42.log'), cell('11', 'baseline-hs/dv/cases/hs-hazards-zero-42.log'), cell('3.909', 'baseline-hs/dv/cases/hs-hazards-zero-42.log')),
    ('ALU / zero wait', cell('PASS', 'baseline-hs/dv/cases/hs-alu-zero-1.log'), cell('4,096', 'baseline-hs/dv/cases/hs-alu-zero-1.log'), cell('1,024', 'baseline-hs/dv/cases/hs-alu-zero-1.log'), cell('4.000', 'baseline-hs/dv/cases/hs-alu-zero-1.log')),
    ('Mixed / zero wait, seed 1', cell('PASS', 'baseline-hs/dv/cases/hs-mixed-zero-1.log'), cell('3,896', 'baseline-hs/dv/cases/hs-mixed-zero-1.log'), cell('1,000', 'baseline-hs/dv/cases/hs-mixed-zero-1.log'), cell('3.896', 'baseline-hs/dv/cases/hs-mixed-zero-1.log')),
    ('Mixed / one-cycle wait', cell('PASS', 'baseline-hs/dv/cases/hs-mixed-one-1.log'), cell('5,126', 'baseline-hs/dv/cases/hs-mixed-one-1.log'), cell('1,000', 'baseline-hs/dv/cases/hs-mixed-one-1.log'), cell('5.126', 'baseline-hs/dv/cases/hs-mixed-one-1.log')),
    ('Mixed / random wait', cell('PASS', 'baseline-hs/dv/cases/hs-mixed-random-1.log'), cell('8,738', 'baseline-hs/dv/cases/hs-mixed-random-1.log'), cell('1,000', 'baseline-hs/dv/cases/hs-mixed-random-1.log'), cell('8.738', 'baseline-hs/dv/cases/hs-mixed-random-1.log')),
    ('Mixed / long wait', cell('PASS', 'baseline-hs/dv/cases/hs-mixed-long-1.log'), cell('42,026', 'baseline-hs/dv/cases/hs-mixed-long-1.log'), cell('1,000', 'baseline-hs/dv/cases/hs-mixed-long-1.log'), cell('42.026', 'baseline-hs/dv/cases/hs-mixed-long-1.log')),
    ('Reset / zero wait', cell('PASS', 'baseline-hs/dv/cases/hs-reset-zero-42.log'), cell('27', 'baseline-hs/dv/cases/hs-reset-zero-42.log'), cell('4', 'baseline-hs/dv/cases/hs-reset-zero-42.log'), cell('6.750', 'baseline-hs/dv/cases/hs-reset-zero-42.log')),
    ('ALU exhaustive', cell('524,288 vectors PASS', 'baseline-hs/dv/alu.log'), '—', '—', '—'),
    ('Registered LB/SB', cell('PASS; 2 stores', 'baseline-hs/dv/memory.log'), '—', '—', '—'),
    ('Protocol formal', cell('bounded PASS, depth 12', 'baseline-hs/formal/protocol.log'), '—', '—', '—'),
])
b.get_element_by_id('baseline-synth').text = 'Synthesis and frontend hardware statistics'
replace_table(b, 1, ['Metric', 'Baseline HS FE12', 'Condition'], [
    ('Technology / library', cell('sky130A / sky130_fd_sc_hd', 'baseline-hs/fe/criteria.rpt'), 'AREA 0, resource sharing; 10 ns ideal clock'),
    ('Mapped cells', cell('593', 'baseline-hs/fe/stat.rpt'), 'Pre-PnR'),
    ('Sequential / combinational cells', cell('132 / 461', 'baseline-hs/fe/stat.rpt'), '132 D flip-flops'),
    ('Mux / buffer and inverter cells', cell('132 / 12', 'baseline-hs/fe/stat.rpt'), '0 buffers; 12 inverters'),
    ('Total mapped area', cell('8,013.9360 µm²', 'baseline-hs/fe/stat.rpt'), 'Pre-PnR'),
    ('Sequential / combinational area', cell('3,468.3264 / 4,545.6096 µm²', 'baseline-hs/fe/stat.rpt'), '43.28% sequential'),
    ('Structural errors / inferred latches', cell('0 / 0', 'baseline-hs/fe/chk.rpt', 'baseline-hs/fe/latch.rpt'), 'Synthesis checks'),
])
replace_table(b, 2, ['Workload, zero wait', 'Cycles / retired / CPI', 'Power / energy'], [
    ('ALU seed 1', cell('4,096 / 1,024 / 4.000', 'baseline-hs/power/alu-1.rpt'), cell('0.816304 mW / 32.652162 pJ/inst', 'baseline-hs/power/alu-1.rpt')),
    ('Mixed seed 1', cell('3,896 / 1,000 / 3.896', 'baseline-hs/power/mixed-1.rpt'), cell('0.876990 mW / 34.167513 pJ/inst', 'baseline-hs/power/mixed-1.rpt')),
    ('Mixed weighted, 3 seeds', cell('11,776 / 3,000 / 3.925333', 'baseline-hs/power/summary.rpt'), cell('0.874437 mW / 34.324563 pJ/inst', 'baseline-hs/power/summary.rpt')),
])
b.get_element_by_id('baseline-timing').text = 'Baseline HS pre-PnR timing'
corners = [('TT 25 °C / 1.80 V', 'tt_025C_1v80', '+3.713247', '+0.245334', '0', '0', '0', '139', '1', '9'),
           ('SS 100 °C / 1.60 V', 'ss_100C_1v60', '−3.107793', '+0.736907', '−36.340848', '0', '33', '167', '1', '9'),
           ('FF −40 °C / 1.95 V', 'ff_n40C_1v95', '+4.399167', '+0.067676', '0', '0', '0', '139', '1', '9')]
replace_table(b, 3, ['Corner', 'Setup WS', 'Setup TNS', 'Setup violations', 'Hold WS', 'Hold TNS', 'Hold violations'], [
    (label, cell(su+' ns', f'baseline-hs/fe/{slug}/max.rpt'), cell(tn+' ns', 'baseline-hs/fe/criteria.rpt'),
     cell(viol, 'baseline-hs/fe/criteria.rpt'), cell(ho+' ns', f'baseline-hs/fe/{slug}/min.rpt'),
     cell('0 ns', 'baseline-hs/fe/criteria.rpt'), cell('0', 'baseline-hs/fe/criteria.rpt'))
    for label, slug, su, ho, tn, _, viol, *_ in corners])
replace_table(b, 4, ['Path / corner', 'Startpoint → endpoint', 'Arrival / required', 'Slack'], [
    ('Worst setup, SS', cell('_1021_/Q → _0915_/D', 'baseline-hs/fe/ss_100C_1v60/max.rpt'), cell('See path report', 'baseline-hs/fe/ss_100C_1v60/max.rpt'), cell('−3.107793 ns', 'baseline-hs/fe/ss_100C_1v60/max.rpt')),
    ('Worst hold, FF', cell('_0925_/Q → _0901_/D', 'baseline-hs/fe/ff_n40C_1v95/min.rpt'), cell('0.302038 / 0.234362 ns', 'baseline-hs/fe/ff_n40C_1v95/min.rpt'), cell('+0.067676 ns', 'baseline-hs/fe/ff_n40C_1v95/min.rpt')),
    ('Handshake input checks, SS', cell('imem_ready_i / dmem_ready_i', 'baseline-hs/ports/ss_100C_1v60/imem_ready_i.max.rpt', 'baseline-hs/ports/ss_100C_1v60/dmem_ready_i.max.rpt'), 'See per-port reports', 'Not the global worst path'),
    ('Handshake output checks, SS', cell('imem_valid_o / dmem_valid_o', 'baseline-hs/ports/ss_100C_1v60/imem_valid_o.max.rpt', 'baseline-hs/ports/ss_100C_1v60/dmem_valid_o.max.rpt'), 'See per-port reports', 'Not the global worst path'),
])
add_after(b.xpath('.//div[contains(@class,"table-wrap")]')[4], ['Corner', 'Slew violations', 'Cap violations', 'Fanout violations'], [
    (label, cell(slew, 'baseline-hs/fe/criteria.rpt'), cell(cap, 'baseline-hs/fe/criteria.rpt'), cell(fan, 'baseline-hs/fe/criteria.rpt'))
    for label, slug, su, ho, tn, _, viol, slew, cap, fan in corners])
for x in b.xpath('./p'):
    if x.text and x.text.startswith('Source: doc/baseline.md'):
        x.text = 'FE12 ideal clock, 10 ns; max slew 0.75 ns, capacitance 0.20 pF and fanout 10. Power uses TT zero-wait RTL VCD (2,492/2,492 annotated pins); it is a CPU estimate without extracted RC.'
for x in b.xpath('./p'):
    if x.text and x.text.startswith('Historical routed baseline fails'):
        x.text = 'Baseline HS fails SS setup and electrical checks at the 10 ns FE12 stage. The approved FE12 criteria require nonnegative setup and hold slack, zero TNS and zero violations; area, power and CPI limits in the release policy remain DRAFT.'
replace_table(b, 6, ['Metric', 'Baseline HS', 'Target', 'Reason'], [
    ('Worst setup, SS', cell('−3.107793 ns', 'baseline-hs/fe/criteria.rpt'), cell('≥ 0 ns', 'v010/policy/targets.json'), 'Multicycle control path'),
    ('Setup TNS / violations, SS', cell('−36.340848 ns / 33', 'baseline-hs/fe/criteria.rpt'), cell('0 ns / 0', 'v010/policy/targets.json'), 'Timing closure'),
    ('Slew / cap / fanout, SS', cell('167 / 1 / 9', 'baseline-hs/fe/criteria.rpt'), cell('0 / 0 / 0', 'v010/policy/targets.json'), 'Electrical closure'),
    ('Mixed zero-wait CPI', cell('3.925333', 'baseline-hs/power/summary.rpt'), cell('≤ 1.5 (DRAFT)', 'v010/policy/release_policy.json'), 'Multicycle instruction cost'),
    ('Mapped area', cell('8,013.9360 µm²', 'baseline-hs/fe/stat.rpt'), cell('≤ 7,613.24 µm² (DRAFT)', 'v010/policy/release_policy.json'), 'Sequential and mux area'),
])

# Section 05: retain architecture and prose; complete the existing numerical tables.
replace_table(p, 0, ['Test / check', 'Result', 'Evidence / scope'], [
    ('RTL compile / lint', cell('PASS / 0 reported warnings', 'v010/dv/compile.log', 'v010/dv/lint.log'), 'Current RTL'),
    ('Regression', cell('40 / 40 PASS; 17,580 retired', 'v010/dv/regress.log'), 'Zero, one, random and long wait modes'),
    ('Hazard / reset', cell('4 / 4 each PASS', 'v010/dv/regress.log'), 'All four wait modes'),
    ('ALU exhaustive', cell('524,288 vectors PASS', 'v010/dv/alu.log'), 'Separate ALU test'),
    ('Registered LB/SB', cell('PASS', 'v010/dv/memory.log'), 'Handshake memory test'),
    ('Line / branch / toggle coverage', cell('23/25 = 92% / 12/12 / 465/466', 'v010/coverage/summary.rpt'), 'Line target 95% DRAFT; incomplete'),
    ('Full LEC', cell('13 proven / 50 unresolved', 'v010/lec/summary.rpt'), 'No established mismatch; proof incomplete'),
])
replace_table(p, 1, ['Condition', 'v0.1.0 FE12', 'Scope'], [
    ('Technology / library', cell('sky130A / sky130_fd_sc_hd', 'v010/fe/criteria.rpt'), 'Same PDK family as HS'),
    ('Synthesis', cell('AREA 0; resource sharing', 'v010/fe/stat.rpt'), 'Same FE12 configuration as HS'),
    ('Clock', cell('10 ns / 100 MHz', 'v010/release/riscv_mini.sdc'), '0.25 ns uncertainty; ideal clock'),
    ('I/O', cell('2 ns input/output; 33.442 fF load', 'v010/release/riscv_mini.sdc'), '0.75 ns slew, 0.20 pF cap, fanout 10'),
    ('PVT', cell('TT / SS / FF', 'v010/fe/criteria.rpt'), 'Pre-PnR, no extracted RC'),
])
replace_table(p, 2, ['Metric', 'v0.1.0 FE12', 'Condition'], [
    ('Mapped cells', cell('615', 'v010/fe/stat.rpt'), 'Pre-PnR'),
    ('Sequential / combinational cells', cell('111 / 504', 'v010/fe/stat.rpt'), '111 flip-flops'),
    ('Mux / buffer and inverter cells', cell('97 / 55', 'v010/fe/stat.rpt'), '32 buf2 + 2 buf4 + 21 inv'),
    ('Mapped area', cell('7,567.2576 µm²', 'v010/fe/stat.rpt'), 'Pre-PnR'),
    ('Sequential / combinational area', cell('2,726.3648 / 4,840.8928 µm²', 'v010/fe/stat.rpt'), '36.03% sequential'),
    ('Structural errors / inferred latches', cell('0 / 0', 'v010/fe/chk.rpt', 'v010/fe/latch.rpt'), 'Synthesis checks'),
])
replace_table(p, 3, ['Corner', 'Setup WS', 'Setup TNS / violations', 'Hold WS', 'Hold TNS / violations'], [
    (label, cell(su+' ns', f'v010/fe/{slug}/max.rpt'), cell('0 ns / 0', 'v010/fe/criteria.rpt'),
     cell(ho+' ns', f'v010/fe/{slug}/min.rpt'), cell('0 ns / 0', 'v010/fe/criteria.rpt'))
    for label, slug, su, ho in [('TT 25 °C / 1.80 V','tt_025C_1v80','+4.969414','+0.252900'),
                                ('SS 100 °C / 1.60 V','ss_100C_1v60','+2.484340','+0.756487'),
                                ('FF −40 °C / 1.95 V','ff_n40C_1v95','+5.243956','+0.076179')]])
replace_table(p, 4, ['Path / corner', 'Startpoint → endpoint', 'Arrival / slack'], [
    ('Worst setup, SS', cell('_810_/Q → _773_/D', 'v010/fe/ss_100C_1v60/max.rpt'), cell('6.996811 ns / +2.484340 ns', 'v010/fe/ss_100C_1v60/max.rpt')),
    ('Worst hold, FF', cell('_849_/Q → _849_/D', 'v010/fe/ff_n40C_1v95/min.rpt'), cell('0.312245 ns / +0.076179 ns', 'v010/fe/ff_n40C_1v95/min.rpt')),
])
replace_table(p, 5, ['Corner', 'Slew', 'Capacitance', 'Fanout'], [
    (label, cell('0', 'v010/fe/criteria.rpt'), cell('0', 'v010/fe/criteria.rpt'), cell('0', 'v010/fe/criteria.rpt'))
    for label in ('TT', 'SS', 'FF')])
replace_table(p, 6, ['Workload, zero wait', 'Cycles / retired / CPI / IPC', 'Power / energy'], [
    ('ALU seed 1', cell('1,025 / 1,024 / 1.000977 / 0.999024', 'v010/power/alu-1.rpt'), cell('0.566445 mW / 5.669979 pJ/inst', 'v010/power/alu-1.rpt')),
    ('Mixed seed 1', cell('1,396 / 1,000 / 1.396 / 0.716332', 'v010/power/mixed-1.rpt'), cell('0.830963 mW / 11.600245 pJ/inst', 'v010/power/mixed-1.rpt')),
    ('Mixed seed 42', cell('1,317 / 1,000 / 1.317 / 0.759301', 'v010/power/mixed-42.rpt'), cell('0.842837 mW / 11.100164 pJ/inst', 'v010/power/mixed-42.rpt')),
    ('Mixed seed 72953', cell('1,386 / 1,000 / 1.386 / 0.721501', 'v010/power/mixed-72953.rpt'), cell('0.798853 mW / 11.072103 pJ/inst', 'v010/power/mixed-72953.rpt')),
    ('Mixed weighted', cell('4,099 / 3,000 / 1.366333 / 0.731886', 'v010/power/summary.rpt'), cell('0.823921 mW / 11.257504 pJ/inst', 'v010/power/summary.rpt')),
])
replace_table(p, 7, ['Mixed seed 1', 'Power', 'Condition'], [
    (k, cell(val, 'v010/power/mixed-1.rpt'), 'TT; annotated RTL VCD')
    for k, val in [('Internal','0.647849 mW'),('Switching','0.183111 mW'),('Leakage','0.00000292 mW'),('Total','0.830963 mW')]])

cmp = [
    ('Mapped cells','593','615','+22 (+3.71%)','No approved limit','baseline-hs/fe/stat.rpt','v010/fe/stat.rpt'),
    ('Sequential cells','132','111','−21 (−15.91%)','No approved limit','baseline-hs/fe/stat.rpt','v010/fe/stat.rpt'),
    ('Combinational cells','461','504','+43 (+9.33%)','No approved limit','baseline-hs/fe/stat.rpt','v010/fe/stat.rpt'),
    ('Mapped area','8,013.9360 µm²','7,567.2576 µm²','−446.6784 µm² (−5.57%)','≤7,613.24 µm² DRAFT','baseline-hs/fe/stat.rpt','v010/fe/stat.rpt'),
    ('Sequential area','3,468.3264 µm²','2,726.3648 µm²','−741.9616 µm² (−21.39%)','No approved limit','baseline-hs/fe/stat.rpt','v010/fe/stat.rpt'),
    ('Worst setup WS, SS','−3.107793 ns','+2.484340 ns','+5.592133 ns','≥0 ns','baseline-hs/fe/ss_100C_1v60/max.rpt','v010/fe/ss_100C_1v60/max.rpt'),
    ('Worst hold WS, FF','+0.067676 ns','+0.076179 ns','+0.008503 ns','≥0 ns','baseline-hs/fe/ff_n40C_1v95/min.rpt','v010/fe/ff_n40C_1v95/min.rpt'),
    ('Setup TNS, SS','−36.340848 ns','0 ns','+36.340848 ns','0 ns','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Hold TNS, all corners','0 ns','0 ns','0 ns','0 ns','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Setup violations, SS','33','0','−33','0','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Hold violations, all corners','0','0','0','0','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Slew violations, SS','167','0','−167','0','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Cap violations, SS','1','0','−1','0','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Fanout violations, SS','9','0','−9','0','baseline-hs/fe/criteria.rpt','v010/fe/criteria.rpt'),
    ('Mixed weighted CPI','3.925333','1.366333','−2.559000 (−65.19%)','≤1.5 DRAFT','baseline-hs/power/summary.rpt','v010/power/summary.rpt'),
    ('Mixed weighted IPC','0.254755','0.731886','+0.477131','No approved limit','baseline-hs/power/summary.rpt','v010/power/summary.rpt'),
    ('Mixed weighted power','0.874437 mW','0.823921 mW','−5.78%','≤0.8307 mW DRAFT','baseline-hs/power/summary.rpt','v010/power/summary.rpt'),
    ('Mixed energy / instruction','34.324563 pJ','11.257504 pJ','−67.20%','≤17.16 pJ DRAFT','baseline-hs/power/summary.rpt','v010/power/summary.rpt'),
]
replace_table(p, 8, ['Metric', 'Baseline HS', 'v0.1.0', 'Change', 'Target'], [
    (name, cell(a, linka), cell(bv, linkb), cell(delta, linka, linkb), target)
    for name, a, bv, delta, target, linka, linkb in cmp])
for x in p.xpath('./p'):
    if x.text and x.text.startswith('RTL → scoreboard'):
        x.text = ('Both FE12 runs use sky130A/HD, AREA 0, the same 10 ns ideal-clock and I/O constraints; '
                  'mixed workload comparisons use zero-wait memory and seeds 1, 42 and 72953. '
                  'Change = pipeline minus HS; reductions divide by HS. Slack changes are absolute ns. '
                  'FE12 technical criteria PASS; full frontend acceptance BLOCKED; the frozen package is an experimental PD candidate, not a production release.')
replace_table(p, 9, ['Check', 'Requirement', 'Measured result', 'Status'], [
    ('RTL regression', '0 failures', cell('40/40 PASS', 'v010/dv/regress.log'), 'PASS'),
    ('Lint / synthesis', '0 errors or latches', cell('0 / 0', 'v010/dv/lint.log', 'v010/fe/chk.rpt', 'v010/fe/latch.rpt'), 'PASS'),
    ('FE12 timing / electrical', 'Nonnegative WS, zero TNS/violations', cell('All three corners clean', 'v010/fe/criteria.rpt'), 'PASS'),
    ('Constraint queries', '43/43 met', cell('43/43', 'v010/fe/checks-summary.rpt'), 'PASS'),
    ('Line coverage', '≥95% DRAFT', cell('23/25 = 92%', 'v010/coverage/summary.rpt'), 'BLOCKED'),
    ('Full equivalence', 'Complete proof', cell('13 proven / 50 unresolved', 'v010/lec/summary.rpt'), 'BLOCKED'),
    ('Extended STA / integration', 'Complete evidence / contract', cell('Incomplete', 'v010/fe/acceptance.rpt'), 'BLOCKED'),
    ('Netlist / SDC / manifest', 'Frozen candidate files', cell('Present; ready_for_pd=false', 'v010/release/manifest.json', 'v010/release/riscv_mini.sdc'), 'CANDIDATE'),
    ('Release policy', 'Owner approval', cell('DRAFT', 'v010/policy/release_policy.json'), 'BLOCKED'),
    ('Full frontend acceptance', 'All gates complete', cell('BLOCKED', 'v010/fe/acceptance.rpt'), 'BLOCKED'),
])

# Section 06: measured backend stages. All rows link directly to the archived run logs.
replace_table(d, 0, ['Step', 'Measured result', 'Source'], [
    ('Die / core', cell('139.675 × 139.675 / 129.260 × 127.840 µm', 'pd/floorplan.def', 'pd/global_place.log'), 'Die 19,509.11 µm²; core 16,524.60 µm²'),
    ('Rows / site', cell('47 / unithd (0.460 × 2.720 µm)', 'pd/floorplan.log', 'pd/global_place.log'), '45% floorplan target'),
    ('Pins', cell('55; IMEM left, DMEM right, clock/reset top', 'pd/pins.def', 'pd/pins.tcl'), 'met2 / met3 placement layers'),
    ('Tapcells / endcaps', cell('220 / 94', 'pd/tapcell.log'), 'sky130_hd'),
    ('PDN', cell('VPWR / VGND; met1 rails, met4 vertical, met5 horizontal', 'pd/pdn.tcl', 'pd/pdn.log'), '1.6 µm straps, 30 µm pitch, 1.7 µm spacing; offsets 16.32/16.65 µm'),
])
replace_table(d, 1, ['Step', 'Measured result', 'Source / limit'], [
    ('Global placement', cell('615 cells; 47.603% util; 0.55 target density', 'pd/global_place.log'), 'Final Nesterov overflow 0.099933'),
    ('Detailed placement', cell('HPWL 30,967.5 µm; 224 RF / 94 ALU_WB / 65 CTL', 'pd/placement.log', 'pd/groups.tcl'), 'Groups validated by script; no region bounds or placement constraints'),
    ('Post-place STA', cell('SS setup +1.75 ns; FF hold +0.10 ns; TNS 0', 'pd/post_place_sta.log'), 'Estimated parasitics; area 7,843 µm²'),
])
replace_table(d, 2, ['CTS check', 'Measured result', 'Source'], [
    ('Clock / period', cell('clk_i / 10 ns', 'pd/cts.log', 'v010/release/riscv_mini.sdc'), 'Propagated clock'),
    ('Sinks / buffers / depth', cell('111 / 9 / 2', 'pd/cts.log'), 'clkbuf_16 root; clkbuf_8 sink selected'),
    ('Setup skew / uncertainty', cell('0.29 / 0.25 ns', 'pd/cts.log'), 'Reported setup skew includes uncertainty'),
    ('Timing after CTS', cell('Setup +1.40 ns / hold +0.08 ns; TNS 0', 'pd/cts.log'), 'Estimated parasitics'),
])
replace_table(d, 3, ['Global route', 'Measured result', 'Source'], [
    ('Usage / overflow', cell('44.25% / 0', 'pd/global_route.log'), 'Resource demand 5,214 / 11,784'),
    ('Routed nets / vias', cell('652 / 6,265', 'pd/global_route.log'), 'Estimated wirelength 52,315 µm'),
    ('Worst setup', cell('+1.10 ns', 'pd/global_route.log'), 'Estimated parasitics'),
])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[3], ['Detailed route', 'Measured result', 'Source'], [
    ('Total wirelength', cell('38,014 µm', 'pd/detailed_route.log'), 'Final detailed route geometry'),
    ('Vias', cell('6,335', 'pd/detailed_route.log'), 'OpenROAD up-via count by lower routing layer'),
    ('DRT violations', cell('0', 'pd/detailed_route.log'), 'Detailed router only'),
])
replace_table(d, 5, ['Corner', 'Setup WS', 'Hold WS', 'TNS'], [
    (c, cell(su+' ns', f'pd/route_{slug}_setup.rpt'), cell(ho+' ns', f'pd/route_{slug}_hold.rpt'), cell('0 ns', 'pd/post_route_sta.log'))
    for c,slug,su,ho in [('TT','TT','+3.93','+0.29'),('SS','SS','+0.45','+0.41'),('FF','FF','+5.08','+0.09')]])
replace_table(d, 6, ['Check', 'Measured result', 'Condition'], [
    ('RC extraction', cell('652 nets / 3,983 R / 3,983 ground C / 9,914 coupling C', 'pd/post_route_sta.log'), 'NOM extraction, SPEF written'),
    ('Worst post-route timing', cell('Setup +0.45 ns / hold +0.09 ns; TNS 0', 'pd/post_route_sta.log'), 'Global worst over all corners'),
    ('Max slew', cell('73 violations; worst 1.05 ns / 0.75 ns limit', 'pd/post_route_sta.log'), '_701_/A and related data pins'),
    ('Max fanout', cell('6 violations; worst 21 / 10 limit', 'pd/post_route_sta.log'), 'Clock buffers; worst clkbuf_3_5__f_clk_i/X'),
    ('Power, TT', cell('1.28 mW; 8,068 µm² / 49% util', 'pd/post_route_sta.log'), 'Default tool activity, extracted RC; not RTL-VCD equivalent'),
    ('IR drop, TT', cell('VPWR 0.231 mV / VGND 0.227 mV', 'pd/ir_drop.log'), 'FULL source, 1.8 V; both grids connected'),
])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[0], ['PDN layer', 'Width / pitch / spacing', 'Offset / connection'], [
    ('met1 rails', cell('0.48 µm', 'pd/pdn.tcl'), cell('Followpins; met1↔met4', 'pd/pdn.tcl')),
    ('met4 vertical', cell('1.6 / 30 / 1.7 µm', 'pd/pdn.tcl'), cell('16.32 µm; met4↔met5', 'pd/pdn.tcl')),
    ('met5 horizontal', cell('1.6 / 30 / 1.7 µm', 'pd/pdn.tcl'), cell('16.65 µm', 'pd/pdn.tcl')),
])
add_after(d.get_element_by_id('manual-routing').getnext(), ['Layer', 'Capacity', 'Demand', 'Usage', 'Overflow'], [
    (layer, cell(cap,'pd/global_route.log'), cell(dem,'pd/global_route.log'), cell(usage,'pd/global_route.log'), cell('0','pd/global_route.log'))
    for layer,cap,dem,usage in [('met1','3,753','1,730','46.10%'),('met2','3,813','1,966','51.56%'),
                                ('met3','2,629','1,051','39.98%'),('met4','1,285','396','30.82%'),
                                ('met5','304','71','23.36%')]])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[5], ['Layer', 'Wirelength', 'Up-vias from layer'], [
    (layer, cell(wire+' µm','pd/detailed_route.log'), cell(via,'pd/detailed_route.log'))
    for layer,wire,via in [('met1','11,849','2,999'),('met2','14,224','780'),('met3','8,358','256'),
                           ('met4','3,115','18'),('met5','465','0')]])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[-1], ['Stage', 'Worst setup', 'Worst hold', 'TNS', 'Parasitics'], [
    ('Pre-PnR FE12', cell('+2.484340 ns','v010/fe/ss_100C_1v60/max.rpt'), cell('+0.076179 ns','v010/fe/ff_n40C_1v95/min.rpt'), cell('0 ns','v010/fe/criteria.rpt'), 'Ideal clock; no RC'),
    ('Post-placement', cell('+1.75 ns','pd/post_place_sta.log'), cell('+0.10 ns','pd/post_place_sta.log'), cell('0 ns','pd/post_place_sta.log'), 'Estimated'),
    ('Post-CTS', cell('+1.40 ns','pd/cts.log'), cell('+0.08 ns','pd/cts.log'), cell('0 ns','pd/cts.log'), 'Estimated'),
    ('Global routing', cell('+1.10 ns','pd/global_route.log'), '—', '—', 'Estimated'),
    ('Detailed route + RC', cell('+0.45 ns','pd/post_route_sta.log'), cell('+0.09 ns','pd/post_route_sta.log'), cell('0 ns','pd/post_route_sta.log'), 'Extracted NOM'),
])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[-1], ['Post-route power group', 'Internal', 'Switching', 'Leakage', 'Total'], [
    (group, cell(internal,'pd/post_route_sta.log'), cell(switching,'pd/post_route_sta.log'), cell(leak,'pd/post_route_sta.log'), cell(total,'pd/post_route_sta.log'))
    for group,internal,switching,leak,total in [('Sequential','0.489 mW','0.162 mW','1.21×10⁻⁶ mW','0.651 mW'),
        ('Combinational','0.121 mW','0.194 mW','2.00×10⁻⁶ mW','0.315 mW'),
        ('Clock','0.159 mW','0.154 mW','0.415×10⁻⁶ mW','0.313 mW'),
        ('Total','0.769 mW','0.510 mW','3.62×10⁻⁶ mW','1.28 mW')]])
add_after(d.xpath('.//div[contains(@class,"table-wrap")]')[-1], ['Physical check', 'Evidence', 'Status'], [
    ('Detailed router DRC', cell('0 violations','pd/detailed_route.log'), 'PASS (router only)'),
    ('Power grid connectivity', cell('VPWR / VGND connected','pd/ir_drop.log'), 'PASS'),
    ('Antenna, Magic/KLayout DRC, LVS', 'No run-matched report', 'Unavailable'),
    ('GDS, post-layout / SDF simulation', 'No run-matched report', 'Unavailable'),
])

OUT.mkdir(parents=True, exist_ok=True)
doc.write(str(OUT / 'index.html'), encoding='utf-8', method='html', doctype='<!doctype html>')

audit = ROOT / 'RV8BIT_EVIDENCE_AUDIT.md'
lines = ['# RV8bit numerical evidence audit', '',
         'Baseline HS and v0.1.0 are different RTL variants. All FE12 values are pre-PnR, 10 ns, sky130A/HD, AREA 0 with the same I/O assumptions. The PD run uses the v0.1.0 candidate. Historical v0.2.7 website sections were removed on request; those figures do not enter the current comparison.', '',
         '## Inventory', '',
         '| Variant | Original source path | Website destination | Stage | Corner | Type | Origin | SHA256 |',
         '|---|---|---|---|---|---|---|---|']
lines += ['| ' + ' | '.join(x) + ' |' for x in inventory]
lines += ['', '## Findings and limitations', '',
    '- Baseline HS artifacts came from `/workspace/.Trash-1000/files/RV8bit-baseline-run-20261218/build`; its run metadata pins source SHA `153118cce…`. The clean FE12 ZIP contains source only, not report artifacts.',
    '- Baseline FE12 criteria FAIL: SS setup −3.107793 ns, setup TNS −36.340848 ns, 33 setup violations and 167/1/9 SS electrical violations. Historical v0.0.4 post-route figures previously in Section 04 were removed from the HS comparison.',
    '- v0.1.0 FE12 criteria PASS. Full frontend acceptance remains BLOCKED: line coverage 23/25 (92%), full LEC 13 proven and 50 unresolved, extended STA and integration contract incomplete, policy DRAFT. The PD handoff is experimental only; manifest says `ready_for_pd: false`.',
    '- PD after detailed routing has 73 slew and six fanout violations (post_route_sta.log). DRT reports zero router violations, which is not physical signoff.',
    '- Post-route power uses default tool activity and extracted NOM RC; FE power uses functional RTL VCD and ideal clock. These are different measurement methods.',
    '- OpenROAD detailed-route via totals count up-vias by lower layer; li1 adds 2,282 and met1–met4 add 2,999/780/256/18 = 6,335 total. The routing resource table excludes li1 because its capacity is zero.',
    '- Group counts in groups.tcl are validated instance lists only. There are no region bounds or explicit placement group constraints in that script.',
    '- No original run-matched antenna, Magic/KLayout DRC, LVS, GDS, SDF or post-layout simulation report was found in pd/build. Historical v0.2.7 raw reports remain unavailable; the historical website sections and their availability notes were removed.',
    '- No report was regenerated. To regenerate missing frontend evidence, use the exact RTL revision, `make help`/Makefile flow, pinned PDK, original `release/fe-candidate-0.1.1/constraints/riscv_mini.sdc`, and separate output directory; do not overwrite build/. For PD reports, load the matching pd/build/*.odb with `pd/load.tcl`, TT/SS/FF Liberty, that SDC and routed_nom.spef, then run report_checks/report_tns in an isolated output directory. Signoff checks require their own matched tool flows and cannot be inferred from DRT.',
    '']
audit.write_text('\n'.join(lines))
print(f'Staged {len(inventory)} original artifacts and report at {OUT}; audit {audit}')
