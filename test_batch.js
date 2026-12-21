'use strict';
const {readBatch,matchBatch}=require('./match.js');
const assert=require('node:assert/strict');
const qa=require('./check.js');
const rows=[{id:'a',src:'一'},{id:'b',src:'二'},{id:'c',src:'二'},
 {id:'d',src:'%s'},{id:'e',src:'五',dst:'old'}];
const flags=s=>matchBatch(readBatch(s),rows,'CHAIN',qa).map(r=>r.status);
assert.deepEqual(flags('原文,译文\n一,"one, 1"\n二,two\n五,five'),['ready','ambiguous','filled']);
assert.deepEqual(flags('id\tdst\nc\tsecond\nd\tmissing'),['ready','tokens']);
assert.deepEqual(flags('id,src,dst\na,二,one\nb,二,B\nb,二,B2'),['changed','duplicate','duplicate']);
assert.deepEqual(flags('[{"game":"JFS","id":"a","dst":"1"},{"src":"一","dst":""}]'),['game','empty']);
assert.deepEqual(flags('{"src":"unknown","dst":"1"}\n{"id":"b","dst":"2"}'),['unknown','ready']);
assert.equal(readBatch('src,dst\n"a\nb","c""d"')[0].dst,'c"d');
assert.throws(()=>readBatch('src,dst\na,"broken'));
console.log('7 batch tests passed');
