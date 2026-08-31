# GLB Inspector — 练习项目 spec

> 这份文档是完整 spec,可直接作为新对话的起始输入。
> 目标:2 小时内打通 hackathon 所需的全部技术链路。

---

## 0. 我的背景(给协助者)

- **Python / MATLAB scripting 熟练**,机械/电气工程背景,几何、CAD、装配树是母语
- **Node / npm / JavaScript 零经验**
- Git 只用过自己的 main 分支,没做过 merge
- 机器:**2018 MacBook Air,Intel,8GB 内存,核显 UHD 617**
- 已装好:Node LTS、npm、Python 3.12、trimesh / numpy / matplotlib
- 已注册:Tripo、Convex

**请逐文件给完整代码,并说明每个文件放在哪。JS 语法细节不用解释太多,直接给能跑的代码;但涉及"为什么这样组织"的地方请说一句。**

---

## 0.5 Hackathon 工具参考

活动:**Spatial Intelligence + Generative 3D Hackathon**
主办:Founders, Inc. (Fort Mason, SF)
赞助:World Labs × Tripo × mint.gg × Convex.dev

### 四个赞助工具(一条流水线的四层)

| 层 | 工具 | 做什么 | 产出 | 链接 |
|---|---|---|---|---|
| 环境 | **World Labs** | Large world models,从 prompt 或图片生成沉浸式可探索世界 | 整个场景/世界 | [worldlabs.ai](https://worldlabs.ai) |
| 物体 | **Tripo** | 快速 3D 资产生成,分钟级出 game-ready 物体 | 单个 GLB 网格 | [tripo3d.ai](https://tripo3d.ai) |
| 逻辑 | **mint.gg** | Agentic 创作平台 + 开发者工具,把世界和资产组装成可交互/可玩体验 | 玩法/agent 行为 | [mint.gg](https://mint.gg) |
| 状态 | **Convex.dev** | 实时后端基础设施,管理应用数据、状态、多人系统、agentic 体验 | 持久化/实时/多人 | [convex.dev](https://convex.dev) |

### 三个 Track

1. **Gaming & Interactive Worlds** — 可玩世界、游戏、多人体验、交互应用、实时 3D 场景
2. **Physical AI & Simulation** — 机器人、仿真、embodied agent、空间推理、训练环境、数字孪生 ← **我的目标 track**
3. **Creative 3D & VFX** — 视觉特效、虚拟制片、电影体验、创意工具、实时图形、不归入前两个的实验项目

### 奖品

每个 track 前两名各获:$1k World Labs credits + $1k Tripo credits + $1k mint.gg credits = **$3k/队**
Convex 额外发三个 membership(每 track 第一名各一个)

### 日程

| 时间 | 内容 |
|---|---|
| 8:30–9:00 | Check-in、早餐、领 API key |
| 9:00–9:15 | 开幕、规则、评审标准 |
| 9:15–10:00 | 赞助方 presentation(World Labs: Ian Curtis, Design; Tripo: Aiko Dai, Global Marketing US; mint.gg: Alex Carrabre, Co-founder; Convex.dev) |
| 10:00–1:00 | 上午 build block,mentor 可用 |
| 1:00–1:45 | 午餐 + 非正式进度 check-in |
| 1:45–6:00 | 下午 build block |
| 6:00 | 提交截止 |
| 6:00–7:00 | Demo + 评审 |
| 7:00–7:30 | 颁奖 + networking |

### 关键人物

- **Ian Curtis** — World Labs, Design。会做 partner presentation,跟 3D 场景生成最近
- **Aiko Dai** — Tripo, Global Marketing US。中文母语可能性高,技术细节问深的通道
- **Alex Carrabre** — mint.gg Co-founder,也是活动 host 之一
- **Wayne Sutton** — Convex

### 实际可用时间

8:30 到 10:00 被 check-in 和 presentation 吃掉,1:00–1:45 午餐,6:00 截止。**真正写代码大约 6 小时**。

---

## 1. 项目逻辑

给 Tripo 一个**带明确尺寸**的 prompt,量它生成的 3D 模型尺寸对不对。

```
prompt(带尺寸) → Tripo API → GLB → trimesh 量 bbox → 跟要求比 → 误差数字 → 网页展示
```

一句话结论(demo 时要说的):

> 给 Tripo 带尺寸的工程 prompt,尺寸词对输出比例没有影响。绝对尺度可以乘个常数修好,比例不行。

---

## 2. 判据设计

「尺寸不对」是两件不同的事,必须分开:

| | 含义 | 严重性 |
|---|---|---|
| **绝对尺度错** | 要 50mm,给了 1.0 单位 | 乘常数可修 |
| **比例错** | 要 5:3:2,给了 1:1:0.8 | **不可修** |

生成模型几乎肯定把输出归一化到单位包围盒,所以绝对尺度必然错,测出来不意外。

**主判据 = 长宽高比例保真度。**

```python
import numpy as np

def aspect_error(bbox_extents, requested_dims):
    """0 = 完美。排序是为了消掉朝向这个不关心的自由度。"""
    a = np.sort(np.asarray(bbox_extents, float))[::-1]
    r = np.sort(np.asarray(requested_dims, float))[::-1]
    a = a / a[0]
    r = r / r[0]
    return float(np.max(np.abs(a - r)))
```

排序的理由:模型可能把零件躺着生成。不排序的话,一个比例正确但朝向不同的模型会被误判为失败。

**副指标**(免费):`max(bbox)` 的绝对值。如果所有模型都落在 1.0 附近,直接证实「统一归一化」猜测。

---

## 3. 测试集

| 组 | prompt | 预期 |
|---|---|---|
| **T0 校准** | trimesh 生成的 50×30×20 方盒 | error **必须** = 0 |
| **T1 极简** | "rectangular plate, 50mm × 30mm × 20mm" | 最容易 |
| **T2 工程件** | "L-bracket, 50mm × 30mm × 20mm, M8 hole" | 真实零件 |
| **T3 对照** | "L-bracket"(**不给尺寸**) | 关键对照 |

- **T0 是地面真值。** 它不过,后面所有数字都不可信,先修代码
- **T3 是实验的支点。** 如果 T2 和 T3 比例基本一致,证明 prompt 里的尺寸数字完全没进入生成过程。这是可证伪的结论,不是感想

每组 3 个 prompt,共 9 次生成 + 1 个校准件。Tripo 免费额度(300 credits/月)够。

---

## 4. 目录结构

```
glb-inspector/
├── public/
│   ├── models/          # .glb 文件
│   └── results.json     # Python 输出
├── src/
│   └── main.js
├── analyze.py
├── fetch_tripo.py
├── index.html
└── package.json
```

**关键**:Vite 把 `public/` 映射到网址根目录。
`public/models/duck.glb` 在 JS 里是 `/models/duck.glb` — **不带 public**。这条搞混会浪费半小时。

---

## 5. 几何素材来源

分成两类,分别验证两件不同的事。**这个区分很重要**——否则出问题时无法判断是加载器坏了还是分析器坏了。

**A 类:已知好的文件 → 验证加载器**

Khronos 官方样本库:`github.com/KhronosGroup/glTF-Sample-Assets`
(旧的 `glTF-Sample-Models` 已归档,别用)

- `Models/Duck/glTF-Binary/Duck.glb` — 118 KB,最经典的测试件

Duck 加载不出来 = 代码问题,不是文件问题。

**B 类:已知尺寸的文件 → 验证分析器**

```python
import trimesh
box = trimesh.creation.box(extents=[50, 30, 20])
box.export('public/models/box_50x30x20.glb')
```

分析器跑完 bbox 不是 [50, 30, 20] = 代码错了。

---

## 6. Python 侧 spec

### `analyze.py`

**输入**:`public/models/*.glb`
**输出 1**:`public/results.json`

```json
[
  {
    "name": "t2_bracket_01.glb",
    "prompt": "L-bracket, 50mm x 30mm x 20mm, M8 hole",
    "group": "T2",
    "requested": [50, 30, 20],
    "bbox": [1.00, 0.82, 0.79],
    "aspect_error": 0.42,
    "abs_scale": 1.00,
    "watertight": false,
    "faces": 4212,
    "edges_nonmanifold": 18
  }
]
```

**输出 2**:`chart.png` — 横向条形图,x 轴 `aspect_error`,按 T0/T1/T2/T3 分组配色。T0 那根应该贴着 0。

**已知坑**:`trimesh.load()` 读 GLB 返回的是 `Scene` 不是 `Trimesh`(因为 glTF 有节点层级)。要先合并成单个网格才能算属性。不知道这点会卡很久。

### `fetch_tripo.py`

生成类 API **不是请求-响应**,是**提交 → 轮询 → 下载**。这是当天所有生成工具的共同模式,值得单独踩一次。

```python
# 1. 提交
POST https://openapi.tripo3d.ai/v3/generation/text-to-model
headers: {"Authorization": "Bearer {api_key}", "Content-Type": "application/json"}
payload: {"prompt": "...", "model": "v3.1-20260211"}
# → task_id

# 2. 轮询直到 status == success

# 3. 下载 GLB 到 public/models/
```

**API key 绝对不能写进前端 JS。** 全部在 Python 侧调用。用环境变量,不要硬编码。

**注意**:免费 Basic 计划生成的模型是公开的,CC BY 4.0,不可商用。练习无所谓。

---

## 7. Web 侧 spec

**用纯 JS,不用 TypeScript。** TS 在两小时练习里是纯摩擦(tsconfig、类型报错挡住 dev server)。

### 页面

左边 canvas 显示 3D 模型(鼠标可拖动旋转),右边表格显示该模型的指标,顶部按钮切换模型。

### Three.js 最小心智模型

能显示东西最少要四样,缺任何一样都是黑屏:

| 组件 | 对应 CAD 概念 |
|---|---|
| **Scene** | 装配树的根节点 |
| **Camera** | 视角 |
| **Renderer** | 绑到 canvas |
| **Light** | **没有对应物,最容易漏** |

加一个**渲染循环**(`requestAnimationFrame`,每秒 60 次重画)。这跟 matplotlib 画一次就完了不同。

### 必须知道的 import 路径

GLTFLoader 和 OrbitControls **不在** `three` 主包导出里:

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
```

写成 `from 'three'` 直接报错。

### 相机自动对焦

GLB 尺度可能是 0.001 也可能是 5000。相机固定的话,模型不是塞满屏幕就是看不见:

```js
const box = new THREE.Box3().setFromObject(gltf.scene);
const size = box.getSize(new THREE.Vector3());
const center = box.getCenter(new THREE.Vector3());
const dist = Math.max(size.x, size.y, size.z) * 2.5;
camera.position.set(center.x + dist, center.y + dist, center.z + dist);
camera.lookAt(center);
```

**这跟 `analyze.py` 算的是同一个 bbox。** 写前端的过程中会自己撞上"生成模型尺度任意"这个结论。

### `src/main.js` 结构

```
1. imports
2. 初始化: scene / camera / renderer / 两个灯 / OrbitControls
3. async loadResults()   → fetch('/results.json')
4. async loadModel(name) → GLTFLoader.loadAsync + autoFit + 销毁旧的
5. animate()             → controls.update() + renderer.render()
6. buildUI(results)      → 顶部按钮 + 右侧表格
```

**灯要两个**:`AmbientLight`(整体亮度)+ `DirectionalLight`(有明暗才看得出形状)。只给环境光模型是平的一片。

**切模型必须销毁旧的**:`scene.remove(old)` + 遍历 dispose geometry 和 material。8GB 上不 dispose,切五次就开始换页。

### 机器约束(务必遵守)

- canvas 固定 **600×400**,不要全屏
- `renderer.setPixelRatio(1)`
- 场景里同时只有一个模型

理由:Intel UHD 617 核显,8GB 内存。

---

## 8. 黑屏调试清单

按顺序查,覆盖绝大多数情况:

1. **控制台有没有红色报错** — 先看这个,别猜
2. **加灯了吗** — 标准材质没光就是纯黑
3. **模型在视野里吗** — 临时加 `new THREE.BoxHelper(gltf.scene)` 和 `new THREE.AxesHelper(1)`,能看见框就说明加载成功,只是相机不对
4. **`console.log(box.getSize())`** — 尺寸是不是 0.001 或 10000
5. **路径** — `/models/duck.glb`,不带 `public`

---

## 9. 时间表

| 时间 | 内容 | |
|---|---|---|
| 0:00–0:20 | `npm create vite` → 跑起来 → 一个旋转立方体 | 必做 |
| 0:20–0:50 | **GLB 加载 + autoFit + OrbitControls** | **必做,最重要** |
| 0:50–1:20 | `analyze.py` → results.json + chart.png | 必做 |
| 1:20–1:40 | fetch 读 JSON → 渲染表格 | 必做 |
| 1:40–2:00 | `fetch_tripo.py` 跑通一次 | 必做 |
| 2:00+ | 多模型切换按钮、Convex quickstart | 可砍 |

**0:20–0:50 那段做不完,后面全部推迟。先保它。**

---

## 10. Git 演练(单独 15 分钟,不算在计时里)

```bash
git init && git add . && git commit -m "init"
git checkout -b feature
# 改 index.html 里的标题 → commit
git checkout main
# 改同一行成别的 → commit
git merge feature        # 制造冲突
```

手动编辑冲突文件:删掉 `<<<<<<<`、`=======`、`>>>>>>>` 三行标记,保留要的内容,`git add` + `git commit`。

**做一次就够。目的是当天不慌,不是学会 git。**

hackathon 里真正的技巧不是 git 命令,是**开工前约定谁改哪些文件**。大部分冲突来自两人同时改一个文件,那是协作问题不是工具问题。

---

## 11. 完成判据

- [ ] 浏览器里能转动一个 GLB
- [ ] 页面上显示了 Python 算出来的数字
- [ ] T0 校准件的 `aspect_error` = 0
- [ ] 用 Python 调通一次 Tripo,拿到 GLB,`analyze.py` 吃下去了
- [ ] 手动解过一次 merge 冲突
- [ ] 跑了 `sysctl vm.swapusage`,有真实数字

六条打勾 = 当天技术风险清零,只剩组队和想法的问题。

---

## 附:GLB 是什么

**glTF** = Khronos Group 的实时 3D 传输格式,「3D 界的 JPEG」。
`.gltf` 是 JSON + 外部文件,`.glb` 是二进制单文件(所以是网上事实标准)。

| | STEP | STL | GLB |
|---|---|---|---|
| 几何 | B-rep,精确 NURBS | 三角网格 | 三角网格 |
| 材质 | 无 | 无 | 有(PBR) |
| 装配层级 | 有 | **无** | **有**(scene graph) |
| 用途 | 制造/CAD 交换 | 3D 打印 | 实时渲染 |

**GLB ≠ 带材质的 STL。** 它有节点树和父子变换 = 装配树。这也是 trimesh 读进来是 `Scene` 的原因。

**关于单位**:glTF 规范明确规定线性距离单位是**米**。所以格式本身能表达尺寸,但没有设计意图——没有公差、没有基准、没法声明「这个必须是 50mm」。

**所以失败全在生成模型一侧,不在格式。** 这个区分让项目论点更锋利:不是「格式不支持工程」,而是「格式支持,生成模型不遵守」。
