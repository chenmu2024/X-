import unittest
from feedback_weights import review_weights
W=dict(relevance=30,action=25,business=20,scarcity=10,credibility=15)
def v(id,d,delta,owner=True,explicit=True):
    return dict(message_id=id,dimension=d,direction=delta,authenticated_owner=owner,explicit_dimension_vote=explicit)
class FeedbackTests(unittest.TestCase):
    def test_empty_and_implicit_unchanged(self):
        self.assertEqual(review_weights(W,[])[0],W)
        self.assertEqual(review_weights(W,[v("a","action",1,explicit=False),v("b","scarcity",-1,owner=False)])[0],W)
    def test_duplicate_prior_and_conflicts(self):
        x=[v("a","relevance",1),v("a","business",1),v("b","scarcity",-1),v("b","scarcity",-1),v("c","action",1)]
        self.assertEqual(review_weights(W,x,prior_ids=["c"]),(W,[],"insufficient_feedback"))
    def test_balanced_change(self):
        x=[v("a","action",1),v("b","action",1),v("c","scarcity",-1),v("d","business",-1)]
        n,consumed,why=review_weights(W,x)
        self.assertEqual((sum(n.values()),n["action"],len(consumed),why),(100,27,4,"adjusted"))
        self.assertEqual(review_weights(n,x,prior_ids=consumed)[0],n)
    def test_credibility_floor(self):
        x=[v("a","action",1),v("b","credibility",-1),v("c","credibility",-1)]
        self.assertEqual(review_weights(W,x)[0],W)
    def test_global_weekly_transfer_budget(self):
        x=[v(str(i),"action",1) for i in range(20)]+[v(str(i),"business",-1) for i in range(20,40)]
        new,_,_=review_weights(W,x)
        self.assertEqual((new["action"],new["business"]),(29,16))
if __name__=="__main__":unittest.main()
