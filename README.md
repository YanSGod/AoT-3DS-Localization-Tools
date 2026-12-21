# AoT 3DS Localization Tools

[简体中文](README.zh-CN.md) · [Download Script QA](https://github.com/YanSGod/AoT-3DS-Localization-Tools/releases/latest)

Check translated game scripts before packing a build. Script QA runs locally and leaves the source files untouched. It accepts the JSON layouts used in the three Attack on Titan 3DS translation projects and other projects with the same fields.

## Try it offline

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
