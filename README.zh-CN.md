# 进击的巨人 3DS 翻译工具

[English](README.md) · [Studio 1.3.1 更新说明](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v1.3.1) · [模拟器补丁](https://yansgod.github.io/AoT-3DS-Patches/?lang=zh-Hans)

### [下载 Windows 单文件版](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-Studio-v1.3.1.exe)　·　[下载便携 ZIP](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-Studio-Portable-v1.3.1.zip)

![3DS Localization Tools](cover.png)

## Windows 桌面版

**Studio 1.3.1**　压制 SRT 字幕时，左右眼画面按同一时刻显示字幕，原片音频逐包复制并核对。旧工程若提示暂存影片的音频格式不匹配，请用原片和字幕重新生成。

| 日文索引 1.2.0（可选） | 适用场景 |
|---|---|
| [定位版](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-3DS-JP-Locations-1.2.0.aotindex) | 从自己的日版游戏提取文本，补充零散字段的位置。 |
| [全文版](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-3DS-JP-1.2.0.aotindex) | 包含相同定位信息，可直接查阅三作的 80,767 条非空日文原文。 |

**已有工程请先保存。** 在「索引与设置」中选择一种索引，启用后新建工程。旧工程继续使用原有缓存。《逃出死地》新增 1,122 个定长文本位置和 15 个程序字段，另有 5 项归回程序文本。这些字段仅供定位复核。

首次运行默认英文。点击首页右上角的语言选项或按 Ctrl + L 切换到简体中文，程序会记住选择。无需安装 Python。首次打开可用示例工程试译。要翻译游戏，选择对应日版作品并点「从 RomFS 目录提取」。输入译文后自动保存到工程内的 studio-draft.json，按 Ctrl + Enter 切换到下一条。镜像解包或视频处理所需程序可在「索引与设置」中配置。

测试译文时，如果遇到字间切线、黑屏或人物对白缺失，可到 [AoT-3DS-Patches](https://github.com/YanSGod/AoT-3DS-Patches/blob/main/README.zh-Hans.md) 按作品和版本查找修复补丁。

![文本翻译](screens/editor-zh.png)

[人类最后之翼 CHAIN](screens/chain.png) · [未来的坐标](screens/coordinates.png) · [逃出死地](screens/escape.png)

### 对照来源

- 在原文旁点「？」查看当前格式符并插入译文。保留 %ls、%02d 等格式以及不可见的颜色控制符。
- 「原文定位」以只读方式跳到原始字节。嵌套脚本显示成员内偏移，复用位置可切换。贴图可直接打开原始 PNG。
- 双击视频选择字幕。自动匹配同目录同名 SRT，也可手动关联。双击带时间码的字幕，生成本地 MP4 预览并定位。需要 Moflex 与 FFmpeg。没有时间码的文字不会自动推测位置。
- 直接扫描不要求下载索引。它不包含零散字段的完整定位，也不自动转录语音或烧录在画面中的文字。

### 图片与视频 AI 预览

**贴图**　选中贴图后点「AI 重绘」。有核准译文时优先使用它。对照原图检查排字、透明边缘与尺寸后再暂存。候选和高清母版保留在工程 AI 目录。

**视频**　打开「字幕与 AI」。已有滚动字幕时也可以单独听写全片。支持内嵌音轨、外置音频以及左右声道。选择原字幕并点「双轨对照」，可核对最新听写并生成独立复核稿。重叠行会同时保留，请人工去重、检查行宽和时序后再压制。外置原声只供预览和听写，压制不改变游戏原来的声音组织。视频画面里的滚动文字不会自动擦除或提取。

![双轨示例](screens/tracks.png)

联网功能需要兼容接口，发送前会列出目标和内容。请只发送有权分享的素材。音频模型须返回 SRT，压缩音频上限 24 MB。媒体 API 测试使用模拟响应，未验证真实服务。桌面源码入口为 desktop.py，另需 tkinterdnd2。

## 源码版与网页工具


用 **Script Studio** 对照日文原文和原图翻译，再用 **Script QA** 检查译稿。生成一次原文库后，双击 **studio.html** 就可以选游戏。

| 日版游戏 | 产品码 | 可提取内容 |
| --- | --- | --- |
| 人类最后之翼 CHAIN | CTR-P-BG2J | 系统文本、贴图、视频 |
| 未来的坐标 | CTR-P-AKPJ | 系统文本、片尾、贴图、视频 |
| 逃出死地 | CTR-P-AEVJ | 剧情、贴图、视频 |

## 从游戏直接提取

首次使用无需下载索引。Windows 可双击 **Start.cmd**。浏览器负责翻译和复核，桌面启动器负责解包、资源替换和构建。请使用文件副本。桌面版需要 Python 3.10 以上版本、Tk、NumPy 和 Pillow。

```sh
python -m pip install numpy Pillow
python launcher.py
```

1. **建立工程**　选游戏。已有 RomFS 用「从目录提取」，可追加更新、DLC 和 ExeFS 目录。已有解密本体可选「解包」，再指定新工程的父目录。进入「翻译器」开始编辑。
2. **批量导入**　支持 JSON、JSONL、CSV、TSV。推荐列名为 `game,id,src,dst`，也识别「作品、编号、原文、译文」。先核对作品与编号，附带原文时需一致。缺编号时仅匹配当前游戏中唯一的原文。同文多处、编号冲突、已有译文、控制符异常均不自动写入。预览后应用，撤销会保留之后手改的内容。
3. **AI 翻译**　在批量面板编辑规则、设置相邻剧情行数，保存命名方案或导入导出 JSON。预览并导出请求，在启动器选择模型和服务，确认地址后发送。支持 Ollama、OpenAI、DeepSeek、Claude、Gemini 和兼容接口。密钥仅在启动器填写。二次复核会额外发送一次。结果导回网页预览，确认后应用。
4. **贴图与立绘**　按路径及槽位导出 PNG。按原尺寸编辑后导入同一槽位。只填贴图文字不会自动重绘图片。
5. **视频**　三作共 90 个路径。网页可以分别导入、编辑和导出 SRT，字幕与主译稿单独保存。启动器可导出 AVI、导入成片，或为兼容的 400×240、布局 6 影片压制 SRT。左右眼按帧对显示同一条字幕。内嵌音轨用 MoflexTool 的 mix 命令从原片复制，并逐包校验。导入和构建均检查视频布局、音频编码、采样率和声道。旧工程如提示音频格式不符，请移走对应的暂存影片，用原片重新压制。视频重编码有损，帧数变化会终止导入。
6. **构建**　「含译稿构建」读取导出的 JSON 和已暂存素材，「仅贴图与视频」跳过正文。每次生成独立的 `Build-…/<Title ID>/romfs` 覆盖目录。通过「解包」建的工程还可选「整包」，指定构建结果里的 romfs 目录和新文件名。CCI 输出只含主游戏分区，另装更新可能覆盖本体。

镜像处理另需 3dstool，输出 CCI 另需 makerom，视频处理另需 MoflexTool 命令行版和带 libass 的 FFmpeg。把对应程序加入 PATH。工具包不附带这些程序。补汉字需本机宋体或通过 `AOT_FONT` 指定字体文件。使用同批输出的字库和数据。

### 《逃出死地》追加剧情写回

先在「索引与设置」导入[日版定位索引 1.2.0](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v1.3.1)，启用后新建工程。选择日版本体 RomFS，追加包含各 `ext_c.*/romfs` 的 DLC 根目录。也可分别选择包含目录表及各 `aoc_*.bin` 的文件夹。展开件须保留原始成员编号和哈希文件名。

前八篇可改 661 条显示文本、8 个目录标题和 8 条简介。标题与剧本首行自动同步，两处填写时译文须一致。9 条事件调用只读。标题最多 63 字节，简介最多 127 字节，按 UTF-8 计算。

在「构建与打包」中构建译文。输出目录下，追加内容位于 `0004008C001AE100/romfs`，本体和补字文件位于 `00040000001AE100/romfs`。请配套使用同批结果。输出仅含改动的 RomFS 文件。不会生成可安装的 DLC，也不会自动安装。运行和分支播放仍需自行验证。

**写回范围**　前两作系统表、《未来的坐标》片尾、《逃出死地》剧情及其复用脚本、支持的贴图与视频。程序字段、特典表和未归类短串暂时只供提取复核，构建用译稿请排除这些行。《逃出死地》新增汉字借位需要可用字槽索引。没有自动压行。

三作分别做过文字、字形、贴图和字幕样本构建。《逃出死地》另测了已解密 APP 的解包、重新打包和 RomFS 回读。其他整包路径、实机播放及真实模型输出尚待验证。

## 生成本地原文库

解压工具包到可写目录。准备 Python 3.10 以上版本及自己已解包的日版文件。下列参数均为目录，换成实际路径，有空格时用引号包住。更新目录放在本体之前，按需要运行对应作品的命令。

```sh
python extract.py BG2J update/romfs base/romfs update/exefs base/exefs
python extract.py AKPJ update/romfs base/romfs update/exefs base/exefs
python extract.py AEVJ base/romfs base/exefs dlc/romfs
```

CHAIN 读取 `_catfiles_lists/system.cf`。《未来的坐标》读取日版本体或 1.2 更新的 `0/00` 和片尾表 `D/84`。《逃出死地》读取 `DATA.BIN`。程序文字使用已解包的 `code.bin` 和 `icon.bin`。追加剧情可按需列出各个含 `aoc_*.bin` 或 `ContentInfoArchive_JPN_ja.bin` 的目录。缺少的文件和不匹配的字段会列入作品目录下的 `skipped.json`。只验证了索引对应的文件版本。 程序字段、特典与 DLC 需要额外定位数据。

**贴图**　安装 `numpy` 和 `Pillow` 后，在提取命令末尾加 `--pictures`。贴图槽位包含图标、背景和不同按钮状态，部分日文只存在于像素中。

**可选识别**　安装 `onnxruntime`、`numpy`、`opencv-python-headless`，另备兼容的 RapidOCR 模型。所有需要的贴图提取完成后运行以下命令。

```sh
python ocr.py ch_PP-OCRv3_det_infer.onnx japan_PP-OCRv4_rec_mobile.onnx
```

<a id="srt"></a>

## 网页版字幕轨

在源码版 `studio.html` 中展开「视频与字幕轨」，选中影片后导入 SRT。支持 UTF-8 或带 BOM 的 UTF-16，单个文件最大 8 MiB。列表为空时，请先检查工程是否包含视频路径。

每条字幕轨旁显示字幕条数。星号表示改动尚未导出。切换语言或影片后，页面会记住本次选择的字幕轨。「导出 SRT」只保存当前轨。关闭页面前请逐轨导出，主译稿不包含字幕。

每条字幕之间留一行空行。允许多条字幕同时出现。毫秒前可用逗号或小数点，导出时统一用逗号，编码为 UTF-8。

## 编辑与保存

打开 **studio.html**，点击右上角「简体中文」。可以按游戏、分类、原文、译文和编号查找。《逃出死地》的事件标识和其他短串单独筛选。识别候选请对照原图确认或手动修订，未经确认的识别结果不进入导出原文。

按 **Ctrl + Enter** 前进一条。刷新或关闭前请点「导出译稿」，保存所有作品已编辑的行。下次用「加载译稿」接续，按作品、编号和原文核对。要写回支持的资源，请使用桌面启动器。

## 可选索引

直接扫描会在本地缓存定位结果。把 .aotindex 拖到 Start.cmd 或点「导入索引」，可选择启用补充定位数据或打开随附原文。另建工程可使用新版索引，打开旧工程可恢复缓存版本。导出默认用途是分享位置，选择附带原文后请仅在本地保留。索引是发行页上的独立附件，可按需下载。命令行可加 --scan 强制扫描。

37 项自动检查包含模拟接口响应。尚未验证真实服务与实机。

## 译稿检查



1. 解压发行包，保留同目录的 **check.js**，打开 **index.html**，点击右上角「简体中文」。
2. 点击「示例」或导入 **example.json**。第一条译文漏掉了 `{name}`。
3. 选择随附的 **chars.txt**，第二条会提示缺少「回」。正式检查时请换成目标游戏支持的字符清单，每个字符写一次即可。
4. 可隐藏仅换行变化的记录。导出报告会保留当前筛选结果、原译文、行号及已有的 ID 或偏移。未公开的译稿请勿直接上传报告。

## 批量检查

使用 Node.js 20 或更高版本，无需安装依赖。

```sh
node test.js
node cli.js --ignore-lines --glyphs chars.txt example.json > report.json
node cli.js first.json second.json
```

退出码 0 表示无提示，1 表示有待复核项，2 表示输入出错。两个选项均可省略，同时使用时按示例顺序排列。

## 输入与判断

使用 UTF-8 JSON 数组，或带有 `strings` 数组的对象。每条记录需要字符串 `src`，译文 `dst` 缺失或为 null 时按空处理。可选字段为 `id` 和 `offset`。

- **blank** 检查空译文。
- **tokens** 比较常见 printf 占位符、花括号变量、简单标签及 `\c[2]` 一类控制符。允许具名变量和带位置编号的参数换序。
- **glyphs** 按自备字符清单查缺字，跳过空白和已识别控制符。
- **kana** 提示译文中的假名。
- **lines** 提示行数或末尾换行变化。

假名和换行需结合场景判断。工具不判定翻译准确性、像素宽度或全部游戏专用指令。发行包不含游戏文件。
