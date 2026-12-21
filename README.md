# AoT 3DS Localization Tools

![3DS Localization Tools](cover.png)

[简体中文](README.zh-CN.md) · [Stable editor](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/latest) · [Project beta](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v0.3.0-beta.1)

Extract Japanese scripts, translate alongside the original text and images, and review drafts offline. **Script Studio** opens your local library. **Script QA** checks a draft in the browser or from a terminal.

| Japanese game | Index | Content |
| --- | --- | --- |
| Humanity in Chains (CHAIN) | CHAIN | System text, program labels and textures |
| Future Coordinates | MNZ | System text, staff credits, program labels and textures |
| Escape from Certain Death | JFS | Story scripts, extras, program labels, optional DLC and textures |

## Game projects · beta

The [project beta](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v0.3.0-beta.1) includes a desktop launcher, batch translation, image replacement and movie tools. **Start with a copy of your files.** The web editor works offline. The desktop workflow uses Python 3.10+ with Tk, NumPy and Pillow.

```sh
python -m pip install numpy Pillow
python launcher.py
```

1. Select a game. **From folders** accepts an extracted RomFS, then optional update, DLC or ExeFS directories. **Unpack** takes a decrypted main application or cartridge image. Select a parent directory for the new project. Open **Studio** to translate.
2. **Batch & AI translation** accepts JSON arrays, JSONL, CSV and TSV. Use `game,id,src,dst` columns. The importer checks the ID and any supplied source. Without an ID the source must be unique in the selected game. Review the preview before applying. Duplicate rows, conflicting sources, filled translations and control-code mismatches are excluded. Undo keeps later manual changes.
3. **Local AI** exports a request for a locally installed Ollama model. Enter its exact model name, then select the request in the launcher. Import the resulting JSON to preview it. The client calls only `127.0.0.1:11434/api/chat`. Alternatively copy the prompt into a translator of your choice and paste back JSON. Only send text you can share.
4. **Textures** opens a searchable slot list. Export the original PNG, edit it at the same dimensions and import it into the same slot. This also works for portraits. A textual transcription alone cannot repaint pixels.
5. **Movies** lists the original 90 paths across three games. In Studio, import and edit SRT tracks independently of script drafts. Save each track separately. In the launcher export AVI, import an edited clip, or burn SRT into a compatible 400×240 layout-6 movie. The builder checks the stream layout, decoded frame count and audio presence. Subtitle builds with embedded audio also compare decoded PCM. Encoded video is lossy. Replacements with a changed frame count are rejected.
6. **Build with draft** consumes your exported JSON plus staged assets. **Media only** skips text. Each build creates a new `Build-…/<Title ID>/romfs` overlay. **Pack image** takes that overlay's romfs directory and a new output name. Full image packing is available only for projects created by Unpack. CCI output contains the main game partition only. Separately installed updates may override the base program.

Add your own 3dstool to PATH for image work, makerom for CCI output, and MoflexTool CLI plus FFmpeg with libass for video. They are not bundled. For Han characters use a compatible local font such as SimSun or set `AOT_FONT` to your font file. Keep each build's font and data files together.

**Write coverage** — CHAIN and Future Coordinates system tables, Future Coordinates credits, Escape story scripts and shared copies, supported indexed textures, staged movies. Program fields, extra tables, DLC and unclassified script fragments remain extraction and review only. Omit those rows from build drafts. Extra Han glyphs in Escape use up to 2,087 indexed slots. No automatic line fitting or hardware validation is included.

Tests covered separate text, font, texture and subtitle samples in each game. Escape also passed a decrypted APP unpack, rebuild and RomFS readback. Other full-image routes, hardware playback and live model output need testing.

## Build a local library

Extract the ZIP into a writable folder. Use Python 3.10+ and your own unpacked Japanese files. Pass **directories** in priority order, with update files first. Each path below stands for a folder on your machine. Run only the command for the game you have.

```sh
python extract.py CHAIN update/romfs base/romfs update/exefs base/exefs
python extract.py MNZ update/romfs base/romfs update/exefs base/exefs
python extract.py JFS base/romfs base/exefs dlc/romfs
```

CHAIN expects `_catfiles_lists/system.cf`, MNZ expects the Japanese 1.2 update table `0/00` or base table and `D/84`, and Escape expects `DATA.BIN`. Program fields use unpacked `code.bin` and `icon.bin`. For optional episodes, add each folder containing an `aoc_*.bin` or `ContentInfoArchive_JPN_ja.bin`. Check the generated game folder's `skipped.json` for absent files and mismatched fields. Only the indexed layouts have been tested.

**Images** — Install `numpy` and `Pillow`, then append `--pictures` to the extraction command. The tables cover texture slots, including backgrounds, icons and alternate states. Some Japanese lettering exists only inside an image.

**Optional OCR** — Install `onnxruntime`, `numpy` and `opencv-python-headless`. Supply compatible RapidOCR models separately. Run after all desired image extractions.

```sh
python ocr.py ch_PP-OCRv3_det_infer.onnx japan_PP-OCRv4_rec_mobile.onnx
```

## Translate

Open **studio.html** in a browser. Select a game, filter by category and search by source text or ID. Event identifiers and short script fragments in Escape have their own filters. Inspect OCR suggestions against the image and confirm or correct the transcription. Unconfirmed suggestions stay out of exported source fields.

Use **Ctrl + Enter** to advance. **Export draft** saves edited rows across games as JSON. Save before closing or refreshing. **Load draft** matches game, ID and source. Use the desktop beta for supported game builds.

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
