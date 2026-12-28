# AoT 3DS Localization Tools

[简体中文](README.zh-CN.md) · [Studio 1.3.1 release notes](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v1.3.1) · [Emulator patches](https://yansgod.github.io/AoT-3DS-Patches/?lang=en)

### [Download for Windows](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-Studio-v1.3.1.exe)　·　[Portable ZIP](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-Studio-Portable-v1.3.1.zip)

![3DS Localization Tools](cover.png)

## Windows desktop

**Studio 1.3.1** displays each SRT cue at the same time in both eyes and copies the original audio packet by packet. If an older project reports an audio format mismatch, rebuild the staged movie from the original video and subtitles.

| Optional Japanese index 1.2.0 | When to use it |
|---|---|
| [Locations](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-3DS-JP-Locations-1.2.0.aotindex) | Extract your own Japanese game files with additional field locations. |
| [Full text](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/download/v1.3.1/AoT-3DS-JP-1.2.0.aotindex) | Browse 80,767 nonempty Japanese entries across three games with the same location data. |

**Save your work first.** Activate one index before creating a new project. Existing projects keep their cached version. Escape from Certain Death gains 1,122 fixed text locations and 15 program fields. Five existing entries now appear under program text. These fields are for review only.

English is the default. Select the language at the top right or press Ctrl + L to switch to Simplified Chinese. Try the built-in sample or select your Japanese game and extract a RomFS folder. Changes autosave to studio-draft.json in the project. Ctrl + Enter advances to the next row. Configure external tools for image unpacking and movies in Settings. No Python installation is required for the Windows download.

If you see seams between letters, black screens or missing dialogue while testing a translation, check [AoT-3DS-Patches](https://github.com/YanSGod/AoT-3DS-Patches) for fixes by game and version.

![Translation workspace](screens/editor.png)

[CHAIN](screens/chain.png) · [Future Coordinates](screens/coordinates.png) · [Escape from Certain Death](screens/escape.png)

### Follow a line to its source

- Select **?** beside the source to inspect and insert the current placeholders, including %ls, %02d and color controls.
- **Locate source** highlights the original bytes. Nested scripts show member-relative offsets and shared locations. **Open PNG** opens the original texture.
- Double-click a movie to find matching SRT sidecars or link your own. Double-click a timed cue to create a local MP4 preview at that timestamp. Requires Moflex and FFmpeg.
- Direct scanning does not need an index download. It does not locate every fixed field or transcribe speech or burned-in text.

### Optional AI media preview

**Textures** · Select **AI edit** to request a localized image. Check the original and candidate before staging. The high-resolution master stays in the project.

**Movies** · Open **Tracks & AI**. Transcribe the full audio even when subtitles exist. Choose embedded audio or an external recording and select mix, left or right. Compare your reference with the latest transcript. A review draft preserves simultaneous lines. Review duplicates, timing and line width before burning. External audio is for review only. Burned-in rolling text is not removed or read automatically.

![Sample timeline](screens/tracks.png)

Review the destination before sending anything. Use only material you can share. Requires compatible media APIs. Speech must support timed SRT output and compressed audio up to 24 MB. Tests used simulated responses. For desktop development run desktop.py with tkinterdnd2 installed.

## Source and web tools


Extract Japanese scripts, translate alongside the original text and images, and review drafts offline. **Script Studio** opens your local library. **Script QA** checks a draft in the browser or from a terminal.

| Japanese game | Product code | Content |
| --- | --- | --- |
| The Last Wings of Mankind CHAIN | CTR-P-BG2J | System text, textures and movies |
| Future Coordinates | CTR-P-AKPJ | System text, staff credits, textures and movies |
| Escape from Certain Death | CTR-P-AEVJ | Story scripts, textures and movies |

## Extract directly from game files

No index download is required. On Windows open **Start.cmd**. The launcher includes batch translation, image replacement and movie tools. **Start with a copy of your files.** The web editor works offline. The desktop workflow uses Python 3.10+ with Tk, NumPy and Pillow.

```sh
python -m pip install numpy Pillow
python launcher.py
```

1. Select a game. **From folders** accepts an extracted RomFS, then optional update, DLC or ExeFS directories. **Unpack** takes a decrypted main application or cartridge image. Select a parent directory for the new project. Open **Studio** to translate.
2. **Batch & AI translation** accepts JSON arrays, JSONL, CSV and TSV. Use `game,id,src,dst` columns. The importer checks the ID and any supplied source. Without an ID the source must be unique in the selected game. Review the preview before applying. Duplicate rows, conflicting sources, filled translations and control-code mismatches are excluded. Undo keeps later manual changes.
3. **AI translation** lets you edit instructions and nearby story context, save named profiles and exchange JSON presets. Preview and export a request, then choose Ollama, OpenAI, DeepSeek, Claude, Gemini or an OpenAI-compatible base URL in the launcher. Enter credentials there only. Check the destination before sending. Optional review sends a second request. Import the result for review.
4. **Textures** opens a searchable slot list. Export the original PNG, edit it at the same dimensions and import it into the same slot. This also works for portraits. A textual transcription alone cannot repaint pixels.
5. **Movies** lists the original 90 paths across three games. In Studio, import and edit SRT tracks independently of script drafts. Save each track separately. In the launcher export AVI, import an edited clip, or burn SRT into a compatible 400×240 layout-6 movie. Both eyes use the same cue time. Subtitle builds use MoflexTool’s mix command to copy the source audio and verify every compressed packet. Import and build check the video layout, audio codec, sample rate and channels. If an older staged clip fails this check, move it aside and burn the subtitles again from the original. Encoded video is lossy. Replacements with a changed frame count are rejected.
6. **Build with draft** consumes your exported JSON plus staged assets. **Media only** skips text. Each build creates a new `Build-…/<Title ID>/romfs` overlay. **Pack image** takes that overlay's romfs directory and a new output name. Full image packing is available only for projects created by Unpack. CCI output contains the main game partition only. Separately installed updates may override the base program.

Add your own 3dstool to PATH for image work, makerom for CCI output, and MoflexTool CLI plus FFmpeg with libass for video. They are not bundled. For Han characters use a compatible local font such as SimSun or set `AOT_FONT` to your font file. Keep each build's font and data files together.

### Escape from Certain Death episodes

Activate the [Japanese 1.2.0 location index](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/tag/v1.3.1). Start a new project with the Japanese base RomFS. Add the folder containing the DLC `ext_c.*/romfs` directories, or add the individual folders containing the menu and episode archives. Expanded members need their original numbered filenames and hashes.

The first eight episodes support 661 display strings and 16 menu fields. The story title and menu title stay in sync. Conflicting titles stop the build. Nine event calls are read-only. Titles allow 63 UTF-8 bytes and descriptions allow 127.

Build the translation and use the changed files in `0004008C001AE100/romfs` together with any base files and fonts in `00040000001AE100/romfs` from that build. This produces RomFS changes only. DLC packaging, installation and in-game playback verification are separate steps.

**Write coverage** — CHAIN and Future Coordinates system tables, Future Coordinates credits, Escape story scripts and shared copies, supported indexed textures, staged movies. Program fields, extra tables and unclassified script fragments remain extraction and review only. Omit those rows from build drafts. Extra Han glyphs in Escape require a compatible free-slot index. No automatic line fitting or hardware validation is included.

Tests covered separate text, font, texture and subtitle samples in each game. Escape also passed a decrypted APP unpack, rebuild and RomFS readback. Other full-image routes, hardware playback and live model output need testing.

## Build a local library

Extract the ZIP into a writable folder. Use Python 3.10+ and your own unpacked Japanese files. Pass **directories** in priority order, with update files first. Each path below stands for a folder on your machine. Run only the command for the game you have.

```sh
python extract.py BG2J update/romfs base/romfs update/exefs base/exefs
python extract.py AKPJ update/romfs base/romfs update/exefs base/exefs
python extract.py AEVJ base/romfs base/exefs dlc/romfs
```

BG2J expects `_catfiles_lists/system.cf`, AKPJ expects the Japanese 1.2 update table `0/00` or base table and `D/84`, and AEVJ expects `DATA.BIN`. Program fields use unpacked `code.bin` and `icon.bin`. For optional episodes, add each folder containing an `aoc_*.bin` or `ContentInfoArchive_JPN_ja.bin`. Check the generated game folder's `skipped.json` for absent files and mismatched fields. Only the indexed layouts have been tested. Program fields, extras and DLC require supplemental locations.

**Images** — Install `numpy` and `Pillow`, then append `--pictures` to the extraction command. The tables cover texture slots, including backgrounds, icons and alternate states. Some Japanese lettering exists only inside an image.

**Optional OCR** — Install `onnxruntime`, `numpy` and `opencv-python-headless`. Supply compatible RapidOCR models separately. Run after all desired image extractions.

```sh
python ocr.py ch_PP-OCRv3_det_infer.onnx japan_PP-OCRv4_rec_mobile.onnx
```

## Translate

Open **studio.html** in a browser. Select a game, filter by category and search by source text or ID. Event identifiers and short script fragments in Escape have their own filters. Inspect OCR suggestions against the image and confirm or correct the transcription. Unconfirmed suggestions stay out of exported source fields.

Use **Ctrl + Enter** to advance. **Export draft** saves edited rows across games as JSON. Save before closing or refreshing. **Load draft** matches game, ID and source. Use the desktop launcher for supported game builds.

## Optional indexes

Direct scans cache file locations locally. Drop an .aotindex on Start.cmd or use Import to activate locations or open an included text library. Extract a new project for updated locations. Reopening an existing project restores its cached version. Export locations alone for sharing. Keep exports containing source text private. Both indexes are separate downloads on the release page. Use --scan to force discovery on the command line.

37 automated checks include simulated provider responses. Live services and hardware remain untested.

<a id="srt"></a>

## SRT tracks in Script Studio

In the source version of `studio.html`, open **Movies & subtitle tracks**, choose the movie and import a UTF-8 SRT or UTF-16 SRT with a byte order mark (up to 8 MiB). Select the movie before importing. An empty list means this project has no movie paths.

Each track shows its cue count. An asterisk marks edits that still need exporting. Switching languages or movies keeps the selection for each clip until you close the page. **Save SRT** exports only the selected track. Exporting the script draft does not save subtitles.

Separate cues with a blank line. Simultaneous lines are allowed. The browser accepts dot or comma milliseconds and exports UTF-8 with comma timestamps.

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
