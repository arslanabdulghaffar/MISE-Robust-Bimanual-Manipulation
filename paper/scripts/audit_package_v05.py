#!/usr/bin/env python3
"""Inventory the new author-review package; never execute scientific code.

Run after final PDF/QA generation. The output excludes itself and its staging
list from hashing to avoid recursive identities. Historical content and the
six unrelated local files are never enumerated or read by this inventory.
"""
from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'paper/revision_v05'
BASE = '16166b661d4d593e43d005cb24e2e7f35fc6487f'
EXCLUDED = {
    'paper/revision_v05/package_integrity_v05.json',
    'paper/revision_v05/intended_files_v05.txt',
}
FILES = [
    'paper/mise-manuscript-v0.5.md',
    'paper/mise-supplement-v0.5.md',
    'paper/references-v0.5.md',
    'paper/reference-audit-v0.5.md',
    'paper/reference-audit-v0.5.json',
    'paper/review-pdf/mise-manuscript-v0.5-author-review.pdf',
    'paper/review-pdf/mise-supplement-v0.5-author-review.pdf',
    'paper/scripts/assemble_manuscript_v05.py',
    'paper/scripts/audit_manuscript_v05.py',
    'paper/scripts/audit_package_v05.py',
    'paper/scripts/build_frame_grids_v05.py',
    'paper/scripts/build_labeled_transitions_v05.py',
    'paper/scripts/build_publication_assets_v05.py',
    'paper/scripts/build_v05_review_pdf.py',
]
DIRS = ['paper/figures/v05', 'paper/tables/v05', 'paper/revision_v05']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    paths = {ROOT / name for name in FILES}
    for name in DIRS:
        paths.update(p for p in (ROOT / name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    paths = sorted(p for p in paths if str(p.relative_to(ROOT)) not in EXCLUDED)
    assert all(p.exists() and not p.is_symlink() for p in paths)
    # Only new files are authorized relative to the verified research state.
    diff = subprocess.check_output(['git', 'diff', BASE, '--name-status'], cwd=ROOT, text=True)
    assert all(line.startswith('A\t') for line in diff.splitlines()), diff
    tracked = set(subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', BASE], cwd=ROOT, text=True).splitlines())
    assert not any(str(p.relative_to(ROOT)) in tracked for p in paths)
    numeric = json.loads((OUT / 'numerical_audit_v05.json').read_text())
    assert numeric['main_sha256'] == digest(ROOT / FILES[0])
    assert numeric['supplement_sha256'] == digest(ROOT / FILES[1])
    assert numeric['status'].startswith('PASS') and all(c['passed'] for c in numeric['checks'])
    pdf_checks = []
    for kind in ['MANUSCRIPT', 'SUPPLEMENT']:
        audit = json.loads((OUT / f'PDF_{kind}_BUILD_AUDIT.json').read_text())
        assert audit['source_sha256'] == digest(ROOT / audit['source'])
        assert audit['pdf_sha256'] == digest(ROOT / audit['pdf'])
        tables = [b for b in audit['blocks'] if b['kind'] == 'table']
        assert tables and all(b['table_content_check']['all_cells_extracted_in_source_order'] for b in tables)
        pdf_checks.append({'kind': kind, 'pages': audit['page_count'], 'source_and_pdf_hashes_match': True, 'all_table_cells_preserved_in_order': True})
    for name in ['FIGURE_VISUAL_QA.md', 'PDF_VISUAL_REVIEW.md', 'REVIEWER_GAP_MATRIX.md']:
        assert (OUT / name).exists(), name
    items = [{'path': str(p.relative_to(ROOT)), 'bytes': p.stat().st_size, 'sha256': digest(p)} for p in paths]
    payload = {
        'schema': 'mise.author_review_package.v05',
        'verified_research_base': BASE,
        'scope': 'New v0.5 publication and provenance files only; no experiment or statistical estimation.',
        'historical_tracked_changes': [],
        'pdf_checks': pdf_checks,
        'excluded_from_hashing': sorted(EXCLUDED),
        'inventory_count_excluding_self_and_staging_list': len(items),
        'total_bytes_excluding_self_and_staging_list': sum(i['bytes'] for i in items),
        'files': items,
    }
    (OUT / 'package_integrity_v05.json').write_text(json.dumps(payload, indent=2) + '\n')
    intended = sorted([i['path'] for i in items] + list(EXCLUDED))
    (OUT / 'intended_files_v05.txt').write_text('\n'.join(intended) + '\n')
    print(json.dumps({'status': 'PASS', 'intended_files': len(intended), 'hashed_files': len(items), 'historical_modifications': 0}))


if __name__ == '__main__':
    main()
