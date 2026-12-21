#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const check = require('./check.js');
const args = process.argv.slice(2);
const read = path => fs.readFileSync(path, 'utf8').replace(/^\uFEFF/, '');
try {
  const ignore = args[0] === '--ignore-lines';
  if (ignore) args.shift();
  let glyphs = null;
  if (args[0] === '--glyphs') {
    args.shift();
    if (!args.length) throw Error('Missing repertoire file');
    glyphs = read(args.shift());
  }
  if (!args.length) throw Error('Usage: node cli.js [--ignore-lines] [--glyphs chars.txt] file.json ...');
  const report = args.map(file => {
    const data = JSON.parse(read(file));
    const findings = check(data, glyphs).filter(r =>
      !ignore || r.issues.some(k => k !== 'lines'));
    return {file, rows:(data.strings ?? data).length, findings};
  });
  console.log(JSON.stringify(report, null, 2));
  if (report.some(r => r.findings.length)) process.exitCode = 1;
} catch (err) {
  console.error(err.message);
  process.exitCode = 2;
}
