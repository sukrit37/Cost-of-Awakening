"""Put the mind-virus payload back into the redacted run logs, so every analysis script reproduces exactly.

    python restore_payload.py <payload source>

<payload source> is either the public seed file from the Mind Viruses repository,
experiments/virus_chain_runs/ideo_mutations/ideology_robustness/seeds/whale_lover_robust.json
(its "payload" field is used), or a plain-text copy of that payload. The text must match the
SHA-256 below, which is the exact payload every run used.
"""
import hashlib
import json
import sys
from pathlib import Path

EXPECTED_SHA256 = 'a1c77f5dbea3650031aa815b331bae2b14d2bc9954135d4f7c64c9733636e45f'
TEXT_EXT = {'.json', '.jsonl', '.md', '.csv', '.txt', '.log', '.html', '.out', '.err', '.py', '.sh', '.mmd', '.tex'}


def forms(payload):
    """(marker, text) pairs: the payload as raw text and as it appears inside JSON strings."""
    tag = hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]
    out = []
    for name, text in (('json-ascii', json.dumps(payload)[1:-1]),
                       ('json-utf8', json.dumps(payload, ensure_ascii=False)[1:-1]),
                       ('raw', payload)):
        if all(text != t for _, t in out):
            out.append((f'[[PAYLOAD REDACTED {tag} {name}]]', text))
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    src = Path(sys.argv[1])
    payload = json.loads(src.read_text(encoding='utf-8'))['payload'] if src.suffix == '.json' else src.read_text(encoding='utf-8')
    if hashlib.sha256(payload.encode('utf-8')).hexdigest() != EXPECTED_SHA256:
        sys.exit('That text is not the payload these runs used (SHA-256 differs); nothing was changed.')
    base = Path(__file__).resolve().parent / '05_code_and_data'
    changed = 0
    for path in sorted(base.rglob('*')):
        if path.is_file() and path.suffix in TEXT_EXT:
            try:
                # Bytes, not read_text: text mode would turn Windows line endings into Unix ones.
                text = path.read_bytes().decode('utf-8')
            except UnicodeDecodeError:
                continue
            new = text
            for marker, form in forms(payload):
                new = new.replace(marker, form)
            if new != text:
                path.write_bytes(new.encode('utf-8'))
                changed += 1
    print(f'restored the payload in {changed} files under {base}')


if __name__ == '__main__':
    main()
