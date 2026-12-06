"""Check class counts and musical relationships against Stage 2 evidence."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from musica.config import ROOT,driver,query

with driver() as db:
    reference=json.loads((ROOT/'data/stage2/docs/etapa2/evidencia/instances.informe.json').read_text())
    actual=query(db,'MATCH (n:Resource) UNWIND labels(n) AS label WITH label,count(*) AS count WHERE label STARTS WITH "mus__" RETURN label,count ORDER BY label')
    counts={r['label'].removeprefix('mus__'):r['count'] for r in actual}
    assert counts==reference['por_clase'],(counts,reference['por_clase'])
    checks={
        'recordings':'MATCH (n:mus__Grabacion) RETURN count(n) AS count',
        'recordings_with_accepted_mbid':'MATCH (n:mus__Grabacion) WHERE n.mus__mbid IS NOT NULL RETURN count(n) AS count',
        'invalid_credits':'''MATCH (c:mus__CreditoArtistico) OPTIONAL MATCH (c)-[:mus__artistaAcreditado]->(a) WITH c,count(DISTINCT a) AS artists OPTIONAL MATCH (c)-[:mus__acreditaEntidad]->(s) WITH c,artists,count(DISTINCT s) AS subjects WHERE artists<>1 OR subjects<>1 RETURN count(c) AS count''',
        'invalid_genre_assignments':'''MATCH (a:mus__AsignacionGenero) OPTIONAL MATCH (a)-[:mus__generoAsignado]->(g) WITH a,count(DISTINCT g) AS genres WHERE genres<>1 RETURN count(a) AS count''',
        'composition_paths':'''MATCH (g:mus__Grabacion)-[:mus__interpretaObra]->(w:mus__ObraMusical)<-[:mus__compuso]-(a:mus__Artista) RETURN count(*) AS count''',
        'release_group_paths':'''MATCH (g:mus__Grabacion)-[:mus__apareceEn]->(r:mus__Lanzamiento)-[:mus__perteneceAGrupo]->(a:mus__GrupoLanzamientos) RETURN count(*) AS count''',
        'canonical_recordings':'MATCH (s:Song) RETURN count(s) AS count',
        'musical_projection_edges':'''MATCH ()-[r:R_ARTIST|R_WORK|R_GROUP|R_COMPOSER|R_GENRE]->() RETURN count(r) AS count''',
    }
    results={name:query(db,text)[0]['count'] for name,text in checks.items()}
    assert results['recordings']==100000
    assert results['recordings_with_accepted_mbid']==32175
    assert results['canonical_recordings']==99965
    assert results['invalid_credits']==results['invalid_genre_assignments']==0
    assert results['composition_paths']>0 and results['release_group_paths']>0
    report={'passed':True,'class_counts':counts,'checks':results,'cypher':checks,
        'note':'The RDF file contains 8,128,035 serialized instance triples including repeats; Stage 2 reports 7,606,648 distinct instance triples. n10s parsed counts are not distinct-triple counts.'}
    (ROOT/'evidence/graph_validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(results,indent=2))
