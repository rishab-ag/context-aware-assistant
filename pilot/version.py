"""Version and reproducibility fingerprint of evaluation source files."""
from hashlib import sha256
from pathlib import Path

IMPLEMENTATION_VERSION = "13.7-extraction-degradation-v1"


def source_fingerprint() -> str:
    root = Path(__file__).resolve().parent.parent
    digest = sha256()
    for directory in ('pilot', 'baseline', 'evaluation'):
        for path in sorted((root / directory).rglob('*.py')):
            digest.update(str(path.relative_to(root)).encode('utf-8') + b'\0')
            digest.update(path.read_bytes())
            digest.update(b'\0')
    return digest.hexdigest()
