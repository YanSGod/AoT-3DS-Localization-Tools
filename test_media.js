'use strict';
// No project, game data or browser dependencies.
const assert=require('node:assert/strict');
const {test}=require('node:test');
const source=require('node:fs').readFileSync(require.resolve('./media.js'),'utf8');
function studio(){
 const controls={},downloads=[];
 class Option {
  constructor(label,value){this.textContent=label;this.value=String(value)}
 }
 class Select {
  replaceChildren(...items){this.options=items;this.selectedIndex=items.length?0:-1}
  get selectedOptions(){return [this.options[this.selectedIndex]]}
  get value(){return this.selectedOptions[0]?.value||''}
  set value(value){this.selectedIndex=this.options.findIndex(o=>o.value===value)}
 }
 controls.movie=new Select();
 controls.track=new Select();
 const $=id=>controls[id]??={addEventListener(){}};
 const ctx={game:'CHAIN',zh:false,tracks:{},movieMap:{CHAIN:{first:'aa',second:'bb'},MNZ:{}},
  $,Option,TextDecoder,Blob,t:(en,zh)=>ctx.zh?zh:en,window:{addEventListener(){}},
  document:{createElement(){return {click(){downloads.push(this.href)}}}},
  URL:{createObjectURL:blob=>blob},setTimeout(){}};
 require('node:vm').runInNewContext(source,ctx);
 const read=bytes=>$('srtFile').onchange({target:{files:[{name:'sub.srt',size:bytes.length,arrayBuffer:async()=>bytes}]}});
 const edit=text=>{$('srt').value=text;$('srt').oninput()};
 return {$,ctx,read,edit,downloads};
}
const cue='00:00:00,300 --> 00:00:01,000\n一\nTwo';
test('importing a second track updates counts and keeps the selection when switching languages and clips',async()=>{
 const {$,ctx,read,edit}=studio();
 $('movie').value='second';$('movie').onchange();
 $('newSrt').onclick();
 await read(Buffer.from('\ufeff1\n'+cue,'utf16le'));
 assert.equal($('srt').value,'1\n'+cue);
 assert.match($('movie').selectedOptions[0].textContent,/·  2$/);
 edit('1\n'+cue+'\n\n2\n'+cue);
 ctx.zh=true;ctx.movieList();
 assert.equal($('movie').value,'second');
 assert.equal($('track').selectedIndex,1);
 assert.match($('track').selectedOptions[0].textContent,/^\* 已导入 · 2 ·/);
 $('movie').value='first';$('movie').onchange();
 $('movie').value='second';$('movie').onchange();
 assert.equal($('track').selectedIndex,1);
 assert.equal($('srt').value,'1\n'+cue+'\n\n2\n'+cue);
});
test('export normalizes optional numbers and dot timestamps while preserving simultaneous lines',async()=>{
 const {$,read,downloads}=studio();
 await read(Buffer.from('0:00:00.300-->0:00:01.000\n一\nTwo\n\n'+cue));
 $('writeSrt').onclick();
 assert.equal(await downloads[0].text(),'1\n'+cue+'\n\n2\n'+cue+'\n');
});
test('bad file encodings and invalid timing never overwrite an edited track',async()=>{
 const {$,read,edit,downloads}=studio();
 $('newSrt').onclick();
 edit('1\n'+cue);
 await read(Buffer.from([255,0,255]));
 assert.equal($('track').options.length,1);
 assert.equal($('srt').value,'1\n'+cue);
 for(const text of ['','1','1\n'+cue+'\n2\n'+cue,cue.replace('01,000','00,300'),cue+'\n\n'+cue.replace('00,300','00,100')]){
  edit(text);$('writeSrt').onclick();
  assert.match($('videoInfo').textContent,/Check timing/);
  assert.match($('track').selectedOptions[0].textContent,/^\* /);
 }
 assert.equal(downloads.length,0);
});
test('a project without movies has no placeholder track',()=>{
 const {$,ctx}=studio();
 ctx.game='MNZ';ctx.movieList();
 assert($('newSrt').disabled&&$('readSrt').disabled&&$('writeSrt').disabled);
 $('newSrt').onclick();
 assert.deepEqual(Object.keys(ctx.tracks),[]);
});
