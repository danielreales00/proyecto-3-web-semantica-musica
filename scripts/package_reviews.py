"""Freeze attributed review data and publish checksums for reproducible downloads."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'deliverables';OUT.mkdir(exist_ok=True)
reviews=json.loads((ROOT/'data/reviews/corpus.json').read_text())
assert json.loads((ROOT/'evidence/review_coverage.json').read_text())['status']=='complete'
licenses=Counter(r['license'] for r in reviews)
notice='''# Procedencia y condiciones de los datos\n\nEl código no cambia las condiciones de las fuentes. Uso académico del Grupo 2.\n\n## Etapas 1 y 2\n\nEl paquete original conserva la tabla `output/csv/fuentes.csv`, las capturas, los métodos de correspondencia y sus huellas. MusicBrainz y Wikidata aportan identificadores y relaciones; jMIR, tagtraum y AcousticBrainz aportan descriptores y clasificaciones. jMIR declara CC BY-NC-SA 2.0; tagtraum limita el uso a investigación no comercial. El núcleo MusicBrainz y los datos estructurados de Wikidata y AcousticBrainz se documentan como CC0; los datos suplementarios pueden tener otras condiciones. Consultar las fuentes originales antes de reutilizar fuera del contexto académico.\n\n## CritiqueBrainz\n\nLas reseñas pertenecen a sus autores. `corpus.json` conserva autor, URL de la reseña, licencia y enlace de licencia; las respuestas originales están en `raw/`. No se relicencian estos textos como código. Los fragmentos conservan su reseña y atribución. Las reseñas de grupos de lanzamientos se identifican como tales y no se atribuyen a grabaciones individuales.\n\nLicencias observadas en el corpus:\n\n'''
notice+='\n'.join(f'- {license}: {count} reseñas.' for license,count in sorted(licenses.items(),key=lambda x:str(x[0])))+'\n\nFuente: https://critiquebrainz.org/ ; API: https://critiquebrainz.readthedocs.io/api/endpoints.html#reviews\n'
(ROOT/'docs/DATA_NOTICES.md').write_text(notice)
(ROOT/'data/reviews/ATTRIBUTION.md').write_text(notice)
package=OUT/'reviews_snapshot.zip'
with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted((ROOT/'data/reviews').rglob('*')):
        if p.is_file():z.write(p,p.relative_to(ROOT/'data/reviews'))
config=json.loads((ROOT/'docs/data_sources.json').read_text())
config['assets']=[a for a in config['assets'] if a['kind']!='reviews']
config['assets'].append({'kind':'reviews','filename':package.name,'url':'https://github.com/danielreales00/proyecto-3-web-semantica-musica/releases/download/entrega-etapa-3/'+package.name,'sha256':hashlib.sha256(package.read_bytes()).hexdigest()})
(ROOT/'docs/data_sources.json').write_text(json.dumps(config,indent=2)+'\n')
print('Snapshot bytes',package.stat().st_size,'reviews',len(reviews))
