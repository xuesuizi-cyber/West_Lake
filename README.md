<p align="center">
  <a href="https://westlake.xuesuizi.top/"><img src="previews/west-lake.jpg" width="100%" alt="Explore West Lake · 西湖四季 — Hangzhou, China"></a>
</p>

<p align="center">
  <strong><a href="https://westlake.xuesuizi.top/">Explore West Lake in 3D</a></strong><br>
  Eight views of Hangzhou in English and Chinese.<br>
  <a href="README.zh-CN.md">简体中文</a> &nbsp; · &nbsp;
  <a href="#run-locally">Quick start</a> &nbsp; · &nbsp;
  <a href="#asset-packs">Assets</a> &nbsp; · &nbsp;
  <a href="previews/share.jpg">Cover</a>
</p>

<p align="center">
  孤山落月趁疏钟，画舫参差柳岸风。<br>
  <em>A bell tolls as the moon sets over Gushan.<br>
  Painted boats sway along the willow shore.</em><br>
  <sub>Wang Wei (王洧) · Spring Dawn on Su Causeway</sub>
</p>

![Spring orioles, summer lotus, Leifeng at sunset and a snowbound pavilion](previews/seasons.jpg)

## A bridge across nine centuries

In 1090, the poet and governor Su Shi (苏轼) had West Lake dredged. The silt became a causeway with six bridges. Today, people still cross the lake on the path he laid out.

![The same view along Su Causeway in the Northern Song and today](previews/causeway.jpg)

Watch the bridge as the years pass. A boy runs past with a kite. A porter clears the crest. A visitor raises a phone to take a picture. The camera stays on the same stretch of stone.

Choose a view on the painted map or select **Begin journey** to follow the seasons. Turn on sound to hear the calls on the causeway change with the crowd. At Three Pools, the film pauses to compare the towers with the scene on the back of a one-yuan note.

<details>
<summary><strong>Explore all eight views</strong> · Chinese and English titles</summary>

