'use strict';
const $=id=>document.getElementById(id),all=s=>Array.from(document.querySelectorAll(s)),esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const paths={plus:'M12 4v16M4 12h16',folder:'M3 19h18V7H11L9 4H3z M3 10h18',export:'M12 15V3m-5 5 5-5 5 5M4 14v6h16v-6',film:'M3 4h18v16H3z M7 4v16M17 4v16M3 9h4m-4 6h4m10-6h4m-4 6h4',power:'M12 2v10M6 5a9 9 0 1 0 12 0',help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2c-2 1-2 2-2 3m0 3h.1',volume:'M4 9h4l5-4v14l-5-4H4zM16 9q3 3 0 6m3-9q6 6 0 12',mute:'M4 9h4l5-4v14l-5-4H4zM16 10l5 5m0-5-5 5',prev:'M5 5v14m14-14L8 12l11 7z',next:'M19 5v14M5 5l11 7-11 7z',play:'M6 4l13 8-13 8z',pause:'M6 5h4v14H6zM14 5h4v14h-4z',full:'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',left:'M15 6l-6 6 6 6',right:'M9 6l6 6-6 6',copy:'M9 9h12v12H9zM5 16H3V3h13v2',trash:'M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3m-5 4v7m4-7v7',x:'M5 5l14 14M19 5 5 19',download:'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',photo:'M3 4h18v16H3zM3 16l6-6 6 6 2-2 4 4M16 8h.1',mic:'M9 6a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 10v2a7 7 0 0 0 14 0v-2m-7 9v3'};
const icon=k=>`<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
all('[data-i]').forEach(b=>b.insertAdjacentHTML('afterbegin',icon(b.dataset.i)));
const clock=t=>String(Math.floor(t/60)).padStart(2,'0')+':'+String(Math.floor(t%60)).padStart(2,'0');
let p=null,idx=0,tab='shot',data={},busy=false,dirty=false,saving=null,timeout,saveTimer,player=null;
function msg(s){if($('dialog').open){$('warn').textContent=s;return}$('toast').textContent=s;$('toast').hidden=false;clearTimeout(timeout);timeout=setTimeout(()=>$('toast').hidden=true,4400)}
async function api(path,b){
 const opts=b===undefined?{}:{method:'POST',headers:{'X-Workbench':'1'},body:b instanceof FormData?b:JSON.stringify(b)};
 if(opts.headers&&!(b instanceof FormData))opts.headers['Content-Type']='application/json';
 const r=await fetch('/api/'+path,opts);let j=await r.json();if(!r.ok)throw Error(j.error||'操作失败');return j;
}
window.onunhandledrejection=e=>{msg(e.reason?.message||'操作失败');console.error(e.reason)};
const ready=()=>!!p?.result&&p.rev===p.result.rev&&!dirty&&!saving;
const out=name=>`/out/${p.id}/${p.result.version}/${name}`;
const pic=(i,sm=false)=>`/preview/${p.id}/${i}?rev=${p.rev}${sm?'&small':''}`;
const duration=i=>ready()?p.result.timeline[i].duration:Math.max(1,(p.shots[i]?.text.length||1)/(4.8*p.speed));
function projects(){
 $('total').textContent=data.projects.length;
 $('projects').innerHTML=data.projects.map(v=>`<button data-id="${v.id}" class="${p?.id===v.id?'active':''}">${icon('film')}<span>${esc(v.title)}<small>${v.count} 镜　/　${v.ready?'已出片':'草稿'}</small></span></button>`).join('');
 all('[data-id]').forEach(b=>b.onclick=()=>load(b.dataset.id));
}
async function load(id,keep=false){
 if(busy)return;await flush();
 $('audio').pause();document.querySelector('aside').classList.remove('show');
 $('export').disabled=$('open').disabled=$('title').disabled=false;p=await api('project/'+id);localStorage.last=p.id;idx=keep?Math.min(idx,Math.max(0,p.shots.length-1)):0;
 if(!keep)tab='shot';
 $('title').value=p.title; $('save').textContent='已保存';projects();render();
}
function render(){timeline();monitor();panel()}
function mark(){
 if(busy)return;
 dirty=true;$('save').textContent='保存中…';clearTimeout(saveTimer);saveTimer=setTimeout(flush,650);
}
async function flush(){
 clearTimeout(saveTimer);if(saving)await saving;if(!dirty)return;
 dirty=false;
 saving=api('save/'+p.id,p).then(r=>{p.rev=r.rev;p.updated=r.updated}).catch(e=>{dirty=true;$('save').textContent='未保存';throw e}).finally(()=>saving=null);
 await saving;if(dirty)return flush();
 $('save').textContent='已保存';data=await api('state');projects();timeline();monitor();
}
window.onbeforeunload=e=>{if(saving||dirty){e.preventDefault();e.returnValue=''}};
$('title').oninput=e=>{p.title=e.target.value;mark()};
function timeline(){
 const a=p.shots;$('strip').innerHTML=a.map((s,i)=>`<button data-idx="${i}" class="${i===idx?'active':''}" title="${esc(s.heading)}"><img loading="lazy" src="${pic(i,true)}" alt=""><span>${String(i+1).padStart(2,'0')}</span><span>${ready()?'':'≈'}${duration(i).toFixed(1)}s</span></button>`).join('');
 $('count').textContent=`${a.length} 镜　/　${ready()?'':'约 ' }${clock(a.reduce((z,s,i)=>z+duration(i),0))}`;
 all('[data-idx]').forEach(b=>b.onclick=()=>choose(+b.dataset.idx));highlight()
}
function highlight(){
 all('[data-idx]').forEach((b,i)=>b.classList.toggle('active',i===idx));
 let a=$('strip').querySelector('.active');if(a){let l=a.offsetLeft-$('strip').offsetLeft;if(l<$('strip').scrollLeft||l+a.offsetWidth>$('strip').scrollLeft+$('strip').clientWidth)$('strip').scrollLeft=l-15}
 $('left').disabled=$('prev').disabled=idx===0;
 $('next').disabled=$('right').disabled=idx>=p.shots.length-1;
 $('del').disabled=p.shots.length<2;$('copy').disabled=!p.shots.length;
}
async function choose(i,go=true){
 if(busy||i<0||i>=p.shots.length)return;
 await flush();idx=i;highlight();if(go){tab='shot';if(player)player.currentTime=p.result.timeline[idx].start+.27;else monitor()}
 if(tab==='shot')panel();
}
function monitor(){
 if(player)player.pause();player=null;
 const ok=ready();
 $('viewTitle').textContent=ok?'成片预览':'分镜预览';
 $('info').textContent=`${p.ratio}　 ${p.quality}P　 24 FPS`;
 $('tc').textContent='00:00';$('end').textContent=ok?clock(p.result.length):'--:--';$('scrub').value=0;
 $('scrub').disabled=$('play').disabled=$('sound').disabled=!ok;
 $('play').innerHTML=icon('play');$('sound').innerHTML=icon('volume');
 if(!ok){$('media').innerHTML=p.shots.length?`<img src="${pic(idx)}" alt="镜头预览">`:'<span class="hint">等待生成分镜</span>';return}
 $('media').innerHTML=`<video preload="metadata" playsinline src="${out('成片.mp4')}" poster="${out('封面.jpg')}"></video>`;
 const v=player=$('media').firstChild;
 if(idx)v.onloadedmetadata=()=>{v.currentTime=p.result.timeline[idx].start+.27};
 v.onclick=$('play').onclick=()=>v.paused?v.play():v.pause();
 v.onplay=()=>{$('audio').pause();$('play').innerHTML=icon('pause')};
 v.onpause=()=>{$('play').innerHTML=icon('play')};
 v.ontimeupdate=()=>{if(v!==player)return;let t=v.currentTime;
 $('tc').textContent=clock(t);$('scrub').value=t/p.result.length*1000;
 let i=p.result.timeline.findLastIndex(z=>z.start<=t);if(i>=0&&i!==idx)choose(i,false)};
 $('scrub').oninput=e=>v.currentTime=p.result.length*(e.target.value/1000);
 $('sound').onclick=()=>{v.muted=!v.muted;$('sound').innerHTML=icon(v.muted?'mute':'volume')};
}
$('full').onclick=()=>{if(player){player.controls=true;player.onfullscreenchange=()=>player&&(player.controls=!!document.fullscreenElement);player.requestFullscreen()}else $('media').requestFullscreen()};
$('prev').onclick=()=>choose(idx-1);$('next').onclick=()=>choose(idx+1);
for(let key of ['left','right','copy','del','add'])$(key).onclick=async()=>{
 if(busy)return;await flush();let a=p.shots;
 if(key==='del'){if(!confirm('删除当前镜头和旁白？'))return;a.splice(idx,1);idx=Math.max(0,idx-1)}
 else if(key==='add'||key==='copy'){if(a.length===300)return msg('每个项目最多 300 镜');const z=key==='copy'?{...a[idx]}:{heading:'新镜头',text:'',style:'mountain',asset:''};idx=a.length?idx+1:0;a.splice(idx,0,z)}
 else{let j=idx+(key==='left'?-1:1);[a[j],a[idx]]=[a[idx],a[j]];idx=j}
 tab='shot';mark();await flush();panel();if(key==='add')$('text').focus();
};
function options(map,sel){return Object.entries(map).map(([k,v])=>`<option value="${esc(k)}" ${String(sel)===k?'selected':''}>${esc(v)}</option>`).join('')}
const voices={45:'女声 01',46:'女声 02',47:'女声 03',48:'女声 04',49:'男声 01',50:'男声 02',51:'男声 03',52:'男声 04'};
const ratios={'16:9':'横屏 16:9','9:16':'竖屏 9:16'},quality={720:'高清 720P',1080:'全高清 1080P'};
function select(id,label,o,v){return `<div><label for="${id}">${label}</label><select id="${id}">${options(o,v)}</select></div>`}
function bind(key,object=p){let el=$(key);el.oninput=()=>{object[key]=el.type==='checkbox'?el.checked:typeof object[key]==='number'?+el.value:el.value;mark()};el.onfocus=()=>player?.pause()}
function upload(accept,doit){let u=$('upload');u.multiple=false;u.accept=accept;u.value='';u.onchange=async()=>{if(u.files[0]){let f=new FormData();f.append('file',u.files[0]);await doit(f)}};u.click()}
$('batch').onclick=()=>{
 if(busy||!p.shots.length)return msg('请先添加分镜');
 const u=$('upload');u.value='';u.multiple=true;u.accept='.png,.jpg,.jpeg,.webp,.mp4,.m4v,.mov,.webm';
 u.onchange=async()=>{
 const files=Array.from(u.files).sort((a,b)=>a.name.localeCompare(b.name,'zh-CN',{numeric:true}));
 if(!files.length)return;
 if(files.length>p.shots.length)return msg('素材数量超过分镜数，请减少选择');
 await flush();player?.pause();
 const pool=p.shots.map((s,i)=>i),pairs=[];
 for(const f of files){
   let tag=f.name.replace(/\.[^.]+$/,'').trim().toLowerCase();
   let number=tag.match(/^(?:镜头|shot)?0*(\d+)(?:\D|$)/i);
   let target=number?Number(number[1])-1:-1;
   if(!pool.includes(target)&&tag.length>1)target=pool.find(i=>(p.shots[i].heading+p.shots[i].text).toLowerCase().includes(tag));
   if(pool.includes(target))pool.splice(pool.indexOf(target),1);else target=null;
   pairs.push([f,target]);
 }
 pairs.forEach(pair=>{if(pair[1]===null)pair[1]=pool.shift()});
 if(!confirm('按编号、文件名和顺序匹配，替换以下镜头的画面。\n'+pairs.slice(0,10).map(([f,i])=>'镜头 '+(i+1)+'　'+f.name).join('\n')+(pairs.length>10?'\n共 '+pairs.length+' 个素材':'')))return;
 block(true);let jobs=[];
 try{
   for(const [f,i] of pairs){
    $('busy').textContent='正在导入素材 '+(jobs.length+1)+' / '+files.length;
    const fd=new FormData();fd.append('file',f);
    jobs.push([i,(await api('file/'+p.id,fd)).asset])
   }
 }finally{block(false)}
 jobs.forEach(([i,key])=>p.shots[i].asset=key);mark();await flush();panel();msg('已匹配 '+jobs.length+' 个镜头');
 };
 u.click()
};
function panel(){
 all('[data-tab]').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));
 let a=$('panel'),z=p.shots[idx];a.scrollTop=0;
 if(tab==='shot'){
 if(!z){a.innerHTML='<p class="hint">可以重试生成分镜，或在时间线添加镜头手动编辑。</p><button class="wide pad" id="retry">重新写稿</button>';$('retry').onclick=()=>run('plan');return}
 a.innerHTML=`<div class="row"><b>镜头 ${String(idx+1).padStart(2,'0')}</b><span class="tag">${ready()?'':'≈'}${duration(idx).toFixed(1)} s</span></div>
 <label for="heading">画面标题</label><input id="heading" maxlength="22" value="${esc(z.heading)}">
 <div class="row pad"><label for="text">旁白与字幕</label><button class="chip" id="listen">${icon('mic')}试听</button></div>
 <textarea id="text" rows="4" class="pad" maxlength="700" placeholder="输入这一镜的中文旁白">${esc(z.text)}</textarea>
 <div class="row pad"><label>画面素材</label><button class="ghost action" id="asset">${icon('photo')}导入素材</button></div>
 ${z.asset?`<button class="wide" id="detach">已使用本地素材，点击还原</button>`:`<select id="style">${options(data.styles,z.style)}</select>`}
 <div class="hint pad">${z.asset?'画面居中裁切，视频静音循环。':'根据旁白自动选景，也可以导入图片或视频。'}</div>`;
 bind('heading',z);bind('text',z);if(!z.asset)bind('style',z);
 else $('detach').onclick=async()=>{z.asset='';mark();await flush();panel()};
 $('listen').onclick=()=>run('listen');
 $('asset').onclick=()=>upload('.png,.jpg,.jpeg,.webp,.mp4,.m4v,.mov,.webm',async f=>{z.asset=(await api('file/'+p.id,f)).asset;mark();await flush();panel()});
 }else if(tab==='source'){
 a.innerHTML=`<b>参考资料</b><p class="hint pad">${esc(p.notice)}</p>
 <label>项目笔记</label><textarea id="notes" rows="5" maxlength="50000" placeholder="在这里保存资料与备注">${esc(p.notes)}</textarea>
 <p class="hint">修改笔记会保留现有旁白。可带入新项目重新写稿。</p>
 <button class="wide pad" id="rewrite">带入资料新建视频</button>
 ${p.refs.map(r=>`<div class="ref"><a target="_blank" rel="noopener noreferrer" href="${esc(r.url)}">${esc(r.title)} ↗</a><small>${esc(r.excerpt)}</small></div>`).join('')}`;
 bind('notes');$('rewrite').onclick=()=>create(true);
 }else if(tab==='config'){
 a.innerHTML=`<b>声音</b><div class="grid">${select('voice','中文配音',voices,p.voice)}${select('speed','语速',{'0.8':'0.8 倍','0.9':'0.9 倍','1':'原速','1.1':'1.1 倍','1.2':'1.2 倍','1.3':'1.3 倍'},p.speed)}</div>
 <button class="wide pad" id="music">${p.music?'移除已导入的配乐':'+　导入本地配乐'}</button>
 <label for="volume">配乐音量　<span id="vol">${p.volume}%</span></label><input id="volume" type="range" min="0" max="80" value="${p.volume}">
 <div class="line"></div><b>画面</b><div class="grid">${select('ratio','画幅',ratios,p.ratio)}${select('quality','分辨率',quality,p.quality)}</div>
 ${select('accent','标题点缀色',{mint:'薄荷绿',gold:'琥珀金',white:'纯白'},p.accent)}
 <label class="row"><input type="checkbox" id="titles" ${p.titles?'checked':''}>显示镜头标题</label><label class="row"><input type="checkbox" id="subs" ${p.subs?'checked':''}>将字幕压入画面</label><p class="hint">每次导出都会单独保存字幕文件。</p>`;
 for(let k of ['voice','speed','ratio','quality','accent','subs','titles','volume'])bind(k);
 $('volume').addEventListener('input',e=>$('vol').textContent=e.target.value+'%');
 $('music').onclick=async()=>{if(p.music){p.music='';mark();panel();return}upload('.mp3,.m4a,.wav,.flac',async f=>{p.music=(await api('file/'+p.id+'?music',f)).asset;mark();await flush();panel()})};
 }else{
 a.innerHTML=`<b>${ready()?'已导出':p.result?'上次导出':'尚未导出'}</b><p class="hint pad">${ready()?'每次导出都会保留独立版本。':'点击右上角「导出视频」制作最新版本。'}</p>${p.result?`<button class="wide primary pad" id="dest">${icon('folder')}打开成品文件夹</button>${['成片.mp4','字幕.srt','旁白.wav','旁白.txt','分镜.json','资料.txt','封面.jpg'].map(n=>`<a class="row pad" download href="${out(n)}?download">${n}${icon('download')}</a>`).join('')}`:''}`;
 if($('dest'))$('dest').onclick=()=>api('open/'+p.id,{})
 }
}
all('[data-tab]').forEach(b=>b.onclick=async()=>{if(!busy){await flush();tab=b.dataset.tab;panel()}});
function modal(title,body){
 let d=$('dialog');d.innerHTML=`<div class="row"><h2>${title}</h2><button class="ghost" id="close" aria-label="关闭">${icon('x')}</button></div>${body}<div id="warn"></div>`;
 $('close').onclick=()=>d.close();d.showModal();
}
async function create(reuse=false){
 if(busy)return;await flush();player?.pause();$('audio').pause();document.querySelector('aside').classList.remove('show');
 let original=false;
 modal('新建视频',`<div class="switch"><button class="active" id="ai">选题生成</button><button id="original">使用原稿</button></div>
 <label for="topic">视频选题 / 片名</label><input id="topic" maxlength="50" placeholder="例如，极光为什么会变色？" value="${reuse?esc(p.title):''}">
 <div class="row pad"><label for="input" id="material">参考资料（可选）</label><button id="read" class="chip">${icon('folder')}导入文档</button></div>
 <textarea id="input" class="pad" rows="4" maxlength="50000" placeholder="粘贴文章、数据或写作要点，支持 TXT、MD、Word 和文字版 PDF">${reuse?esc(p.notes):''}</textarea>
 <div id="ask"><div class="grid">${select('howmany','镜头数',{3:'3 镜',5:'5 镜',8:'8 镜',12:'12 镜',18:'18 镜'},5)}${select('tone','旁白风格',{'平实科普':'平实科普','纪录片解说':'纪录片解说','亲切口语':'亲切口语','简明新闻播报':'简明新闻播报'},'平实科普')}</div>
 <label class="row"><input type="checkbox" id="search" checked>联网检索参考资料</label>
 <div class="hint">仅将选题发送给必应，文档与旁白在本机处理。检索摘要和生成内容需自行核实。</div></div>
 <div class="grid">${select('format','画幅',ratios,'16:9')}${select('who','中文配音',voices,49)}</div>
 <div class="row last"><button id="plan">先看分镜</button><button id="make" class="primary">${icon('play')}一键成片</button></div>`);
 $('topic').focus();
 function type(is){original=is;$('ask').hidden=is;$('ai').classList.toggle('active',!is);$('original').classList.toggle('active',is);$('material').textContent=is?'原文旁白（按段落分镜，不改写）':'参考资料（可选）';$('input').placeholder=is?'粘贴中文原稿，每行一镜，超过 120 字自动分段':'粘贴文章、数据或写作要点'}
 $('ai').onclick=()=>type(false);$('original').onclick=()=>type(true);
 $('read').onclick=()=>upload('.txt,.md,.docx,.pdf',async f=>{let r=await api('text',f);$('input').value=r.text;if(original&&!$('topic').value)$('topic').value=f.get('file').name.replace(/\.[^.]+$/,'').slice(0,50)});
 const make=async auto=>{
 const body={title:$('topic').value.trim(),notes:original?'':$('input').value,script:original?$('input').value:'',count:+$('howmany').value,tone:$('tone').value,ratio:$('format').value,voice:+$('who').value,search:!original&&$('search').checked,original,auto};
 if(!body.title)return msg('请填写选题或片名');
 if(original&&!body.script.trim())return msg('请输入原稿');
 $('plan').disabled=$('make').disabled=true;
 try{let job=await api('new',body);$('dialog').close();idx=0;tab='shot';await watch(job)}
 finally{if($('plan'))$('plan').disabled=$('make').disabled=false}
 };
 $('plan').onclick=()=>make(false);$('make').onclick=()=>make(true)
}
$('new').onclick=()=>create();$('library').onclick=()=>document.querySelector('aside').classList.toggle('show');
$('help').onclick=()=>modal('使用指南',`<p>选择「新建视频」，写下一个主题。手头有资料时建议一并导入。选「先看分镜」可以在配音前检查文字，选「一键成片」会一路制作到 MP4。</p><p>已有旁白请用「使用原稿」。每行一镜，长段自动拆分。在时间线点选镜头，修改标题、旁白和背景，或导入本地图片、视频。「批量配图」优先匹配文件名前的镜头编号，其次匹配文字，其余依次排列。</p><p>「设置」里可以改声音、语速、画幅和字幕。编辑会自动保存为草稿，重新导出后才能播放新版。空格播放或暂停，左右键切换分镜。</p><p>「成品」里有成片、字幕、封面、分镜与资料。请核查自动生成的事实和读音，确保拥有导入素材的使用权。</p><p>关闭浏览器后任务会继续运行。使用左下角「退出工作台」释放资源。</p>`);
$('open').onclick=()=>api('open/'+p.id+'?project',{});
$('quit').onclick=async()=>{await flush();await api('quit',{});document.body.innerHTML='<p style="text-align:center;margin:30vh auto">工作台已退出，可以关闭本页。</p>'};
function block(on){
 busy=on;$('busy').hidden=!on;
 for(let el of document.querySelectorAll('header,aside,nav,#panel,.timeline,.controls,.transport'))el.inert=on;
}
async function watch(j){
 const k=j.id;
 block(true);player?.pause();$('audio').pause();
 try{
 if(p?.id!==k){p=await api('project/'+k);localStorage.last=k;data=await api('state');projects();$('title').value=p.title;$('save').textContent='已保存';render()}
 $('busy').innerHTML=`<h3 id="step"></h3><progress id="progress" max="100"></progress><div class="hint" id="time"></div><button id="cancel">停止任务</button>`;
 $('cancel').onclick=async()=>{await api('cancel',{});$('cancel').disabled=true;$('cancel').textContent='正在停止…'};
 while(j.running){
 $('step').textContent=j.stage;$('progress').value=j.progress;
 $('time').textContent=j.progress+'%　/　已用时 '+clock(Math.max(0,Date.now()/1000-j.started));
 await new Promise(r=>setTimeout(r,650));j=await api('job')
 }
 }finally{block(false)}
 if(j.mode==='listen'&&!j.error){$('audio').src='/listen/'+k+'?t='+Date.now();await $('audio').play();return}
 data=await api('state');await load(k,true);
 if(j.error){modal('任务已停止',`<p>${esc(j.error)}</p><p>已完成的草稿和旧版本仍在项目中。</p>`);return}
 if(['auto','plan'].includes(j.mode)&&p.notice.includes('未在参考资料')){tab='source';panel();msg('生成完成，有数字需要核实，请查看资料栏')}
 else msg(ready()?'视频已导出，点击播放查看成片':'分镜已生成，可以逐镜调整')
}
async function run(mode){
 if(busy)return;await flush();if(mode==='listen'&&!p.shots[idx].text.trim())return msg('请先填写中文旁白');
 await watch(await api('run/'+p.id+'/'+mode+'?i='+idx,{}));
}
$('export').onclick=async()=>{if(!p.shots.length)return msg('先生成或添加分镜');await flush();if(!ready()){await run('render');return}tab='file';panel()};
document.addEventListener('keydown',e=>{
 if(busy||$('dialog').open||['INPUT','TEXTAREA','SELECT','BUTTON'].includes(e.target.tagName))return;
 if(e.key===' '&&player){e.preventDefault();$('play').click()}
 if(e.key==='ArrowLeft')choose(idx-1);
 if(e.key==='ArrowRight')choose(idx+1)
});
async function boot(){
 data=await api('state');if(data.job.running){await watch(data.job);return}
 if(!data.projects.length){projects();document.querySelector('aside').classList.add('show');$('export').disabled=$('open').disabled=$('title').disabled=true;create();return}
 const k=data.projects.find(x=>x.id===localStorage.last)?.id||data.projects[0].id;await load(k)
}
boot();
