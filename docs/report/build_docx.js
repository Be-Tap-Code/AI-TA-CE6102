#!/usr/bin/env node
// Markdown (restricted subset) -> .docx converter for the course report.
// Usage: node build_docx.js input.md output.docx
const fs = require('fs');
const path = require('path');
let D;
try { D = require('docx'); } catch (e) { D = require(path.join(__dirname, 'node_modules', 'docx')); }
const {
  Document, Packer, Paragraph, TextRun, ExternalHyperlink, HeadingLevel, AlignmentType, LevelFormat,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, ImageRun, PageNumber, Header, Footer,
  TableOfContents, PageBreak,
} = D;

const [,, inFile, outFile] = process.argv;
if (!inFile || !outFile) { console.error('Usage: node build_docx.js input.md output.docx'); process.exit(1); }
const baseDir = path.dirname(path.resolve(inFile));

const FONT = 'Arial', MONO = 'Consolas';
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1134;
const CONTENT_W = PAGE_W - 2 * MARGIN; // 9638
const GREY = 'F2F2F2';

// ---------- front matter ----------
const src = fs.readFileSync(inFile, 'utf8').replace(/^﻿/, '').replace(/\r\n?/g, '\n');
const meta = {};
let lines = src.split('\n');
if (lines[0].trim() === '---') {
  const end = lines.findIndex((l, k) => k > 0 && l.trim() === '---');
  if (end > 0) {
    for (const l of lines.slice(1, end)) {
      const m = l.match(/^([A-Za-z_]+)\s*:\s*(.*)$/);
      if (m) meta[m[1].toLowerCase()] = m[2].trim().replace(/^["'](.*)["']$/, '$1');
    }
    lines = lines.slice(end + 1);
  }
}

// ---------- inline formatting ----------
function inline(text, st = {}) {
  const out = [];
  const re = /`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|(?<![\w*])\*([^*\s](?:[^*]*[^*\s])?)\*(?![\w*])/g;
  let last = 0, m;
  const plain = (s) => {
    if (s) out.push(new TextRun({ text: s, bold: st.bold, italics: st.italics, size: st.size }));
  };
  while ((m = re.exec(text))) {
    plain(text.slice(last, m.index));
    last = re.lastIndex;
    if (m[1] !== undefined) {
      out.push(new TextRun({ text: m[1], font: MONO, size: 20, bold: st.bold, italics: st.italics,
        shading: { type: ShadingType.CLEAR, fill: 'E7E7E7', color: 'auto' } }));
    } else if (m[2] !== undefined) {
      out.push(...inline(m[2], { ...st, bold: true }));
    } else if (m[3] !== undefined) {
      out.push(new ExternalHyperlink({ link: m[4], children: [new TextRun({
        text: m[3], color: '0563C1', underline: { type: 'single' }, bold: st.bold, italics: st.italics, size: st.size })] }));
    } else {
      out.push(...inline(m[5], { ...st, italics: true }));
    }
  }
  plain(text.slice(last));
  return out;
}
const plainLen = (s) => s.replace(/`|\*\*|\*|\[([^\]]*)\]\([^)]*\)/g, '$1').length;

// ---------- image header parsing (PNG / JPEG) ----------
function imageInfo(file) {
  const b = fs.readFileSync(file);
  if (b.slice(1, 4).toString() === 'PNG') return { type: 'png', w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
  if (b[0] === 0xFF && b[1] === 0xD8) {
    let k = 2;
    while (k < b.length - 9) {
      if (b[k] !== 0xFF) { k++; continue; }
      const mk = b[k + 1];
      if (mk >= 0xC0 && mk <= 0xCF && ![0xC4, 0xC8, 0xCC].includes(mk)) {
        return { type: 'jpg', h: b.readUInt16BE(k + 5), w: b.readUInt16BE(k + 7), data: b };
      }
      k += 2 + b.readUInt16BE(k + 2);
    }
  }
  throw new Error('Unsupported or unreadable image: ' + file);
}

// ---------- numbering ----------
const numberingConfigs = [{
  reference: 'bullets',
  levels: [0, 1].map((level) => ({
    level, format: LevelFormat.BULLET, text: level ? '–' : '•', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 720 * (level + 1), hanging: 360 } } },
  })),
}];
let numCounter = 0;
function newNumbering() {
  const reference = 'num' + (++numCounter);
  numberingConfigs.push({ reference, levels: [0, 1].map((level) => ({
    level, format: level ? LevelFormat.LOWER_LETTER : LevelFormat.DECIMAL, text: `%${level + 1}.`, alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 720 * (level + 1), hanging: 360 } } },
  })) });
  return reference;
}

