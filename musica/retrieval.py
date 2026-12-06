"""Small, deterministic BM25 index over attributed review passages."""
from collections import Counter, defaultdict
import html
import math
import re
import unicodedata

STOP = set('the a an and or is are was were of to in on for it this that with as by i my you your we they be at from but have has had not la el los las de del y en un una que con por para es'.split())


def tokens(text):
    plain=unicodedata.normalize('NFKD',text.casefold())
    return [t for t in re.findall(r'[^\W_]+',plain) if len(t)>1 and t not in STOP and not t.isnumeric()]


def clean(text):
    return html.unescape(re.sub(r'<[^>]+>', ' ',text))


class ReviewIndex:
    def __init__(self, reviews):
        self.reviews={r['id']:r for r in reviews}
        self.chunks=[]
        self.by_track=defaultdict(list)
        for review in reviews:
            words=clean(review['text']).split()
            for number,start in enumerate(range(0,len(words),150)):
                text=' '.join(words[start:start+180])
                chunk={'id':review['id']+':'+str(number),'review_id':review['id'],'text':text}
                self.chunks.append(chunk)
                for track in review['track_ids']:
                    self.by_track[track].append(len(self.chunks)-1)
                if start+180>=len(words):break
        self.counts=[Counter(tokens(c['text'])) for c in self.chunks]
        self.lengths=[sum(c.values()) for c in self.counts]
        self.average=sum(self.lengths)/max(1,len(self.lengths))
        self.df=Counter(t for c in self.counts for t in c)

    def retrieve(self, track_ids, text, limit=2):
        indices={i for track in track_ids for i in self.by_track.get(track,[])}
        terms=set(tokens(text))
        scored=[]
        for index in indices:
            counter=self.counts[index]
            score=0.0
            for term in terms:
                freq=counter[term]
                if not freq:continue
                idf=math.log(1+(len(self.chunks)-self.df[term]+0.5)/(self.df[term]+0.5))
                score+=idf*freq*2.2/(freq+1.2*(0.25+0.75*self.lengths[index]/max(self.average,1)))
            chunk=self.chunks[index]
            review=self.reviews[chunk['review_id']]
            scored.append({**chunk,'bm25':score,'entity_type':review['entity_type'],'entity_id':review['entity_id'],'entity_title':review.get('entity_title',''),'url':review['url'],'author':review['author'],'rating':review['rating'],'license':review['license'],'license_url':review['license_url']})
        scored.sort(key=lambda c:(-c['bm25'],c['id']))
        selected=[]
        for chunk in scored:
            if chunk['review_id'] not in {r['review_id'] for r in selected}:
                selected.append(chunk)
            if len(selected)>=limit:break
        return selected
