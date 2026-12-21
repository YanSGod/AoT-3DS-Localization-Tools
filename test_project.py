"""Regression checks with synthetic data only."""
import tempfile,struct,json,unittest
from pathlib import Path
from unittest.mock import patch
from rebuild import script,carchive,table
from extract import part
from project_tools import local_ai

class Tests(unittest.TestCase):
    def test_jump(self):
        b=b'\x1b\x09\0\0\x04\x02\0A\0\x01'
        self.assertEqual(script(b,{4:('A','ABC')}),b'\x1b\x0b\0\0\x04\x04\0ABC\0\x01')
        with self.assertRaises(ValueError):script(b,{4:('X','abc')})
    def test_cdar(self):
        b=b'CDAR'+struct.pack('<II',4,1)+b'DBzy'+struct.pack('<IIII',1,32,1,1)+b'z'
        out=carchive(b,{0:b'run'*200})
        self.assertEqual(part(out,0),b'run'*200)
    def test_credits(self):
        b=struct.pack('<IIHH15I2I',100,1,0,2,*([2]*15),80,84)+b'A\0\0\0B\0\0\0'
        new=table(b,{16:('A','abc')},True)
        self.assertEqual(new[88:92],b'B\0\0\0')
    @patch('project_tools.http.client.HTTPConnection')
    def test_model(self,conn):
        response=conn.return_value.getresponse.return_value
        response.status=200
        with tempfile.TemporaryDirectory() as tmp:
            req=Path(tmp)/'batch.json'
            out=Path(tmp)/'out.json'
            req.write_text(json.dumps(dict(model='test',language='en',rows=[dict(id='a',src='x'),dict(id='b',src='y')])))
            def reply(rows):
                response.read.return_value=json.dumps({'message':{'content':json.dumps({'rows':rows})}})
            reply([dict(id='c',dst='z')])
            with self.assertRaises(ValueError):local_ai(req,out)
            self.assertFalse(out.exists())
            reply([dict(id='b',dst='B'),dict(id='a',dst='A')])
            local_ai(req,out)
            self.assertEqual([r['dst'] for r in json.loads(out.read_bytes())],['A','B'])
    def test_scan(self):
        import catalog,extract
        with tempfile.TemporaryDirectory() as td,patch.object(catalog,'STORE',Path(td)/'cache'):
            root=Path(td)
            raw=b'\x04\x03\x00\x82\xa0\x00\x04\x04\x00\x81B\n\x00'
            (root/'DATA.BIN').write_bytes(b'CDAR'+struct.pack('<II',4,1)+b'DBzy'+struct.pack('<IIII',1,32,len(raw),len(raw))+raw)
            rows=extract.run('JFS',[root],root/'work')
            self.assertEqual(rows[1]['src'],'。\n')
            catalog.export(root/'local.aotindex',root/'work')
            catalog.install(root/'local.aotindex')
            self.assertEqual(catalog.active()['texts']['JFS'][1]['src'],'。\n')
            catalog.export(root/'public.aotindex')
            self.assertNotIn('texts',catalog.load(root/'public.aotindex'))
            with self.assertRaises(ValueError):catalog.safe('../data')
    @patch('ai.http.client.HTTPSConnection')
    def test_providers(self,conn):
        import ai
        res=conn.return_value.getresponse.return_value
        res.status=200
        with tempfile.TemporaryDirectory() as td:
            for name in list(ai.providers)[1:]:
                body=json.dumps(dict(rows=[dict(id='a',dst='A')]))
                obj=dict(output=[dict(content=[dict(type='output_text',text=body)])],content=[dict(text=body)],choices=[dict(message=dict(content=body))])
                res.read.return_value=json.dumps(obj)
                out=Path(td)/name
                ai.translate(dict(rows=[dict(id='a',src='x')],language='en'),out,name,'model','test','https://example.org/v1',True)
                self.assertEqual(json.loads(out.read_bytes())[0]['dst'],'A')
            self.assertEqual(conn.call_count,10)
            with self.assertRaises(ValueError):ai.endpoint('OpenAI compatible','http://example.org')
if __name__=='__main__':unittest.main()
