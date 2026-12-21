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
if __name__=='__main__':unittest.main()
