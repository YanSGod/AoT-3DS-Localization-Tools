'use strict';
const $=id=>document.getElementById(id);
const titles={CHAIN:['The Last Wings of Mankind CHAIN','人类最后之翼 CHAIN'],MNZ:['Future Coordinates','未来的坐标'],JFS:['Escape from Certain Death','逃出死地']};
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

$('codeHelp').onclick=()=>{
 const area=$('explain');
 area.replaceChildren();
 const codes=[...new Set($('src').value.match(/\x1b.|%%|%(?:\d+\$)?[-+ #0-9.]*(?:ls|[sdifuxX])|\{[\w.]+\}|<\/?[\w]+[^>]*>|\\[A-Za-z]+\[\d+\]|\r\n|[\n\r\tｧ-ｴﾆ-ﾐ□●★※×]/gu)||[])];
 const notes={"%s": ["Text inserted at runtime, e.g. an item or character name.", "运行时填入文字，如道具名或人物名。"], "%ls": ["Wide text inserted at runtime, e.g. a player name. Keep the lowercase l.", "运行时插入宽字符串，如玩家名。保留小写字母 l。"], "%%": ["Displays a literal percent sign. Keep both characters.", "显示一个百分号。保留两个百分号。"], "%d": ["An integer supplied by the game, e.g. a count or duration.", "由游戏填入整数，例如数量或时间。"], "%f": ["Numeric format. Preserve all flags and digits.", "数值格式。保留所有标记和数字。"], "%i": ["An integer supplied by the game, e.g. a count or duration.", "由游戏填入整数，例如数量或时间。"], "%u": ["An integer supplied by the game, e.g. a count or duration.", "由游戏填入整数，例如数量或时间。"], "%x": ["Numeric format. Preserve all flags and digits.", "数值格式。保留所有标记和数字。"], "%X": ["Numeric format. Preserve all flags and digits.", "数值格式。保留所有标记和数字。"], "\u001bｲ": ["Start text color emphasis. Keep the invisible ESC byte.", "开始文字颜色强调。保留不可见的 ESC 控制符。"], "\u001bｳ": ["End text color emphasis. Keep the invisible ESC byte.", "结束文字颜色强调。保留不可见的 ESC 控制符。"], "\n": ["Line break. Preserve its position, including a final break.", "换行。留意句末换行，勿随意删行。"], "\r": ["Line break. Preserve its position, including a final break.", "换行。留意句末换行，勿随意删行。"], "\r\n": ["Line break. Preserve its position, including a final break.", "换行。留意句末换行，勿随意删行。"], "\t": ["Tab for alignment. Keep it intact.", "制表符，用于对齐，原样保留。"], "□": ["Visible symbol. Check its role in context, such as a bullet, marker or count.", "可见符号，结合上下文判断是项目符号、标记还是数量符号。"], "●": ["Visible symbol. Check its role in context, such as a bullet, marker or count.", "可见符号，结合上下文判断是项目符号、标记还是数量符号。"], "★": ["Visible symbol. Check its role in context, such as a bullet, marker or count.", "可见符号，结合上下文判断是项目符号、标记还是数量符号。"], "※": ["Visible symbol. Check its role in context, such as a bullet, marker or count.", "可见符号，结合上下文判断是项目符号、标记还是数量符号。"], "×": ["Visible symbol. Check its role in context, such as a bullet, marker or count.", "可见符号，结合上下文判断是项目符号、标记还是数量符号。"], "ｧ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｨ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｩ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｪ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｫ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｬ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｭ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｮ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｯ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｰ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｱ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｲ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｳ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ｴ": ["May represent a button or stick in a control hint. Keep the original symbol.", "在操作提示里可能代表按键或摇杆。原样保留。"], "ﾆ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾇ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾈ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾉ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾊ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾋ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾌ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾍ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾎ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾏ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "ﾐ": ["May mark a change of text style. Keep the symbol near the same phrase.", "可能用于切换文字样式，保留在对应词语旁。"], "%01d": ["Integer with at least 1 digits. 7 → 7.", "整数至少显示 1 位，不足补零。7 → 7。"], "%.1d": ["Integer with at least 1 digits. 7 → 7.", "整数至少显示 1 位，不足补零。7 → 7。"], "%0.1d": ["Integer with at least 1 digits. 7 → 7.", "整数至少显示 1 位，不足补零。7 → 7。"], "%1d": ["Integer, minimum field width 1. Spaces align columns.", "整数，字段最少占 1 位，不足用空格对齐。"], "%02d": ["Integer with at least 2 digits. 7 → 07.", "整数至少显示 2 位，不足补零。7 → 07。"], "%.2d": ["Integer with at least 2 digits. 7 → 07.", "整数至少显示 2 位，不足补零。7 → 07。"], "%0.2d": ["Integer with at least 2 digits. 7 → 07.", "整数至少显示 2 位，不足补零。7 → 07。"], "%2d": ["Integer, minimum field width 2. Spaces align columns.", "整数，字段最少占 2 位，不足用空格对齐。"], "%03d": ["Integer with at least 3 digits. 7 → 007.", "整数至少显示 3 位，不足补零。7 → 007。"], "%.3d": ["Integer with at least 3 digits. 7 → 007.", "整数至少显示 3 位，不足补零。7 → 007。"], "%0.3d": ["Integer with at least 3 digits. 7 → 007.", "整数至少显示 3 位，不足补零。7 → 007。"], "%3d": ["Integer, minimum field width 3. Spaces align columns.", "整数，字段最少占 3 位，不足用空格对齐。"], "%04d": ["Integer with at least 4 digits. 7 → 0007.", "整数至少显示 4 位，不足补零。7 → 0007。"], "%.4d": ["Integer with at least 4 digits. 7 → 0007.", "整数至少显示 4 位，不足补零。7 → 0007。"], "%0.4d": ["Integer with at least 4 digits. 7 → 0007.", "整数至少显示 4 位，不足补零。7 → 0007。"], "%4d": ["Integer, minimum field width 4. Spaces align columns.", "整数，字段最少占 4 位，不足用空格对齐。"], "%05d": ["Integer with at least 5 digits. 7 → 00007.", "整数至少显示 5 位，不足补零。7 → 00007。"], "%.5d": ["Integer with at least 5 digits. 7 → 00007.", "整数至少显示 5 位，不足补零。7 → 00007。"], "%0.5d": ["Integer with at least 5 digits. 7 → 00007.", "整数至少显示 5 位，不足补零。7 → 00007。"], "%5d": ["Integer, minimum field width 5. Spaces align columns.", "整数，字段最少占 5 位，不足用空格对齐。"], "%06d": ["Integer with at least 6 digits. 7 → 000007.", "整数至少显示 6 位，不足补零。7 → 000007。"], "%.6d": ["Integer with at least 6 digits. 7 → 000007.", "整数至少显示 6 位，不足补零。7 → 000007。"], "%0.6d": ["Integer with at least 6 digits. 7 → 000007.", "整数至少显示 6 位，不足补零。7 → 000007。"], "%6d": ["Integer, minimum field width 6. Spaces align columns.", "整数，字段最少占 6 位，不足用空格对齐。"], "%07d": ["Integer with at least 7 digits. 7 → 0000007.", "整数至少显示 7 位，不足补零。7 → 0000007。"], "%.7d": ["Integer with at least 7 digits. 7 → 0000007.", "整数至少显示 7 位，不足补零。7 → 0000007。"], "%0.7d": ["Integer with at least 7 digits. 7 → 0000007.", "整数至少显示 7 位，不足补零。7 → 0000007。"], "%7d": ["Integer, minimum field width 7. Spaces align columns.", "整数，字段最少占 7 位，不足用空格对齐。"], "%08d": ["Integer with at least 8 digits. 7 → 00000007.", "整数至少显示 8 位，不足补零。7 → 00000007。"], "%.8d": ["Integer with at least 8 digits. 7 → 00000007.", "整数至少显示 8 位，不足补零。7 → 00000007。"], "%0.8d": ["Integer with at least 8 digits. 7 → 00000007.", "整数至少显示 8 位，不足补零。7 → 00000007。"], "%8d": ["Integer, minimum field width 8. Spaces align columns.", "整数，字段最少占 8 位，不足用空格对齐。"], "%09d": ["Integer with at least 9 digits. 7 → 000000007.", "整数至少显示 9 位，不足补零。7 → 000000007。"], "%.9d": ["Integer with at least 9 digits. 7 → 000000007.", "整数至少显示 9 位，不足补零。7 → 000000007。"], "%0.9d": ["Integer with at least 9 digits. 7 → 000000007.", "整数至少显示 9 位，不足补零。7 → 000000007。"], "%9d": ["Integer, minimum field width 9. Spaces align columns.", "整数，字段最少占 9 位，不足用空格对齐。"], "%010d": ["Integer with at least 10 digits. 7 → 0000000007.", "整数至少显示 10 位，不足补零。7 → 0000000007。"], "%.10d": ["Integer with at least 10 digits. 7 → 0000000007.", "整数至少显示 10 位，不足补零。7 → 0000000007。"], "%0.10d": ["Integer with at least 10 digits. 7 → 0000000007.", "整数至少显示 10 位，不足补零。7 → 0000000007。"], "%10d": ["Integer, minimum field width 10. Spaces align columns.", "整数，字段最少占 10 位，不足用空格对齐。"], "%011d": ["Integer with at least 11 digits. 7 → 00000000007.", "整数至少显示 11 位，不足补零。7 → 00000000007。"], "%.11d": ["Integer with at least 11 digits. 7 → 00000000007.", "整数至少显示 11 位，不足补零。7 → 00000000007。"], "%0.11d": ["Integer with at least 11 digits. 7 → 00000000007.", "整数至少显示 11 位，不足补零。7 → 00000000007。"], "%11d": ["Integer, minimum field width 11. Spaces align columns.", "整数，字段最少占 11 位，不足用空格对齐。"], "%012d": ["Integer with at least 12 digits. 7 → 000000000007.", "整数至少显示 12 位，不足补零。7 → 000000000007。"], "%.12d": ["Integer with at least 12 digits. 7 → 000000000007.", "整数至少显示 12 位，不足补零。7 → 000000000007。"], "%0.12d": ["Integer with at least 12 digits. 7 → 000000000007.", "整数至少显示 12 位，不足补零。7 → 000000000007。"], "%12d": ["Integer, minimum field width 12. Spaces align columns.", "整数，字段最少占 12 位，不足用空格对齐。"]};
 const tip=document.createElement('p');
 tip.textContent=codes.length?t('Select a symbol to insert it at the cursor. Keep the original order and count.','点击符号插入译文光标处。请保留原顺序和数量。'):t('No special characters detected in this entry.','这条原文中没有识别到特殊字符。');
 area.append(tip);
 for(const code of codes){
  const row=document.createElement('p'),btn=document.createElement('button');
  btn.textContent=code.replace('\x1b','ESC ').replace('\r','\\r').replace('\n','\\n').replace('\t','\\t');
  btn.onclick=()=>{
   const dest=$('dst');
   dest.setRangeText(code,dest.selectionStart,dest.selectionEnd,'end');
   dest.dispatchEvent(new Event('input'));$('codeDialog').close();dest.focus();
  };
  row.append(btn,document.createTextNode('  '+(notes[code]?.[+zh]||t('Preserve the exact code.','原样保留此控制标记。'))));area.append(row);
 }
 $('codeDialog').showModal();
};
