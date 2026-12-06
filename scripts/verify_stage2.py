"""Verify manifest hashes while extracting the original Stage 2 package."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile


def verify(archive, target):
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError('Duplicate archive entries')
        manifest = json.loads(z.read('MANIFIESTO_ETAPA2.json'))
        unexpected = set(names) - set(manifest) - {'MANIFIESTO_ETAPA2.json'}
        if unexpected:
            raise ValueError(f'Unmanifested entries: {unexpected}')
        results = []
        for name, expected in manifest.items():
            out = (target / name).resolve()
            if not out.is_relative_to(target):
                raise ValueError('Unsafe archive path')
            out.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            size = 0
            with z.open(name) as source, out.open('wb') as dest:
                while chunk := source.read(1024 * 1024):
                    digest.update(chunk)
                    size += len(chunk)
                    dest.write(chunk)
            if size != expected['bytes'] or digest.hexdigest() != expected['sha256']:
                raise ValueError(f'Manifest mismatch: {name}')
            results.append({'path': name, 'bytes': size, 'sha256': digest.hexdigest()})
        (target / 'MANIFIESTO_ETAPA2.json').write_bytes(z.read('MANIFIESTO_ETAPA2.json'))
    return {'verified': True, 'files': len(results), 'bytes': sum(r['bytes'] for r in results), 'entries': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    parser.add_argument('--destination', type=Path, default=Path('data/stage2'))
    parser.add_argument('--report', type=Path, default=Path('evidence/stage2_manifest.json'))
    args = parser.parse_args()
    result = verify(args.archive, args.destination)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'entries'}))
