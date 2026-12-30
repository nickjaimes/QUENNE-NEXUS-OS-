import unittest
from center import load_catalog, repository_url, web_url, filter_rows

class CatalogTests(unittest.TestCase):
    def test_catalog(self):
        c=load_catalog()
        self.assertGreater(len(c["repositories"]),0)
        self.assertEqual(len({r["name"] for r in c["repositories"]}),len(c["repositories"]))
    def test_search(self):
        self.assertTrue(filter_rows(load_catalog()["repositories"],"quenne nexus"))
        self.assertFalse(filter_rows(load_catalog()["repositories"],"no-such-repository-test"))
    def test_invalid_repository(self):
        for name in ("../foo","https://evil.test","a/b",".."):
            with self.assertRaises(ValueError): repository_url(name)
    def test_invalid_web(self):
        for url in ("http://x.chatgpt.site","https://x.chatgpt.site.evil.test","https://evil.test","https://user@x.chatgpt.site"):
            with self.assertRaises(ValueError): web_url(url)
    def test_valid(self):
        self.assertEqual(repository_url("QUENNE-NEXUS-OS-"),"https://github.com/nickjaimes/QUENNE-NEXUS-OS-")
        self.assertEqual(web_url("https://x.chatgpt.site"),"https://x.chatgpt.site")
if __name__ == "__main__": unittest.main()
