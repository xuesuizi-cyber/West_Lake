<p align="center">
  <a href="https://westlake.xuesuizi.top/"><img src="previews/west-lake.jpg" width="100%" alt="进入西湖四季 · West Lake — 中国杭州"></a>
</p>

<p align="center">
  <strong><a href="https://westlake.xuesuizi.top/">展开画卷，在线游西湖</a></strong><br>
  从春晓到残雪，中英双语漫游八景。<br>
  <a href="README.md">English</a> &nbsp; · &nbsp;
  <a href="#本地运行">本地运行</a> &nbsp; · &nbsp;
  <a href="#按需下载资源">下载资源</a> &nbsp; · &nbsp;
  <a href="previews/share.jpg">收藏画卷</a>
</p>

<p align="center">
  孤山落月趁疏钟，画舫参差柳岸风。<br>
  <sub>宋 · 王洧《湖山十景·苏堤春晓》</sub>
</p>

![春听柳浪，夏看风荷，秋望雷峰，冬赏断桥残雪](previews/seasons.jpg)

## 同一座桥，九百多年

元祐五年，苏轼在杭州主持疏浚西湖。清出的葑草和淤泥，筑成了一条连通南北的长堤。堤上架了六座桥，杭州人至今还从这里走。

![从北宋到今天，苏堤上同一机位的两幅画面](previews/causeway.jpg)

先别急着挪开镜头。孩子牵着风筝跑上桥，挑担人从桥那头走来。等人群中有人举起手机，脚下还是那段石板路。

在画卷上点选一景，也可以从「四季连游」出发。打开声音，听沿街的吆喝声渐渐变成游人的交谈。到了三潭印月，镜头稍停，一元纸币背面的湖山在三座石塔旁展开。

<details>
<summary><strong>展开八景目录</strong> · 中英对照</summary>

