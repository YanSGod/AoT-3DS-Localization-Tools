'use strict';
const category={candidate:['Candidate','独立候选'],current:['Workspace','在编字幕'],transcript:['Listening notes','中日听写初稿'],user:['Imported','已导入']};
let clip='';
const selectedMovie=new Map(),selectedTrack=new Map();
function movieLabel(path){
 return path+'  ·  '+(tracks[game+'/'+path]?.length||0);
}
function trackLabel(track){
 return (track.unsaved?'* ':'')+category[track.kind][+zh]+' · '+track.count+' · '+track.name;
}
function countCues(text){
 return text.match(/^[ \t]*\d{1,3}:[0-5]\d:[0-5]\d[.,]\d{3}[ \t]*-->/gm)?.length||0;
}
function updateTrackLabel(track){
 const option=$('track').selectedOptions[0];
 option.textContent=trackLabel(track);
}
function movieList(){
 const paths=Object.keys(movieMap[game]||{});
 $('movie').replaceChildren(...paths.map(path=>new Option(movieLabel(path),path)));
 if(paths.includes(selectedMovie.get(game)))$('movie').value=selectedMovie.get(game);
 $('movie').disabled=$('newSrt').disabled=$('readSrt').disabled=!paths.length;
 $('videoTitle').textContent=t('Movies & subtitle tracks','视频与字幕轨')+' · '+paths.length;
 $('readSrt').textContent=t('Import SRT','导入 SRT');
 $('writeSrt').textContent=t('Save SRT','导出 SRT');
 $('newSrt').textContent=t('New track','新建字幕轨');
 $('movieHelp').textContent=t('Export each edited track (*) before closing. Listening notes are read-only.','星号表示字幕轨有改动，请逐轨导出后再关闭。听写初稿只读。');
 showMovie();
}
function showMovie(){
 const path=$('movie').value;
 selectedMovie.set(game,path);
 clip=path?game+'/'+path:'';
 const choices=tracks[clip]||[];
 $('track').replaceChildren(...choices.map((v,i)=>{
  v.count??=v.text==null?v.cues.length:countCues(v.text);
  return new Option(trackLabel(v),i);
 }));
 if(choices.length)$('track').selectedIndex=selectedTrack.get(clip)||0;
 $('track').disabled=!choices.length;
 showTrack();
}
function showTrack(){
 const r=tracks[clip]?.[+$('track').value];
 if(r)selectedTrack.set(clip,$('track').selectedIndex);
 $('srt').value=r?(r.text??r.cues.map(([time,text],i)=>(i+1)+'\n'+time+'\n'+text).join('\n\n')):'';
 $('srt').readOnly=!r||r.kind==='transcript';
 $('writeSrt').disabled=$('srt').readOnly;
 $('videoInfo').textContent=clip?clip+' · '+movieMap[game][$('movie').value].slice(0,16):t('No movies in this project.','当前工程没有视频。');
}
function importTrack(text,name){
 if(!clip)return;
 if(!tracks[clip])tracks[clip]=[];
 tracks[clip].push({kind:'user',name,text});
 $('movie').selectedOptions[0].textContent=movieLabel($('movie').value);
 selectedTrack.set(clip,tracks[clip].length-1);
 showMovie();
}
$('movie').onchange=showMovie;$('track').onchange=showTrack;
$('newSrt').onclick=()=>importTrack('1\n00:00:00,000 --> 00:00:01,000\n','SRT');
$('readSrt').onclick=()=>$('srtFile').click();
$('srtFile').onchange=async e=>{
 const file=e.target.files[0],id=clip;
 if(!file)return;
 try{
  if(file.size>8*1024*1024){
   $('videoInfo').textContent=t('SRT files must be 8 MiB or smaller.','SRT 文件不能超过 8 MiB。');
   return;
  }
  const bytes=new Uint8Array(await file.arrayBuffer());
  const encoding=bytes[0]===255&&bytes[1]===254?'utf-16le':bytes[0]===254&&bytes[1]===255?'utf-16be':'utf-8';
  const text=new TextDecoder(encoding,{fatal:true}).decode(bytes);
  if(text.includes('\0')||!text.trim())throw Error('Invalid SRT');
  if(id===clip)importTrack(text,file.name);
 }catch{
  if(id===clip)$('videoInfo').textContent=t('Check that your SRT contains text in UTF-8 or UTF-16 with a BOM.','请确认 SRT 有正文，编码为 UTF-8 或带 BOM 的 UTF-16。');
 }finally{e.target.value=''}
};
$('srt').oninput=()=>{
 const r=tracks[clip][+$('track').value];r.text=$('srt').value;r.unsaved=true;
 r.count=countCues(r.text);
 updateTrackLabel(r);
};
$('writeSrt').onclick=()=>{
 const list=$('srt').value.trim().split(/\n(?:[ \t]*\n)+/);
 const output=[];
 let last=0;
 for(const [index,block] of list.entries()){
  const lines=block.split('\n');
  const number=/^\d+$/.test(lines[0].trim())?lines.shift().trim():String(index+1);
  const m=lines.shift()?.trim().match(/^(\d{1,3}):([0-5]\d):([0-5]\d)[,.](\d{3})[ \t]*-->[ \t]*(\d{1,3}):([0-5]\d):([0-5]\d)[,.](\d{3})$/);
  const time=i=>Number(m[i])*3600000+Number(m[i+1])*60000+Number(m[i+2])*1000+Number(m[i+3]);
  if(!m||!lines.join('').trim()||countCues(lines.join('\n'))||time(1)<last||time(5)<=time(1)){
   $('videoInfo').textContent=t('Check timing, text and blank lines at cue ','请检查时间轴、正文及分隔空行，字幕序号 ')+number;return;
  }
  const stamp=i=>m[i].padStart(2,'0')+':'+m[i+1]+':'+m[i+2]+','+m[i+3];
  output.push([number,stamp(1)+' --> '+stamp(5),...lines].join('\n'));
  last=time(1);
 }
 const a=document.createElement('a');
 a.download=clip.replaceAll('/','-')+'.srt';
 a.href=URL.createObjectURL(new Blob([output.join('\n\n')+'\n'],{type:'text/plain;charset=utf-8'}));a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),2000);
 const r=tracks[clip][+$('track').value];r.unsaved=false;
 updateTrackLabel(r);
 $('videoInfo').textContent=t('Exported cues · ','已导出字幕条数 · ')+output.length;
};
window.addEventListener('beforeunload',e=>{
 if(Object.values(tracks).some(a=>a.some(r=>r.unsaved))){e.preventDefault();e.returnValue=true}
});
$('game').addEventListener('change',movieList);
$('lang').addEventListener('click',movieList);
movieList();
