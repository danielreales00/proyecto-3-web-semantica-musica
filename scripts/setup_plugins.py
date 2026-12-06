"""Download pinned official plugins and validate known SHA-256 hashes."""
import hashlib,json,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for item in json.loads((ROOT/'evidence/plugins.json').read_text()):
    p=ROOT/'plugins'/item['file'];p.parent.mkdir(exist_ok=True)
    if not p.exists():urllib.request.urlretrieve(item['url'],p)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:raise ValueError('Plugin hash mismatch: '+item['file'])
    print('Verified',item['file'])