// ---------- tables ----------
const splitRow = (l) => l.trim().replace(/^\|/, '').replace(/\|$/, '').split(/(?<!\\)\|/).map((c) => c.trim().replace(/\\\|/g, '|'));
function buildTable(rows) {
  const ncol = rows[0].length;
  const weights = Array.from({ length: ncol }, (_, c) =>
    Math.min(Math.max(Math.max(...rows.map((r) => plainLen(r[c]))), 8), 60));
  const total = weights.reduce((a, b) => a + b, 0);
  const MINW = 800;
  const widths = weights.map((w) => Math.max(MINW, Math.floor(CONTENT_W * w / total)));
  const diff = CONTENT_W - widths.reduce((a, b) => a + b, 0);
  widths[widths.indexOf(Math.max(...widths))] += diff; // sum exactly to content width
  const bd = { style: BorderStyle.SINGLE, size: 4, color: 'A6A6A6' };
  const borders = { top: bd, bottom: bd, left: bd, right: bd };
  const trs = rows.map((r, ri) => new TableRow({
    tableHeader: ri === 0, cantSplit: true,
    children: r.map((cell, c) => new TableCell({
      width: { size: widths[c], type: WidthType.DXA }, borders,
      margins: { top: 60, bottom: 60, left: 100, right: 100 },
      shading: ri === 0 ? { type: ShadingType.CLEAR, fill: 'DCE6F1', color: 'auto' } : undefined,
      children: [new Paragraph({ spacing: { before: 0, after: 0, line: 252 },
        children: inline(cell, { size: 19, bold: ri === 0 ? true : undefined }) })],
    })),
  }));
  return new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}

// ---------- block parser ----------
const body = [];
let figN = 0;
const HL = { 1: HeadingLevel.HEADING_1, 2: HeadingLevel.HEADING_2, 3: HeadingLevel.HEADING_3 };
const isBlank = (l) => l.trim() === '';
const reBullet = /^(\s*)[-*+]\s+(.*)$/, reNum = /^(\s*)\d+[.)]\s+(.*)$/;
const reTableSep = /^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$/;
const reImg = /^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$/;
const rePB = /^\s*<!--\s*pagebreak\s*-->\s*$/, reHR = /^\s*---+\s*$/;
const isItem = (l) => reBullet.test(l) || reNum.test(l);
const startsBlock = (l) => /^#{1,3}\s/.test(l) || /^\s*```/.test(l) || isItem(l) || reImg.test(l) || rePB.test(l) || reHR.test(l) || /^\s*\|/.test(l);
const boxB = { style: BorderStyle.SINGLE, size: 4, color: 'BFBFBF', space: 4 };