| Season | View | English title |
| --- | --- | --- |
| Spring | 苏堤春晓 | [Su Causeway in the Morning of Spring](https://westlake.xuesuizi.top/#su) |
| | 柳浪闻莺 | [Orioles Singing in the Willows](https://westlake.xuesuizi.top/#willow) |
| Summer | 曲院风荷 | [Breeze-ruffled Lotus at Winding Garden](https://westlake.xuesuizi.top/#lotus) |
| | 三潭印月 | [Three Pools Mirroring the Moon](https://westlake.xuesuizi.top/#pools) |
| Autumn | 雷峰夕照 | [Leifeng Pagoda in Evening Glow](https://westlake.xuesuizi.top/#leifeng) |
| | 南屏晚钟 | [Evening Bell Ringing at Nanping Hill](https://westlake.xuesuizi.top/#nanping) |
| | 平湖秋月 | [Autumn Moon Over the Calm Lake](https://westlake.xuesuizi.top/#moon) |
| Winter | 断桥残雪 | [Lingering Snow on Broken Bridge](https://westlake.xuesuizi.top/#snow) |

</details>

**Viewpoints** offers 50 camera positions. Drag to look around, right-drag to pan, and scroll or pinch to zoom. Use <kbd>WASD</kbd> to move, <kbd>Q</kbd> / <kbd>E</kbd> to descend or rise, and hold <kbd>Shift</kbd> to sprint. Choose **Orbit** in viewing settings to circle a landmark instead of turning in place. **Return to film** resumes the journey.

Quality is automatic by default. In viewing settings you can choose a fixed quality, freeze the scene when paused, inspect performance or browse the 18 UHD stills without WebGL. If rendering stops, use **Retry safely** to reopen the same view at a lower budget. Completed downloads and verified partial blocks can be reused while browser storage is available.

## Run locally

The viewer runs on Three.js and WebGL 2. Use **Node.js 22.12+**, npm, `tar` and a modern browser. You don’t need Blender or Git LFS to run the website.

```sh
git clone https://github.com/xuesuizi-cyber/West_Lake.git
cd West_Lake
npm ci
npm run assets
npm run dev
```

Open the local URL printed by Vite. The first asset download is about **3.16 GB** for the complete web build. Visitors to a deployed site load scenes on demand. The browser reuses cached files when storage is available. A desktop browser is recommended; some mobile WebKit devices may reload when switching between large scenes.

## Asset packs

The Git checkout contains source code, the map, audio, fonts and previews. [Releases](https://github.com/xuesuizi-cyber/West_Lake/releases) hold the full-resolution assets. [assets.json](assets.json) pins each pack to a release and records SHA-256 checksums.

| Command | Installs |
| --- | --- |
| `npm run assets` | Web scenes, texture levels, visitor tiles and skies |
| `npm run assets -- blender` | Eight `.blend` files, source artwork, textures and skies |
| `npm run assets -- renders` | 18 full-size 3840 × 2160 WebGL stills |
| `npm run assets -- all` | All nine packs, including shared skies only once |

Run the same command after pulling changes or if a download stops. Matching packs are skipped. Back up edited assets before updating. For offline installation, set `WEST_LAKE_ASSETS` to a directory containing the downloaded `.tar` files.

<details>
<summary><strong>Maintaining a release</strong></summary>

Install all packs before editing assets. After exporting a scene, set `BASISU` to the Basis Universal encoder, run `npm run detail` to regenerate the geometry pages and KTX2 textures, then `npm run assets:pack -- v2.1.0` with an unused tag. Commit the new manifests, and upload only changed archives from `work/releases/` to the matching draft. On `main`, dispatch **Publish verified asset draft** with that tag. Keep previous releases available; unchanged packs keep their original tags.

</details>

## Working with Blender

After installing the Blender packs, open `models/su.blend` or another scene in `models/`. Keep the surrounding folders together: the files use relative paths. Each Blender unit represents one metre. The shoreline and terrain use geographic data; the historical figures, interiors and some sightlines are interpretations. The three stone towers are closer together for the banknote composition.

For procedural rebuilding, use Blender 5.0, Bash, Python 3 with NumPy, SciPy, OpenCV and Pillow, and `clang++` with C++17 support. Set `BLENDER` to the executable if it is not in the default macOS location. Work in a separate checkout if you have hand-edited scenes: **`npm run models` replaces the generated `.blend` files**.

```sh
npm run assets -- all
npm run models -- willow
npm run export
npm run detail
npm run build
```

Omit `-- willow` to regenerate all eight scenes. Export processes all eight models and checks triangle counts. Skip `npm run models` when exporting hand edits. After exporting, regenerate streamed detail with `npm run detail` (requires the Basis Universal encoder on `BASISU`).

## Build and deploy

```sh
npm run build
npm run preview
```

Serve the contents of `dist/` at the root of an HTTPS site. Revalidate `index.html` and `sw.js` on each visit. Content-addressed scene files can be cached for a year. The [Nginx example](ops/westlake.conf) is a location snippet for an existing HTTPS server.

## Sources and credits

- [Hangzhou’s heritage guide](https://wgly.hangzhou.gov.cn/en/oc/wh/wl/index.html) supplies the English scene titles. [Stories](src/stories.json) and [poetry](src/verses.json) include references for each scene.
- The map adapts the [West Lake handscroll attributed to Li Song](https://commons.wikimedia.org/wiki/File:李嵩_西湖图卷.jpg). [Shoreline data](art/shore.json) © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. Elevation: [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/).
- Visitor scans: [HSRD-100, Digital Reality Lab](https://huggingface.co/datasets/digitalrealitylab/HSRD-100), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), adapted for rigging, animation and tiled textures. Motion: [CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/), NSF EIA-0196217.
- See [material credits](textures/credits.json) and **About the scroll** in the app for individual sources. Font licenses: [Ma Shan Zheng](public/MaShanZheng-OFL.txt), [EB Garamond](public/Garamond-OFL.txt) and [Noto Serif CJK](public/NotoSerifCJK-OFL.txt). Third-party materials retain their original terms.

<details>
<summary><strong>Asset attribution and adaptations</strong></summary>

- HSRD-100 by [Digital Reality Lab](https://www.digitalrealitylab.com), 2025, modified under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Five [source scans](https://huggingface.co/datasets/digitalrealitylab/HSRD-100/tree/d4d8029fd97e4823573555a5812743d21553693a/data) were repositioned, rigged and animated. One texture was restored from its registered scan. See [capture.py](art/capture.py) for the pose IDs.
- The data used in this project was obtained from [mocap.cs.cmu.edu](http://mocap.cs.cmu.edu/). The database was created with funding from NSF EIA-0196217. Do not resell the motion data directly, even in converted form.
- The [Autumn Moon plates](model/calm_lake.py) were cropped, rectified and colour-balanced. Adaptations of photographs by [钉钉](https://commons.wikimedia.org/wiki/File:Autumn_Moon_Over_the_Calm_Lake.jpg) and [Nekitarc © CrB. @CrB_Nekit](https://commons.wikimedia.org/wiki/File:平湖秋月御碑亭.JPG) retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The [空之境界 photograph](https://commons.wikimedia.org/wiki/File:平湖秋月_-_panoramio_%281%29.jpg) and its adaptations are under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
- Global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. Global ETOPO1 terrain data: U.S. National Oceanic and Atmospheric Administration. [Terrain sources](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) · [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Noto Serif CJK SC © 2017–2024 Adobe. The banknote specimen is from the [People’s Bank of China Gazette, p. 6](https://wuhan.pbc.gov.cn/chubanwu/114566/114579/4356048/4356262/2021100915341668702.pdf#page=8). Exhibit references: [Leifeng Pagoda](http://jing.leifengta.com/introduction.aspx?c_kind=4&c_kind2=16&c_kind3=22). Source links do not grant permission to reuse these images.

</details>

![Leifeng Pagoda at sunset, framed by branches across the lake](previews/leifeng.jpg)

<p align="center"><em>Leifeng Pagoda in Evening Glow</em> &nbsp; · &nbsp; 雷峰夕照</p>
