'use strict';
function readBatch(raw) {
  let s=raw.replace(/^\uFEFF/,'').trimStart().replace(/^\x60{3}(?:json)?\s*/i,'').replace(/\s*\x60{3}\s*$/,'');
  let input;
  if(/^[\[{]/.test(s)){
    try{input=JSON.parse(s)}
    catch{input=s.trim().split(/\r?\n/).map(line=>JSON.parse(line))}
    if(!Array.isArray(input))input=input.strings??input.rows??input.translations??[input];
  }else{
    const sep=s.split(/\r?\n/)[0].includes('\t')?'\t':',';
    const lines=[];let row=[],field='',quoted=false;
    for(let i=0;i<=s.length;i++){
      const c=s[i]??'\n';
      if(c==='"'){
        if(quoted&&s[i+1]==='"'){field+='"';i++}
        else if(quoted||!field)quoted=!quoted;
        else field+=c;
      }else if(!quoted&&(c===sep||c==='\n'||c==='\r')){
        row.push(field);field='';
        if(c!==sep){if(row.some(Boolean))lines.push(row);row=[];if(c==='\r'&&s[i+1]==='\n')i++}
      }else field+=c;
    }
    if(quoted||!lines.length)throw Error('CSV');
    const keys=lines.shift().map(k=>k.trim().toLowerCase());
    if(new Set(keys).size!==keys.length)throw Error('Headers');
    input=lines.map(line=>{
      if(line.length!==keys.length)throw Error('Columns');
      return Object.fromEntries(keys.map((k,i)=>[k,line[i]]));
    });
  }
  if(!Array.isArray(input)||!input.length)throw Error('Rows');
  return input.map(v=>{
    const dst=v.dst??v.translation??v.target??v['译文']??v['简中']??v['中文'];
    const src=v.src??v.source??v['原文']??v['日文'];
    const id=v.id??v.ID??v['编号'];
    if(typeof dst!=='string'||(src!=null&&typeof src!=='string')||
      (id!=null&&!['string','number'].includes(typeof id)))throw Error('Record');
    return {game:String(v.game??v['作品']??'').trim().toUpperCase(),id:String(id??'').trim(),src,dst};
  });
}
function matchBatch(input, rows, game, check, allowed=null){
  const ids=new Map(),sources=new Map(), repeated=new Map();
  const norm=s=>s.replace(/\r\n?/g,'\n');
  for(const r of rows){
    ids.set(r.id,r);
    if(!r.src.trim())continue;
    const Japanese=norm(r.src);
    sources.set(Japanese,sources.has(Japanese)?null:r);
  }
  const report=input.map((v,i)=>{
    const x={...v,row:i+1};
    const fail=status=>({...x,status});
    if(v.game&&v.game!==game)return fail('game');
    if(!v.dst.trim())return fail('empty');
    let r;
    if(v.id){
      r=ids.get(v.id);
      if(!r)return fail('unknown');
      if(v.src!=null&&norm(v.src)!==norm(r.src))return fail('changed');
    }else{
      if(!v.src?.trim())return fail('unknown');
      r=sources.get(norm(v.src));
      if(r===null)return fail('ambiguous');
      if(!r)return fail('unknown');
    }
    if(!r.src.trim()||(allowed&&!allowed.has(r.id)))return fail('unknown');
    x.id=r.id;x.src=r.src;
    repeated.set(r.id,(repeated.get(r.id)||0)+1);
    if(r.dst?.trim())return fail('filled');
    const codes=check([{src:r.src,dst:v.dst}])[0]?.issues||[];
    if(codes.includes('tokens'))return fail('tokens');
    x.hints=codes;
    return fail('ready');
  });
  for(const x of report)if(x.status==='ready'&&repeated.get(x.id)>1)x.status='duplicate';
  return report;
}
if(typeof module!=='undefined')module.exports={readBatch,matchBatch};
