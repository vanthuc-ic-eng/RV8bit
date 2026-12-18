#!/usr/bin/env python3
"""Check the published RV8bit report's raw-source links and variant scope."""
from pathlib import Path
from urllib.parse import unquote
from lxml import html

ROOT = Path('/home/nguyen-van-thuc/website-public/public/rv8bit-report')
page = html.parse(str(ROOT / 'index.html'))
links = page.xpath('//a[contains(concat(" ", normalize-space(@class), " "), " rv8-source ")]')
errors = []
for link in links:
    href = unquote(link.get('href', ''))
    resolved = (ROOT / href).resolve()
    if not href.startswith('sources/') or not resolved.is_relative_to(ROOT.resolve()):
        errors.append(f'bad path: {href}')
        continue
    if not resolved.is_file() or resolved.stat().st_size < 12:
        errors.append(f'missing or empty: {href}')
        continue
    section = link.xpath('ancestor::section[1]')
    section_id = section[0].get('id') if section else ''
    if section_id == 'baseline' and href.startswith('sources/v010/') and '/policy/' not in href:
        errors.append(f'pipeline source in baseline: {href}')
    if section_id == 'v010' and href.startswith('sources/baseline-hs/') and 'compare' not in ''.join(
            x.get('id', '') for x in link.xpath('preceding::h3[1]')):
        errors.append(f'HS source outside comparison: {href}')
    for marker in ('tt_025C_1v80', 'ss_100C_1v60', 'ff_n40C_1v95'):
        if marker in href and marker not in resolved.as_posix():
            errors.append(f'corner mismatch: {href}')

for source in (ROOT / 'sources').rglob('*'):
    if source.is_file() and source.stat().st_size == 0:
        errors.append(f'zero-byte source: {source.relative_to(ROOT)}')

missing_count = len(page.xpath('//*[contains(@class,"rv8-source-missing")]'))
print(f'{len(links)} links, {len(set(x.get("href") for x in links))} unique targets, '
      f'{missing_count} unavailable notes')
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
print('PASS: paths, case-sensitive files, nonempty content and section variant scope')
