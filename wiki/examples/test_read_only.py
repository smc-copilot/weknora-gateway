"""Synthetic fixtures for the client only. No WeKnora requests."""
import unittest
from types import SimpleNamespace
import read_only as demo


class Check(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.args = SimpleNamespace(org=None, kb=['P', 'S'], query='mark', separate=False, read_first=True, show_content=False)
        self.hit = {'id':'C', 'knowledge_id':'D', 'knowledge_base_id':'S', 'content':'private-test'}
        self.s = {'knowledge_base':{'id':'S'}, 'share_id':'link', 'is_mine':False}
        self.agent = {'knowledge_base':{'id':'G'}, 'share_id':'', 'source_from_agent':{'agent_id':'A'}, 'is_mine':False}
        self.shared = [self.s]
        self.org = [self.s, self.agent]

    def call(self, path, body=None):
        self.calls.append((path, body))
        if path == '/knowledge-bases':
            return dict(data=[{'id':'P'}])
        if path == '/shared-knowledge-bases':
            return dict(data=self.shared)
        if path == '/organizations/O/shared-knowledge-bases':
            return dict(data=self.org)
        if path == '/knowledge-search':
            return dict(data=[self.hit] if 'S' in body['knowledge_base_ids'] else [])
        if path == '/knowledge/D':
            return dict(data={'id':'D','knowledge_base_id':'S'})
        if path.startswith('/chunks/D?'):
            i = int(path.split('page=')[1].split('&')[0])
            return dict(data=[{'id':str(i),'knowledge_id':'D','knowledge_base_id':'S',
                               'chunk_index':i,'content':'private-test'}],page=i,total=2)
        raise AssertionError('Unexpected endpoint')

    def test_union(self):
        out = demo.run(self.call, self.args)
        self.assertEqual(out[0]['first_document_text_chunks'],2)
        self.assertNotIn('private-test',str(out))
        self.assertEqual(self.calls[2][1]['knowledge_base_ids'],['P','S'])
        self.assertEqual(out[0]['matched_kbs'],['S'])

    def test_separate(self):
        self.args.separate = True
        self.assertEqual([r['hits'] for r in demo.run(self.call,self.args)],[0,1])

    def test_restricted_or_revoked(self):
        self.shared = []
        with self.assertRaises(ValueError):
            demo.run(self.call,self.args)
        self.assertEqual(len(self.calls),2)

    def test_org_excludes_agent(self):
        self.assertEqual(demo.discover(self.call,'O'),({'P'},{'S'}))

    def test_org_filter(self):
        self.org = [self.agent]
        self.args.org = 'O'
        with self.assertRaises(ValueError):
            demo.run(self.call,self.args)

    def test_orphan(self):
        del self.hit['knowledge_base_id']
        self.assertEqual(demo.run(self.call,self.args)[0]['matched_kbs'],['S'])

    def test_unexpected_binding(self):
        self.hit['knowledge_base_id'] = 'X'
        with self.assertRaises(ValueError):
            demo.run(self.call,self.args)

    def test_no_fallback(self):
        self.args.kb = []
        with self.assertRaises(ValueError):
            demo.run(self.call,self.args)
        self.assertFalse(any(body for _,body in self.calls))

    def test_document_changed(self):
        with self.assertRaises(ValueError):
            demo.text_chunks(self.call,'P','D')

    def test_no_redirect(self):
        self.assertIsNone(demo.RefuseRedirect().redirect_request(None, None, 302, '', {}, 'https://example.invalid'))

if __name__ == '__main__':
    unittest.main()
