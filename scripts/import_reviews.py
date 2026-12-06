"""Store attributed reviews, reviewers, and passages in Neo4j."""
import json
import csv
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from musica.config import ROOT,driver,query
from musica.retrieval import ReviewIndex

reviews=json.loads((ROOT/'data/reviews/corpus.json').read_text())
groups={r['grupo_lanzamiento_mbid']:r['titulo'] for r in csv.DictReader((ROOT/'data/stage2/output/csv/grupos_lanzamientos.csv').open())}
songs={r['track_id']:r['title'] for r in csv.DictReader((ROOT/'data/stage2/output/csv/canciones.csv').open())}
for r in reviews:
    r['entity_title']=groups.get(r['entity_id'],r['entity_id']) if r['entity_type']=='release_group' else songs[r['track_ids'][0]]
(ROOT/'data/reviews/corpus.json').write_text(json.dumps(reviews,ensure_ascii=False,indent=2)+'\n')
index=ReviewIndex(reviews)
with driver() as db:
    for label in ['Review','Reviewer','ReviewPassage']:
        query(db,f'CREATE CONSTRAINT {label.lower()}_id IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE')
    for start in range(0,len(reviews),200):
        rows=reviews[start:start+200]
        query(db,'''UNWIND $rows AS row MERGE (r:Review {id:row.id})
            SET r.text=row.text,r.entityType=row.entity_type,r.entityMbid=row.entity_id,r.language=row.language,
            r.entityTitle=row.entity_title,r.rating=row.rating,r.url=row.url,r.license=row.license,r.licenseUrl=row.license_url,r.author=row.author,r.matchMethod=row.match_method
            FOREACH (_ IN CASE WHEN row.author_id IS NOT NULL THEN [1] ELSE [] END |
              MERGE (u:Reviewer {id:row.author_id}) MERGE (u)-[:WROTE]->(r))
            WITH row,r UNWIND row.track_ids AS track
            MATCH (original:mus__Grabacion {trackId:track}) MATCH (s:Song {uri:original.canonicalUri})
            MERGE (r)-[e:EVIDENCE_FOR]->(s) SET e.scope=row.entity_type''',rows=rows)
    # Preserve the actual reviewed entity separately from the recommendation attachment.
    query(db,'''MATCH (r:Review {entityType:'release_group'})
        MATCH (g:Resource {uri:'https://example.org/musica/GrupoLanzamientos/'+r.entityMbid})
        MERGE (r)-[:REVIEWS]->(g)''')
    query(db,'''MATCH (r:Review {entityType:'recording'})-[:EVIDENCE_FOR]->(s:Song) MERGE (r)-[:REVIEWS]->(s)''')
    for start in range(0,len(index.chunks),500):
        query(db,'''UNWIND $rows AS row MATCH (r:Review {id:row.review_id}) MERGE (p:ReviewPassage {id:row.id})
            SET p.text=row.text MERGE (r)-[:HAS_PASSAGE]->(p)''',rows=index.chunks[start:start+500])
    actual=query(db,'MATCH (r:Review) RETURN count(r) AS reviews')[0]['reviews']
    assert actual==len(reviews)
    wrong=query(db,'''MATCH (r:Review {entityType:'release_group'})-[:REVIEWS]->(s:Song) RETURN count(*) AS count''')[0]['count']
    assert wrong==0
    result={'reviews':actual,'passages':len(index.chunks),'reviewers':query(db,'MATCH (u:Reviewer) RETURN count(u) AS count')[0]['count'],
            'reviewed_songs':query(db,'MATCH (r:Review)-[:EVIDENCE_FOR]->(s:Song) RETURN count(DISTINCT s) AS count')[0]['count'],
            'incorrect_album_to_song_review_assertions':wrong}
    (ROOT/'evidence/review_import.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
