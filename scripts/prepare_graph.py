"""Derive a musical projection without changing the original RDF relationships."""
import csv
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from musica.config import ROOT, GRAPH, RELATIONSHIPS, driver, query


def prepare():
    started = time.monotonic()
    with driver() as db:
        for statement in [
            'CREATE INDEX song_uri IF NOT EXISTS FOR (n:Song) ON (n.uri)',
            'CREATE INDEX recnode_uri IF NOT EXISTS FOR (n:RecNode) ON (n.uri)',
            'CREATE INDEX recording_canonical IF NOT EXISTS FOR (n:mus__Grabacion) ON (n.canonicalUri)',
            'CREATE INDEX song_track IF NOT EXISTS FOR (n:Song) ON (n.trackId)',
            'CREATE INDEX song_search IF NOT EXISTS FOR (n:Song) ON (n.searchText)',
            'CREATE INDEX recording_track IF NOT EXISTS FOR (n:mus__Grabacion) ON (n.trackId)',
        ]:
            query(db, statement)
        canonical = {}
        batch = []
        with (ROOT/'data/stage2/output/csv/canciones.csv').open() as file:
            for row in csv.DictReader(file):
                mbid = row['recording_mbid_dump'] if row['estado_musicbrainz_dump']=='aceptada' else row['recording_mbid'] if row['estado_musicbrainz_grabacion']=='aceptada' else ''
                identity = mbid or row['track_id']
                uri = 'https://example.org/musica/Grabacion/'+row['track_id']
                canon = canonical.setdefault(identity, uri)
                batch.append({'uri':uri,'canonical':canon,'track':row['track_id'],'title':row['title'],'artist':row['artist_name'],'mbid':mbid,'search':(row['title']+' '+row['artist_name']).casefold()})
                if len(batch) == 2000:
                    write_songs(db,batch);batch=[]
        write_songs(db,batch)
        query(db,'MATCH (n:mus__Grabacion) WHERE n.uri=n.canonicalUri SET n:Song:RecNode')
        query(db,'CALL db.awaitIndexes(120)')
        derivations = [
            ('R_ARTIST', 'MATCH (original:mus__Grabacion)-[:mus__tieneCredito]->(:mus__CreditoArtistico)-[:mus__artistaAcreditado]->(b:mus__Artista) MATCH (a:Song {uri:original.canonicalUri})'),
            ('R_ARTIST', 'MATCH (original:mus__Grabacion)-[:mus__artistaSuministrado]->(b:mus__Artista) MATCH (a:Song {uri:original.canonicalUri})'),
            ('R_WORK', 'MATCH (original:mus__Grabacion)-[:mus__interpretaObra]->(b:mus__ObraMusical) MATCH (a:Song {uri:original.canonicalUri})'),
            ('R_GROUP', 'MATCH (original:mus__Grabacion)-[:mus__apareceEn]->(:mus__Lanzamiento)-[:mus__perteneceAGrupo]->(b:mus__GrupoLanzamientos) MATCH (a:Song {uri:original.canonicalUri})'),
            ('R_COMPOSER', 'MATCH (b:mus__Artista)-[:mus__compuso]->(a:mus__ObraMusical)'),
            ('R_GENRE', 'MATCH (original:mus__Grabacion)-[:mus__tieneAsignacionGenero]->(:mus__AsignacionGenero)-[:mus__generoAsignado]->(b:mus__GeneroMusical) MATCH (a:Song {uri:original.canonicalUri})'),
            ('R_GENRE', 'MATCH (a)-[:mus__tieneAsignacionGenero]->(:mus__AsignacionGenero)-[:mus__generoAsignado]->(b:mus__GeneroMusical) WHERE a:mus__Artista OR a:mus__GrupoLanzamientos'),
        ]
        for rel, match in derivations:
            rows=query(db, match + f' WITH DISTINCT a,b SET a:RecNode,b:RecNode MERGE (a)-[r:{rel}]->(b) SET r.weight=$weight RETURN count(*) AS pairs',weight=RELATIONSHIPS[rel])
            print(rel,rows,flush=True)
        query(db,"MATCH (n:RecNode) WHERE NOT n:Song SET n.displayName=split(head(n.rdfs__label),'@')[0]")
        query(db,"CREATE FULLTEXT INDEX music_search IF NOT EXISTS FOR (n:Song|RecNode) ON EACH [n.title,n.artist,n.displayName]")
        query(db,'CALL db.awaitIndexes(120)')
        # Projection is intentionally undirected; each derived pair is stored once.
        if query(db,'CALL gds.graph.exists($name) YIELD exists RETURN exists',name=GRAPH)[0]['exists']:
            query(db,'CALL gds.graph.drop($name)',name=GRAPH)
        projection=query(db,'CALL gds.graph.project($name,"RecNode",$rels)',name=GRAPH,rels={rel:{'type':rel,'orientation':'UNDIRECTED','properties':'weight'} for rel in RELATIONSHIPS})
        classes=query(db,'MATCH (n:Resource) UNWIND labels(n) AS label WITH label,count(*) AS count WHERE label STARTS WITH "mus__" RETURN label,count ORDER BY label')
        relationships=query(db,'MATCH ()-[r]->() RETURN type(r) AS relationship,count(*) AS count ORDER BY relationship')
        result={'projection':projection,'class_counts':classes,'relationships':relationships,'canonical_recordings':len(canonical),'seconds':round(time.monotonic()-started,2),'relationship_weights':RELATIONSHIPS}
        (ROOT/'evidence/graph_preparation.json').write_text(json.dumps(result,indent=2,default=str)+'\n')
        print('Prepared',len(canonical),'canonical recordings',flush=True)


def write_songs(db,batch):
    if batch:
        query(db,'UNWIND $rows AS row MATCH (n:Resource {uri:row.uri}) SET n.canonicalUri=row.canonical,n.trackId=row.track,n.title=row.title,n.artist=row.artist,n.recordingMbid=row.mbid,n.searchText=row.search',rows=batch)

if __name__=='__main__':
    prepare()
