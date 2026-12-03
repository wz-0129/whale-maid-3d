# 大肥鱼 · Q 版鲸鱼女仆 3D 模型

**[▶ 30 秒演示](demo/whale-maid-turntable-demo.mp4)** — 真渲染：Blender 5.3 无头模式（`-b`）打开 `whale_maid.blend`，逐帧把 `WhaleMaid` 空物体转 360°，360 帧 / 12 fps / EEVEE 20 采样 / 600×976 透明底出图，再拼成 30 秒转台。不是拿 `renders/` 里的图做轮播；只有相机为了不转出框退了 1.38 倍，场景灯光和材质没动。

参考图里我选了 **05 CHIBI BLUE MAID**：Q 版比例最适合做成 3D 手办，鲸尾、鳍耳、蓝渐变长发这三个记忆点也最鲜明。

![四视图](renders/sheet_turnaround.png)

![展示板](renders/board_presentation.png)

---

## 文件

| 文件 | 说明 |
| --- | --- |
| `whale_maid.blend` | Blender 工程（5.3）。全部物件已打组、挂在 `WhaleMaid` 空物体下，自带 5 个相机（正视/侧/背/主视觉/脸特写）+ 5 盏灯 + 世界环境 |
| `whale_maid.glb` | 导出模型，可直接拖进网页 / Unity / 其他软件（含顶点色、贴图、修改器已应用） |
| `renders/final_hero.png` | 主视觉 3/4 视角 1240×1650 |
| `renders/sheet_turnaround.png` | 正 / 侧 / 背 三视图（对照原设定图） |
| `renders/board_presentation.png` | 主视觉 + 脸部特写 + 围裙/鲸尾细节 |
| `renders/final_front/side/back/face/detail.png` | 单张原图（透明背景 PNG，可直接抠图用） |
| `tex/face.png` | 脸部贴图（眼睛/腮红/嘴，带 alpha，程序生成） |
| `scripts/*.py` | 生成这个模型的全套 Python 脚本（见下） |

## 造型要点（对着参考图做的）

- **头发**：深海军蓝 → 青蓝渐变的及腰长发，径向渐变烘焙在**顶点色**里；齐刘海带尖角发梢、两侧 S 形长鬓发、呆毛（那撮卷毛）、后脑一整片分层长发
- **鳍耳**：头侧 3 瓣鱼鳍状耳鳍，深蓝到浅蓝渐变
- **女仆头饰**：白色荷叶边发带 + 头侧两枚蓝色缎带蝴蝶结
- **女仆装**：海军蓝连身裙、白色彼得潘领、胸前白围裙（带荷叶边）、蓝缎带领结、泡泡袖 + 白色袖口、腰部束带、背后大白蝴蝶结
- **围裙**：白围裙 + 荷叶边包边 + 小鲸鱼刺绣（几何做的立体小鲸鱼）
- **裙子**：12 道褶的蓬裙 + 白色荷叶边下摆
- **袜鞋**：白短袜（带花边）+ 深蓝玛丽珍鞋（鞋头朝前、带搭扣和金属扣）
- **鲸尾**：从裙后伸出的鲸鱼尾，两片尾鳍，蓝→浅蓝渐变
- **脸**：Q 版大眼睛（瞳孔/虹膜渐变/双高光/睫毛）、腮红、小开口笑、淡眉 —— 全部画在贴图上，再用球面贴片贴在头上

## 怎么用

```
双击 whale_maid.blend          # Blender 5.3 打开
```

打开后：

- 想换角度：切到 `CAM_hero`（主视觉）或 `CAM_front`，按 `0`（小键盘）进相机视角
- 整个角色挂在 `WhaleMaid` 空物体下，选中它旋转 = 转台
- 灯光在 `Setup` 集合里；渲染引擎 EEVEE，`Standard` 色彩变换
- 头发颜色是顶点色（`Col` 属性），想改渐变直接改材质里的 Attribute 节点或重跑脚本

## 技术实现

不是手捏的，是**全程序化生成**：`scripts/` 里都是纯 Python，跑一遍就出模型。

| 脚本 | 作用 |
| --- | --- |
| `lib.py` | 网格库：旋转体、放样、沿曲线扫掠（椭圆截面）、荷叶边、椭球、顶点色、材质 |
| `char.py` | 头/颈/躯干/裙/四肢 + 脸部贴片 |
| `hair.py` | 头发壳体、刘海片、侧发、后发、呆毛、鳍耳、发带、蝴蝶结 |
| `dress.py` | 领子、围裙、荷叶边、束带、袖口、袜鞋、鲸尾、小鲸鱼刺绣、缎带蝴蝶结 |
| `scene.py` | 灯光、相机、渲染设置 |
| `build_all.py` | 组装全部并保存 .blend |
| `final_render.py` | 出图 + 导出 GLB |
| `tex/make_face.py` | 用 Pillow 画脸部贴图（外部 Python，Blender 里没用 PIL） |

重建一遍：

```bash
B="/Users/wz/Library/Application Support/Steam/steamapps/common/Blender/Blender.app/Contents/MacOS/Blender"
$B -b -noaudio --factory-startup -P scripts/build_all.py -- 800     # 建模 + 存 .blend
$B -b -noaudio -P scripts/final_render.py                           # 出图 + GLB
```

> 另外 `scripts/render_toon.py` + `scripts/toon.py` 是一版**赛璐璐（卡通）渲染**的实验：把所有材质换成 Shader-to-RGB + ColorRamp 的硬边光影，走的是教程里"二次元渲染预设"的思路。目前那版没加描边、偏平，只能算备选，想走插画风可以在这上面继续加 inverted-hull 描边。

## 学习来源

照着 B 站那期教程（[BV1Q2xq6dE3c](https://www.bilibili.com/video/BV1Q2xq6dE3c)，同一个角色）抄的几条思路：

- 头发用"曲线 + 自定义截面"做，不是一根根圆柱 —— 这里换成了 `tube()` 的椭圆截面扫掠，等价
- 发根要从头皮往外鼓一点再垂下来，不能从一点直接拉下来
- 后脑头发要分两层（一层底 + 一层发片），否则会露头皮 —— 这里是"后发 14 根贴着头骨的股 + 刘海/鬓发"
- 侧发要包住脸，但别盖住眼睛

## 还可以继续改的地方（老实说）

- 手是"手套式"的简形，没有分指
- 头发是壳 + 发片，不是一根根发丝，近距离看是块面感
- 尾巴目前偏"卡通"，如果你想要更真实的鲸尾弧度可以改 `dress.py:build_tail` 里的 spine 控制点
- 没有骨骼绑定；要动起来需要加 armature（模型是按部件分的，绑起来不算难）
