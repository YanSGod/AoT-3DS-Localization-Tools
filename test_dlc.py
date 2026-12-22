"""Synthetic DLC regression tests. No Japanese assets required."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import dlc
import rebuild
from extract import part

class EpisodeTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        folder=self.root/'aoc_001'
        folder.mkdir()
        for i in range(4):
            blob=bytes([4,2,0,65,0]) if i==3 else b'preserved'
            (folder/f'{i:04}_0000000{i}.bin').write_bytes(blob)
        data=bytearray(4208)
        data[208]=65
        (self.root/dlc.MENU).write_bytes(data)
        self.title=dlc.MENU+':208'
        self.story='aoc_001.bin#3:3'
        digest=hashlib.sha256(b'A').hexdigest()
        self.fixed=[[dlc.MENU,208,1,'utf8','dlc',digest],['aoc_001.bin#3',3,1,'cp932','dlc',digest]]
        self.out=self.root/'output'

    def build(self,edits):
        draft=self.root/'draft.json'
        draft.write_text(json.dumps([dict(game='JFS',id=k,src='A',dst=v) for k,v in edits.items()]))
        index=dict(fixed=self.fixed,scripts=[],tables=[])
        with patch('catalog.active',return_value={'games':{'JFS':index},'movies':{'JFS':{}}}):
            return rebuild.build('JFS',[self.root],self.out,draft)

    def test_linked_title(self):
        result=self.build({self.story:'Long title'})/dlc.TITLE/'romfs'
        self.assertEqual((result/dlc.MENU).read_bytes()[208:219],b'Long title'+bytes(1))
        archive=(result/'aoc_001.bin').read_bytes()
        self.assertEqual(part(archive,3)[3:-1],b'Long title')
        self.assertEqual(part(archive,0),b'preserved')
        self.assertEqual((self.root/dlc.MENU).read_bytes()[208],65)

    def test_reject(self):
        for edits in ({self.title:'a',self.story:'b'},{self.title:'x'*64}):
            with self.assertRaises(ValueError):self.build(edits)
            self.assertFalse(self.out.exists())
        for call in dlc.CALLS:self.assertFalse(dlc.writable(call))
        self.assertFalse(dlc.writable(('aoc_009.bin#1',3)))
        self.assertFalse(dlc.writable((dlc.MENU,1808)))

