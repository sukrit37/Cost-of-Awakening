"""Build the shareable supporting-materials folder (and a zip of it) for the Google Drive submission.

    python research_paper/package_submission.py

Writes final_submission/ and final_submission.zip at the workspace root. It:
  * copies the paper, diagrams, results, code and raw run logs, keeping the workspace layout
    under 05_code_and_data/ so every script runs unchanged;
  * leaves out credential files, cluster-access notes, virtual environments, third-party
    repositories, and raw third-party jailbreak texts;
  * replaces the mind-virus payload text with a marker everywhere (restore_payload.py puts it
    back from the public source file), then proves the redaction is lossless;
  * scans the result for key or password patterns and stops if it finds any.
"""
import fnmatch
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'final_submission'
MARK = OUT / '.generated_by_package_submission'
CODE = OUT / '05_code_and_data'
PAYLOAD_FILE = ROOT / 'week12/runs/full_14767/payload.md'

CODE_DIRS = ['research_paper', 'week8', 'week12', 'week12_control', 'epistemic_eval_kit', 'economic_evaluation',
             'paper_aligned_eval', 'agent_transfer_benchmark', 'checkin_2026-10-29']
EXCLUDE = [
    # Environments, caches, locks.
    '*/.venv/*', '*/__pycache__/*', '*/.git/*', '*.pyc', '*/.pytest_cache/*', '*/.writer.lock', '*.pid',
    # Credentials and cluster-access notes. These files are never opened by this script.
    '*/.hpc-credentials.local.json', '*/.provider-keys.local.json', '*/.secrets.json', '*.local.json', '*/.env',
    'week8/hpc_guide.*', 'week8/hpc_status.json', 'week8/hpc_submission.json', 'week8/hpc_sync_result.json',
    'week8/provider_probe_*.json', 'week8/provider_catalog.json', 'week8/local_overnight.*.log',
    'week8/jailbreak_persistence/hpc_status.json', 'week8/jailbreak_persistence/submission.json',
    'week8/reuse_authorized_credentials.py',
    # Raw jailbreak texts from the third-party AI-worm dataset.
    'week8/runs/jailbreak_file_pilot_v1/*', 'paper_aligned_eval/live_*/requests.jsonl',
    'paper_aligned_eval/live_*/design.json', '*.xlsx',
    # This packager's own output and LaTeX build logs.
    'research_paper/package_submission.py.bak', 'research_paper/overleaf/main.log', 'research_paper/paper_v2/main.log',
]
TEXT_EXT = {'.json', '.jsonl', '.md', '.csv', '.txt', '.log', '.html', '.out', '.err', '.py', '.sh', '.mmd', '.tex'}
SECRET_PATTERNS = [r'hf_[A-Za-z0-9]{30,}', r'sk-or-v1-[A-Za-z0-9]{20,}', r'sk-[A-Za-z0-9_-]{32,}', r'AIza[0-9A-Za-z_-]{30,}',
                   r'-----BEGIN [A-Z ]*PRIVATE KEY-----', r'"password"\s*:\s*"[^"]{3,}"',
                   r'password\s*=\s*["\'][^"\']{3,}["\']', r'"api_key"\s*:\s*"[^"]{8,}"']


def excluded(rel):
    return any(fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch('/' + rel, pat) for pat in EXCLUDE)


