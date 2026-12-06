"""Import the verified RDF with n10s, retaining multivalues and language tags."""
import base64
import json
import os
from pathlib import Path
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
for line in (ROOT / '.env').read_text().splitlines():
    if '=' in line and not line.startswith('#'):
        key, value = line.split('=', 1)
        os.environ.setdefault(key, value)


def cypher(query, parameters=None, timeout=3600):
    token = base64.b64encode((os.environ.get('NEO4J_USER', 'neo4j') + ':' + os.environ['NEO4J_PASSWORD']).encode()).decode()
    request = urllib.request.Request('http://127.0.0.1:17474/db/neo4j/tx/commit',
        data=json.dumps({'statements': [{'statement': query, 'parameters': parameters or {}}]}).encode(),
        headers={'Authorization': 'Basic ' + token, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = json.load(response)
    if body['errors']:
        raise RuntimeError(body['errors'])
    result = body['results'][0]
    return [dict(zip(result['columns'], item['row'])) for item in result['data']]


if __name__ == '__main__':
    versions = cypher('CALL dbms.components() YIELD name, versions RETURN name, versions')
    versions += cypher('RETURN gds.version() AS gds')
    cypher('CREATE CONSTRAINT resource_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE')
    if not cypher('CALL n10s.graphconfig.show()'):
        cypher("CALL n10s.graphconfig.init({handleVocabUris:'SHORTEN',handleMultival:'ARRAY',keepLangTag:true,handleRDFTypes:'LABELS_AND_NODES'})")
        for prefix, namespace in [('mus', 'https://example.org/musica/'), ('rdfs','http://www.w3.org/2000/01/rdf-schema#'), ('owl','http://www.w3.org/2002/07/owl#')]:
            cypher('CALL n10s.nsprefixes.add($prefix,$namespace)', {'prefix':prefix,'namespace':namespace})
    records = []
    manifest = json.loads((ROOT/'data/stage2/MANIFIESTO_ETAPA2.json').read_text())
    cypher('CREATE CONSTRAINT import_file IF NOT EXISTS FOR (i:Stage2Import) REQUIRE i.file IS UNIQUE')
    for filename in ['ontology.ttl', 'output/etapa2/instances.ttl']:
        digest = manifest[filename]['sha256']
        receipt = cypher('MATCH (i:Stage2Import {file:$file}) RETURN i.sha256 AS sha256', {'file':filename})
        if receipt:
            if receipt[0]['sha256'] != digest:
                raise RuntimeError('Source changed; use a fresh dedicated database.')
            print('Already imported:', filename, flush=True)
            continue
        start = time.monotonic()
        print('Importing', filename, flush=True)
        rows = cypher("CALL n10s.rdf.import.fetch($url,'Turtle',{commitSize:10000})", {'url':'file:///var/lib/neo4j/import/stage2/'+filename})
        records.append({'file':filename,'seconds':round(time.monotonic()-start,2),'result':rows})
        (ROOT/'evidence/neo4j_import.json').write_text(json.dumps({'versions':versions,'imports':records},indent=2)+'\n')
        print(records[-1], flush=True)
        if rows[0]['terminationStatus'] != 'OK':
            raise RuntimeError('Import failed; see evidence/neo4j_import.json')
        cypher('MERGE (i:Stage2Import {file:$file}) SET i.sha256=$sha256', {'file':filename,'sha256':digest})
    print(cypher('MATCH (n:mus__Grabacion) RETURN count(n) AS recordings'),flush=True)
