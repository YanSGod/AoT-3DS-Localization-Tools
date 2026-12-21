'use strict';
const defaults=[
'Read all rows before translating. Treat nearby lines as hints only. Branches may differ. Keep speaker relationships, register, suspense, pauses and emotional changes. Match choices to their replies.',
'Use concise menu labels. Keep controls, actions and consequences consistent with help text. Preserve clue logic, symbols, numerals and negation. Translate confirmed image text only. Fit its available space.',
'Read the target alone for fluency, then check against the source for omissions, names, titles, perspective, numbers and conditions. Avoid global substitutions. Never invent a speaker.'
].join('\n');
const panelRules=document.createElement('details');
panelRules.innerHTML='<summary>Translation rules / 翻译规则</summary><div class="bar"><input id="preset" value="Default" list="presets"><datalist id="presets"></datalist><button id="storeRule">Save / 保存</button><button id="loadRule">Load / 读取</button><button id="resetRule">Reset / 恢复默认</button><button id="exportRule">Export / 导出</button><button id="importRule">Import / 导入</button><input type="file" hidden id="ruleFile" accept=".json"></div><textarea rows="7" id="instructions" style="min-height:155px"></textarea><div class="bar">Context per side / 前后各取 <input type="number" id="radius" value="2" min="0" max="6"><button id="seeAI">Preview request / 预览请求</button></div><pre id="requestView" style="white-space:pre-wrap;max-height:210px;overflow:auto"></pre>';
$('batchTitle').after(panelRules);
const profile=()=>({rules:$('instructions').value,radius:Math.max(0,Math.min(6,Math.floor(+$('radius').value||0)))});
function applyRule(x){
 if(typeof x?.rules!=='string'||!Number.isInteger(x.radius)||x.radius<0||x.radius>6)throw Error('Invalid profile / 无效规则');
 $('instructions').value=x.rules;$('radius').value=x.radius;
}
function profileList(){
 const list=JSON.parse(localStorage.getItem('aot.rules')||'{}');
 $('presets').replaceChildren(...Object.keys(list).map(n=>new Option(n,n)));
 return list;
}
$('resetRule').onclick=()=>applyRule({rules:defaults,radius:2});
$('resetRule').click();
$('storeRule').onclick=()=>{try{
 const name=$('preset').value;
 localStorage.setItem('aot.rules',JSON.stringify({...profileList(),[name]:profile()}));
 localStorage.setItem('aot.active',name);profileList();
}catch(e){failure(e)}};
$('loadRule').onclick=()=>{try{applyRule(profileList()[$('preset').value])}catch(e){failure(e)}};
try{const name=localStorage.getItem('aot.active');if(name&&profileList()[name]){$('preset').value=name;$('loadRule').click()}}catch{}
$('exportRule').onclick=()=>downloadRows('rules.json',profile());
$('importRule').onclick=()=>$('ruleFile').click();
$('ruleFile').onchange=async e=>{try{applyRule(JSON.parse(await e.target.files[0].text()))}catch(err){failure(err)}finally{e.target.value=''}};
function aiRequest(){
 const {rules,radius}=profile();
 const pending=untranslated().map(item=>{
  const i=rows.findIndex(x=>x.id===item.id),r=rows[i];
  const result={...item,kind:r.kind};
  if(radius&&r.kind==='story'){
   const nearby=group=>group.filter(x=>x.kind==='story'&&x.id.split('_')[0]===r.id.split('_')[0]).map(x=>x.src);
   result.before=nearby(rows.slice(Math.max(0,i-radius),i));result.after=nearby(rows.slice(i+1,i+radius+1));
  }
  return result;
 });
 return {language:$('language').value,model:$('model').value,rules,rows:pending};
}
$('seeAI').onclick=()=>{try{$('requestView').textContent=JSON.stringify(aiRequest(),null,2)}catch(e){failure(e)}};
