'use strict';
const $=s=>document.querySelector(s),msg=s=>$('#status').textContent=s;
const files=new Map(),nativeFetch=window.fetch.bind(window);
window.fetch=async (input,options)=>{
 let url=new URL(typeof input==='string'?input:input.url||input,location.href);
 let key=decodeURIComponent(url.pathname).replaceAll('\\','/').split('/').pop();
 let path=decodeURIComponent(url.pathname).match(/(?:^|\/)((?:img|res|content)\/.*)$/i);
 if(path)key=path[1];
 if(files.has(key.toLowerCase()))return new Response(files.get(key.toLowerCase()),{headers:{'Content-Type':files.get(key.toLowerCase()).type}});
 if(Object.hasOwn(bundles,key)){
   let [type,data]=bundles[key], raw=atob(data),b=new Uint8Array(raw.length);
   for(let i=0;i<raw.length;i++)b[i]=raw.charCodeAt(i);
   const result=new Response(b,{headers:{'Content-Type':type,'Content-Length':b.length}});Object.defineProperty(result,'url',{value:url.href});return result;
 }
 if(['blob:','data:'].includes(url.protocol))return nativeFetch(input,options);
 return new Response(null,{status:404});
};
$('#full').onclick=()=>document.querySelector('main').requestFullscreen();
$('#images').onclick=()=>{if(confirm('挂载图包会重新启动游戏，未保存的进度会丢失。请先在游戏中存档。确定继续吗？'))$('#dir').click()};
$('#dir').onchange=e=>{
 files.clear();
 for(let f of e.target.files)if(/^image\//.test(f.type))files.set('img/'+f.webkitRelativePath.split('/').slice(1).join('/').toLowerCase(),f);
 startGame('yes');msg('本次已挂载 '+files.size+' 张图片');
};
const player=window.RufflePlayer.newest().createPlayer();
$('main').append(player);
function startGame(mode){return player.ruffle().load({parameters:{zhImages:mode},url:new URL("play.swf",location.href).href,autoplay:"on",splashScreen:true,allowScriptAccess:false,allowNetworking:"all",fontSources:["CoCXHan.ttf"],defaultFonts:{sans:["CoCXHan"],serif:["CoCXHan"],typewriter:["CoCXHan"]},unmuteOverlay:"hidden",scale:"showAll",backgroundColor:"#090d10"}).then(()=>msg('离线运行　·　导出前请先在游戏内存档')).catch(e=>$('#error').textContent='载入失败，请完整解压并使用桌面版 Chrome 或 Edge。'+e);
}
const saveKey=/^localhost\/\/CoC_(?:Main|[1-9]\d*(?:_backup)?)$/;
const records=()=>Object.entries(localStorage).filter(([k,v])=>saveKey.test(k)&&v).sort(([a],[b])=>a.localeCompare(b));
$('#backup').onclick=()=>{
 const data=records();
 if(!data.some(([k])=>/_\d+$/.test(k)))return alert('还没有已保存的槽位。请先在游戏里点「存档」并保存。');
 const a=document.createElement('a');
 a.download='CoCX-'+new Date().toISOString().replaceAll(':','-').slice(0,19)+'.json';
 a.href=URL.createObjectURL(new Blob([JSON.stringify({format:'CoCX-Streamline-v3',records:data})],{type:'application/json'}));
 a.click();setTimeout(()=>URL.revokeObjectURL(a.href),60000);
 msg('已导出 '+data.length+' 条存档记录（含备份）');
};
$('#restore').onclick=()=>$('#pick').click();
$('#pick').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{
  if(file.size>30000000)throw Error('文件过大');
  const src=JSON.parse(await file.text());
  if(src?.format!=='CoCX-Streamline-v3'||!Array.isArray(src.records)||!src.records.length)throw Error('请选择本版导出的 JSON');
  const names=new Set();
  for(let row of src.records){
    if(!Array.isArray(row)||row.length!==2)throw Error('记录不完整');
    let [k,v]=row;
    if(typeof k!=='string'||typeof v!=='string'||!saveKey.test(k)||names.has(k)||!v.startsWith('AL8'))throw Error('不是有效的 CoCX 记录');
    let raw=atob(v),name=k.slice(11);
    if(raw.slice(6,10)!=='TCSO'||raw.slice(18,18+name.length)!==name||raw.charCodeAt(17)!==name.length)throw Error('存档标识不匹配');
    names.add(k);
  }
  if(!confirm('共 '+names.size+' 项记录，其中 '+records().filter(([k])=>names.has(k)).length+' 项将覆盖原有数据。游戏会重启，未保存的进度将丢失。确定恢复？'))return;
  sessionStorage.setItem('CoCX-pending-'+location.pathname,JSON.stringify(src.records));
  location.reload();
 }catch(err){alert('恢复失败。'+err.message)}
};

// Apply imports only after the previous Flash instance has flushed SharedObjects.
function resumeImport(){
 const key='CoCX-pending-'+location.pathname;
 const pending=sessionStorage.getItem(key);
 if(!pending)return;
 sessionStorage.removeItem(key);
 const old=records(),rows=JSON.parse(pending);
 try {
   for(const [k,v]of rows){
     if(!saveKey.test(k)||typeof v!=='string'||!v.startsWith('AL8'))throw Error('数据格式无效');
     localStorage.setItem(k,v);
   }
   if(!rows.every(([k,v])=>localStorage.getItem(k)===v))throw Error('存档写入校验失败');
 }catch(e){
   for(const [k]of rows)if(saveKey.test(k))localStorage.removeItem(k);
   for(const [k,v]of old)localStorage.setItem(k,v);
   alert('恢复失败，已保留原存档。'+e.message);
 }
}
try{resumeImport()}catch(e){alert('无法读取暂存备份。请在允许保存本地数据的窗口打开。'+e.message)}
startGame('no');
