"""Graph candidates, deterministic review reranking, and attributable connections."""
import json
import re
from .config import ROOT,GRAPH,driver,query,ensure_projection
from .retrieval import ReviewIndex


def combine_score(graph, relevance, rating, has_review):
    if not has_review:
        return graph, graph
    rating_score=(rating-1)/4 if rating is not None else 0.5
    user_signal=0.75*relevance+0.25*rating_score
    return 0.8*graph+0.2*user_signal,user_signal


class Recommender:
    def __init__(self):
        self.db=driver()
        ensure_projection(self.db)
        self.review_path=ROOT/'data/reviews/corpus.json'
        self.review_stamp=None
        self.reload_reviews()

    def reload_reviews(self):
        stamp=self.review_path.stat().st_mtime if self.review_path.exists() else 0
        if stamp!=self.review_stamp:
            self.index=ReviewIndex(json.loads(self.review_path.read_text()) if stamp else [])
            self.review_stamp=stamp

    def search(self,text):
        # Escape Lucene syntax by accepting word tokens only.
        words=re.findall(r'\w+',text,flags=re.UNICODE)[:8]
        if not words:return []
        term=' AND '.join(word+'*' for word in words)
        return query(self.db,'''CALL db.index.fulltext.queryNodes('music_search',$q,{limit:80}) YIELD node,score
            WHERE node:Song OR node:mus__Artista
            RETURN node.uri AS uri, CASE WHEN node:Song THEN node.title ELSE node.displayName END AS title,
            coalesce(node.artist,'Artista') AS artist, CASE WHEN node:Song THEN 'song' ELSE 'artist' END AS kind
            ORDER BY score DESC,uri LIMIT 20''',q=term)

    def recommend(self,seeds,preference='',k=10):
        self.reload_reviews()
        seeds=list(dict.fromkeys(seeds))
        if not 1<=len(seeds)<=5:raise ValueError('Selecciona entre una y cinco preferencias.')
        if not 1<=k<=20:raise ValueError('K debe estar entre 1 y 20.')
        source=query(self.db,'''UNWIND $uris AS uri MATCH (n:RecNode {uri:uri})
            WHERE n:Song OR n:mus__Artista
            RETURN id(n) AS id,n.uri AS uri,coalesce(n.title,n.displayName) AS name''',uris=seeds)
        if len(source)!=len(seeds):raise ValueError('Una preferencia no está disponible en el grafo.')
        seed_ids=[s['id'] for s in source]
        candidates=query(self.db,'''CALL gds.pageRank.stream($graph,{sourceNodes:$seeds,relationshipWeightProperty:'weight',
            dampingFactor:0.85,maxIterations:50,tolerance:0.000001,concurrency:1}) YIELD nodeId,score
            WITH gds.util.asNode(nodeId) AS n,score
            WHERE n:Song AND NOT id(n) IN $seeds AND score>0
            RETURN n.uri AS uri,n.trackId AS track_id,n.title AS title,n.artist AS artist,n.recordingMbid AS mbid,score AS graph_raw
            ORDER BY score DESC,uri LIMIT 100''',graph=GRAPH,seeds=seed_ids)
        if not candidates:return {'results':[],'seeds':source,'message':'No hay candidatos conectados para estas preferencias.'}
        identities=query(self.db,'''UNWIND $uris AS uri MATCH (original:mus__Grabacion {canonicalUri:uri})
            RETURN uri,collect(original.trackId) AS tracks''',uris=[c['uri'] for c in candidates])
        tracks={row['uri']:row['tracks'] for row in identities}
        if preference.strip():
            retrieval_query=preference.strip()
        else:
            context=query(self.db,'''MATCH (s:RecNode)-[:R_GENRE]-(g:mus__GeneroMusical)
                WHERE s.uri IN $uris RETURN DISTINCT g.displayName AS name LIMIT 12''',uris=seeds)
            retrieval_query=' '.join(c['name'] for c in context if c['name']) or ' '.join(s['name'] for s in source)
        for candidate in candidates:
            candidate['evidence']=self.index.retrieve(tracks.get(candidate['uri'],[candidate['track_id']]),retrieval_query)
        max_graph=max(c['graph_raw'] for c in candidates)
        max_review=max((e['bm25'] for c in candidates for e in c['evidence']),default=0)
        for c in candidates:
            c['graph_score']=c['graph_raw']/max_graph
            c['review_relevance']=max((e['bm25'] for e in c['evidence']),default=0)/max_review if max_review else 0
            ratings=[e['rating'] for e in c['evidence'] if isinstance(e.get('rating'),(int,float)) and 1<=e['rating']<=5]
            c['score'],c['review_signal']=combine_score(c['graph_score'],c['review_relevance'],sum(ratings)/len(ratings) if ratings else None,bool(c['evidence']))
            c['review_scope']=sorted({e['entity_type'] for e in c['evidence']})
        candidates.sort(key=lambda c:(-c['score'],c['uri']))
        results=candidates[:k]
        for rank,c in enumerate(results,1):
            c['rank']=rank
            c['connections']=self.connections(seeds,c['uri'])
        return {'results':results,'seeds':source,'preference':preference,'retrieval_query':retrieval_query,
                'candidate_count':len(candidates),'parameters':{'algorithm':'Personalized PageRank','damping':0.85,'iterations':50,'graph_weight':0.8,'review_weight':0.2,'review_text_weight':0.75,'review_rating_weight':0.25},
                'review_coverage_in_candidates':sum(bool(c['evidence']) for c in candidates)}

    def connections(self,seeds,target):
        rows=query(self.db,'''MATCH (s:RecNode),(t:Song {uri:$target}) WHERE s.uri IN $seeds
            MATCH p=shortestPath((s)-[:R_ARTIST|R_WORK|R_GROUP|R_COMPOSER|R_GENRE*..6]-(t))
            RETURN [n IN nodes(p)|coalesce(n.title,n.displayName,n.uri)] AS entities,
                   [r IN relationships(p)|type(r)] AS relationships
            ORDER BY length(p),s.uri LIMIT 2''',seeds=seeds,target=target)
        return rows
