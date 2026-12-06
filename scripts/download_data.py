"""Download the versioned Stage 2 package and frozen review snapshot."""
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile
from verify_stage2 import verify

ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'docs/data_sources.json').read_text())
for item in config['assets']:
    target=ROOT/'data/downloads'/item['filename'];target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        print('Downloading',item['filename'],flush=True)
        urllib.request.urlretrieve(item['url'],target)
    h=hashlib.sha256()
    with target.open('rb') as f:
        while chunk:=f.read(1024*1024):h.update(chunk)
    if h.hexdigest()!=item['sha256']:raise ValueError('Data checksum mismatch: '+item['filename'])
    if item['kind']=='stage2':
        report=verify(target,ROOT/'data/stage2')
        (ROOT/'evidence/stage2_manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    else:
        with zipfile.ZipFile(target) as z:
            for name in z.namelist():
                dest=(ROOT/'data/reviews'/name).resolve()
                if not dest.is_relative_to((ROOT/'data/reviews').resolve()):raise ValueError('Unsafe archive member')
            z.extractall(ROOT/'data/reviews')
    print('Verified',item['filename'],flush=True)
