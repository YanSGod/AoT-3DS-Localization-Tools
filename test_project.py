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
    def test_special_characters(self):
        import symbols,re
        text='%ls %+d %02d %s \x1bｲabc\x1bｳ\n'
        self.assertEqual(symbols.symbols(text),['%ls','%+d','%02d','%s','\x1bｲ','\x1bｳ','\n'])
        self.assertIn('07',symbols.describe('%02d')[0])
        self.assertNotEqual(re.findall(symbols.PATTERN,'%ls'),re.findall(symbols.PATTERN,'%s'))
    def test_subtitle_link(self):
        import source_view as sv
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            (t/'a.srt').write_text('1\n00:00:03,250 --> 00:00:04,000\nA','utf8')
            result=sv.sidecars('CHAIN',['a.moflex','ab.moflex'],[t,t])
            self.assertEqual(list(result),['CHAIN/a.moflex'])
            self.assertEqual(sv.seconds(result['CHAIN/a.moflex'][0]['cues'][0][0]),3.25)
    def test_excerpt(self):
        import source_view as sv
        with tempfile.TemporaryDirectory() as td:
            t=Path(td)
            (t/'test').write_bytes(b'1234A\0')
            row=dict(id='test:16',src='A',offset=4,kind='system')
            self.assertEqual(sv.excerpt([t],row,'test',{'fixed':[]})[3],4)
            row['src']='B'
            with self.assertRaises(ValueError):sv.excerpt([t],row,'test',{'fixed':[]})
    def test_overlapping_voice(self):
        import media_ai as m
        text=[('00:00:01,000 --> 00:00:08,000','rolling credits')]
        voice=[('00:00:02,000 --> 00:00:04,000','narration'),('00:00:08,000 --> 00:00:09,000','extra')]
        rows=m.compare(text,voice)
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[1][-1],['rolling credits'])
        self.assertEqual(rows[2][-1],[])
        draft=m.combine(text,voice)
        self.assertEqual(draft[1],['00:00:02,000 --> 00:00:04,000','rolling credits\nnarration'])
        self.assertEqual(draft[-1][1],'extra')
    @patch('media_ai.post')
    def test_image_result(self,post):
        import media_ai as m,base64
        from PIL import Image
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/'source.png'
            Image.new('RGBA',(32,16)).save(src)
            post.return_value=json.dumps(dict(output=[dict(type='image_generation_call',result=base64.b64encode(src.read_bytes()).decode())]))
            file=m.edit_texture(src,Path(td)/'test.png','OpenAI','','mock','model','','en','','')
            with Image.open(file) as im:self.assertEqual(im.size,(32,16))
            self.assertTrue(file.with_suffix('.master.png').exists())
    @patch('ai.translate')
    def test_subtitle_result(self,translate):
        import media_ai as m
        def mock(data,out,*args):
            out.write_text(json.dumps([dict(r,dst='translation') for r in data['rows']]))
        translate.side_effect=mock
        with tempfile.TemporaryDirectory() as td:
            stamp='00:00:01,200 --> 00:00:02,400'
            f=m.subtitles([(stamp,'source')],Path(td)/'new.srt','OpenAI','','mock','test','en','')
            self.assertEqual(m.source_view.read_srt(f),[[stamp,'translation']])
if __name__=='__main__':unittest.main()
