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
import sliders from '@phosphor-icons/core/regular/sliders-horizontal.svg?raw'
import images from '@phosphor-icons/core/regular/images.svg?raw'
import speedometer from '@phosphor-icons/core/regular/speedometer.svg?raw'
import {grades,preferences} from './quality.js'

const $=s=>document.querySelector(s)
const css=document.documentElement.style
css.setProperty('--scroll',`url('${__art__['lake.webp']}')`)
css.setProperty('--portrait',`url('${__art__['portrait.webp']}')`)
for(const family of ['brush','garamond','serif-sc']){
  const font=new FontFace(family,`url('${__art__[family+'.woff2']}')`,{display:'swap'})
  document.fonts.add(font);font.load()
}
const setting=(key,value)=>preferences('localStorage',key,value)
const session=(key,value)=>preferences('sessionStorage','lake:'+key,value)
let zh=setting('language')==='zh', sound=false, filter=0, touring=false
let current, view, mode, timer, guideTimer, noteHidden=false, request
let verseIndex=0, storyPinned=false, chapterTime=0, heritage=false
let selectedAngle=-1
let stats={},failure,phase,retained,photoIndex=0,safeLimit=3,losses=0,started=0
const grade=$('#grade'),navigation=$('#navigation')
const freeze=$('#freeze')
freeze.checked=setting('lake-freeze')==='yes'
grade.value=setting('lake-grade')||'auto'
if(!grade.value)grade.value='auto'
navigation.value=setting('lake-navigation')==='orbit'?'orbit':'flight'
const gallery=['su','su-p0','willow','willow-pond','lotus','lotus-p0','pools','leifeng','leifeng-borrow','leifeng-p0','leifeng-wide','nanping','nanping-p0','nanping-prayer','moon','moon-library','snow','snow-pavilion']
const telemetry=$('#telemetry')
telemetry.hidden=!new URLSearchParams(location.search).has('stats')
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
  $('#guide').textContent=$('#navigationHelp').textContent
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
  button('retry',replay,safeLimit<3?tr('Retry safely','安全重试'):tr('Try again','重试'),true)
  button('stillView',images,tr('View stills','高清图册'),true)
  button('diagnose',speedometer,tr('Details','诊断'),true)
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
  if(mode==='album')photoLabels()
}
function menu(){
  button('settings',sliders,tr('Viewing settings','游览设置'))
  button('metrics',speedometer,tr('Performance','性能统计'),true)
  button('showAlbum',images,tr('View stills','高清图册'),true)
  button('hideStats',close,tr('Close','关闭'))
  button('copyStats','',tr('Copy diagnostics','复制诊断'),true)
  $('#qualityTitle').textContent=tr('Quality','画质')
  $('#navigationTitle').textContent=tr('Free roam','漫游方式')
  $('#freezeTitle').textContent=tr('Freeze motion when paused','暂停时冻结动态效果')
  const labels=tr(['Automatic','Ultra','High','Balanced','Eco'],['自动','极致','高清','均衡','节能'])
  for(const option of grade.options)option.textContent=labels[option.index]
  const ways=tr(['Free flight','Orbit'],['自由飞行','环绕观察'])
  for(const option of navigation.options)option.textContent=ways[option.index]
  $('#navigationHelp').textContent=(navigation.value==='orbit'?tr('Drag to orbit','拖动环绕'):tr('Drag to look around','拖动转头'))+
    tr(' · Right drag to pan · Scroll or pinch to zoom · WASD to move · Hold Shift to sprint · Q / E down or up',' · 右键平移 · 滚轮或双指缩放 · WASD 移动 · 按住 Shift 疾跑 · Q 下降 / E 上升')
  $('#showAlbum').hidden=mode==='album'
  grade.disabled=!!current&&(mode==='loading'||mode==='render')
  showStats()
}
function render(){
  document.documentElement.lang=zh?'zh-CN':'en'
  button('language','',tr('中文','English'),true)
  button('sound',sound?volume:mute,sound?tr('Mute','关闭声音'):tr('Enable sound','开启声音'))
  button('closeInfo',close,tr('Close','关闭'))
  menu()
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
  const failed=mode==='error'
  const labels={
    offline:['Offline. Waiting to reconnect…','网络已断开，正在等候重连…'],
    retry:['Connection interrupted. Resuming…','连接中断，正在续传…'],
    decode:['Unpacking the scene','正在解码场景'],
    setup:['Preparing the landscape','正在布置场景'],
    compile:['Preparing light and shadow','正在准备光影'],
    render:['Drawing the first frame','正在绘制首帧'],
    ready:['Ready','就绪'],
    HTTP:failure?.status===404?['A scene file is missing. Check for an update.','此景缺少资源，请检查更新。']:['The server could not deliver a scene file.','服务器暂时无法提供此景的资源。'],
    NETWORK:['Connection lost. Retry to resume.','网络中断，可从已保存的进度继续。'],
    TIMEOUT:['Download stalled. Retry to resume.','下载超时，可继续传输。'],
    OFFLINE:['Reconnect to continue the download.','恢复网络连接后可继续下载。'],
    INTEGRITY:['A file was damaged in transit. Retry to replace it.','文件校验失败，重试将重新获取损坏的文件。'],
    DECODE:['A scene file could not be decoded.','场景资源解码失败。'],
    CONTEXT:['3D rendering stopped. Try a lower setting or open the gallery.','图形上下文已丢失，可降低画质重试或浏览图册。'],
    RENDER:['Could not draw the view. Try a lower setting.','画面绘制失败，可降低画质重试。'],
    WEBGL:['This browser cannot start WebGL 2. The gallery is still available.','浏览器无法启动 WebGL 2，仍可浏览图册。'],
    MODULE:['Could not load the 3D viewer. Check your connection.','三维查看器下载失败，请检查网络。'],
    SCENE:['Could not prepare this scene. See details below.','场景初始化失败，可查看诊断信息。']
  }
  const label=tr(...(failed?(labels[failure.code]||labels.SCENE):(labels[phase]||['Loading the landscape','正在铺展画卷'])))
  $('.load-meter p').textContent=label
  $('#poetry').hidden=failed
  $('#loadProgress').setAttribute('aria-label',label)
  $('#loadProgress').hidden=$('#percentage').hidden=failed
  $('#loading').classList.toggle('rendering',mode==='render')
  $('#recovery').hidden=$('#retry').hidden=!failed
}
function received(loaded,total,step='network',extra={}){
  const stages={setup:.88,compile:.93,render:.98,ready:1}
  const next=step==='network'&&loaded===total?'decode':step
  if(phase!==next){
    phase=next
    if(next in stages||next==='decode'){
      mode='render'
      stats.downloadMs??=performance.now()-started
      stats.initialBytes??=stats.networkBytes
    }
    loadingText()
  }
  const fraction=stages[next]??Math.min(1,loaded/Math.max(1,total))*.85
  const progress=$('#loadProgress')
  if(!loaded||fraction>progress.value){
    progress.value=fraction
    $('#percentage').value=`${Math.floor(fraction*100)}%`
  }
  if(extra.attempt)stats.attempt=extra.attempt
  if(!telemetry.hidden)showStats()
}
function showStats(){
  if(telemetry.hidden)return
  const mb=bytes=>((bytes||0)/1048576).toFixed(1)
  const s=stats,geo=s.geometry
  const rows=[`West Lake  ${__build__}  ·  ${current?.id||'map'}  ·  ${mode==='error'?failure.code:mode==='album'?'gallery':current?phase:'map'}`]
  if(s.tier!=null&&!s.width)rows.push(grades[s.tier])
  if(s.width)rows.push(`${grades[s.tier]}  ${s.width} × ${s.height}  ${s.fps??'–'} FPS`,
    `Frame ${s.frameMs?.toFixed(1)||'–'} ms   GPU ${s.gpuMs?.toFixed(1)||'–'} ms`,
    `Draws ${s.calls||0}   Triangles ${s.triangles||0}`,`Textures ${s.textures||0}   Mip budget ${s.textureMiB||0} MiB`,
    `Targets ≈ ${mb(s.targetBytes)} MiB`)
  if(geo)rows.push(`LOD ${geo.resident}/${geo.pages}   ${mb(geo.bytes)} MiB   Pending ${geo.queued}`)
  if(s.woodland){
    const {crowns,sprays,trees,floor}=s.woodland
    rows.push(tr(`Crowns ${crowns} · Fine ${sprays} · Trees ${trees} · Floor ${floor}`,`树冠 ${crowns} · 细枝 ${sprays} · 补植 ${trees} · 地被 ${floor}`))
  }
  if(s.detail)rows.push(`Mip +${mb(s.detail.bytes)} MiB   KTX2 ${s.detail.compressed}   Sky ${s.detail.skyWidth}px`)
  const bytes=s.initialBytes??s.networkBytes
  if(bytes)rows.push(`Initial load ${(bytes/1048576/Math.max(.001,(s.downloadMs??(performance.now()-started))/1000)).toFixed(1)} MiB/s`)
  if(current)rows.push(`Network ${mb(s.networkBytes)} MiB   Retries ${s.retries||0}`,
    `Cache ${mb(s.cacheBytes)} MiB   Hits ${s.hits||0}`,`Resumed ${mb(s.resumedBytes)} MiB   Evicted ${s.evictions||0}`,
    `First frame ${s.firstFrame?Math.round(s.firstFrame)+' ms':'–'}`)
  if(failure)rows.push(`${failure.stage} · ${failure.code} ${failure.status||''}`,failure.file)
  $('#telemetry pre').textContent=rows.join('\n')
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
let inAlbum=false,stableTimer
function home(){stopTour();inAlbum=false;location.hash=''}
function focusCanvas(){if(view)$('#lake').focus({preventScroll:true})}
function photoLabels(){
  button('prevPhoto',prev,tr('Previous photograph','上一幅'))
  button('nextPhoto',next,tr('Next photograph','下一幅'))
  button('open3d',compass,tr('Open 3D','进入三维'),true)
  button('albumStory',book,tr('Story','掌故'))
  $('#photoLabel').textContent=`${current.zh} · ${photoIndex+1} / ${gallery.length}`
  $('#album img').alt=`${current.zh} · ${current.en}`
}
function photo(){
  photoLabels()
  const image=$('#album img')
  image.onerror=()=>{$('#photoLabel').textContent=tr('Image unavailable','图片暂时不可用')}
  image.src=__art__[`gallery/${gallery[photoIndex]}.webp`]
}
function turn(delta){
  photoIndex=(photoIndex+delta+gallery.length)%gallery.length
  const id=gallery[photoIndex].split('-')[0]
  if(id===current.id)photo()
  else location.hash=id
}
function openAlbum(){
  inAlbum=true;stopTour();$('#preferences').hidePopover()
  if(!current){photoIndex=0;go(0);return}
  if(view)retained=view.snapshot()
  photoIndex=gallery.indexOf(current.id)
  navigate(true)
}
function closeView(){
  clearTimeout(timer);clearTimeout(guideTimer);clearTimeout(stableTimer)
  request?.abort();view?.close();view=null
  $('#viewpoints').hidePopover()
  $('#preferences').hidePopover()
  $('#focusName').hidden=$('#guide').hidden=true
}
function failed(error){
  if(!current||request.signal.aborted)return
  if(view)retained=view.snapshot()
  const code=typeof error.code==='string'?error.code:phase==='module'?'MODULE':phase==='render'||phase==='compile'||phase==='ready'?'RENDER':'SCENE'
  failure={code,status:error.status,stage:phase,file:error.url?.split('?')[0].split('/').pop()||''}
  const gpu=['CONTEXT','RENDER','WEBGL'].includes(code)
  if(gpu){
    ++losses
    safeLimit=losses>1?0:Math.max(0,(view?.settings.tier??stats.tier??2)-1)
    session('losses:'+current.id,String(losses))
  }
  closeView();stopTour();session('opening',null)
  if(gpu)$('#lake').replaceWith($('#lake').cloneNode(false))
  if(gpu&&losses>=3){openAlbum();return}
  mode='error'
  document.body.classList.remove('ready','roaming')
  $('#eras').hidden=$('#note').hidden=$('#guide').hidden=true
  $('#loading').hidden=false
  render()
}
async function navigate(retrying=false){
  if(request)session('opening',null)
  closeView()
  selectedAngle=-1
  request=new AbortController()
  const {signal}=request
  const previous=current
  current=stories.find(s=>s.id===location.hash.slice(1))
  if(!retrying||current!==previous){
    retained=null
    losses=current?Number(session('losses:'+current.id))||0:0
    if(current&&session('opening')===current.id){
      ++losses
      session('losses:'+current.id,String(losses))
      session('opening',null)
    }
    safeLimit=losses>1?0:losses?1:3
    if(losses>=3)inAlbum=true
  }
  if(!current)inAlbum=false
  failure=null;stats={};phase='module';started=performance.now()
  document.body.classList.toggle('in-album',inAlbum)
  $('#album').hidden=!inAlbum
  if(!inAlbum)$('#album img').removeAttribute('src')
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
  mode=inAlbum?'album':'loading';render()
  if(!current){stopTour();return}
  if(inAlbum){
    stopTour()
    if(gallery[photoIndex].split('-')[0]!==current.id)photoIndex=gallery.indexOf(current.id)
    $('#loading').hidden=$('article').hidden=true
    $('#shortTitle').hidden=false
    document.body.classList.add('ready')
    photo();return
  }
  received(0,1,'module')
  const marker=$(`#places [data-id="${current.id}"]`)
  if(marker&&!marker.hidden){
    const area=$('#places')
    $('#painting').style.transformOrigin=`${area.offsetLeft+marker.offsetLeft}px ${area.offsetTop+marker.offsetTop}px`
  }else $('#painting').style.transformOrigin='50% 50%'
  $('#loading').hidden=false
  $('article').hidden=false
  if(current.id==='pools')$('#note img').src=__art__['yuan.png']
  const fail=err=>{if(!signal.aborted){console.error(err);failed(err)}}
  try{
    const {loadView}=await import('./viewer.js')
    if(signal.aborted)return
    const report=(loaded,total,step,extra)=>{
      if(signal.aborted)return
      if(step==='setup'||step==='decode'||loaded===total&&step==='network')session('opening',current.id)
      received(loaded,total,step,extra)
    }
    const active=await loadView(current.id,$('#lake'),signal,progress,roam,report,{
      stats,grade:grade.value,limit:safeLimit,navigation:navigation.value,resume:retained,fail,tick:showStats,frozen:()=>freeze.checked
    })
    if(signal.aborted){active?.close();return}
    view=active
    stats.firstFrame=performance.now()-started
    mode=retained?(retained.auto?(retained.playing?'play':'pause'):'roam'):reduced&&!touring?'pause':'play'
    progress(retained?.progress||0)
    if(mode==='roam'){
      $('article').hidden=true
      $('#eras').hidden=current.id!=='su'
      selectedAngle=view.angles.findIndex(([name])=>name===retained.angle)
      $('#note').hidden=retained.angle!=='一元之景'
      eraState(retained.era>=.5?1:0)
    }
    retained=null
    menu();playback();$('#loading').hidden=true
    document.body.classList.add('ready')
    if(mode==='play')view.play()
    if(!$('#preferences').matches(':popover-open'))focusCanvas()
    stableTimer=setTimeout(()=>{
      session('opening',null)
      session('losses:'+current.id,null)
    },15000)
  }catch(err){fail(err)}
}
$('#about').onclick=()=>$('#info').showModal()
$('#language').onclick=()=>{zh=!zh;setting('language',zh?'zh':'en');render()}
$('#sound').onclick=()=>{sound=!sound;setSound(sound,current?.id||'map');render()}
$('#places').onclick=e=>{const el=e.target.closest('button');if(el)location.hash=el.dataset.id}
$('#seasons').onclick=e=>{const el=e.target.closest('button');if(el){filter=+el.dataset.index;drawMap();$('#seasons [aria-pressed=true]').focus({preventScroll:true})}}
$('#tour').onclick=()=>{touring=true;go(0)}
$('#back').onclick=home
$('#previous').onclick=()=>go(index()-1)
$('#next').onclick=()=>go(index()+1)
$('#play').onclick=toggle
$('#roam').onclick=()=>{if(mode==='roam')toggle();else roam();focusCanvas()}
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
  view.frame(selectedAngle);focusCanvas()
  if(chosen==='桥上留影')eraState(1)
  playback()
  if(!reduced)$('#lake').animate([{opacity:.45},{opacity:1}],{duration:470,easing:'ease-out'})
}
// Static GPU buffers no longer have CPU copies. Restore from the verified
// cache on a fresh canvas, never by reloading a failing page in a loop.
$('#stage').addEventListener('webglcontextlost',event=>{
  if(!current||event.target!==$('#lake')||inAlbum)return
  failed({code:'CONTEXT'})
},true)
window.addEventListener('pagehide',()=>session('opening',null))
$('#retry').onclick=()=>navigate(true)
$('#showAlbum').onclick=$('#stillView').onclick=openAlbum
$('#nextPhoto').onclick=()=>turn(1)
$('#prevPhoto').onclick=()=>turn(-1)
$('#albumStory').onclick=()=>{$('article').hidden=!$('article').hidden}
$('#open3d').onclick=()=>{inAlbum=false;losses=Math.min(losses,2);navigate(true)}
$('#metrics').onclick=$('#diagnose').onclick=()=>{
  $('#preferences').hidePopover()
  telemetry.hidden=!telemetry.hidden;showStats()
}
$('#hideStats').onclick=()=>{telemetry.hidden=true;focusCanvas()}
$('#copyStats').onclick=async()=>{
  try{await navigator.clipboard.writeText($('#telemetry pre').textContent);$('#copyStats').textContent=tr('Copied','已复制')}
  catch{$('#copyStats').textContent=tr('Select the text to copy','请选中文字复制')}
}
freeze.onchange=()=>{setting('lake-freeze',freeze.checked?'yes':'no');view?.refresh()}
grade.onchange=()=>{
  setting('lake-grade',grade.value)
  if(view)view.setQuality(grade.value)
  else if(mode==='error')safeLimit=3
}
navigation.onchange=()=>{
  setting('lake-navigation',navigation.value)
  view?.setMode(navigation.value);menu()
  if(view){roam();playback();$('#preferences').hidePopover();focusCanvas()}
}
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
  view.period(era);focusCanvas()
  eraState(era)
}
$('#timeline').oninput=e=>{
  if(!view)return
  stopTour();const t=e.target.value/2400;view.seek(t);mode='pause';noteHidden=false;storyPinned=false;progress(t);playback()
}
window.addEventListener('keydown',e=>{
  if(!current||$('#viewpoints').matches(':popover-open')||$('#preferences').matches(':popover-open'))return
  if(e.key==='Escape')home()
  if(e.target.matches('input,a,select')||e.key===' '&&e.target.matches('button'))return
  if(inAlbum){
    if(e.key==='ArrowRight')turn(1)
    if(e.key==='ArrowLeft')turn(-1)
    return
  }
  if(e.key===' '){e.preventDefault();toggle()}
  if(e.key==='ArrowRight')go(index()+1)
  if(e.key==='ArrowLeft')go(index()-1)
})
window.addEventListener('hashchange',()=>navigate())
navigate()
if(import.meta.env.PROD && 'serviceWorker' in navigator){
  navigator.serviceWorker.register('/sw.js?v='+__build__,{updateViaCache:'none'}).catch(error=>{
    console.warn('Offline navigation unavailable:',error.message)
  })
}