| 时节 | 景名 | 英文名 |
| --- | --- | --- |
| 春 | [苏堤春晓](https://westlake.xuesuizi.top/#su) | Su Causeway in the Morning of Spring |
| | [柳浪闻莺](https://westlake.xuesuizi.top/#willow) | Orioles Singing in the Willows |
| 夏 | [曲院风荷](https://westlake.xuesuizi.top/#lotus) | Breeze-ruffled Lotus at Winding Garden |
| | [三潭印月](https://westlake.xuesuizi.top/#pools) | Three Pools Mirroring the Moon |
| 秋 | [雷峰夕照](https://westlake.xuesuizi.top/#leifeng) | Leifeng Pagoda in Evening Glow |
| | [南屏晚钟](https://westlake.xuesuizi.top/#nanping) | Evening Bell Ringing at Nanping Hill |
| | [平湖秋月](https://westlake.xuesuizi.top/#moon) | Autumn Moon Over the Calm Lake |
| 冬 | [断桥残雪](https://westlake.xuesuizi.top/#snow) | Lingering Snow on Broken Bridge |

</details>

八景共设 **50 个取景机位**。拖动转头，右键平移，滚轮或双指缩放。<kbd>WASD</kbd> 移动，<kbd>Q</kbd> / <kbd>E</kbd> 下降或上升，按住 <kbd>Shift</kbd> 疾跑。在游览设置中选择「环绕观察」可绕景物旋转。选择「返回运镜」继续跟随镜头。

画质默认自动调节。游览设置里也可以手动选档、在暂停时冻结画面、查看性能统计，或直接浏览 18 张高清画面，无需 WebGL。当图形上下文丢失时，可选择「安全重试」降低资源预算并恢复机位。浏览器存储可用时，已完成的文件和保存的分段可以复用。

## 本地运行

网页用 Three.js 和 WebGL 2 实时绘制。需要 **Node.js 22.12 或更高版本**、npm、`tar` 和支持 WebGL 2 的浏览器。只运行网站无需安装 Blender 或 Git LFS。

```sh
git clone https://github.com/xuesuizi-cyber/West_Lake.git
cd West_Lake
npm ci
npm run assets
npm run dev
```

打开 Vite 输出的本地地址即可。首次准备完整网站需要下载约 **3.16 GB** 资源。线上访客按场景加载，浏览器会在存储空间允许时复用已下载的文件。建议使用桌面浏览器；部分移动端 WebKit 环境连续切换大型场景时可能重新加载页面。

## 按需下载资源

Git 仓库包含代码、地图、音频、字体和预览图。完整素材存放在 [GitHub Releases](https://github.com/xuesuizi-cyber/West_Lake/releases)，[assets.json](assets.json) 记录每个资源包对应的版本与 SHA-256 校验值。

| 命令 | 下载内容 |
| --- | --- |
| `npm run assets` | 网页场景、分级贴图、人物纹理分块和天空环境贴图 |
| `npm run assets -- blender` | 八个 `.blend` 工程、美术原件、材质和天空环境贴图 |
| `npm run assets -- renders` | 18 张 3840 × 2160 的 WebGL 原尺寸画面 |
| `npm run assets -- all` | 全部九个资源包，共用的天空贴图只下载一次 |

拉取代码更新或下载中断后，重新运行同一条命令即可。校验一致的资源包会跳过。更新前请备份手工修改过的素材。离线安装时，将环境变量 `WEST_LAKE_ASSETS` 指向存放 `.tar` 包的本地目录。

<details>
<summary><strong>维护与发布新版本</strong></summary>

先安装全部资源包。导出场景后，将 `BASISU` 指向 Basis Universal 编码器，运行 `npm run detail` 生成分区几何和 KTX2 贴图。使用未用过的版本号执行 `npm run assets:pack -- v2.1.0`，把清单与代码一起提交，将 `work/releases/` 内新生成的包上传到同名 GitHub Release 草稿。在 `main` 上运行「Publish verified asset draft」工作流并填写版本号。未变化的包仍指向原版本，请保留旧版发布文件。

</details>

## 编辑 Blender 场景

下载 Blender 资源后，可以直接打开 `models/su.blend` 或 `models/` 中的其他场景。贴图使用相对路径，请保留目录结构。每个 Blender 单位代表一米。地形与岸线以地理数据为基础，历史人物、建筑内部和部分视角包含艺术推演。为便于和纸币构图对照，三座石塔的间距做了调整。

程序化重建需要 Blender 5.0、Bash、Python 3、NumPy、SciPy、OpenCV、Pillow，以及支持 C++17 的 `clang++`。如果 Blender 不在 macOS 默认安装位置，请将 `BLENDER` 环境变量设为可执行文件路径。**`npm run models` 会覆盖对应的 `.blend` 文件**，手工修改过场景时建议在另一个副本中重建。

```sh
npm run assets -- all
npm run models -- willow
npm run export
npm run detail
npm run build
```

示例只重建柳浪闻莺。省略 `-- willow` 会重建八景。导出命令会处理全部八个工程，核对三角面数量，并重新生成网页资源清单。如果只是导出在 Blender 中手工修改的场景，请跳过 `npm run models`。

## 构建与部署

```sh
npm run build
npm run preview
```

将 `dist/` 内的文件部署到 HTTPS 站点根目录。`index.html` 和 `sw.js` 应在每次访问时重新验证，文件名含内容哈希的场景资源可以缓存一年。[Nginx 配置示例](ops/westlake.conf) 可放入已有的 HTTPS `server` 配置中。

## 资料与致谢

- 英文景名取自[杭州市文旅局西湖遗产导览](https://wgly.hangzhou.gov.cn/en/oc/wh/wl/index.html)。各景的[故事](src/stories.json)和[诗文](src/verses.json)均附有出处。
- 地图改编自[传南宋李嵩《西湖图卷》](https://commons.wikimedia.org/wiki/File:李嵩_西湖图卷.jpg)。[岸线数据](art/shore.json) © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，遵循 ODbL。高程来自 [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)。
- 游客扫描模型来自 Digital Reality Lab 的 [HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用并进行了绑定、动画及纹理分块处理。动作捕捉来自 [CMU Graphics Lab](https://mocap.cs.cmu.edu/)，NSF EIA-0196217。
- 更多素材出处见[材质署名清单](textures/credits.json)和地图上的「关于画卷」。字体许可：[马善政](public/MaShanZheng-OFL.txt)、[EB Garamond](public/Garamond-OFL.txt)、[思源宋体系列 Noto Serif CJK](public/NotoSerifCJK-OFL.txt)。第三方素材沿用各自的许可条款。

<details>
<summary><strong>素材作者与改编说明</strong></summary>

- [Digital Reality Lab](https://www.digitalrealitylab.com) 于 2025 年发布的 HSRD-100 按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。[五组原始扫描](https://huggingface.co/datasets/digitalrealitylab/HSRD-100/tree/d4d8029fd97e4823573555a5812743d21553693a/data) 经坐标变换、绑定和动画适配，其中一组贴图根据配准的扫描数据修复。姿态编号见 [capture.py](art/capture.py)。
- 动作数据取自 [mocap.cs.cmu.edu](http://mocap.cs.cmu.edu/)，数据库由 NSF EIA-0196217 资助。请勿单独转售动作数据，包括格式转换后的数据。
- [平湖秋月的题字和碑刻照片](model/calm_lake.py)经过裁剪、透视校正与调色。[钉钉](https://commons.wikimedia.org/wiki/File:Autumn_Moon_Over_the_Calm_Lake.jpg)与 [Nekitarc © CrB. @CrB_Nekit](https://commons.wikimedia.org/wiki/File:平湖秋月御碑亭.JPG) 的照片和改编图沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。[空之境界的照片](https://commons.wikimedia.org/wiki/File:平湖秋月_-_panoramio_%281%29.jpg)和改编图沿用 [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/)。
- 全球 GMTED2010 与 SRTM 高程数据由美国地质调查局提供，全球 ETOPO1 数据来自美国国家海洋和大气管理局。[地形数据来源](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) · [岸线数据许可 ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。
- Noto Serif CJK SC © 2017–2024 Adobe。纸币图样取自[《中国人民银行文告》第 6 页](https://wuhan.pbc.gov.cn/chubanwu/114566/114579/4356048/4356262/2021100915341668702.pdf#page=8)，塔内陈设参考[雷峰塔文化陈设资料](http://jing.leifengta.com/introduction.aspx?c_kind=4&c_kind2=16&c_kind3=22)。列出来源不代表取得这些图片的再使用许可。

</details>

![从花枝间望向落日下的雷峰塔](previews/leifeng.jpg)

<p align="center">雷峰夕照 &nbsp; · &nbsp; <em>Leifeng Pagoda in Evening Glow</em></p>
