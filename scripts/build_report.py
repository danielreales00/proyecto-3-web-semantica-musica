"""Compile the editable LaTeX report in the Stage 2 document format."""
from pathlib import Path
import shutil
import subprocess
import tempfile
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'latex/informe_etapa3.tex'
compiler = shutil.which('tectonic')
if not compiler:
    raise SystemExit('Install Tectonic and ensure it is available on PATH.')
with tempfile.TemporaryDirectory(prefix='musica-report-') as temporary:
    subprocess.run([compiler, str(source), '--outdir', temporary, '--keep-logs'], check=True)
    pdf = Path(temporary) / 'informe_etapa3.pdf'
    pages = len(PdfReader(pdf).pages)
    if pages > 5:
        raise SystemExit(f'Report exceeds the five-page limit: {pages} pages.')
    shutil.copy2(pdf, ROOT / 'deliverables/informe_etapa3.pdf')
print(f'Report: {pages} pages, compiled from {source.relative_to(ROOT)}')
