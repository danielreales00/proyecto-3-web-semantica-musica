"""Cache CritiqueBrainz reviews and reconcile exact MBIDs; never match by title."""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/reviews/raw'
RAW.mkdir(parents=True, exist_ok=True)


def fetch(kind, offset):
    path = RAW / f'{kind}_{offset:06d}.json'
    if path.exists():
        return json.loads(path.read_text())
    url = f'https://critiquebrainz.org/ws/1/review/?entity_type={kind}&review_type=review&limit=50&offset={offset}&sort=published_on&sort_order=asc'
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'MusicaEtapa3/1.0 (academic recommendation project)'})
            with urllib.request.urlopen(req, timeout=45) as response:
                body = json.load(response)
            path.write_text(json.dumps({'url':url, 'fetched_at':datetime.now(timezone.utc).isoformat(),'response':body},ensure_ascii=False))
            time.sleep(1)
            return json.loads(path.read_text())
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(min(2 ** attempt, 15))


def mappings():
    songs = {}
    recordings, groups = {}, {}
    with (ROOT/'data/stage2/output/csv/canciones.csv').open() as file:
        for row in csv.DictReader(file):
            songs[row['track_id']] = row
            mbid = row['recording_mbid_dump'] if row['estado_musicbrainz_dump'] == 'aceptada' else row['recording_mbid'] if row['estado_musicbrainz_grabacion'] == 'aceptada' else ''
            if mbid:
                recordings.setdefault(mbid, []).append(row['track_id'])
            if row['estado_grupo_lanzamiento'] == 'unica' and row['grupo_lanzamiento_mbid']:
                groups.setdefault(row['grupo_lanzamiento_mbid'], []).append(row['track_id'])
    return songs, {'recording': recordings, 'release_group': groups}


def collect():
    songs, maps = mappings()
    corpus, stats = {}, {}
    for kind in ['recording', 'release_group']:
        offset = 0
        matched = set()
        visited = set()
        while True:
            page = fetch(kind, offset)
            body = page['response']
            for review in body['reviews']:
                visited.add(review['id'])
                tracks = maps[kind].get(review.get('entity_id'), [])
                if review.get('entity_type') != kind or not tracks or not review.get('text','').strip() or review.get('is_hidden') or review.get('is_draft'):
                    continue
                corpus[review['id']] = {
                    'id':review['id'], 'entity_type':kind,'entity_id':review['entity_id'],
                    'track_ids': sorted(tracks), 'text':review['text'], 'language':review.get('language'),
                    'rating':review.get('rating'), 'author_id':(review.get('user') or {}).get('id'),
                    'author':(review.get('user') or {}).get('display_name',''),
                    'url':'https://critiquebrainz.org/review/'+review['id'],
                    'source_url':review.get('source_url'), 'license':review.get('license_id'),
                    'license_url':review.get('info_url'), 'updated_at':review.get('last_updated'),
                    'match_method':'accepted recording MBID' if kind=='recording' else 'unique release-group MBID from Stage 1',
                }
                matched.update(tracks)
            offset += 50
            print(kind, min(offset,body['count']), '/',body['count'],'matched reviews',len(corpus),'songs',len(matched),flush=True)
            if offset >= body['count'] or not body['reviews']:
                break
        stats[kind]={'api_count':body['count'],'unique_reviews_scanned':len(visited),'reported_count_minus_unique':body['count']-len(visited),'matched_songs':len(matched),'matched_reviews':sum(r['entity_type']==kind for r in corpus.values())}
        (ROOT/'data/reviews/corpus.json').write_text(json.dumps(list(corpus.values()),ensure_ascii=False,indent=2)+'\n')
        (ROOT/'evidence/review_coverage.json').write_text(json.dumps({'total_songs':len(songs),'by_source_entity':stats,'unique_songs_with_text':len({t for r in corpus.values() for t in r['track_ids']}),'reviews':len(corpus),'status':'complete' if kind=='release_group' else 'recordings_complete'},indent=2)+'\n')
    manifest=[{'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(RAW.glob('*.json'))]
    (ROOT/'evidence/review_snapshot.json').write_text(json.dumps(manifest,indent=2)+'\n')

if __name__ == '__main__':
    collect()
