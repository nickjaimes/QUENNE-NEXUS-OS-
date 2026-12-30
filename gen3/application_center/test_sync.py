import tempfile
import time
import unittest
from pathlib import Path
from sync import discover, difference, read_cache, write_cache, validate_rows

def row(i, **kwargs):
    return dict(id=i,name='app-'+str(i),owner={'login':'nickjaimes'},private=False,visibility='public',archived=False,size=1) | kwargs

class SyncTests(unittest.TestCase):
    def test_pagination(self):
        calls=[]
        def page(p):
            calls.append(p)
            return [row(i) for i in range(1,101)] if p==1 else [row(101)]
        self.assertEqual(len(discover(page)),101)
        self.assertEqual(calls,[1,2])
    def test_empty(self):
        self.assertEqual(discover(lambda _: []),[])
    def test_private_rejected(self):
        with self.assertRaises(ValueError): discover(lambda _: [row(1,private=True)])
    def test_foreign_rejected(self):
        with self.assertRaises(ValueError): discover(lambda _: [row(1,owner={'login':'other'})])
    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError): discover(lambda _: [row(1),row(1)])
    def test_incomplete_rejected(self):
        def page(p):
            if p==1:return [row(i) for i in range(1,101)]
            raise OSError('network failure')
        with self.assertRaises(OSError):discover(page)
    def test_diff(self):
        old=discover(lambda _: [row(1),row(2)])
        new=discover(lambda _: [row(1,name='new-name'),row(3)])
        self.assertEqual(difference(old,new),{'added':['app-3'],'removed':['app-2'],'renamed':[{'from':'app-1','to':'new-name'}]})
    def test_cache(self):
        rows=discover(lambda _: [row(1)])
        value={'rows':rows,'syncedAt':time.time(),'changes':difference([],rows)}
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'cache.json'
            write_cache(value,path)
            self.assertEqual(read_cache(path),value)
            path.write_text('broken')
            self.assertIsNone(read_cache(path))
    def test_invalid_name(self):
        with self.assertRaises(ValueError):discover(lambda _: [row(1,name='../escape')])
if __name__=='__main__':unittest.main()
