'use strict';
const $=id=>document.getElementById(id);
const titles={CHAIN:['Humanity in Chains','人类最后之翼 CHAIN'],MNZ:['Future Coordinates','未来的坐标'],JFS:['Escape from Certain Death','死地逃生']};
const groups={extra:['Extra text','补充文字'],all:['Main entries','主要内容'],fragments:['Other script fragments','其他脚本短串'],events:['Event identifiers','事件标识'],story:['Story','剧情'],system:['System & dialogue','系统与对话'],album:['Extras','特典与选项'],dlc:['DLC','追加内容'],program:['Program','程序'],credits:['Credits','片尾'],texture:['Textures','贴图']};
let zh=false, game='', rows=[], view=[], pos=0, dirty=false;
const edits=new Map(), t=(a,b)=>zh?b:a;
const key=r=>game+'/'+r.id;
const draft=r=>edits.get(key(r))||{};
const original=r=>r.image?(draft(r).src??window.ocr[key(r)]??''):r.src;
function options(id,items){
 const node=$(id), selected=node.value;
 node.replaceChildren(...items.map(([k,v])=>new Option(v[+zh],k)));
 if(items.some(([k])=>k===selected))node.value=selected;
}
function loadGame(){
 game=$('game').value;document.body.dataset.game=game;
 rows=(library[game]||[]).filter(r=>r.image||r.src.trim()).sort((a,b)=>Number(!!a.image)-Number(!!b.image)||(b.priority||0)-(a.priority||0));
 options('kind',Object.entries(groups).filter(([k])=>k==='all'||rows.some(r=>r.kind===k)));
 search();
}
function labels(){
 $('lang').textContent=t('简体中文','English');
 $('open').textContent=t('Load draft','加载译稿');
 $('save').textContent=t('Export draft','导出译稿');
 $('find').placeholder=t('Search Japanese, draft or ID','搜索日文、译文或编号');
 $('confirm').textContent=t('Accept transcription','确认原图文字');
 $('target').textContent=t('Translation','译文');
 $('qa').textContent=t('Script QA','译稿检查');
 options('game',Object.entries(titles).filter(([g])=>!Object.keys(library).length||library[g]));
 options('filter',[['all',['Any status','所有状态']],['todo',['Untranslated','未填写']],['done',['Translated','已填写']],['ocr',['OCR suggestions','贴图识别候选']],['manual',['Needs transcription','贴图待录入']]]);
 loadGame();
}
function search(){
 const query=$('find').value.toLowerCase(), mode=$('filter').value, group=$('kind').value;
 view=rows.filter(r=>(group==='all'?!['events','fragments'].includes(r.kind):group===r.kind)&&(mode==='ocr'?r.image&&window.ocr[key(r)]&&draft(r).src==null:mode==='manual'?r.image&&!original(r):mode==='all'||Boolean(draft(r).dst?.trim())===(mode==='done'))&&
 (!query||[r.id,original(r),draft(r).dst||''].some(s=>s.toLowerCase().includes(query))));
 pos=0;render();
}
function render(){
 const start=Math.floor(pos/40)*40;
 $('message').textContent=rows.length?'':t('Run extract.py for this game, then reload. See README.md.','请按中文说明运行 extract.py 生成本作原文库，再刷新页面。');
 $('count').textContent=view.length+' / '+rows.length+t(' entries',' 条记录');
 $('page').textContent=(view.length?1+start/40:0)+' / '+Math.ceil(view.length/40);
 $('prev').disabled=start===0;$('next').disabled=start+40>=view.length;
 $('list').replaceChildren(...view.slice(start,start+40).map((r,i)=>{
  const b=document.createElement('button');
  b.textContent=(draft(r).dst?'✓ ':'')+(original(r).trim()||r.id);
  b.className=start+i===pos?'active':'';
  b.onclick=()=>{pos=start+i;render()};return b;
 }));
 $('list').querySelector('.active')?.scrollIntoView({block:'nearest'});
 const r=view[pos];$('editor').hidden=!r;
 if(!r)return;
 $('loc').textContent=groups[r.kind][+zh]+' / '+r.id+(r.offset!=null?' / 0x'+r.offset.toString(16):'');
 $('frame').hidden=!r.image;$('confirm').hidden=!r.image;
 if(r.image)$('img').src=r.image;
 $('source').textContent=r.image?(draft(r).src!=null?t('Transcription','人工录入'):window.ocr[key(r)]?t('OCR · verify against image','识别候选 · 请核对原图'):t('Transcribe Japanese from image','日文原图录入')):t('Japanese','日文原文');
 $('src').readOnly=!r.image;$('src').value=original(r);$('dst').value=draft(r).dst||'';
 $('back').disabled=!pos;$('forward').disabled=pos+1>=view.length;
 $('status').textContent=t('Ctrl + Enter · next row. Export to keep your work.','Ctrl + Enter 下一条，导出译稿后再关闭。');
}
function step(n){pos=Math.max(0,Math.min(view.length-1,pos+n));render();$('dst').focus()}
$('back').onclick=()=>step(-1);$('forward').onclick=()=>step(1);
$('prev').onclick=()=>step(-40);$('next').onclick=()=>step(40-pos%40);
$('dst').onkeydown=e=>{if(e.ctrlKey&&e.key==='Enter'){e.preventDefault();step(1)}};
$('game').onchange=loadGame;$('find').oninput=search;$('filter').onchange=$('kind').onchange=search;
$('lang').onclick=()=>{zh=!zh;labels()};
$('src').oninput=$('dst').oninput=e=>{
 const r=view[pos],v={...draft(r),dst:$('dst').value};
 if(e.target===$('src'))v.src=$('src').value;
 edits.set(key(r),v);dirty=true;
 $('status').textContent=t('Unsaved · export before closing','尚未保存 · 关闭前请导出');
};
$('confirm').onclick=()=>{if($('src').value.trim()){$('src').dispatchEvent(new Event('input'));render()}};
window.onbeforeunload=e=>{if(dirty){e.preventDefault();e.returnValue=true}};
$('save').onclick=()=>{
 const result=[];
 for(const [g,items] of Object.entries(library))for(const r of items){
  const v=edits.get(g+'/'+r.id);
  if(v)result.push({game:g,id:r.id,src:v.src??r.src,dst:v.dst,transcribed:v.src!=null});
 }
 if(!result.length){$('message').textContent=t('No edits to export.','还没有编辑记录。');return}
 const a=document.createElement('a');a.download='script-draft.json';
 a.href=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);dirty=false;
};
$('open').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
 try{
  const file=e.target.files[0];if(!file)return;
  const records=JSON.parse((await file.text()).replace(/^\uFEFF/,''));
  if(!Array.isArray(records))throw Error();
  const lookup=new Map(), incoming=new Map();
  for(const [g,items] of Object.entries(library))for(const r of items)lookup.set(g+'/'+r.id,r);
  for(const v of records){
   const k=v.game+'/'+v.id,r=lookup.get(k);
   if(!r||incoming.has(k)||typeof v.dst!=='string'||typeof v.src!=='string'||(!r.image&&r.src!==v.src))throw Error();
   incoming.set(k,r.image&&v.transcribed?{dst:v.dst,src:v.src}:{dst:v.dst});
  }
  if([...incoming.keys()].some(k=>edits.has(k))&&!confirm(t('Replace overlapping rows?','覆盖编号相同的在编条目？')))return;
  incoming.forEach((v,k)=>edits.set(k,v));search();
 }catch{$('message').textContent=t('Draft format or source mismatch.','译稿格式或原文不匹配。')}
 finally{e.target.value=''}
};
labels();
