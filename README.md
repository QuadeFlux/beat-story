<p align="center">
  <img src="docs/beat-story.svg" alt="Beat Story" width="100%">
</p>

<p align="center">
  <strong>把一段故事和一首音乐，做成踩着鼓点的二维动画。</strong><br>
  Codex &nbsp;·&nbsp; Claude Code &nbsp;·&nbsp; 本地渲染 &nbsp;·&nbsp; 3.0.0
</p>

<p align="center">
  <a href="https://github.com/QuadeFlux/beat-story/releases/download/v3.0.0/BeatStory-3.0.0.zip"><strong>下载 ZIP</strong></a> &nbsp; / &nbsp;
  <a href="README.en.md">English</a> &nbsp; / &nbsp; <a href="#第一次使用">快速开始</a> &nbsp; / &nbsp;
  <a href="examples/lights/README.md">复现演示</a> &nbsp; / &nbsp;
  <a href="提示词模板.md">提示词模板</a> &nbsp; / &nbsp;
  <a href="#当前限制">使用边界</a>
</p>

<p align="center">
  <a href="examples/lights/README.md"><img src="examples/lights/preview.webp" width="704" alt="熄灯以后。少年用台灯向对面宿舍打招呼，窗灯隔空回应。"></a>
</p>

<p align="center">
  <strong>《熄灯以后》</strong> &nbsp;·&nbsp; 20 秒 &nbsp;·&nbsp; 10 个镜头 &nbsp;·&nbsp; 32 个拟音<br>
  <a href="examples/lights/lights.mp4">下载拟音版 MP4</a> &nbsp;·&nbsp;
  <a href="examples/lights/README.md">看分镜与配乐流程</a> &nbsp;·&nbsp;
  <a href="examples/lights/cues.csv">看逐帧卡点表</a>
</p>

熄灯后，对面只剩一扇亮着的窗。我闪了两下台灯，那个人也回了两下。**如果再闪一下呢？**

在这条片子里，我们先把整栋楼亮灯的瞬间留给《Chaikovsky》第 **91.634 秒**，再向前安排试探、回应和等待。成片播到 **15.450 秒**，鼓组进来，窗户一起亮了。

