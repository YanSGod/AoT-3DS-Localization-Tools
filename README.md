# AoT 3DS Localization Tools

![3DS Localization Tools](cover.png)

[简体中文](README.zh-CN.md) · [Download the toolkit](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/latest)

Extract Japanese scripts, translate alongside the original text and images, and review drafts offline. **Script Studio** opens your local library. **Script QA** checks a draft in the browser or from a terminal.

| Japanese game | Index | Content |
| --- | --- | --- |
| Humanity in Chains (CHAIN) | CHAIN | System text, program labels and textures |
| Future Coordinates | MNZ | System text, staff credits, program labels and textures |
| Escape from Certain Death | JFS | Story scripts, extras, program labels, optional DLC and textures |

## Build a local library

Extract the ZIP into a writable folder. Use Python 3.10+ and your own unpacked Japanese files. Pass **directories** in priority order, with update files first. Each path below stands for a folder on your machine. Run only the command for the game you have.

```sh
python extract.py CHAIN update/romfs base/romfs update/exefs base/exefs
python extract.py MNZ update/romfs base/romfs update/exefs base/exefs
python extract.py JFS base/romfs base/exefs dlc/romfs
```

CHAIN expects `_catfiles_lists/system.cf`, MNZ expects the Japanese 1.2 update table `0/00` and `D/84`, and Escape expects `DATA.BIN`. Program fields use unpacked `code.bin` and `icon.bin`. For optional episodes, add each folder containing an `aoc_*.bin` or `ContentInfoArchive_JPN_ja.bin`. Check the generated game folder's `skipped.json` for absent files and mismatched fields. Only the indexed layouts have been tested.

**Images** — Install `numpy` and `Pillow`, then append `--pictures` to the extraction command. The tables cover texture slots, including backgrounds, icons and alternate states. Some Japanese lettering exists only inside an image.

**Optional OCR** — Install `onnxruntime`, `numpy` and `opencv-python-headless`. Supply compatible RapidOCR models separately. Run after all desired image extractions.

```sh
python ocr.py ch_PP-OCRv3_det_infer.onnx japan_PP-OCRv4_rec_mobile.onnx
```

## Translate

Open **studio.html** in a browser. Select a game, filter by category and search by source text or ID. Event identifiers and short script fragments in Escape have their own filters. Inspect OCR suggestions against the image and confirm or correct the transcription. Unconfirmed suggestions stay out of exported source fields.

Use **Ctrl + Enter** to advance. **Export draft** saves edited rows across games as JSON. Save before closing or refreshing. **Load draft** matches game, ID and source. The toolkit produces editable drafts. It does not insert them into a game.

Generated libraries and reports can contain game content. Keep them local. The release includes code, location indexes and synthetic examples only.

## Script QA



1. Extract the release ZIP and open **index.html**. Keep **check.js** beside it.
2. Choose **Example** or load **example.json**. The first translation drops `{name}`.
3. Add **chars.txt** as the character list. The second translation now flags `回`, which the sample list lacks.
4. Export the findings as JSON. Each finding includes the row number, available ID or offset, and both texts. Keep reports private if the script is unpublished.

## Batch checks

Use Node.js 20 or newer. No package installation is required.

```sh
node test.js
node cli.js --ignore-lines --glyphs chars.txt example.json > report.json
node cli.js first.json second.json
```

Exit codes are **0** for no findings, **1** for review needed and **2** for input errors. The optional line filter hides rows whose only change is line layout, including in exported reports.

## Input and checks

Use UTF-8 JSON. Supply an array of records or an object with a `strings` array. Each record needs a string `src`. A missing or null `dst` counts as empty. Optional `id` and `offset` identify the row.

| Finding | What to inspect |
| --- | --- |
| blank | Nonempty source with no translation |
| tokens | Common printf fields, named braces, simple tags and controls like `\c[2]`. Numbered printf and named fields can move. |
| glyphs | Characters missing from your UTF-8 text list. Whitespace and recognized codes are skipped. |
| kana | Japanese kana retained in the translation |
| lines | Changed line count or trailing newline |

Kana and line changes often need context. The checker cannot assess translation quality, pixel width or every game-specific control code. Supply your own character list and script exports. No game files are included.
