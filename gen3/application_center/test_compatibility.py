import unittest
from compatibility import assess_tree,assess_repo

COMMIT='a'*40
TREE='b'*40
def mock_fetch(url):
    if '/git/trees/' in url:return {'sha':TREE,'truncated':False,'tree':[{'path':'pyproject.toml','type':'blob'},{'path':'LICENSE','type':'blob'}]}
    if '/commits/' in url:return {'sha':COMMIT,'commit':{'tree':{'sha':TREE}}}
    return {'owner':{'login':'nickjaimes'},'name':'demo','private':False,'visibility':'public','default_branch':'main'}

class CompatibilityTests(unittest.TestCase):
    def test_pinned(self):
        r=assess_repo('demo',mock_fetch)
        self.assertEqual(r['commit'],COMMIT)
        self.assertEqual(r['evidence'][0]['runtime'],'Python')
        self.assertEqual(r['installation'],'Blocked pending review')
    def test_multiple(self):
        r=assess_tree([{'path':'Cargo.toml','type':'blob'},{'path':'package.json','type':'blob'},{'path':'debian','type':'tree'}])
        self.assertEqual({x['runtime'] for x in r['evidence']},{'Rust','Node.js','Debian packaging'})
    def test_symlink_and_nested(self):
        r=assess_tree([{'path':'package.json','type':'blob','mode':'120000'},{'path':'src/requirements.txt','type':'blob'}])
        self.assertFalse(r['evidence'])
    def test_tree_mismatch(self):
        def fetch(url):
            if '/git/trees/' in url:return {'sha':'c'*40,'truncated':False,'tree':[]}
            return mock_fetch(url)
        with self.assertRaises(ValueError):assess_repo('demo',fetch)
    def test_truncated(self):
        def fetch(url):
            if '/git/trees/' in url:return {'sha':TREE,'truncated':True,'tree':[]}
            return mock_fetch(url)
        with self.assertRaises(ValueError):assess_repo('demo',fetch)
    def test_private(self):
        with self.assertRaises(ValueError):assess_repo('demo',lambda _: {'private':True})
    def test_path_injection(self):
        with self.assertRaises(ValueError):assess_repo('../x',mock_fetch)
if __name__=='__main__':unittest.main()