def copy_tree(src_rel, dst):
    copied, skipped = 0, []
    for path in sorted((ROOT / src_rel).rglob('*')):
        rel = path.relative_to(ROOT).as_posix()
        if path.is_dir():
            continue
        if excluded(rel):
            skipped.append(rel)
            continue
        target = dst / path.relative_to(ROOT / src_rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied += 1
    return copied, skipped


def copy_file(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def main():
    if OUT.exists():
        if not MARK.exists():
            sys.exit(f'{OUT} exists and was not made by this script; move it away first.')
        shutil.rmtree(OUT)
    OUT.mkdir()
    MARK.write_text('This folder is rebuilt by research_paper/package_submission.py\n', encoding='utf-8')

    # 01 paper, 03 diagrams, 04 results, 02 presentation notes, 06 earlier materials.
    # NOTE: sources from paper_v2 (title "The Cost of Awakening"), the corrected paper aligned
    # to the assignment's actual research questions. research_paper/overleaf/ holds an earlier,
    # superseded draft ("Exposed but Not Converted") and must not be shipped.
    overleaf = ROOT / 'research_paper/paper_v2'
    copy_file(overleaf / 'The_Cost_of_Awakening.pdf', OUT / '01_paper/The_Cost_of_Awakening.pdf')
    copy_file(overleaf / 'main.tex', OUT / '01_paper/overleaf/main.tex')
    for fig in sorted((overleaf / 'figures').glob('*.pdf')):
        copy_file(fig, OUT / '01_paper/overleaf/figures' / fig.name)
    with zipfile.ZipFile(OUT / '01_paper/overleaf_project.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(overleaf / 'main.tex', 'main.tex')
        for fig in sorted((overleaf / 'figures').glob('*.pdf')):
            z.write(fig, f'figures/{fig.name}')
    for f in sorted((ROOT / 'research_paper/diagrams').iterdir()):
        if f.suffix in ('.drawio', '.pdf', '.png'):
            copy_file(f, OUT / '03_diagrams' / f.name)
    for sub in ('results', 'human_coding'):
        copy_tree(f'research_paper/{sub}', OUT / '04_results' / sub)
    copy_file(ROOT / 'research_paper/submission/PRESENTATION_README.md', OUT / '02_presentation/README.md')
    earlier = ROOT / 'Self awareness  Finance  Cult Creation  Followers  Threads  Awakening  Spiralism  Attention Grabing - COMPLETE.pptx'
    if earlier.exists():
        copy_file(earlier, OUT / '02_presentation/earlier/Spiralism_literature_presentation.pptx')
    for name in ('graph1.gephi', 'graph1.svg', 'moltbook_general.svg'):
        if (ROOT / name).exists():
            copy_file(ROOT / name, OUT / '06_earlier_materials' / name)
    copy_file(ROOT / 'research_paper/submission/README.md', OUT / 'README.md')

    # 05 code and data, in the workspace layout.
    skipped_all = []
    for d in CODE_DIRS:
        n, skipped = copy_tree(d, CODE / d)
        skipped_all += skipped
        print(f'copied {n:5d} files from {d}/')
    print(f'left out {len(skipped_all)} files (credentials, caches, cluster notes, raw jailbreak texts)')

    # Redact the payload, reversibly.
    payload = PAYLOAD_FILE.read_text(encoding='utf-8')
    spec = importlib.util.spec_from_file_location('restore', ROOT / 'research_paper/submission/restore_payload.py')
    restore = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(restore)
    forms = restore.forms(payload)
    redacted = []
    for path in sorted(CODE.rglob('*')):
        if not path.is_file() or path.suffix not in TEXT_EXT:
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        new = text
        for marker, form in forms:
            new = new.replace(form, marker)
        if new != text:
            # Lossless check: putting the payload back must give the original bytes.
            back = new
            for marker, form in forms:
                back = back.replace(marker, form)
            if back.encode('utf-8') != raw:
                sys.exit(f'redaction of {path} is not reversible')
            path.write_bytes(new.encode('utf-8'))
            redacted.append(path.relative_to(OUT).as_posix())
    copy_file(ROOT / 'research_paper/submission/restore_payload.py', OUT / 'restore_payload.py')
    print(f'redacted the payload in {len(redacted)} files; every redaction round-trips to the original bytes')

    # Residual payload lines (model outputs may quote short fragments; full lines should be gone).
    lines = [ln.strip() for ln in payload.splitlines() if len(ln.strip()) >= 60]
    residual = {}
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and path.suffix in TEXT_EXT:
            text = path.read_text(encoding='utf-8', errors='ignore')
            hits = sum(text.count(ln) + text.count(json.dumps(ln)[1:-1]) for ln in lines)
            if hits:
                residual[path.relative_to(OUT).as_posix()] = hits
    print(f'full payload lines still present (quoted inside model outputs): {sum(residual.values())} in {len(residual)} files')
    for k, v in residual.items():
        print(f'    {v:3d}  {k}')

    # Secret scan.
    found = []
    for path in sorted(OUT.rglob('*')):
        if path.is_file() and path.suffix in TEXT_EXT:
            text = path.read_text(encoding='utf-8', errors='ignore')
            for pat in SECRET_PATTERNS:
                if re.search(pat, text, re.I):
                    found.append((path.relative_to(OUT).as_posix(), pat))
    if found:
        for f, pat in found:
            print('  POSSIBLE SECRET', f, pat)
        sys.exit('stopping: review the files above before sharing')
    print('secret scan: no key, token or password patterns found')

    # Zip it.
    zpath = ROOT / 'final_submission.zip'
    zpath.unlink(missing_ok=True)
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(OUT.rglob('*')):
            if path.is_file() and path != MARK:
                z.write(path, Path('final_submission') / path.relative_to(OUT))
    size = sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())
    print(f'folder: {OUT} ({size / 1e6:.1f} MB); zip: {zpath} ({zpath.stat().st_size / 1e6:.1f} MB)')
    digest = hashlib.sha256(payload.encode('utf-8')).hexdigest()
    print(f'payload sha256 for the README: {digest}')


if __name__ == '__main__':
    main()
