"""Verify local acceptance artifacts and prepare a compact delivery summary."""
import hashlib
import json
from pathlib import Path
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1]
required=['stage2_manifest.json','graph_validation.json','review_coverage.json','review_import.json','evaluation.json','ui_checks.json','demo_recording.json']
evidence={n:json.loads((ROOT/'evidence'/n).read_text()) for n in required}
assert evidence['stage2_manifest.json']['verified']
assert evidence['graph_validation.json']['passed']
assert evidence['review_coverage.json']['status']=='complete'
assert evidence['review_import.json']['incorrect_album_to_song_review_assertions']==0
assert evidence['evaluation.json']['passed'] and evidence['ui_checks.json']['passed']
pdf=ROOT/'deliverables/informe_etapa3.pdf'
assert len(PdfReader(pdf).pages)==5
assert (ROOT/'deliverables/demo_etapa3.mp4').stat().st_size>100000
result={'passed':True,'report_pages':5,'artifacts':{}}
for name in ['informe_etapa3.pdf','demo_etapa3.mp4','reviews_snapshot.zip']:
 p=ROOT/'deliverables'/name
 result['artifacts'][name]={'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(ROOT/'evidence/delivery_checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
