# 瑞鹤图 · 清晓

北宋政和二年，正月十六。御沟里一片白羽随波打转，水面上是灯火将熄的宣德门。镜头从雾里升起，沿朱扉、炉烟、铺作和瓦垄走到屋脊，再跟随一只丹顶鹤越过端门。最后七秒，十八只飞鹤渐次展开，另两只留在鸱尾上。

**已完成 ·  60 秒 · 1280 × 720（1K / 720p）· 16∶9 · 24 帧每秒 · 1440 帧 · 48 kHz 立体声**

## 交付状态与打开方式

**[下载完整成片](https://github.com/Qsualified/RuiHeTu/raw/refs/heads/main/RuiHeTu_1K.mp4)** · [视频文件](RuiHeTu_1K.mp4) · [工程](RuiHeTu.blend)

成片已通过完整解码检查。工程使用 Git LFS，下载整个工程请先安装 Git LFS，再克隆仓库。仅观看视频可直接下载 MP4。

```sh
git lfs install
git clone https://github.com/Qsualified/RuiHeTu.git
cd RuiHeTu
git lfs pull
```

- [打开 Blender 工程](RuiHeTu.blend)请用 Blender 5.3。移动时将工程与同级的 [assets](assets/) 一起复制。工程默认停在末帧，按 **Shift + ←** 回到开头，空格播放，**F12** 渲染当前帧。复杂场景实时预览可能跳帧。
- 默认实体模式便于检查网格和运动。数字键盘 **0** 进出相机视图，中键拖动可绕看。实体模式只显示简化材质，完整天光、体积云与羽色请看渲染结果。
- [迭代记录](迭代记录.md)收录三组独立审查、反打试拍及取舍。[交付报告](交付报告.md)记录最终规格和校验值。

## 可选 · 重新渲染与自动封装

成片与工程可直接打开。需要重新生成原帧时，在 Windows 中双击 [一键渲染成片.bat](一键渲染成片.bat)。它会切换到自身所在的工程目录。原帧已清理，全新运行从第 1 帧开始。默认每补完 5 帧退出 Blender，等待 20 秒再开下一批。末批结束不额外等待。间隔按时间控制，不读取 GPU 温度。

在工程目录打开 PowerShell，可用以下命令调整计划。第一条仅检查，不启动 Blender、不等待也不封装。第二条会实际渲染指定范围。

```powershell
.\一键渲染成片.bat --dry-run
.\一键渲染成片.bat --first 58 --last 120 --batch-size 3 --cooldown 30
```

| 参数 | 环境变量 | 默认值 | 含义 |
|---|---|---|---|
| `--first` | `FIRST` | 1 | 起始帧，包含该帧 |
| `--last` | `LAST` | 1440 | 结束帧，包含该帧 |
| `--batch-size` | `BATCH_SIZE` | 5 | 每批实际补渲帧数，至少 1 |
| `--cooldown` | `COOLDOWN` | 20 | 批间暂停的整秒数，0 关闭暂停 |

命令行参数优先于环境变量。下面的环境变量只影响当前 PowerShell 会话及其子进程。

```powershell
$env:BATCH_SIZE = '4'
$env:COOLDOWN = '25'
.\一键渲染成片.bat --dry-run
```

1. [render_cool.py](scripts/render_cool.py) 用系统 Python 检查全片编号。已存在的 1280 × 720 PNG 需要通过文件尾、校验码和像素解码检查。缺帧、空文件、损坏文件或错误尺寸都会列入待补清单。只补指定范围内的帧。
2. [render.py](scripts/render.py) 由调度脚本交给 Blender，按批渲染清单中的帧。请用批处理或 `python scripts/render_cool.py` 启动。需要中断时可在批处理窗口按 Ctrl+C，确认停止后再运行同一入口即可续渲。保留 `frames/` 的原编号。若改过场景，旧画面即使尺寸正确也会被复用，应将受影响帧先移到备份目录。
3. 范围外仍有缺帧时会显示剩余数量并正常结束。第 1–1440 帧全部有效后自动调用 [encode.py](scripts/encode.py)，混入 [Qingxiao.wav](assets/Qingxiao.wav)，输出工程根目录的 `RuiHeTu_1K.mp4`，采用 H.264、BT.709、24 fps、60 秒、48 kHz 立体声 AAC。编码期间使用 `.partial.mp4` 临时文件，成功后才改为正式名称。若编码中断，重新运行入口即可。已有同名正式成片会保留，需重新封装时先将旧成片改名。
4. 本机默认 `PYTHON` 为 `D:\Python\Python313\python.exe`，`BLENDER` 为 `E:\Steam\steamapps\common\Blender\blender.exe`。换机时可设置这两个环境变量指向相应的可执行文件。系统 Python 需要 Pillow 与 imageio-ffmpeg，仓库不含本地依赖目录。安装可运行 `python -m pip install Pillow imageio-ffmpeg`。

## 在时间轴上找画面

镜头由时间线上的 11 个相机标记切换。下表时间按第 1 帧从 0 秒开始算，帧号包含首帧与末帧。

| 开始 | 帧号 | 画面 |
|---|---|---|
| 0 秒 | 1–120 | 御沟贴水起升，浮羽、朱杈和残灯倒影 |
| 5 秒 | 121–222 | 回到御街中轴，五门、曲尺廊、朵楼和子母阙同现 |
| 9.25 秒 | 223–300 | 石刻、铺首、七行金钉，抬向宣德门额 |
| 12.5 秒 | 301–396 | 露台折沿炉，碎炭、灰壳与余烟 |
| 16.5 秒 | 397–540 | 横移看七铺作、下昂、阑额与纱灯 |
| 22.5 秒 | 541–672 | 沿举折瓦面上升，穿过低云接近西吻 |
| 28 秒 | 673–816 | 左鹤曲颈回眸，张翼稳身 |
| 34 秒 | 817–960 | 右鹤从足面推至喙尖，昂首两啼 |
| 40 秒 | 961–1152 | 跟随 01 号飞鹤，看翼下和宫内屋面交替入画 |
| 48 秒 | 1153–1272 | 俯看鹤群回旋，视线转回端门 |
| 53 秒 | 1273–1440 | 镜头落在中轴，低檐高天、两鹤立吻与十八鹤盘空 |

## 三维空间与资料边界

工程以米为单位，X 向东，Y 向北，Z 向上。原点在正脊中点的地面投影。御街从南向北通向宣德门，观者面北时西在左、东在右。主楼城台高 12 米，两处鹤足承面高 39.15 米。主楼、门道、露台、曲尺廊、阙楼、御沟、灯山、宫墙和远处院落处于同一场景。云用三维密度场，水面反射来自场景。合成节点只处理颜色、柔光与镜头效应。

这是以外景为重点的艺术复原。按委托采用五门重檐，综合了政和二年画面和北宋晚期门制。题序记“次夕”，本片以诗中的“清晓”安排晨光。远景院落与街坊以轮廓和空间为主，内藏榫卯、完整内装和城中每座屋宇的确切位置没有逐一复原。鸟翼和流云采用物理关系约束的程序动画，灯火与反照也有人工布光。

- [史料、时代取舍与材质来源](notes/考据.md) · [梁架、瓦作、鸱尾与彩画](notes/architecture.md)
- [鹤群体尺、羽色和运动](notes/cranes.md) · [末帧每只鹤的坐标](notes/鹤位.md) · [灯山、纱灯与仪仗](notes/festival.md)
- [立体声母带](assets/Qingxiao.wav) · [录音来源、使用许可及修改说明](notes/sound.md)

两段丹顶鹤鸣声取自 [Jono](https://www.inaturalist.org/observations/307816776) 与 [Jennifer Rycenga](https://www.inaturalist.org/observations/197351938) 的 [CC BY](https://creativecommons.org/licenses/by/4.0/) 野外录音，经剪辑、变速、滤波和立体声混合。分发时请保留声音署名与许可说明。

## 文件与重渲

[工程文件](RuiHeTu.blend)已经保存几何、材质、动画、相机、光源和声音条。打开它不需要运行 Python 建模脚本，也不需要另下载模型。工程内打包 12 张纹理、6 份 OpenVDB 和 1 份立体声。此机 Blender 5.3 仍会从磁盘装入体积网格。若仅保留单个工程文件，在可写目录内使用“文件 → 外部数据 → 解包资源 → 使用原位置的文件”，再重开即可恢复这些资源。仅供重建的雕刻母稿和录音分段保存在工程包的 assets 内。

| 需要调整的部分 | 对应脚本 |
|---|---|
| 总装配、可见性和默认画面 | [build.py](scripts/build.py) |
| 模数、柱网、铺作、举折和脊饰 | [architecture.py](scripts/architecture.py)、[arch_geometry.py](scripts/arch_geometry.py)、[arch_joinery.py](scripts/arch_joinery.py)、[arch_roof.py](scripts/arch_roof.py)、[arch_ornaments.py](scripts/arch_ornaments.py) |
| 城台、门扇、广场、水与街坊 | [masonry.py](scripts/masonry.py)、[district.py](scripts/district.py)、[city.py](scripts/city.py) |
| 节物、灯火和风动 | [festival.py](scripts/festival.py) |
| 鹤体、飞行与落羽 | [cranes.py](scripts/cranes.py)、[flight.py](scripts/flight.py) |
| 云雾、天空和摄影 | [make_clouds.py](scripts/make_clouds.py)、[sky.py](scripts/sky.py)、[cinema.py](scripts/cinema.py) |
| 混音、渲染和封装 | [sound.py](scripts/sound.py)、[render.py](scripts/render.py)、[encode.py](scripts/encode.py) |

打开现有工程不依赖建模脚本和系统字体。仅重新生成音轨才需要 NumPy 与 SciPy。仅从源码重建全部几何才需要运行 build.py，它会写入同名工程，并使用本机 `C:\Windows\Fonts\STKAITI.TTF` 生成匾额。已保存的匾额是网格。若要重建，请在工程副本中操作。
