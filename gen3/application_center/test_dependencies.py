import base64
import unittest
from dependencies import parse_requirements,parse_package,conflicts,inspect

class DependencyTests(unittest.TestCase):
    def test_requirements(self):
        rows,manual=parse_requirements("Requests==2.0\nflask>=2.0,<4\n-r other.txt\nprivate @ https://user:secret@example.com\n")
        self.assertEqual([r["name"] for r in rows],["requests","flask"])
        self.assertEqual(manual,2)
        self.assertEqual(rows[0]["exact"],"2.0")
    def test_python_exact_conflicts(self):
        rows,_=parse_requirements("my_pkg==1.0\nmy-pkg==2.0")
        self.assertEqual(conflicts(rows),[{"name":"Python:my-pkg","versions":["1.0","2.0"]}])
    def test_node(self):
        rows,manual=parse_package('{"dependencies":{"a":"1.0.0","b":"git+https://example.com"},"devDependencies":{"a":"2.0.0"},"scripts":{"install":"do-not-run"}}')
        self.assertEqual(len(rows),2);self.assertEqual(manual,1);self.assertEqual(len(conflicts(rows)),1)
    def test_invalid_manifest(self):
        with self.assertRaises(ValueError):parse_package("[]")
    def test_pinned_manifest(self):
        commit="a"*40;seen=[]
        data=b"demo==1.2.3"
        def fetch(url):
            seen.append(url)
            return {"type":"file","path":"requirements.txt","size":len(data),"encoding":"base64","content":base64.b64encode(data).decode()}
        report=inspect({"name":"demo","commit":commit,"evidence":[{"files":["requirements.txt","pyproject.toml"]}]},fetch)
        self.assertEqual(report["files"],["requirements.txt"])
        self.assertTrue(seen[0].endswith("?ref="+commit))
        self.assertEqual(report["dependencies"][0]["name"],"demo")
    def test_unsafe_response(self):
        with self.assertRaises(ValueError):inspect({"name":"demo","commit":"a"*40,"evidence":[{"files":["package.json"]}]},lambda _:{"type":"symlink"})
    def test_size_mismatch(self):
        with self.assertRaises(ValueError):inspect({"name":"demo","commit":"a"*40,"evidence":[{"files":["package.json"]}]},lambda _:{"type":"file","path":"package.json","size":10,"encoding":"base64","content":"e30="})
if __name__=="__main__":unittest.main()