首页动图静音，MP4 保留开关声等原创拟音。想听它们跟音乐合在一起的效果，可以[用自己的同版音源重建](examples/lights/README.md#本地复现)。没有这首歌也能直接试下面的练习。

Beat Story 负责分析音乐、安排落点、绘制与合成。Codex 或 Claude Code 根据你的创意编排镜头和字幕，需要时为这一集写新代码。官网《半句话》是单独打磨的案例。包内的可编辑示例是《熄灯以后》，人物和镜头不会自动达到官网成片的精修程度。

## 第一次使用

[下载 ZIP](https://github.com/QuadeFlux/beat-story/releases/download/v3.0.0/BeatStory-3.0.0.zip) 并完整解压。用 **Codex** 或 **Claude Code** 打开包含 `README.md`、`requirements.txt` 和隐藏目录 `.claude` 的那一层文件夹。

先安装 Python 3.10+（推荐 3.12）、带 ass 滤镜和 libx264、AAC 编码器的 FFmpeg、ffprobe 和中文字体。打开项目终端，Windows 运行 `python install.py`，macOS 和 Linux 运行 `python3 install.py`。安装脚本只在项目内准备 Python 依赖并检查系统工具。缺少系统工具请看[系统依赖](#系统依赖)。也可以把下面的提示词交给编程助手协助安装。只在可信项目里运行脚本，单集的 custom.py 会执行本地代码。

- **想先看效果** → [先跑内置示例](#先跑内置示例)，不用准备音乐。
- **已经有故事和音乐** → [用自己的故事](#用自己的故事)，不用先跑示例。
- **想填表生成提示词** → 在解压目录里用浏览器打开 [提示词助手.html](提示词助手.html)。它只生成文字，把提示词复制到编程助手里才会开始制作。

两段提示词任选其一。Claude Code 在项目根目录也可以用 `/beat-story` 加上你的需求。首次使用请检查[系统依赖](#系统依赖)，绘制和渲染在本地完成，编程助手会消耗模型额度。

### 先跑内置示例

想确认电脑能否做出有声动画，直接复制这段。故事和镜头已经写好，手边没有音乐也能试。

```text
请读取并遵循当前项目的 .claude/skills/beat-story/SKILL.md。
检查运行环境，优先复用项目虚拟环境。缺少 Python 依赖时，在项目虚拟环境里按 requirements.txt 安装。

用内置的 homework 模板新建工程，做一条 20 秒、16:9 的《写不完的作业》有声预演。
优先用我放在 music/ 里的本地音乐，有多首就先让我选。
没有自备音乐时，用项目的 Python 运行 tests/gen_music.py music/demo，
选用生成的 music/demo/paper-rain-92.wav。

自动选取连续乐段，保留模板的故事、动作和中文叙事字幕，不加旁白。
让书落桌、学生停笔和最后拉远揭晓跟着音乐走。

请直接渲染，给我可播放的有声 MP4、关键帧拼图和卡点表。
保留可编辑工程，等我确认故事和节奏后再精修。
```

### 用自己的故事

把一首有权使用的本地音乐放进 `music/`，例如 FLAC、WAV、MP3 或 M4A。**只替换【故事】下面的一行就能开始。** 想做 30 秒，把片长改为 30 秒，并确保音乐足够长。

```text
请读取并遵循当前项目的 .claude/skills/beat-story/SKILL.md。
检查运行环境，优先复用项目虚拟环境。缺少 Python 依赖时，在项目虚拟环境里按 requirements.txt 安装。

请新建工程，制作一条 20 秒、16:9 的原创无旁白二维动画。

【故事】
[把这一行替换成你的一句话创意或完整剧本]

【音乐】
用我放在 music/ 里的本地音乐。找不到或有多首可选时，先问我。
请根据故事自动选择一段连续的音乐，把最精彩的剧情变化留给合适的重拍。

【第一版】
先用简约的二维人物，根据故事设计场景、分镜和动作。
让人物反应、道具、环境、运镜和拟音跟着音乐走，给停顿留出时间。
用中文叙事字幕把故事讲清楚，每句踩点出现。先让观众看到反转，再用字幕点题。

请直接渲染，给我可播放的有声 MP4、关键帧拼图和卡点表。
保留可编辑工程，等我确认故事和节奏后再精修。
```

## 三种音乐编排模式

上面的原创提示词默认自动选段。想指定时间，只需替换【音乐】的最后一句。**秒数从原曲开头算**，表中的 50 和 32 可以改成你听到的时间，也可以填小数。

| 你的想法 | 复制这一句 |
| :--- | :--- |
| 自动选段 | 请根据故事自动选择一段连续的音乐，把最精彩的剧情变化留给合适的重拍。 |
| 指定高潮 | 把反转第一次出现在画面里的那一帧对准原曲第 50 秒。倒推起点，保持音乐连续，给结尾反应留时间。 |
| 指定起点 | 从原曲第 32 秒开始连续播放，按照这段音乐里的节奏安排动作和揭晓。 |

连续落书、敲键盘，要听高潮前有没有足够多的鼓点。想表现漫长的等待，可以把最安静的一段留给犹豫。指定高潮时，先确认这首歌在那个时间点前后能容下铺垫和结尾。

## 看第一版

打开 `episodes/<工程名>/runs/v01/film.mp4`，看动作落下的瞬间能不能听到对应的声音。再看一次揭晓前的画面，检查字幕或构图有没有提前说破答案。下一轮直接告诉助手你想改哪一处。

> 第六次落书之前，让他愣半秒，抬头看一眼天花板。其他落点不动，保留旧版。

[更多提示词](提示词模板.md) · [自由创作与返修](#自由创作与返修) · [当前限制](#当前限制)

## 能做什么

| 你给出的方向 | 编程助手和 Beat Story 一起完成的工作 |
| :--- | :--- |
| 一句创意或现成剧本 | 助手安排动机、线索、分镜与反转，选择角色和道具，必要时补写本片的绘制代码。 |
| 一首本地音乐 | 引擎分析速度、起音和乐段变化，把镜头、动作和拟音放到同一张时间表上。 |
| 人物与场景 | 默认动漫侧影支持发型、眼镜、连帽衫、视线和手部目标。可从书房、办公室、咖啡馆等场景开始。 |
| 无旁白叙事 | 助手写字幕，引擎对齐入场和重点词。暖白正文、金色重点，短暂上移后保持稳定。 |
| 一次具体的返修 | 按镜头或时间点改动作、运镜和音效，保留旧版。换歌时另建工程重新排拍。 |

《熄灯以后》的宿舍楼、台灯和心形窗灯是为这条片子[单独编写的画面](examples/lights/scene/custom.py)。可以直接读代码改，也可以让助手按你的设定重新设计。

## 自由创作与返修

一句话也能开始。想让第一版更接近你的想法，可以补上**谁想做什么、哪个动作反复发生、最后一镜揭晓什么**。比如把下面这个故事填进[原创提示词](#用自己的故事)。

```text
到了下班时间，办公室里的人都在等别人先走。
有人来回拖同一个文件夹，有人反复拿起又放下背包。
实习生刚说完“那我先走了”，几台电脑接连合上。
镜头拉开，办公室只剩还没迈出第一步的实习生。
```

<details>
<summary><strong>选故事结构</strong> · 四种节奏和三个可运行模板</summary>

| 想讲的故事 | 可用的节奏结构 | 初始时长 |
| --- | --- | --- |
| 一次尝试，出现意外结果 | `short` 短篇反转 | 12 秒 |
| 东西越堆越多，人物越来越忙 | `build-drop` 持续升级 | 20 秒 |
| 担心了很久，答案出乎意料 | `wait-reveal` 等待揭晓 | 19 秒 |
| 连续几次落空，最后换个做法 | `repeat` 重复与反差 | 35 秒 |

这些结构预留了动作、切镜和字幕的位置。时长可以改，角色和剧情要根据你的想法重新编排。想看做好的例子，可以试 `homework`《写不完的作业》、`window`《玻璃上的黑点》和 `umbrella`《伞》。只有《伞》示例依赖指定版本《Chaikovsky》的固定选段。

</details>

<details>
<summary><strong>改镜头、换歌、重做人物</strong> · 可直接复制的返修提示词</summary>

### 换歌或改一处动作

选歌时，先听高潮前的十几秒。想演连续动作，找鼓点清楚的段落。想让观众屏住呼吸，找音乐先收住、再突然爆发的段落。你也可以直接指定原曲第几秒揭晓。

看完预演后，可以发时间点、截图，或直接这样说。

- 「第六次落书前，让他愣半秒。保留其他落点，别加音效。」
- 「拉远再快一点，学生趴下时让笔筒弹一下，别让镜头一直震。」
- 「换成我新放的那首歌，另建工程。保留人物和故事，按新歌重新排拍，再检查字幕有没有抢先揭晓。」

### 保留节奏，重做美术

默认人物是轻量二维动漫侧影，可选弧形偏分配连帽衫、外翘短发或盘发，偏分默认戴圆框眼镜（`"glasses": false` 摘下眼镜，`"hoodie": false` 换成圆领），瞳孔会跟着视线移动。也能调领口和袖口的颜色、轮廓光、比例和动作幅度。沿用旧造型时，在对应的角色设定中写 `"style": "classic"`。书房、办公室、咖啡馆等场景可以搭配桌椅、书本、手机、雨伞等道具。想做自己的角色或画风，可以给助手参考图和文字设定，让它在单片工程中补写二维绘制代码。

```text
从我确认的版本复制一个新工程，保留原版。
锁定音乐选段、帧率、镜头切点、动作接触帧、字幕和拟音时间。
把学生改成戴圆眼镜的短发少年，换成暖色纸片风和旧木桌。
先给我落桌特写和揭晓全景，检查手有没有握住笔、书有没有碰到桌面。
需要新画法就在项目里扩展，别改公共引擎。
等我确认后再输出 1080p，对比新旧卡点表，告诉我哪些帧变了。
```

</details>

<details>
<summary><strong>找到成片和工程</strong> · MP4、字幕、卡点表与版本目录</summary>

打开 `episodes/<工程名>/runs/v01/`，先看 `film.mp4` 和 `check.jpg`。后续版本默认保存在 `v02`、`v03` 等目录。继续修改时，请保留整个工程和原始音乐。

| 文件 | 用途 |
| --- | --- |
| `film.mp4`、`check.jpg` | 有声视频和带时间点的关键帧拼图 |
| `film.json`、`report.txt` | 这版工程的配置快照和构建报告 |
| `cues.csv`、`timing.json` | 主要动作落在哪一帧，依据是实测起音、推算拍还是剧情时间 |
| `fx.csv`、`motion.csv` | 拟音安排和连续动作明细，后者仅在有连续动作时生成 |
| `caption-beats.csv`、`captions.csv` | 默认模式下的入场和重点词卡点依据、实际字幕起止帧 |
| `film-nosub.mp4`、`story.srt`、`story.ass` | 烧录字幕时额外保留的无字幕视频和字幕文件 |

</details>

## 当前限制

- **音乐需要本地文件。** 单独的播放链接无法排拍。没有音频时可以先写故事、画分镜，或用[内置示例](#先跑内置示例)的合成曲试跑。默认用一个连续选段，不拼接、不循环、不变速，选段要够长。
- **节拍有可信度之分。** 自由速度、频繁变速或起音稀少的音乐可能需要手动指定高潮。C/D 级会优先用实测起音和剧情时间。连续书写等动作会在一段时间内细分，每一笔未必都对应一个真实鼓点。
- **人物和场景以预演为主。** 精细手指、自然步态、复杂打斗和多人接触需要额外开发。没有三维建模、任意角色自动绑定或从已有视频中提取角色再驱动的功能。
- **原生画幅为 16:9。** 默认 960×540，可输出 1920×1080，支持 30 或 60 fps。9:16 竖版需要另做构图。支持字幕、音乐和拟音，暂不提供配音或口型同步。
- **成片需要人看、也需要人听。** 自动检查能提示部分遮挡、笔尖偏移或音量问题。笑点是否成立、音效是否舒服，仍要看过一遍再判断。合成曲和《Chaikovsky》已做过测试，其他真实曲风的适配程度会有差异。
- **绘制和渲染在本地完成。** 默认流程不需要额外的生图或视频生成 API。编程助手仍会消耗模型额度，复杂画面、长故事和多轮返修都会增加用量。

## 系统依赖

准备 Python 3.10+、[Python 依赖](requirements.txt)、FFmpeg、ffprobe 和中文字体。带字幕的版本需要 FFmpeg 支持 `libass`。运行 `ffmpeg -hide_banner -filters`，检查有没有单独的 `ass` 滤镜。只做无字幕预演时可在 `build` 后加 `--no-sub`。

<details>
<summary>展开查看 Windows、macOS 和 Ubuntu 的安装提示</summary>

- Windows 已安装 Chocolatey 时可执行 `choco install ffmpeg -y`，中文字体可用微软雅黑。
- Ubuntu 可执行 `sudo apt install ffmpeg fonts-noto-cjk`。
- macOS 可使用系统的苹方或冬青黑。使用 Homebrew 时，安装带 libass 的 [ffmpeg-full](https://formulae.brew.sh/formula/ffmpeg-full)，在启动编程助手的同一终端执行下面两行。

```sh
brew install ffmpeg-full
export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"
```

新开终端后重新执行 `export`。需要指定字体时可设置环境变量 `BEATSTORY_FONT`，值为字体文件的完整路径。

</details>

## 手动运行

<details>
<summary>不使用编程助手，直接用合成曲跑通《写不完的作业》</summary>

在项目根目录运行。已有项目虚拟环境可跳过创建步骤。若 `episodes/first` 已存在，请换一个新工程名。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests/gen_music.py music/demo
.\.venv\Scripts\python.exe .claude/skills/beat-story/engine/bs.py new episodes/first --music music/demo/paper-rain-92.wav --template homework
.\.venv\Scripts\python.exe .claude/skills/beat-story/engine/bs.py build episodes/first
```

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tests/gen_music.py music/demo
.venv/bin/python .claude/skills/beat-story/engine/bs.py new episodes/first --music music/demo/paper-rain-92.wav --template homework
.venv/bin/python .claude/skills/beat-story/engine/bs.py build episodes/first
```

用自己的歌时，跳过 `gen_music.py`，把 `--music` 后的路径换成你的音频文件路径。路径含空格时用双引号括起来。需要高清输出时，在最后一条命令末尾加 `--width 1920`。

首次预演先用项目的 Python 运行 `.claude/skills/beat-story/engine/bs.py doctor` 检查环境。虚拟环境在本地创建，已有可用依赖就直接复用。下文省略解释器和脚本路径。

- `bs.py ref quick` 查看[首版速查](.claude/skills/beat-story/ref/QUICKSTART.md)。需要闭眼、伏案、眼镜下滑时查 `bs.py ref actor`。
- 新建节奏骨架时加 `--seconds 20 --brief`。默认自动选段，指定起点加 `--start 32`，指定高潮加 `--climax 50 --reveal-pos 0.8`。如还需对齐帧首，可在没有指定起点时加 `--align`，这会同时锁定起点。
- `bs.py onsets "music/song.flac" 49.5 50.25` 可独立查看原曲这一段的起音、低高频变化峰和前后电平。结果是 5 毫秒网格上的估计。
- 新工程可加 `--extras` 复制[翻页示例](.claude/skills/beat-story/examples/custom.py)。只在需要自定义组件时查[扩展接口](.claude/skills/beat-story/ref/custom.md)。

更多参数见[编排指南](.claude/skills/beat-story/ref/guide.md)和[连续动作示例](.claude/skills/beat-story/ref/motion.md)。

</details>

## 测试

[查看三平台测试记录](https://github.com/QuadeFlux/beat-story/actions/workflows/test.yml) · [本地测试脚本](tests/)

<details>
<summary>测试范围与本地复测命令</summary>

在已安装依赖的 Python 环境里运行以下命令，测试曲由 [gen_music.py](tests/gen_music.py) 本地合成。

```sh
python tests/test_sync.py
python tests/test_quick.py
python tests/smoke.py
```

第一项检查多种速度、无节拍和起音稀少的情况。第二项验证指定时间、示例和角色动作。第三项检查四种故事结构、三个模板的构建，以及笔尖位置、复制工程和无节拍处理。若有对应的本地音频，可用 `python tests/test_sync.py "你的音频路径"` 额外核对《Chaikovsky》的速度和高潮。

CI 使用 Python 3.12，不含商业音乐，也不覆盖《伞》的固定选段、人工试听或真实设备上的手动验收。

</details>

## 许可证

源码、配套文档和原创示例免费使用，采用 [MIT 许可证](LICENSE)。仓库不含商业音乐音频、《半句话》的专属制作工程或无影观察者角色素材。第三方工具、字体和自备素材各自适用其许可。发布作品前，请自行确认音乐、图片等外部素材的使用权。编程助手的模型额度由各自的服务商提供。

[官网](https://quadeflux.com/) · [Beat Story 教程](https://quadeflux.com/skills/beat-psychology/) · [X @Quadeflux](https://x.com/Quadeflux) · [版本记录](CHANGELOG.md) · [quadeflux@gmail.com](mailto:quadeflux@gmail.com)

<p align="center"><a href="#第一次使用">回到快速开始 ↑</a></p>
