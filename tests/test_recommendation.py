import unittest
from musica.retrieval import ReviewIndex
from musica.recommender import combine_score


def review(id,text,tracks,kind='recording'):
    return {'id':id,'text':text,'track_ids':tracks,'entity_type':kind,'entity_id':id,'url':'https://critiquebrainz.org/review/'+id,'author':'Test','rating':4,'license':'CC BY-SA 3.0','license_url':'https://creativecommons.org/licenses/by-sa/3.0/'}


class RetrievalTests(unittest.TestCase):
    def test_retrieval_never_crosses_recording_identity(self):
        index=ReviewIndex([review('a','warm guitar',['song-a']),review('b','guitar guitar warm vocals',['song-b'])])
        self.assertEqual([r['review_id'] for r in index.retrieve(['song-a'],'guitar')],['a'])

    def test_album_evidence_remains_album_evidence(self):
        result=ReviewIndex([review('album','warm acoustic guitar',['song-a'],'release_group')]).retrieve(['song-a'],'acoustic')
        self.assertEqual(result[0]['entity_type'],'release_group')
        self.assertGreater(result[0]['bm25'],0)

    def test_chunks_retain_review_and_do_not_duplicate_votes(self):
        index=ReviewIndex([review('long','guitar '*400,['song-a'])])
        self.assertGreater(len(index.chunks),1)
        self.assertEqual(len(index.retrieve(['song-a'],'guitar')),1)

    def test_unknown_song_and_empty_corpus(self):
        self.assertEqual(ReviewIndex([]).retrieve(['missing'],'guitar'),[])

    def test_missing_reviews_fall_back_to_graph(self):
        self.assertEqual(combine_score(.62,0,None,False),(.62,.62))

    def test_text_relevance_changes_score_without_claiming_sentiment(self):
        low=combine_score(.5,0,3,True)[0]
        high=combine_score(.5,1,3,True)[0]
        self.assertAlmostEqual(high-low,.15)

    def test_rating_changes_only_rating_component(self):
        low=combine_score(.5,.5,1,True)[0]
        high=combine_score(.5,.5,5,True)[0]
        self.assertAlmostEqual(high-low,.05)

    def test_missing_rating_is_neutral(self):
        self.assertEqual(combine_score(.5,.5,None,True),combine_score(.5,.5,3,True))

if __name__=='__main__':unittest.main()
