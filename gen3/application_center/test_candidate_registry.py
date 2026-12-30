import unittest
from candidate_registry import candidate_report,validate_reviews
CAT={"owner":"nickjaimes","repositories":[{"id":"1","name":"A","status":"Source available"},{"id":"2","name":"B","status":"Empty"}]}
class CandidateTests(unittest.TestCase):
    def test_no_official_numbers_invented(self):
        r=candidate_report(CAT)
        self.assertEqual((r["publicRepositories"],r["sourceAvailable"],r["reviewed"],r["nativeVerified"]),(2,1,0,0))
        self.assertEqual(r["records"][0]["officialNumbers"],[])
    def test_stable_id_and_existing_official_mapping(self):
        official={"schema":"quenne-official-register-v1","records":[{"number":42,"title":"Old","repositoryId":"1"}]}
        reviews={"schema":"quenne-candidate-review-v1","records":[{"repositoryId":"1","decision":"Application candidate"}]}
        r=candidate_report(CAT,official,reviews)
        self.assertEqual(r["records"][0]["officialNumbers"],[42])
        self.assertEqual(r["applicationCandidates"],1)
        renamed={**CAT,"repositories":[{"id":"1","name":"Renamed","status":"Source available"}]}
        self.assertEqual(candidate_report(renamed,official,reviews)["records"][0]["decision"],"Application candidate")
    def test_missing_repo_review_not_reassigned(self):
        r=candidate_report(CAT,reviews={"schema":"quenne-candidate-review-v1","records":[{"repositoryId":"9","decision":"Excluded"}]})
        self.assertEqual(r["reviewed"],0)
    def test_invalid_review_rejected(self):
        for records in [[{"repositoryId":"1","decision":"Verified"}],[{"repositoryId":"1","decision":"Excluded"},{"repositoryId":"1","decision":"Needs review"}]]:
            with self.assertRaises(ValueError):validate_reviews({"schema":"quenne-candidate-review-v1","records":records})
if __name__=="__main__":unittest.main()
