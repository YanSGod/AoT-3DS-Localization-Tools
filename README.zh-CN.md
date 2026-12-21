# 进击的巨人 3DS 汉化工具

[English](README.md) · [下载离线检查器](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/latest)

用于打包前检查译稿。支持三作工程使用的两种 JSON 结构，也适用于字段相同的其他项目。全程在本机读取，不改写源稿。

## 第一次使用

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