let i = 0;
while (i < lines.length) {
  const l = lines[i];
  let m;
  if (isBlank(l)) { i++; continue; }
  if (rePB.test(l)) { body.push(new Paragraph({ children: [new PageBreak()] })); i++; continue; }
  if (reHR.test(l)) {
    body.push(new Paragraph({ spacing: { before: 120, after: 120 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: '808080', space: 1 } }, children: [] }));
    i++; continue;
  }
  if ((m = l.match(/^(#{1,3})\s+(.*?)\s*#*\s*$/))) {
    body.push(new Paragraph({ heading: HL[m[1].length], children: inline(m[2]) }));
    i++; continue;
  }
  if (/^\s*```/.test(l)) {
    i++;
    const code = [];
    while (i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i++]);
    i++;
    code.forEach((cl, k) => body.push(new Paragraph({
      keepLines: true, keepNext: k < code.length - 1,
      spacing: { before: 0, after: k === code.length - 1 ? 160 : 0, line: 240 },
      shading: { type: ShadingType.CLEAR, fill: GREY, color: 'auto' },
      border: { top: boxB, bottom: boxB, left: boxB, right: boxB },
      children: [new TextRun({ text: cl.replace(/\t/g, '    '), font: MONO, size: 19 })],
    })));
    continue;
  }
  if ((m = l.match(reImg))) {
    const rel = m[2].trim(), caption = m[1].trim();
    try {
      const info = imageInfo(path.resolve(baseDir, decodeURI(rel)));
      let w = 640, h = Math.round(w * info.h / info.w); // 640 px = 6.67 in ~ content width
      if (h > 760) { h = 760; w = Math.round(h * info.w / info.h); }
      body.push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
        children: [new ImageRun({ type: info.type, data: info.data, transformation: { width: w, height: h },
          altText: { title: caption || rel, description: caption || rel, name: path.basename(rel) } })] }));
      figN++;
      body.push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 200 },
        children: inline(`Figure ${figN}. ${caption}`, { italics: true, size: 20 }) }));
    } catch (e) {
      console.error('WARNING: image skipped: ' + e.message);
      body.push(new Paragraph({ children: [new TextRun({ text: `[missing image: ${rel}]`, italics: true, color: 'C00000' })] }));
    }
    i++; continue;
  }
  if (/^\s*\|/.test(l) && i + 1 < lines.length && reTableSep.test(lines[i + 1])) {
    const rows = [splitRow(l)];
    i += 2;
    while (i < lines.length && /^\s*\|/.test(lines[i])) rows.push(splitRow(lines[i++]));
    const ncol = rows[0].length;
    body.push(buildTable(rows.map((r) => Array.from({ length: ncol }, (_, c) => r[c] || ''))));
    body.push(new Paragraph({ spacing: { before: 0, after: 120 }, children: [] }));
    continue;
  }
  if (isItem(l)) {
    let ref = null, topKind = null;
    while (i < lines.length) {
      let cur = lines[i];
      if (isBlank(cur)) { // blank line: continue list only if next non-blank is an item of the same top-level kind
        let j = i; while (j < lines.length && isBlank(lines[j])) j++;
        if (j < lines.length && isItem(lines[j]) && (reBullet.test(lines[j]) ? 'b' : 'n') === topKind) { i = j; continue; }
        break;
      }
      const bm = cur.match(reBullet), nm = cur.match(reNum), mm = bm || nm;
      if (!mm) {
        if (startsBlock(cur)) break;
        body.push(new Paragraph({ indent: { left: 720 }, spacing: { after: 40 }, children: inline(cur.trim()) })); // continuation text
        i++; continue;
      }
      const level = mm[1].length >= 2 ? 1 : 0, kind = bm ? 'b' : 'n';
      if (level === 0) {
        if (kind === 'n' && topKind !== 'n') ref = newNumbering(); // each new numbered list restarts
        topKind = kind;
      } else if (kind === 'n' && !ref) ref = newNumbering();
      body.push(new Paragraph({ numbering: { reference: kind === 'b' ? 'bullets' : ref, level },
        spacing: { before: 0, after: 60, line: 276 }, children: inline(mm[2]) }));
      i++;
    }
    body.push(new Paragraph({ spacing: { before: 0, after: 60 }, children: [] }));
    continue;
  }
  const buf = [];
  while (i < lines.length && !isBlank(lines[i]) && (buf.length === 0 || !startsBlock(lines[i]))) buf.push(lines[i++].trim());
  body.push(new Paragraph({ children: inline(buf.join(' ')) }));
}

// ---------- document ----------
const title = meta.title || 'Report';
const center = (text, size, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: o.before || 0, after: o.after || 120 },
  children: [new TextRun({ text, size, bold: o.bold, color: o.color })] });
const titlePage = [new Paragraph({ spacing: { before: 3200 }, children: [] }), center(title, 48, { bold: true, after: 240 })];
if (meta.subtitle) titlePage.push(center(meta.subtitle, 30, { after: 1200, color: '404040' }));
if (meta.author) titlePage.push(center(meta.author, 26, { before: 600 }));
if (meta.student_id) titlePage.push(center('Student ID: ' + meta.student_id, 24));
if (meta.date) titlePage.push(center(meta.date, 24, { before: 240 }));

const tocBlock = [
  new Paragraph({ spacing: { after: 200 }, children: [new TextRun({ text: 'Table of Contents', bold: true, size: 32 })] }),
  new TableOfContents('Table of Contents', { hyperlink: true, headingStyleRange: '1-3' }),
  new Paragraph({ children: [new PageBreak()] }),
];
const hdr = new Header({ children: [new Paragraph({ alignment: AlignmentType.RIGHT,
  children: [new TextRun({ text: title, size: 16, color: '808080' })] })] });
const ftr = new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
  children: [new TextRun({ children: ['Page ', PageNumber.CURRENT, ' of ', PageNumber.TOTAL_PAGES], size: 18, color: '595959' })] })] });

const hStyle = (id, name, size, before, after, level) => ({
  id, name, basedOn: 'Normal', next: 'Normal', quickFormat: true,
  run: { font: FONT, size, bold: true, color: '1F3864' },
  paragraph: { spacing: { before, after }, keepNext: true, keepLines: true, outlineLevel: level },
});
const pageProps = { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } };

const doc = new Document({
  creator: meta.author || '', title,
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: 22 }, paragraph: { spacing: { after: 120, line: 276 } } } },
    paragraphStyles: [
      hStyle('Heading1', 'Heading 1', 32, 360, 160, 0),
      hStyle('Heading2', 'Heading 2', 26, 280, 120, 1),
      hStyle('Heading3', 'Heading 3', 23, 200, 100, 2),
    ],
  },
  numbering: { config: numberingConfigs },
  sections: [
    { properties: pageProps, children: titlePage },
    { properties: pageProps, headers: { default: hdr }, footers: { default: ftr }, children: [...tocBlock, ...body] },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  fs.mkdirSync(path.dirname(path.resolve(outFile)), { recursive: true });
  fs.writeFileSync(outFile, buf);
  console.log(`Wrote ${outFile} (${buf.length} bytes, ${figN} figure(s))`);
});
