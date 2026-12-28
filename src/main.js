import stories from './stories.json'
import verses from './verses.json'
import {setSound} from './sound.js'
import play from '@phosphor-icons/core/fill/play-fill.svg?raw'
import pause from '@phosphor-icons/core/fill/pause-fill.svg?raw'
import replay from '@phosphor-icons/core/regular/arrow-counter-clockwise.svg?raw'
import next from '@phosphor-icons/core/regular/arrow-right.svg?raw'
import prev from '@phosphor-icons/core/regular/arrow-left.svg?raw'
import volume from '@phosphor-icons/core/regular/speaker-high.svg?raw'
import mute from '@phosphor-icons/core/regular/speaker-slash.svg?raw'
import compass from '@phosphor-icons/core/regular/compass.svg?raw'
import book from '@phosphor-icons/core/regular/book-open.svg?raw'
import info from '@phosphor-icons/core/regular/info.svg?raw'
import close from '@phosphor-icons/core/regular/x.svg?raw'
import camera from '@phosphor-icons/core/regular/camera.svg?raw'

const $=s=>document.querySelector(s)
const css=document.documentElement.style
css.setProperty('--scroll',`url('${__art__['lake.webp']}')`)
css.setProperty('--portrait',`url('${__art__['portrait.webp']}')`)
for(const family of ['brush','garamond','serif-sc']){
  const font=new FontFace(family,`url('${__art__[family+'.woff2']}')`,{display:'swap'})
  document.fonts.add(font);font.load()
}
let zh=localStorage.language==='zh', sound=false, filter=0, touring=false
let current, view, mode, timer, guideTimer, noteHidden=false, request
let verseIndex=0, storyPinned=false, chapterTime=0, heritage=false
let selectedAngle=-1
const seasons=[['All views','全景'],['Spring','春'],['Summer','夏'],['Autumn','秋'],['Winter','冬']]
// The Song painter looked west: south is left, north is right. Markers follow the scroll, not Mercator.
const coordinates=[[35,35],[33.5,71],[56.5,32],[51,58],[16,60],[10,33],[73.5,52],[90.5,70]]
const mobile=[[25,12],[73,12],[28,37],[75,37],[24,62],[71,62],[27,87],[74,87]]
const miniature=id=>__art__[`miniatures/${id}.webp`]
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
const tr=(en,cn)=>zh?cn:en
const season=i=>[1,1,2,2,3,3,3,4][i]
const index=()=>stories.indexOf(current)
const button=(id,icon,label,visible=false)=>{
  const el=$('#'+id)
  el.title=label;el.setAttribute('aria-label',label)
  el.innerHTML=icon+(visible?`<span>${label}</span>`:'')
}
const guides={
  su:[['West Lake · How Su Shi (苏轼) built the causeway','西湖管委会 · 苏堤撷英：苏轼筑堤'],['Su Shi (苏轼) on the six bridges','古文岛 · 苏轼咏六桥']],
  willow:[['Hangzhou · Traces of the Song capital','杭州文旅 · 寻古迹岁月'],['West Lake · Orioles Singing in the Willows','西湖管委会 · 柳浪闻莺']],
  lotus:[['West Lake · The former brewery','西湖管委会 · 曲院风荷'],['Hangzhou · Ten Scenes, 2013','杭州文旅 · 西湖十景（2013）']],
  pools:[['West Lake · How the pools mirror the moon','西湖管委会 · “三潭”如何印月？'],['Hangzhou · Xiaoyingzhou on the one-yuan note','杭州文旅 · 小瀛洲与一元纸币'],['Hangzhou · Ten Scenes, 2013','杭州文旅 · 西湖十景（2013）']],
  leifeng:[['Hangzhou · The Legend of the White Snake','杭州文旅 · 白蛇传']],
  nanping:[['West Lake · The bell of Nanping Hill','西湖管委会 · 南屏晚钟'],['Hangzhou · Jingci Temple','杭州文旅 · 净慈寺'],['Hangzhou News · The 108th stroke','杭州网 · 新年的第 108 声钟响']],
  moon:[['Hangzhou · Ten Scenes, 2013','杭州文旅 · 西湖十景（2013）']],
  snow:[['Hangzhou · The thaw on Broken Bridge','杭州文旅 · 断桥消雪'],['Guangming Daily · The history of the Ten Scenes','光明网 · 西湖十景的历史构成'],['Zhang Dai (张岱) · Snow at the Lake Pavilion','维基文库 · 张岱《湖心亭看雪》']]
}
function drawMap(){
  $('h1').textContent=tr('West Lake','西湖四季')
  $('#location').textContent=tr('Hangzhou, China','中国 · 杭州')
  button('about',info,tr('About the scroll','关于画卷'),true)
  button('tour',play,tr('Begin journey','四季连游'),true)
  $('#seasons').innerHTML=seasons.map((s,i)=>`<button aria-pressed="${i===filter}" data-index="${i}">${tr(...s)}</button>`).join('')
  $('#places').innerHTML=stories.map(({zh:cn,id,en},i)=>{
    const [x,y]=coordinates[i], [mx,my]=mobile[i]
    return `<button data-id="${id}" aria-label="${cn} ${en}" style="--x:${x}%;--y:${y}%;--mx:${mx}%;--my:${my}%" ${filter&&filter!==season(i)?'hidden':''}><img src="${miniature(id)}" width="420" height="264" alt=""><strong lang="zh">${cn}</strong>${zh?'':`<span lang="en">${en}</span>`}</button>`
  }).join('')
  $('#info h2').textContent=tr('A lake on silk','画中西湖')
  $('#info p').textContent=tr('This scroll looks west, as in the painting attributed to Li Song (李嵩). Leifeng Pagoda stands to your left, Gushan Island to your right. The eight journeys draw together different centuries. The Three Pools come closer for the one-yuan view; the gardens, interiors and figures are interpretations. The English scene titles follow Hangzhou’s heritage guide. The stories are adapted from the sources below, with new translations of the poems.', '画卷据传为南宋李嵩所绘的《西湖图卷》重新设色，从东向西望，左为雷峰塔，右为孤山。八景交织不同时代，以米为单位建模。三潭为取景拉近了塔距，园景、室内与人物含艺术推演。英文景名沿用杭州市文旅局译名，掌故据下列资料节写，诗文英译为本作翻译。')
  const sources=[[tr('Shanghai Museum · West Lake handscroll','上海博物馆 · 西湖图卷'),'https://commons.wikimedia.org/wiki/File:李嵩_西湖图卷.jpg'],[tr('UNESCO · West Lake','联合国教科文组织 · 西湖文化景观'),'https://whc.unesco.org/en/list/1334/'],
    [tr('Hangzhou · Ten Scenes of West Lake','杭州文旅 · 西湖十景'),stories[0].nameSource],
    [tr('Twin Peaks Piercing the Cloud','双峰插云'),'https://wgly.hangzhou.gov.cn/art/2023/8/17/art_1229740539_58948527.html'],
    [tr('Viewing Fish at Flowery Pond','花港观鱼'),'https://wgly.hangzhou.gov.cn/art/2023/8/17/art_1229740539_58948530.html'],
    [tr('Hangzhou Archives · Jade Belt Bridge','杭州档案 · 玉带晴虹'),'https://www.hzarchives.org.cn/info/6747'],
    [tr('Jinsha Causeway at Dongpu','东浦桥南 · 金沙堤'),'https://www.openstreetmap.org/way/590630495'],
    [tr('Jade Belt Bridge · archival plans','玉带桥 · 图志考证'),'http://iqh.ruc.edu.cn/old/qdhjylyjzx/xszl/lswh/2800d9a79c4742289f90e2cf515faf94.htm'],
    [tr('West Lake Museum · Renfeng Pavilion','西湖博物馆总馆 · 仁风亭'),'https://westlake.hangzhou.gov.cn/art/2025/7/2/art_1639430_59053094.html'],
    [tr('Long Bridge Park · Xiying Pavilion','长桥 · 夕影亭'),'https://hznews.hangzhou.com.cn/chengshi/content/2025-02/26/content_8868229.htm'],
    [tr('Shuangtou Bridge · OpenStreetMap','双投桥 · OpenStreetMap'),'https://www.openstreetmap.org/way/1465334694'],
    [tr('One-yuan note · PBOC Gazette, p. 6','中国人民银行文告 · 第六页'),'https://wuhan.pbc.gov.cn/chubanwu/114566/114579/4356048/4356262/2021100915341668702.pdf#page=8'],
    ['© OpenStreetMap contributors · ODbL','https://www.openstreetmap.org/copyright'],
    [tr('Download shoreline data · ODbL','岸线数据下载 · ODbL'),'/shore.json'],
    ['Poly Haven · CC0','https://polyhaven.com/'],['Terrain Tiles · AWS','https://registry.opendata.aws/terrain-tiles/'],
    [tr('Poly Haven · Weathered rock','Poly Haven · 风化岩石'),'https://polyhaven.com/a/rock_pitted_mossy'],
    [tr('ambientCG · Moss','ambientCG · 苔藓'),'https://ambientcg.com/a/Moss001'],
    ['NASA / GSFC / ASU · LRO','https://commons.wikimedia.org/wiki/File:Moon_nearside_LRO.jpg'],
    ['MakeHuman · CC0','https://static.makehumancommunity.org/assets/assetpacks/makehuman_system_assets.html'],
    [tr('HSRD-100 · Digital Reality Lab (posed and animated)','真人扫描 HSRD-100 · Digital Reality Lab（绑定、动画及材质适配）'),'https://huggingface.co/datasets/digitalrealitylab/HSRD-100'],
    ['CC BY 4.0','https://creativecommons.org/licenses/by/4.0/'],
    ['CMU Graphics Lab Motion Capture Database · NSF EIA-0196217','https://mocap.cs.cmu.edu/']]
  const link=([label,url])=>`<a href="${url}" target="_blank" rel="noopener">${label}</a>`
  const credits=stories.map(s=>{
    const texts=s.sources.map((url,i)=>link([i?tr(...guides[s.id][i-1]):tr('Hangzhou · Official heritage guide','杭州文旅 · 英文遗产导览'),url]))
    const poems=verses[s.id].map(v=>link([tr(v.byEn,v.byZh),v.source]))
    return `<details><summary>${s.zh}${tr(' · '+s.en,'')}</summary>${[...texts,...poems].join('')}</details>`
  })
  const photos=[
    ['钉钉 · CC BY-SA 4.0','Autumn_Moon_Over_the_Calm_Lake.jpg'],
    ['Nekitarc · CC BY-SA 4.0','平湖秋月御碑亭.JPG'],
    ['空之境界 · CC BY 3.0','平湖秋月_-_panoramio_(1).jpg'],
    [tr('Su Shi (苏轼) · Cold Food Observance','苏轼 · 寒食帖'),'Su_Shi-Cold_Food_Observance.jpg'],
    [tr('Fan Kuan (范宽) · Travelers Among Mountains and Streams','范宽 · 溪山行旅图'),'Fan_Kuan_-_Travelers_Among_Mountains_and_Streams_-_Google_Art_Project.jpg'],
    ['The Met · Open Access',null]
  ].map(([name,file])=>link([name,file?'https://commons.wikimedia.org/wiki/File:'+file:'https://www.metmuseum.org/art/collection']))
  $('#sources').innerHTML=sources.map(link).join('')+`<div class="bibliography">${credits.join('')}
    <details><summary>${tr('Photographs and recordings','影像与声音')}</summary>
    <p>${tr('Inscription photographs cropped and rectified. Adaptations retain their original licenses.', '碑刻、匾额照片经裁剪和透视校正，衍生图片沿用原授权。')}</p>
    ${photos.join('')}${link(['CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/'])}${link(['CC BY 3.0','https://creativecommons.org/licenses/by/3.0/'])}
    ${link([tr('Leifeng Pagoda · Interior exhibits','雷峰塔 · 文化陈设'),'http://jing.leifengta.com/introduction.aspx?c_kind=4&c_kind2=16&c_kind3=22&c_kind4=35'])}
    ${link([tr('Field recordings · Freesound, CC0','环境录音 · Freesound，CC0'),'https://freesound.org/'])}</details></div>`
}
function angles(){
  button('angles',camera,tr('Viewpoints','切换视角'),true)
  $('#viewpoints').innerHTML=view.angles.map(([cn,en],i)=>`<button data-angle="${i}" aria-pressed="${selectedAngle===i}"><span lang="zh">${cn}</span>${zh?'':`<span>${en}</span>`}</button>`).join('')
  const chosen=view.angles[selectedAngle]
  $('#focusName').hidden=!chosen
  if(chosen)$('#focusName').textContent=chosen[0]+tr(' · '+chosen[1],'')
}
function playback(){
  button('play',mode==='play'?pause:mode==='end'?replay:play,mode==='play'?tr('Pause','暂停'):mode==='end'?tr('Replay','重播'):tr('Play','播放'))
  button('roam',compass,mode==='roam'?tr('Return to film','返回运镜'):tr('Free roam','自主漫游'),true)
  $('#roam').setAttribute('aria-pressed',mode==='roam')
  $('#details').setAttribute('aria-pressed',!$('article').hidden)
  $('#guide').textContent=tr('Drag to orbit · Pinch to zoom · WASD to move · Q / E to descend or rise','拖动环视 · 双指或滚轮缩放 · WASD 移动 · Q 下降 / E 上升')
  document.body.classList.toggle('roaming',mode==='roam')
  if(mode!=='roam')$('#guide').hidden=true
  $('#shortTitle').textContent=current.zh
  $('#shortTitle').hidden=!$('article').hidden
  if(view){
    if(mode!=='roam')selectedAngle=-1
    angles()
  }
}
function story(){
  $('#story').textContent=heritage?tr(`“${current.guideEn}”`,current.guideZh):tr(current.storyEn,current.storyZh)
  $('#guidebook').textContent=heritage?tr('Back to the story','返回掌故'):tr('From Hangzhou’s official guide','杭州文旅导览 · 节译')
  $('#guidebook').setAttribute('aria-pressed',heritage)
}
$('#guidebook').onclick=()=>{
  heritage=!heritage
  storyPinned=true
  story()
}
function drawScene(){
  button('back',prev,tr('Lake map','返回画卷'),true)
  button('retry',replay,tr('Try again','重试'),true)
  button('details',book,tr('Story','掌故'))
  button('previous',prev,tr('Previous view','上一景'))
  button('next',next,tr('Next view','下一景'))
  button('closeNote',close,tr('Close','关闭'))
  $('#chapter').textContent=`${tr(...seasons[season(index())])}   /   ${tr(`${index()+1} of ${stories.length}`,`第 ${index()+1} 景 · 共 ${stories.length} 景`)}`
  $('h2[lang]').textContent=current.zh
  $('h3').textContent=tr(current.en,'')
  story()
  $('.load-title span').textContent=current.zh
  $('.load-title small').textContent=current.en
  if(mode==='loading'||mode==='render')poem()
  loadingText()
  $('#timeline').setAttribute('aria-label',tr('Camera position','镜头进度'))
  $('#eras').setAttribute('aria-label',tr('Era on the causeway','苏堤时代'))
  $('[data-era="0"]').textContent=tr('Northern Song','北宋')
  $('[data-era="1"]').textContent=tr('Today','今日')
  $('#note img').alt=tr('Three Pools Mirroring the Moon, reverse of the 2019 Chinese one-yuan note','2019 年版人民币一元纸币背面图样：三潭印月')
  $('figcaption').textContent=tr('West Lake on the one-yuan note · 2019','一元人民币背面的西湖 · 2019 年版')
  playback()
}
function render(){
  document.documentElement.lang=zh?'zh-CN':'en'
  button('language','',tr('中文','English'),true)
  button('sound',sound?volume:mute,sound?tr('Mute','关闭声音'):tr('Enable sound','开启声音'))
  button('closeInfo',close,tr('Close','关闭'))
  if(current)drawScene();else drawMap()
}
function poem(){
  const {zh:line,en,byZh,byEn}=verses[current.id][verseIndex]
  const quote=document.createElement('blockquote')
  for(const [tag,lang,text] of [['p','zh',line],['p','en',en],['cite',tr('en','zh'),tr(byEn,byZh)]]){
    const node=document.createElement(tag)
    node.lang=lang;node.textContent=text;quote.append(node)
  }
  $('#poetry').replaceChildren(quote)
}
$('#poetry').onanimationend=e=>{
  if(e.animationName!=='verse'||!current||$('#loading').hidden||mode==='error')return
  verseIndex=(verseIndex+1)%verses[current.id].length
  poem()
}
function loadingText(){
  const opening=mode==='render'
  const failed=mode==='error'
  const label=failed?tr('Unable to open this view. Check your connection and WebGL support.','无法打开此景，请检查网络和 WebGL 支持。'):opening?tr('Drawing the first frame','正在绘制首帧'):tr('Loading the landscape','正在铺展画卷')
  $('.load-meter p').textContent=label
  $('#poetry').hidden=failed
  $('#loadProgress').setAttribute('aria-label',label)
  $('#loadProgress').hidden=$('#percentage').hidden=failed
  $('#loading').classList.toggle('rendering',opening)
  $('#retry').hidden=!failed
}
function received(loaded,total){
  const fraction=loaded/total
  $('#loadProgress').value=fraction
  $('#percentage').value=`${Math.floor(fraction*100)}%`
  if(loaded===total&&mode!=='render'){mode='render';loadingText()}
}
function go(i){location.hash=stories[(i+stories.length)%stories.length].id}
function stopTour(){clearTimeout(timer);touring=false}
function eraState(mix){
  const buttonIndex=mix<.5?0:1
  if($('#eras').dataset.active===String(buttonIndex))return
  $('#eras').dataset.active=buttonIndex
  for(const btn of $('#eras').children)btn.setAttribute('aria-pressed',Number(btn.dataset.era)===buttonIndex)
}
function progress(value){
  chapterTime=value
  $('#timeline').value=value*2400
  css.setProperty('--progress',`${value*100}%`)
  const act=view.act(value)
  if(!storyPinned && $('article').hidden!==(act>.205)){
    $('article').hidden=act>.205
    $('#shortTitle').hidden=!$('article').hidden
    $('#details').setAttribute('aria-pressed',!$('article').hidden)
  }
  $('#note').hidden=!(current.id==='pools'&&value>=.82&&!noteHidden)
  $('#eras').hidden=current.id!=='su'||act<.25||act>=.78
  if(current.id==='su')eraState(act>=.525?1:0)
  if(value===1){
    mode='end';playback()
    if(touring)timer=setTimeout(()=>index()===stories.length-1?home():go(index()+1),4500)
  }
}
function roam(){
  if(!view || mode==='roam')return
  stopTour();mode='roam';view.roam()
  $('article').hidden=true;$('#note').hidden=true;$('#guide').hidden=false
  $('#eras').hidden=current.id!=='su'
  storyPinned=false
  clearTimeout(guideTimer);guideTimer=setTimeout(()=>$('#guide').hidden=true,4400)
  playback()
}
function toggle(){
  if(!view)return
  if(mode==='play'){view.pause();mode='pause';stopTour()}
  else{
    if(mode==='end'){stopTour();storyPinned=false}
    view.play();mode='play';noteHidden=false
  }
  playback()
}
function home(){stopTour();location.hash=''}
async function navigate(){
  request?.abort()
  $('#viewpoints').hidePopover()
  selectedAngle=-1;$('#focusName').hidden=true
  request=new AbortController()
  const {signal}=request
  clearTimeout(timer);clearTimeout(guideTimer);view?.close();view=null
  current=stories.find(s=>s.id===location.hash.slice(1))
  document.body.classList.toggle('inside',!!current)
  document.body.classList.remove('ready','roaming')
  $('#stage').hidden=$('#back').hidden=!current
  $('#map').inert=!!current
  $('#info').close()
  $('.brand').hidden=!!current
  $('#note').hidden=$('#eras').hidden=true
  noteHidden=storyPinned=heritage=false;chapterTime=0;verseIndex=0
  $('#poetry').replaceChildren()
  setSound(sound,current?.id||'map')
  mode='loading';render()
  if(!current){stopTour();return}
  received(0,1)
  const marker=$(`#places [data-id="${current.id}"]`)
  if(marker&&!marker.hidden){
    const area=$('#places')
    $('#painting').style.transformOrigin=`${area.offsetLeft+marker.offsetLeft}px ${area.offsetTop+marker.offsetTop}px`
  }else $('#painting').style.transformOrigin='50% 50%'
  $('#loading').hidden=false
  $('article').hidden=false
  if(current.id==='pools')$('#note img').src=__art__['yuan.png']
  const valid=()=>!signal.aborted
  try{
    const [{loadView}]=await Promise.all([import('./viewer.js'),new Promise(resolve=>setTimeout(resolve,reduced?0:750))])
    if(!valid())return
    const active=await loadView(current.id,$('#lake'),signal,progress,roam,received)
    if(!valid())return
    view=active;mode=reduced&&!touring?'pause':'play'
    progress(0);playback();$('#loading').hidden=true
    document.body.classList.add('ready')
    if(mode==='play')view.play()
  }catch(err){
    if(valid()){console.error(err);mode='error';drawScene()}
  }
}
$('#about').onclick=()=>$('#info').showModal()
$('#language').onclick=()=>{zh=!zh;localStorage.language=zh?'zh':'en';render()}
$('#sound').onclick=()=>{sound=!sound;setSound(sound,current?.id||'map');render()}
$('#places').onclick=e=>{const el=e.target.closest('button');if(el)location.hash=el.dataset.id}
$('#seasons').onclick=e=>{const el=e.target.closest('button');if(el){filter=+el.dataset.index;drawMap();$('#seasons [aria-pressed=true]').focus({preventScroll:true})}}
$('#tour').onclick=()=>{touring=true;go(0)}
$('#back').onclick=home
$('#previous').onclick=()=>go(index()-1)
$('#next').onclick=()=>go(index()+1)
$('#play').onclick=toggle
$('#roam').onclick=()=>mode==='roam'?toggle():roam()
$('#viewpoints').onclick=e=>{
  const item=e.target.closest('button')
  if(!view||!item)return
  selectedAngle=Number(item.dataset.angle)
  $('#viewpoints').hidePopover()
  roam()
  $('#guide').hidden=true
  $('article').hidden=true
  const chosen=view.angles[selectedAngle][0]
  $('#note').hidden=!(current.id==='pools'&&chosen==='一元之景')
  $('#eras').hidden=current.id!=='su'||!['千年同路','桃柳映波','桥上留影'].includes(chosen)
  view.frame(selectedAngle)
  if(chosen==='桥上留影')eraState(1)
  playback()
  if(!reduced)$('#lake').animate([{opacity:.45},{opacity:1}],{duration:470,easing:'ease-out'})
}
// A context restored by WebKit no longer has the static vertex buffers.
// Re-enter explicitly from the local immutable cache with a fresh canvas;
// never auto-reload a page that the OS just put under memory pressure.
$('#stage').addEventListener('webglcontextlost',event=>{
  if(!current||event.target!==$('#lake'))return
  request.abort()
  stopTour()
  view?.close();view=null
  const fresh=event.target.cloneNode(false)
  event.target.replaceWith(fresh)
  mode='error'
  document.body.classList.remove('ready','roaming')
  $('#viewpoints').hidePopover()
  $('#eras').hidden=$('#note').hidden=$('#guide').hidden=true
  $('#loading').hidden=false
  drawScene()
  $('.load-meter p').textContent=tr('Graphics memory was released. Reopen the view from this device’s cache.','设备释放了图形内存，可从本机缓存重新打开此景。')
},true)
$('#retry').onclick=navigate
$('#details').onclick=()=>{
  storyPinned=true
  $('article').hidden=!$('article').hidden
  if(!$('article').hidden){$('#note').hidden=true;noteHidden=true}
  playback()
}
$('#closeNote').onclick=()=>{noteHidden=true;$('#note').hidden=true}
$('#eras').onclick=e=>{
  const btn=e.target.closest('button')
  if(!view||!btn)return
  const era=Number(btn.dataset.era)
  if(mode!=='roam')roam()
  if((view.act(chapterTime)<.25||view.act(chapterTime)>=.78)&&selectedAngle<0){
    selectedAngle=view.angles.findIndex(([name])=>name==='千年同路')
    view.frame(selectedAngle)
    angles()
  }
  $('#guide').hidden=true
  view.period(era)
  eraState(era)
}
$('#timeline').oninput=e=>{
  if(!view)return
  stopTour();const t=e.target.value/2400;view.seek(t);mode='pause';noteHidden=false;storyPinned=false;progress(t);playback()
}
window.addEventListener('keydown',e=>{
  if(!current||$('#viewpoints').matches(':popover-open'))return
  if(e.key==='Escape')home()
  if(e.target.matches('input,a')||e.key===' '&&e.target.matches('button'))return
  if(e.key===' '){e.preventDefault();toggle()}
  if(e.key==='ArrowRight')go(index()+1)
  if(e.key==='ArrowLeft')go(index()-1)
})
window.addEventListener('hashchange',navigate)
navigate()
if(import.meta.env.PROD && 'serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js')
