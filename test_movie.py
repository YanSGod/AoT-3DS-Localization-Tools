"""Movie import and rebuild checks. All fixtures are synthetic."""
from pathlib import Path
import hashlib
import tempfile
import unittest
from unittest.mock import patch
import rebuild

video=b'L2'+bytes(12)+b'\x03\x0d'+bytes(12)+b'\x06'
audio=b'\x02\x06\x01\x01\x00\x7f\xff\x01'
seek=b'\x04\x02\x02\x00'
end=b'\0\0'
original=video+audio+end

class MovieChecks(unittest.TestCase):
    def test_optional_seek_table(self):
        rebuild.check_movie(original,video+audio+seek+end)
        rebuild.check_movie(video+end,video+seek+end)

    def test_stream_changes(self):
        for at in [16,20,28,31,32,34,36]:
            changed=bytearray(original)
            changed[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):
                rebuild.check_movie(original,changed)
        for bad in [video+end,video+audio+audio+end,b'L2',original[:-1],video+seek]:
            with self.assertRaises(ValueError):
                rebuild.check_movie(original,bad)

    def test_legacy_pcm_staging_does_not_publish(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            key='sample.moflex'
            (root/key).write_bytes(original)
            replacement=root/(hashlib.sha256(key.encode()).hexdigest()+'.moflex')
            pcm=bytearray(original)
            pcm[32]=2
            replacement.write_bytes(pcm)
            doc={'games':{'CHAIN':dict(tables=[],scripts=[],textures=[])},
                 'movies':{'CHAIN':{key:hashlib.sha256(original).hexdigest()}}}
            with patch('catalog.active',return_value=doc):
                with self.assertRaisesRegex(ValueError,'Audio format'):
                    rebuild.build('CHAIN',[root],root/'out',assets=root)
                self.assertFalse((root/'out').exists())
                self.assertEqual((root/key).read_bytes(),original)
                self.assertEqual(replacement.read_bytes(),pcm)
