'use strict';
const category={candidate:['Candidate','独立候选'],current:['Workspace','在编字幕'],transcript:['Listening notes','中日听写初稿'],user:['Imported','已导入']};
let clip='',trackNo=0;
function movieList(){
 const paths=Object.keys(movieMap[game]);
 $('movie').replaceChildren(...paths.map(path=>new Option(path+'  ·  '+(tracks[game+'/'+path]?.length||0),path)));
 $('videoTitle').textContent=t('Movies & subtitle tracks','视频与字幕轨')+' · '+paths.length;
 $('readSrt').textContent=t('Import SRT','导入 SRT');
 $('writeSrt').textContent=t('Save SRT','导出 SRT');
 $('newSrt').textContent=t('New track','新建字幕轨');
 $('movieHelp').textContent=t('Tracks stay separate. Export your edits before closing. Listening notes are reference only.','在编、候选与听写分开保留。关闭前请导出修改。听写初稿只读。');
 showMovie();
}
function showMovie(){
 clip=game+'/'+$('movie').value;
 const choices=tracks[clip]||[];
 $('track').replaceChildren(...choices.map((v,i)=>new Option(category[v.kind][+zh]+' · '+v.cues.length+' · '+v.name,i)));
 $('track').disabled=!choices.length;
 showTrack();
}
function showTrack(){
 const r=tracks[clip]?.[+$('track').value];
 $('srt').value=r?(r.text??r.cues.map(([time,text],i)=>(i+1)+'\n'+time+'\n'+text).join('\n\n')):'';
 $('srt').readOnly=!r||r.kind==='transcript';
 $('writeSrt').disabled=$('srt').readOnly;
 $('videoInfo').textContent=clip+' · '+(movieMap[game][$('movie').value]||'').slice(0,16);
}
function importTrack(text,name){
 if(!tracks[clip])tracks[clip]=[];
 tracks[clip].push({kind:'user',name,text,cues:[]});
 showMovie();$('track').selectedIndex=tracks[clip].length-1;showTrack();
}
$('movie').onchange=showMovie;$('track').onchange=showTrack;
$('newSrt').onclick=()=>importTrack('1\n00:00:00,000 --> 00:00:01,000\n','SRT');
$('readSrt').onclick=()=>$('srtFile').click();
$('srtFile').onchange=async e=>{
 const file=e.target.files[0],id=clip;
 if(!file)return;
 const text=await file.text();if(id===clip)importTrack(text,file.name);
 e.target.value='';
};
$('srt').oninput=()=>{
 const r=tracks[clip][+$('track').value];r.text=$('srt').value;r.unsaved=true;
};
$('writeSrt').onclick=()=>{
 const text=$('srt').value.trim();
 const list=text.split(/\r?\n\s*\r?\n/);
 let last=0;
 for(const block of list){
  const lines=block.split(/\r?\n/);
  const m=lines[1]?.match(/^(\d\d):([0-5]\d):([0-5]\d),(\d{3}) --> (\d\d):([0-5]\d):([0-5]\d),(\d{3})$/);
  const time=i=>Number(m[i])*3600000+Number(m[i+1])*60000+Number(m[i+2])*1000+Number(m[i+3]);
  if(!m||!/^\d+$/.test(lines[0])||!lines.slice(2).join('').trim()||time(1)<last||time(5)<=time(1)){
   $('videoInfo').textContent=t('Check timing or text · ','请检查时间轴和正文 · ')+lines[0];return;
  }
  last=time(1);
 }
 const a=document.createElement('a');
 a.download=clip.replaceAll('/','-')+'.srt';
 a.href=URL.createObjectURL(new Blob([text+'\n'],{type:'text/plain;charset=utf-8'}));a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),2000);
 tracks[clip][+$('track').value].unsaved=false;
};
window.addEventListener('beforeunload',e=>{
 if(Object.values(tracks).some(a=>a.some(r=>r.unsaved))){e.preventDefault();e.returnValue=true}
});
$('game').addEventListener('change',movieList);
$('lang').addEventListener('click',movieList);
movieList();
