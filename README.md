# 郑州二七广场 2026 街区重建 · Zhengzhou Erqi Square 2026

**Blender 5.0 程序化街区重建｜OSM 真实骨架 + 二七纪念塔手工模型 + 雨夜材质/灯光/漫游**

![主视觉：雨后蓝调时刻的南广场与二七纪念塔](renders/HERO_01_Erqi_Tower_South_Front_1440p.jpg)

> 以 2026 年 12 月郑州二七广场为研究对象，从“南向双塔正面”参考机位出发，沿二七路、人民路、西大街、正兴街与德化步行街向外延展的可切换机位、可第一人称行走、可继续编辑的 Blender 街区工程。
>
> 它是一套**研究驱动、程序化生成的艺术重建**：606 栋 OSM 真实建筑轮廓 + 197 条道路作为空间骨架，二七纪念塔、纪念馆门楼、德化街牌坊、亚细亚·卓悦城、商城大厦等作为手工/半手工锚点，其余城市肌理、招牌、LED 屏、天空、雨夜氛围由 Python 脚本程序化补齐。**不是测绘级数字孪生**，边界与依据见 [docs/TECHNICAL_PIPELINE.md](docs/TECHNICAL_PIPELINE.md)。

[English abstract](#english-abstract) · [十二机位](#十二机位与镜头) · [专业技术路径](#专业技术路径) · [复现方式](#复现方式) · [研究与边界](#研究依据与诚实的边界)

---

## 项目速览

| 指标 | 数值 |
|---|---:|
| 工程文件 | `blend/Zhengzhou_Erqi_Square_2026.blend`（Blender 5.0，全部贴图已打包） |
| 工程大小 | 约 5.7 MB（70 张打包图像 / 73 张原创贴图） |
| 场景对象 | **2,506** 个对象（其中 2,443 个网格） |
| 几何量 | **372,319** 顶点 / **585,092** 三角面 |
| 材质 / 灯光 / 相机 | **350** 材质 / **51** 盏灯 / **12** 个相机 |
| 集合结构 | `Erqi_Tower`(166) · `Ground_Roads_Plaza`(84) · `City_Buildings`(1750) · `Street_Props`(458) · `Lighting`(35) · `Cameras`(12) |
| 二七纪念塔 | 联体双塔，含红五星总高 **63.32 m**，164 个 `Tower_*` 构件 + 旗杆/国旗 |
| 真实地理骨架 | OpenStreetMap：**606** 栋建筑轮廓、**197** 条道路、**160** 个 POI |
| 商业街肌理 | 德化街 **128** 栋连续店面主体 + 811 个招牌/雨棚/竖招等附件（共 939 个 `Shopfront_*` 构件） |
| 天际线 | 56 栋 `Skyline_*` 远景体量 + 4 栋英雄商业体 + 634 个 `Bldg_*` 街区建筑 |
| 渲染 | Cycles / OptiX（RTX 5090 D v2）· AgX · 12 张 1920×1080 + 2 张 2560×1440 主视觉 |
| 漫游短片 | 10 秒三镜头 1280×720 H.264（南广场推进 / 德化街步行 / 无人机升空） |
| 生成方式 | 100% Python 脚本（`bpy` + Pillow + NumPy + FFmpeg） |

---

## 视觉预览

### 主视觉 · 南广场看二七纪念塔

![主视觉：南广场双塔正面、旗杆、湿地反光与 LED 屏](renders/HERO_01_Erqi_Tower_South_Front_1440p.jpg)

冷灰阴天与雨后蓝调时刻：暖色泛光灯勾勒白干粘石塔身与绿琉璃瓦檐口，塔顶红五星、国旗、亚细亚/商城大厦 LED 屏与湿地积水形成冷暖交错的反光。

### 德化步行街 · 北望二七塔

![德化步行街：招牌峡谷、牌坊与远处二七塔](renders/HERO_02_Dehua_Street_1440p.jpg)

3–6 层连续店面构成的“招牌峡谷”，地摊式主招、二层招、竖招、雨棚、空调外机与湿滑铺装；街道尽头是德化街牌坊与二七塔剪影。

### 十二机位总览

![十二机位总览](renders/00_Overview_Contact_Sheet.jpg)

### 机位与空间结构图

![机位与空间结构图](renders/site_plan.png)

### 关键细节

| 塔基与纪念馆门楼 | 航拍放射街区 |
|---|---|
| ![塔基近景](renders/09_Tower_Base_Museum_Gate.jpg) | ![航拍](renders/07_Aerial_Radial_District.jpg) |

| 下沉花园与镜面水池 | 亚细亚·卓悦城 LED 与商城大厦 |
|---|---|
| ![下沉花园](renders/08_Sunken_Garden.jpg) | ![亚细亚 LED](renders/11_Asia_JoyCity_LED.jpg) |

**漫游短片**：[`renders/Erqi_Square_2026_Walkthrough.mp4`](renders/Erqi_Square_2026_Walkthrough.mp4)（10 s · 24 fps · 1280×720）

---

## 十二机位与镜头

| # | 相机 | 位置（m，+X 东 / +Y 北 / +Z 上） | 焦距 | 画面主题 |
|---|---|---|---:|---|
| 01 | `CAM_01_South_Front` | (4.2, −96.2, 1.72) | 20.5 mm | 南广场看双塔正面主参考机位 |
| 02 | `CAM_02_Dehua_Street` | (24.4, −171.0, 1.65) | 20.0 mm | 德化街内北望塔影与牌坊 |
| 03 | `CAM_03_Erqi_Road_North` | (40.8, 162.0, 1.78) | 31.0 mm | 二七路北段南望，车流与行道树 |
| 04 | `CAM_04_Renmin_Road` | (162.0, 119.0, 1.80) | 26.0 mm | 人民路西南望塔与商业立面 |
| 05 | `CAM_05_Xidajie_East` | (238.0, −66.8, 1.80) | 26.0 mm | 西大街西望，玻璃幕墙与雾中塔 |
| 06 | `CAM_06_Zhengxing_West` | (−228.0, −88.3, 1.80) | 28.0 mm | 正兴街东望，西侧商业体与塔 |
| 07 | `CAM_07_Aerial` | (30.0, −242.0, 258.0) | 29.0 mm | 航拍：放射路网、广场、德化街与下沉花园 |
| 08 | `CAM_08_Sunken_Garden` | (−2.0, −66.0, 9.0) | 23.0 mm | 俯瞰下沉花园镜面水池、金环雕塑、垂直绿墙 |
| 09 | `CAM_09_Tower_Base` | (−11.5, −39.0, 1.58) | 20.0 mm | 塔基近景：干粘石雨痕、绿琉璃瓦、汉白玉栏杆与门楼 |
| 10 | `CAM_10_Dehua_Entrance` | (12.0, −72.0, 1.70) | 26.0 mm | 广场看德化街三间四柱牌坊与 2026 通透街口 |
| 11 | `CAM_11_Asia_LED` | (−40.0, −58.5, 2.0) | 21.0 mm | 亚细亚三面 LED、苏宁易购红屏与下沉花园前景 |
| 12 | `CAM_12_Northwest_Corner` | (−82.0, 30.0, 2.2) | 19.0 mm | 西北角：古塔、商城大厦、地铁口与 LED 同框 |

所有成品图位于 [`renders/`](renders/)：12 张 1080p JPG、2 张 1440p 主视觉 JPG、十二机位总览、机位结构图、10 秒漫游视频。原始无损 PNG 渲染保留在完整本地交付包中；为控制仓库体积，GitHub 仓库以高画质 JPG（quality 93–94）呈现截图，复现脚本可重新输出 PNG。

---

## 专业技术路径

> 完整参数、公式、脚本函数映射与逐阶段设计推导见 **[docs/TECHNICAL_PIPELINE.md](docs/TECHNICAL_PIPELINE.md)**。下面给出端到端技术路线总览。

```mermaid
flowchart LR
    A["研究输入\n2026 新闻/文物资料\nWikimedia 实拍对照"] --> D
    B["OpenStreetMap API\nbbox 113.653,34.7475 → 113.668,34.759\n606 建筑 / 197 道路 / 160 POI"] --> C
    C["osm_parse.py\n局部切平面重投影\n原点=二七塔 (34.75333N,113.66040E)\n+X 东 +Y 北 单位 m"] --> D["osm.json 空间骨架"]
    D --> E["city_ground.py\n广场/道路/标线/下沉花园/西辅草坪/积水"]
    D --> F["city_buildings.py\n606 OSM 建筑 + 4 英雄商业体 + 128 德化店面 + 56 天际线"]
    G["tower.py\n联体双五角形二七塔\n10 层×4.55m + 钟楼 + 红五星\n三层栏杆基座 + 门楼 + 旗杆"] --> H
    E --> H
    F --> H
    I["props.py\n树/灯/车/行人/花箱/石球/地铁口/牌坊"] --> H
    J["textures.py\nPillow 生成 70+ 招牌/LED/钟面/国旗"] --> K["materials.py\n350 个程序化材质\n干粘石/琉璃瓦/汉白玉/湿花岗岩/幕墙"]
    H --> L["build_scene.py\n集合分层/51 灯/12 相机/体积雾/世界"]
    K --> L
    L --> M["Zhengzhou_Erqi_Square_2026.blend"]
    M --> N["render_views.py\nCycles OptiX · AgX\n192/256 samples"]
    M --> O["render_walkthrough.py\n3 镜头 240 帧 24fps"]
    N --> P["postprocess.py\nBloom/冷暖分离/暗角/颗粒"]
    O --> P
    P --> Q["renders/ 成品图 + 10s MP4\n+ make_plan.py 机位结构图"]
```

### 1. 时空基准与坐标系统

- **研究时点**：2026 年 12 月。融合 2023–2026 年公开新闻（广场南广场改造、二七广场隧道、亚细亚·卓悦城重开与裸眼 3D 大屏、德化街业态提升及 2026 年 7–8 月街心玻璃房拆除、2026 年 11 月地铁口调整）。
- **原点**：二七纪念塔 OSM 位置（约 34.75333°N, 113.66040°E）。
- **坐标系**：右手系，`+X` 向东、`+Y` 向北、`+Z` 向上，单位米；OSM 经纬度按局部等距切平面投影到米。
- **验证底图**：ESRI World Imagery 卫星瓦片与 Wikimedia Commons 实拍仅用于空间关系与造型对照，**不打包、不贴图**。

### 2. 真实地理骨架（OSM）

`osm_parse.py` 解析 Overpass/OSM API 原始 XML（`source/data/osm_area.osm`），输出 `source/data/osm.json`：

- **606 栋建筑轮廓**：保留多边形真实转角、进深与街巷占位，建筑高度优先按 `building:levels`，缺失时按面积/距离启发式推断；
- **197 条道路**：按 `highway` 等级赋宽（primary/secondary/tertiary/residential/service/pedestrian），生成车行道带、虚实车道线、双黄线与斑马线；
- **160 个 POI**：地铁口、商铺、地标等，用于德化街/地铁出入口定位；
- 广场边界以塔为圆心结合实际步行范围拟合为 12 点多边形，并以同心/放射铺装强化“以塔为心”的城市空间。

### 3. 二七纪念塔：手工英雄资产

`tower.py` 以公开尺寸与实拍对照建模，是整场景的几何与视觉锚点：

| 部位 | 建模参数 |
|---|---|
| 平面构成 | 两个五角形并联，单塔外接圆半径 5.35 m，塔心距 ±3.30 m |
| 塔身 | 10 层 × 4.55 m，逐层收分 0.75%/层，总高约 49.8 m |
| 檐口 | 每层五面飞檐：外挑 1.42 m、下折 1.05 m、角部起翘 0.66 m；角脊、起翘角兽与圆柱转角 |
| 窗 | 每面红色方框格窗（约 1.5 × 1.7 m，一竖两横格），10–16% 概率暖光亮窗 |
| 钟楼 | 五边形粉褐干粘石钟室，高约 4.9 m；三面直径 2.7 m 钟盘（双塔共 6 面），金环与花饰；双层绿琉璃瓦屋顶与宝顶 |
| 塔顶 | 桅杆 + 红五星（约 2 m），含星总高 **63.32 m** |
| 基座 | 三层汉白玉栏杆阅台（逐层缩小 1.4 m 级高），望柱 270 根、栏板/扶手；南侧 18 级大台阶（宽 9.2 m，两侧垂带）；台阶前“二七纪念馆”重檐门楼、红柱、红灯笼与横幅 |
| 旗杆 | 塔南 y≈−29 m，高 19.5 m，国旗 4.7 × 3.13 m（程序化五星旗贴图） |

塔构件统计：`Tower_*` 164 个网格（37,147 顶点），加 `Plaza_Flagpole` / `Plaza_Flag` 共 166 个 `Erqi_Tower` 集合对象。

### 4. 街区肌理：真实骨架 + 英雄商业体 + 程序化店面

- **4 栋英雄商业体**（手工体量 + 程序化立面 + 原创 LED/招牌贴图）：
  - **亚细亚·卓悦城**：北立面 33 × 16.5 m 主 LED、西北切角副屏、西立面竖屏、屋顶招牌；
  - **商城大厦**：西南立面 26 × 14.6 m 红色“苏宁易购”LED、顶部 30 × 14 m 蓝色“商城大厦”招牌、竖幅；
  - **西侧商业体**：32 × 12 m 时尚/影城广告牌与红色腰带；
  - **东北酒店塔楼**：20 层 76 m 暖米色石材 + 屋顶红牌。
- **德化步行街**：128 栋 3–6 层店面主体（8.5–15.5 m 面宽）+ 811 个附件（主招、二层招、竖招、雨棚、橱窗、空调外机、屋顶 LED），共 939 个 `Shopfront_*` 构件；北口三间四柱牌坊（绿瓦、匾额、楹联）。按 2026 年 7–8 月街心玻璃房拆除后的通透街口表现，不出现违建玻璃房。
- **街区建筑**：`Bldg_*` 634 个（606 个 OSM 轮廓 + 补充体量），按 UV 砖纹生成立面、暖色亮窗约 6–8%；远景 56 栋 `Skyline_*` 防止航拍出现“世界边缘”。
- **地面系统**：青灰花岗岩铺装（1.2 × 0.6 m）+ 同心环带/24 条放射带 + 黄铜嵌条；`Roads_Asphalt`、标线、斑马线；下沉花园（22 × 24 m、深 3.4 m，镜面水池、金环雕塑、垂直绿墙、玻璃栏板）；西辅广场草坪与步道；46 个独立积水镜面对象。
- **街道生活**：`props.py` 生成松树/法桐/绿篱/花箱、智慧灯杆、红绿灯、公交/出租车/轿车、电动车、106 个行人、地铁 A/B/D/H/K 出入口与施工围挡、护栏、垃圾桶、石球、长椅、导向牌等 458 个 `Street_Props` 对象。

### 5. 程序化材质与原创贴图

- **`textures.py`**：Pillow 生成 73 张 PNG（70 张被场景使用）：亚细亚/苏宁易购/银基 LED 屏、各店铺招牌、钟面、国旗、路牌、地铁标识、喷绘围挡等；不依赖外部版权图片。
- **`materials.py`**：350 个材质，关键节点逻辑：
  - **白色干粘石**：奶油白基色 + 微颗粒噪声凹凸 + 纵向拉伸噪声雨痕 + 檐下横向污带 + 底部青苔/锈黄流痕；
  - **绿色琉璃瓦**：檐口 U 向正弦瓦垄 + 程序 UV 瓦面；釉面高光、积灰变暗、地衣/泛碱斑；
  - **汉白玉**：噪声石纹 + 竖向雨渍拉伸 + 接缝积灰；
  - **花岗岩铺装**：世界坐标砖纹 + 双尺度积水遮罩驱动粗糙度 `0.28 → 0.018` 与基色变深；叠加独立积水镜面网格（粗糙度约 0.01）；
  - **幕墙/石材立面**：UV 砖纹把窗格变成“砖”、墙体变成“灰缝”，白噪声控制 6–8% 暖色亮窗；竖向雨痕、脏污与底部潮湿；
  - **玻璃/水面/植被/旗帜**：独立玻璃、镜水池、绿墙、叶片与旗帜材质。

### 6. 灯光、大气与相机

- **天空**：程序化冷灰渐变穹顶 + 低对比云层噪声；世界背景与穹顶匹配。
- **体积雾**：指数高度雾盒（3200 × 3200 × 1600 m，底面基准密度 0.0026，高度尺度 250 m；`ShaderNodeVolumeScatter` + 世界位置指数衰减，避免可见顶边）。
- **51 盏灯**：
  - 4 组塔身暖色泛光 + 塔顶窄光束 + 门楼/旗杆补光；
  - 地铁棚冷白面光、店铺暖色橱窗、屏幕溢色面光（亚细亚粉紫、苏宁红、商城蓝）、广场暖色灯杆与松树投光；
  - 环境冷色天光与暖色地面反射形成冷暖对比。
- **12 个相机**：见上表，按 12 个机位逐一布光验证。
- **雨夜氛围**：215+ 栋建筑亮窗、LED 屏、霓虹招牌、湿地粗糙度遮罩、镜面水池、46 处积水与体积雾共同构成。

### 7. 渲染与后期

- **渲染器**：Blender 5.0 Cycles / OptiX，RTX 5090 D v2；AgX 色彩管理，曝光 +0.42；
- **成品**：12 张 1920×1080、192 采样（自适应阈值 0.012，OIDN 降噪）；主视觉 2 张 2560×1440、256 采样；
- **后期**（`postprocess.py`，NumPy + Pillow）：
  - 高光提取（亮度阈值 0.70）→ 7 / 22 / 55 px 三级高斯辉光，Screen 混合强度 0.75；
  - Film-like 对比度曲线（中心 0.42，×1.06）+ 饱和度 ×1.07；
  - 冷阴影/暖高光分离色调 + 暗角（强度 0.86）+ 细颗粒（σ=0.006）；
  - 仅对成品 PNG/JPG 应用，不改变 `.blend` 原始渲染。

### 8. 漫游动画

`render_walkthrough.py` 生成 10 秒三镜头短片（240 帧，1280×720，Cycles OptiX 28 采样 + OIDN）：

| 镜头 | 路径 | 帧数 | 焦距 |
|---|---|---:|---:|
| A 广场推进 | (3.2, −105.0, 1.78) → (4.4, −82.5, 1.72)，目标 (4.5, 0, 29.5) → (2.5, 0, 28.5) | 84 | 20.5 mm |
| B 德化街步行 | (24.5, −190.0, 1.65) → (24.3, −146.0, 1.65)，目标 (21.5, −85, 14.5) → (20.5, −72, 13.5) | 96 | 20.0 mm |
| C 无人机升空 | (28, −150, 8) → (34, −225, 90)，目标 (6, 0, 24) → (8, 4, 8) | 60 | 24.0 mm |

逐帧 `postprocess.py`（强度 0.8）后由 FFmpeg 编码 H.264 / yuv420p / 24 fps，首尾淡入淡出。

### 9. 研究依据与时间线

| 时间 | 事件与转译 |
|---|---|
| 1971-07-01 / 09-29 | 二七纪念塔动工 / 落成：双五角形联体、63 m、14 层；白色干粘石、绿琉璃瓦飞檐、三层基座 |
| 2022-10 → 2023-02 | 南广场改造：青灰花岗岩铺装、树木、升旗台、智慧灯杆；原二七宾馆用地转辅广场 |
| 2023-03-31 | 二七广场隧道主线通车，地面慢行空间整合 |
| 2023-08-06 | 亚细亚以“亚细亚·卓悦城”重装开业（地上 6 层 + 负一层美食街区 + 屋顶集装箱空间） |
| 2025-09 | 裸眼 3D 大屏（茉莉花主题）成为夜经济亮点；人民网报道南广场、德化步行街改造已实施 |
| 2026-02 | 德化步行街业态提升：计划春节前部分完工、五一前整体焕新 |
| 2026-07-30 → 08-15 | 德化街北端 4 处街心玻璃房（“德化十二坊”部分，324.8 m²）依法拆除完毕，场景按通透街口表现 |
| 2026-11-19 | 二七广场地铁站 8 个出入口调整；I 口施工关闭，场景布置 A/B/D/H/K 五口及 I 口施工围挡 |

完整来源链接见 [docs/RESEARCH_2026.md](docs/RESEARCH_2026.md)。

### 10. 研究依据与诚实的边界

- 本项目是**研究驱动的艺术化重建**，不是测绘级数字孪生。下沉花园为回应“下沉空间”更新议题的设计性介入；德化街 128 栋店面、招牌与租户为程序化/代表性内容，非 2026 年真实租户清单；非地标建筑高度、部分英雄建筑高度与 LED 亮度为合理推断。
- 二七塔斗拱、瓦当、滴水、栏杆雕花等细部做了简化或再设计，塔内展厅未建模。
- 天气设定为阴雨黄昏/蓝调时刻，不是特定日期的气象记录。
- 后期班次：成品图在原始渲染上叠加了电影感调色；`.blend` 打开后直接 F12 得到的是未经后期的基础渲染。

---

## 仓库结构

```text
zhengzhou-erqi-square-2026/
├── README.md
├── LICENSE
├── CREDITS.md
├── blend/
│   └── Zhengzhou_Erqi_Square_2026.blend      # Blender 5.0 工程（贴图已打包）
├── renders/
│   ├── HERO_01_Erqi_Tower_South_Front_1440p.jpg   # 主视觉 2560×1440
│   ├── HERO_02_Dehua_Street_1440p.jpg
│   ├── 01…12 *.jpg                           # 12 个 1080p 机位成品
│   ├── 00_Overview_Contact_Sheet.jpg         # 十二机位总览
│   ├── site_plan.png                         # 机位与空间结构图
│   └── Erqi_Square_2026_Walkthrough.mp4      # 10 秒漫游
├── source/
│   ├── scripts/                              # 13 个 Blender/Python 管线脚本
│   │   ├── osm_parse.py                      # OSM XML → 局部切平面 JSON
│   │   ├── tower.py                          # 二七塔 + 基座/栏杆/门楼/旗杆
│   │   ├── city_ground.py                    # 广场/道路/下沉花园/积水
│   │   ├── city_buildings.py                 # 建筑/英雄体/德化街店面/天际线
│   │   ├── props.py                          # 树木/车辆/行人/灯杆/地铁口/牌坊
│   │   ├── textures.py                       # Pillow 原创贴图
│   │   ├── materials.py                      # 350 个程序化材质
│   │   ├── build_scene.py                    # 组装、51 灯、12 相机、保存 .blend
│   │   ├── render_views.py / render_walkthrough.py / postprocess.py
│   │   └── make_plan.py / test_tower.py
│   ├── data/
│   │   ├── osm_area.osm                      # OSM 原始数据（bbox 113.653,34.7475 → 113.668,34.759）
│   │   └── osm.json                          # 解析后的 606 建筑 / 197 道路 / 160 POI
│   └── assets/textures/                      # 73 张原创 PNG（招牌/LED/钟面/旗帜等）
└── docs/
    ├── TECHNICAL_PIPELINE.md                 # 超详细技术路径、公式、参数与脚本映射
    ├── RESEARCH_2026.md                      # 2026 年现状研究与资料来源
    ├── PROJECT_NOTES.md                      # 场景参数、机位、材质、边界
    └── CREDITS_ARCHIVE.md
```

---

## 复现方式

环境：Blender 5.0（Cycles / OptiX 或 CUDA）、Python 3.11+、Pillow、NumPy、FFmpeg 7+；字体使用 Windows 自带微软雅黑/黑体/楷体/Arial/Impact。

```bash
# 1) 重新解析 OSM（可选；仓库已提供 osm.json 与原始 osm_area.osm）
blender -b --factory-startup --python source/scripts/osm_parse.py

# 2) 重新生成 73 张贴图
blender -b --factory-startup --python source/scripts/textures.py

# 3) 从零重建场景（输出到 source/blend/Zhengzhou_Erqi_Square_2026.blend）
blender -b --factory-startup --python source/scripts/build_scene.py

# 4) 渲染指定机位（示例：全部 12 机位，1920×1080，192 samples）
blender -b source/blend/Zhengzhou_Erqi_Square_2026.blend --python source/scripts/render_views.py -- \
  CAM_01_South_Front,CAM_02_Dehua_Street,CAM_03_Erqi_Road_North,CAM_04_Renmin_Road,CAM_05_Xidajie_East,CAM_06_Zhengxing_West,CAM_07_Aerial,CAM_08_Sunken_Garden,CAM_09_Tower_Base,CAM_10_Dehua_Entrance,CAM_11_Asia_LED,CAM_12_Northwest_Corner \
  1920 1080 192 raw

# 5) 后期（例：主视觉）
python source/scripts/postprocess.py renders/raw_CAM_01_South_Front.png renders/final.png

# 6) 讲漫游短片（240 帧 → MP4）
blender -b source/blend/Zhengzhou_Erqi_Square_2026.blend --python source/scripts/render_walkthrough.py
ffmpeg -framerate 24 -i renders/walk/frame_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 17 \
  renders/Erqi_Square_2026_Walkthrough.mp4
```

> 说明：脚本以 `source/` 为根目录，重建结果写入 `source/blend/`；仓库根目录 `blend/Zhengzhou_Erqi_Square_2026.blend` 为本次交付的同一构建副本。操作系统/显卡不同时渲染时间会有差异。

**打开工程**：进入 Blender 5.0 → 打开 `blend/Zhengzhou_Erqi_Square_2026.blend`；选中 `CAM_01_South_Front` 按 `Ctrl + 小键盘 0` 设活动相机，按 `F12` 重渲；视口进入相机视角后按 `Shift + ~` 进入第一人称行走（WASD + 鼠标）；Outliner 按 `Erqi_Tower / Ground_Roads_Plaza / City_Buildings / Street_Props / Lighting / Cameras` 六个集合组织。

---

## 英文摘要 (English Abstract)

**Zhengzhou Erqi Square 2026 — Procedural District Reconstruction in Blender 5.0.** A research-driven, art-directed reconstruction of Zhengzhou's Erqi Square as of December 2026. The project fuses 606 real OpenStreetMap building footprints and 197 road centerlines with hand-built hero assets: the twin pentagon Erqi Memorial Tower (63.32 m, ten tiers, three-tier marble podium, clock pavilion, red star), the Dehua pedestrian street (128 procedural shopfronts), and four hero commercial buildings with original LED screens. All 73 sign/LED/clock/flag textures are generated procedurally with Pillow; 350 node materials encode rain-streaked dry-pebble stone, glazed green tiles, white marble, wet granite pavers with puddle roughness (0.28 → 0.018), grime and window lighting. Fifty-one lights, an exponential height-graded haze volume, overcast blue-hour sky and puddles drive a 12-camera Cycles/OptiX package plus a 10-second three-shot walkthrough, finished with a custom bloom / split-tone / vignette / grain pass. It is an artistic and openly documented reconstruction, not a survey-grade digital twin.

---

## 许可与致谢

- **代码与脚本**：MIT License（见 [LICENSE](LICENSE)）。
- **地图数据**：© OpenStreetMap contributors，Open Database License (ODbL) 1.0 — 原始 XML 与解析后的几何均遵守 ODbL；请保留署名。
- **研究资料**：百度百科、河南省文物局、河南省人民政府、人民网河南频道、河南日报、澎湃新闻、2026 年相关公开报道；来源链接见 [docs/RESEARCH_2026.md](docs/RESEARCH_2026.md)。
- **参考图像**：Wikimedia Commons（Windmemories 等，CC BY-SA）仅用于造型与空间关系研究对照，未打包、未贴图进工程；场景全部贴图、模型、屏幕画面、钟面、旗帜均由本仓库脚本生成。
- **字体**：贴图文字使用本机系统字体（微软雅黑、黑体、楷体、Arial、Impact），字体文件不随仓库分发。
- 完整致谢见 [CREDITS.md](CREDITS.md)。

---

## 延伸与后续方向

- 更高精度：用无人机摄影测量/激光点云替换 OSM 推断体量；用实拍 HDRI 替换程序化天空；用 PBR 扫描材质（Quixel Megascans 等）替换程序化干粘石/琉璃瓦/花岗岩；为塔身增加实体斗拱、瓦当与滴水几何。
- 交互与实时：将 FBX/材质经 UE5 导入管线（Nanite + Lumen + 局部体积雾/雨系统）转为可玩 5v5 关卡，已在本地另行推进（不在本仓库范围内）。
- 许可注意：若将本工程用于公开演示，请保留 OSM 署名与 [CREDITS.md](CREDITS.md) 中的来源说明。
