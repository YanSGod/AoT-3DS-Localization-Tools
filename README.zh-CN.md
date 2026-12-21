# 进击的巨人 3DS 翻译工具

![3DS Localization Tools](cover.png)

[English](README.md) · [下载离线工具包](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/latest)

用 **Script Studio** 对照日文原文和原图翻译，再用 **Script QA** 检查译稿。生成一次原文库后，双击 **studio.html** 就可以选游戏。

| 日版游戏 | 索引 | 可提取内容 |
| --- | --- | --- |
| 人类最后之翼 CHAIN | CHAIN | 系统文本、程序文字、贴图 |
| 未来的坐标 | MNZ | 系统文本、片尾、程序文字、贴图 |
| 死地逃生 | JFS | 剧情、特典、程序文字、追加内容、贴图 |

## 生成本地原文库

解压工具包到可写目录。准备 Python 3.10 以上版本及自己已解包的日版文件。下列参数均为目录，换成实际路径，有空格时用引号包住。更新目录放在本体之前，按需要运行对应作品的命令。

```sh
python extract.py CHAIN update/romfs base/romfs update/exefs base/exefs
python extract.py MNZ update/romfs base/romfs update/exefs base/exefs
python extract.py JFS base/romfs base/exefs dlc/romfs
```

CHAIN 读取 `_catfiles_lists/system.cf`。《未来的坐标》读取日版 1.2 更新的 `0/00` 和片尾表 `D/84`。《死地逃生》读取 `DATA.BIN`。程序文字使用已解包的 `code.bin` 和 `icon.bin`。追加剧情可按需列出各个含 `aoc_*.bin` 或 `ContentInfoArchive_JPN_ja.bin` 的目录。缺少的文件和不匹配的字段会列入作品目录下的 `skipped.json`。只验证了索引对应的文件版本。

**贴图**　安装 `numpy` 和 `Pillow` 后，在提取命令末尾加 `--pictures`。贴图槽位包含图标、背景和不同按钮状态，部分日文只存在于像素中。

**可选识别**　安装 `onnxruntime`、`numpy`、`opencv-python-headless`，另备兼容的 RapidOCR 模型。所有需要的贴图提取完成后运行以下命令。

```sh
python ocr.py ch_PP-OCRv3_det_infer.onnx japan_PP-OCRv4_rec_mobile.onnx
```

## 编辑与保存

打开 **studio.html**，点击右上角「简体中文」。可以按游戏、分类、原文、译文和编号查找。《死地逃生》的事件标识和其他短串单独筛选。识别候选请对照原图确认或手动修订，未经确认的识别结果不进入导出原文。

按 **Ctrl + Enter** 前进一条。刷新或关闭前请点「导出译稿」，保存所有作品已编辑的行。下次用「加载译稿」接续，按作品、编号和原文核对。当前工具产出 JSON 译稿，尚无写回游戏功能。

生成的原文库和报告可能包含游戏内容，请留在本地。发行包只提供代码、定位索引和自编示例。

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
