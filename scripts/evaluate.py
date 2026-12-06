"""Practical end-to-end checks; does not claim preference-prediction accuracy."""
import json
from pathlib import Path
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from musica.config import ROOT
from musica.recommender import Recommender

engine=Recommender()
scenarios=[('Radiohead','guitar atmospheric'),('All Saints','vocals'),('Miles Davis','jazz trumpet'),('The Beatles','melody guitar')]
records=[]
for name,text in scenarios:
    found=engine.search(name)
    chosen=next((s for s in found if s['kind']=='artist' and s['title'].casefold()==name.casefold()),found[0])
    started=time.monotonic();result=engine.recommend([chosen['uri']],text,10);elapsed=time.monotonic()-started
    assert result['results']
    assert len({r['mbid'] or r['track_id'] for r in result['results']})==len(result['results'])
    assert all(r['connections'] for r in result['results'])
    assert [r['score'] for r in result['results']]==sorted([r['score'] for r in result['results']],reverse=True)
    second=engine.recommend([chosen['uri']],text,10)
    assert [(r['uri'],r['score']) for r in result['results']]==[(r['uri'],r['score']) for r in second['results']]
    rank_changes=sum(1 for i,r in enumerate(result['results']) if r['uri']!=sorted(result['results'],key=lambda x:(-x['graph_score'],x['uri']))[i]['uri'])
    records.append({'scenario':name,'preference':text,'seconds':round(elapsed,3),'returned':len(result['results']),
        'reviewed_results':sum(bool(r['evidence']) for r in result['results']),'unique_artists':len({r['artist'] for r in result['results']}),
        'reviewed_candidates':result['review_coverage_in_candidates'],'order_changes_within_final_list':rank_changes,'result':result})
    print(name,round(elapsed,3),'seconds',records[-1]['reviewed_results'],'reviewed results',flush=True)
# Song seeds must be excluded; two preferences must both be accepted.
seed=records[0]['result']['results'][0]['uri']
other=records[2]['result']['seeds'][0]['uri']
multi=engine.recommend([seed,other],'guitar trumpet',5)
assert len(multi['seeds'])==2 and all(r['uri']!=seed for r in multi['results'])
try:engine.recommend(['https://example.org/missing'])
except ValueError:pass
else:raise AssertionError('Unknown seed accepted')
report={'passed':True,'scenario_count':len(records)+1,'deterministic_repeat_checks':4,'unknown_seed_rejected':True,
 'seed_exclusion_checked':True,'median_seconds':round(statistics.median(r['seconds'] for r in records),3),'scenarios':records,'multiple_preferences':multi,
 'scope':'Functional scenarios and evidence checks; no ground-truth relevance labels or statistical quality claims.'}
(ROOT/'evidence/evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
engine.db.close()
