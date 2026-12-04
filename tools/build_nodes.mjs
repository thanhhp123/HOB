// Build a labeled node tree (.drx) for a color style, one node per tutorial step.
//
// The API cannot add nodes or set wheels/curves, but a .drx can carry a whole
// graph, so the style lands in Resolve as editable nodes instead of one LUT.
// Written with the vendored codec of davinci-resolve-advanced (offline).
//
// Usage:
//   node tools/build_nodes.mjs library/color-styles/<slug> [--variant soft] [--log] [--tone tone.json]
//        [--exposure stops] [--light light.json] [--contrast c.json] [--out file.drx]
//
// Editor rules (2026-11-03): Light Balance and Exposure use only the HDR wheel, White Balance
// runs in Linear gamma, Hero Zone uses only Lum vs Sat, Warm Midtones has Lum Mix 0.
// The codec has no field for the HDR palette's color space or a node's gamma, so setSpaces()
// writes them into the body afterwards: HDR wheel of nodes 3/4 = DaVinci Wide Gamut /
// Intermediate, node 5 gamma = Linear. IDs read from a .drx exported after setting them by
// hand on TestMCP, 2026-11-03.
//
// Levels: a variant that sets "enabled": false on rgb_mixer (L4), toning (L3), soft_clip (L3)
// or lum_vs_sat (L2) keeps that node in the tree but switched off, so the editor can turn it on.
// Resolve 21.1 ignores that flag on ApplyGradeFromDRX and runs every node (frames identical by
// md5 with the flag flipped, Test COLOR, 2026-11-04). After applying, switch the nodes printed
// on the last line off with graph set_node_enabled(false); that call does take effect.
//
// --tone     Split Tone for one scene, chosen from tools/vectorscope.py and approved by the
//            editor: {"shadow": [r, g, b], "highlight": [r, g, b], "low_range": 0.359,
//            "high_range": 0.362} in Log wheel numbers. Ranges default to toning.log_ranges of
//            params.json. Without --tone Split Tone stays neutral: the tutorial's teal/orange is
//            one example, not a default. A style whose Log wheels are part of the look (film
//            stocks) sets toning.split_tone: true, and then toning.shadow/highlight fill the node
//            unless --tone gives other numbers; --tone none leaves it neutral.
// rgb_mixer.saturation (a "De-Sat" mixer s/s/s with Preserve Luminance) goes to the primary
//            Saturation of node 8 as s * 50, the panel scale.
// lum_vs_sat.curve [[input_lum, saturation], ...] (panel readout, 1 = unchanged) fills node 13
//            with the tutorial's own points; without it the LUT thresholds are used.
// --log      footage is log: node 01 is left on "Use timeline" for the editor to set
//            the camera's color space (codes for S-Gamut3 are not verified here).
// --input    footage color space for node 01 as <colorspace>,<gamma>, codes as found in
//            the Resolve binaries, e.g. SGAMUT3CINE_COLORSPACE,SONY_SLOG3_GAMMA (Sony S-Log3).
// --exposure node 4, HDR wheel Global exposure in stops, for one clip. Old CDL offset in DI
//            converts as stops = offset / 0.0733.
// --light    node 3, HDR wheel zones for one clip: {"highlight": {"exposure": -0.3}, ...}, keys
//            global, black, dark, shadow, light, highlight, specular, fields exposure, saturation,
//            colorBalanceX, colorBalanceY.
// --contrast node 6, primaries for one scene: {"contrast": 1.2, "pivot": 0.336, "lift": -0.02} (UI
//            values, Resolve's S-curve contrast). A Y custom curve only moves luma, so dark coloured
//            pixels never reach black, and RGB curves through the codec skewed the channels.
// Default out: <style>/nodes[_<variant>].drx
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const ADV = 'C:/Users/drawt/AppData/Local/davinci-resolve-mcp/resolve-advanced';
const require = createRequire(import.meta.url);
const gen = require(`${ADV}/vendor/drx-codec/drx-generator.js`);
const { normalizeGradeParams } = await import(pathToFileURL(`${ADV}/server/tools/drx.mjs`).href);

const CST = 'com.blackmagicdesign.resolvefx.colorspacetransformv2';
const GRAIN = 'com.blackmagicdesign.resolvefx.filmgrain';
const PIVOT = 0.336; // middle gray in DaVinci Intermediate
// Resolve's Gamma wheel in DI warms ~1.5x more than the LUT model at mid gray (and spreads
// into shadows); scaling by this matched the mid on TestMCP, 2026-11-03.
const GAMMA_RESOLVE = 0.65;
// Node index of the CDL Claude sets per clip (1-based, = order below). Node 5 is in Linear
// gamma, so white balance is slope (gain) per channel, offset 0.
export const CDL_NODES = { balance: 5 };
const HDR_ZONES = ['global', 'black', 'dark', 'shadow', 'light', 'highlight', 'specular'];
// The generator skips a Lum Mix of 0 and Resolve reads a missing one as 100. This value is
// non-zero in JS but rounds to 0 in the float32 the codec writes.
const LUM_MIX_ZERO = Number.MIN_VALUE;
// Primary corrector params of the HDR palette (varint enums) and a node's gamma (tool list
// entry in node field 10). "Use timeline" is the field being absent.
const HDR_COLOR_SPACE = 0x86000307, HDR_GAMMA = 0x86000308, DWG = 110, DI = 158;
const NODE_GAMMA = 0xC0000097, LINEAR = 12;
const HDR_SPACE_NODES = [3, 4], LINEAR_NODES = [5];

// Minimal protobuf: a message is a list of [field, wireType, value]; value is the payload for
// wire type 2 and the raw bytes otherwise.
function varint(n) {
  const out = [];
  while (n >= 128) { out.push((n % 128) | 128); n = Math.floor(n / 128); }
  out.push(n);
  return Buffer.from(out);
}
function readVarint(buf, i) {
  let n = 0, mul = 1, b;
  do { b = buf[i++]; n += (b & 127) * mul; mul *= 128; } while (b & 128);
  return [n, i];
}
function decode(buf) {
  const msg = [];
  for (let i = 0; i < buf.length;) {
    let key, len;
    [key, i] = readVarint(buf, i);
    const f = Math.floor(key / 8), wt = key % 8;
    if (wt === 2) { [len, i] = readVarint(buf, i); msg.push([f, wt, buf.subarray(i, i + len)]); i += len; continue; }
    const start = i;
    if (wt === 0) [, i] = readVarint(buf, i); else if (wt === 1 || wt === 5) i += wt === 1 ? 8 : 4;
    else throw new Error(`wire type ${wt}`);
    msg.push([f, wt, buf.subarray(start, i)]);
  }
  return msg;
}
const encode = (msg) => Buffer.concat(msg.flatMap(([f, wt, v]) =>
  [varint(f * 8 + wt), ...(wt === 2 ? [varint(v.length)] : []), v]));
const vint = (f, n) => [f, 0, varint(n)];
const sub = (f, msg) => [f, 2, encode(msg)];
const num = (msg, f) => { const e = msg.find((x) => x[0] === f && x[1] === 0); return e ? readVarint(e[2], 0)[0] : undefined; };
const enumParam = (id, v) => sub(3, [vint(1, id), sub(2, [vint(2, v)])]);

function patchNode(node) {
  const index = num(node, 2);
  if (HDR_SPACE_NODES.includes(index)) {
    const params = [enumParam(HDR_COLOR_SPACE, DWG), enumParam(HDR_GAMMA, DI)];
    const f9 = node.find((x) => x[0] === 9);
    const list = decode(f9[2]);
    const primary = list.find((x) => x[0] === 1 && num(decode(x[2]), 1) === 1);
    if (primary) {
      const c = decode(primary[2]);
      const f6 = c.find((x) => x[0] === 6);
      const block = decode(f6[2]);
      const f2 = block.find((x) => x[0] === 2);
      f2[2] = encode([...decode(f2[2]), ...params]);
      f6[2] = encode(block);
      primary[2] = encode(c);
    } else {
      list.unshift(sub(1, [vint(1, 1), vint(3, 1), sub(6, [sub(2, [vint(1, 1), ...params])])]));
    }
    f9[2] = encode(list);
  }
  if (LINEAR_NODES.includes(index)) {
    const f10 = node.find((x) => x[0] === 10);
    f10[2] = encode([...decode(f10[2]), sub(1, [vint(1, NODE_GAMMA), sub(2, [vint(2, LINEAR)])])]);
  }
  return encode(node);
}

// Write the HDR palette spaces and node gamma into the grade body (the one holding the node
// list, field 1.7) of a generated .drx.
function setSpaces(xml) {
  let done = 0;
  const out = xml.replace(/<Body>([0-9a-f]+)<\/Body>/g, (whole, hex) => {
    const raw = Buffer.from(hex, 'hex');
    if (raw[0] !== 0x81) return whole;
    const top = decode(zlib.zstdDecompressSync(raw.subarray(1)));
    const f1 = top.find((x) => x[0] === 1 && x[1] === 2);
    let inner;
    try { inner = f1 && decode(f1[2]); } catch { return whole; }
    if (!inner?.some((x) => x[0] === 7 && x[1] === 2)) return whole;
    for (const e of inner) if (e[0] === 7) e[2] = patchNode(decode(e[2]));
    f1[2] = encode(inner);
    done++;
    return `<Body>${Buffer.concat([Buffer.from([0x81]), zlib.zstdCompressSync(encode(top))]).toString('hex')}</Body>`;
  });
  if (done !== 1) throw new Error(`setSpaces: expected 1 grade body, found ${done}`);
  return out;
}

function merge(base, over) {
  const out = { ...base };
  for (const [k, v] of Object.entries(over || {})) {
    out[k] = v && typeof v === 'object' && !Array.isArray(v) ? merge(out[k] || {}, v) : v;
  }
  return out;
}

const rgb = ([r, g, b]) => ({ r, g, b });
const scaled = (v, s) => v.map((x) => x * s);

function nodes(p, { log, input, tone, exposure, light, contrast, out }) {
  const t = p.toning || {};
  const on = (stage) => p[stage]?.enabled !== false;
  const [lowRange, highRange] = [tone?.low_range ?? t.log_ranges?.[0], tone?.high_range ?? t.log_ranges?.[1]];
  const sc = p.soft_clip || {};
  // params.json keeps the tutorial's wheel numbers; a variant only changes the scale.
  const gamK = (t.gamma_scale ?? 0.96) / 0.96 * GAMMA_RESOLVE;

  const m = p.rgb_mixer;
  const row = (v) => { const s = v[0] + v[1] + v[2]; return v.map((x) => x / s); }; // Auto Normalize
  const [R, G, B] = [row(m.red), row(m.green), row(m.blue)];

  const ls = p.lum_vs_sat; // y = sat gain / 2 (0.5 = unchanged)
  // lum_vs_sat.curve: points as the panel reads them, [Input Lum, Saturation] in DI. The tree
  // runs in DI like the tutorial, so its numbers go in as-is; the *_end/*_start fields are the
  // LUT model's Rec.709-range thresholds and only stand in when there is no curve.
  const lumVsSat = ls.curve ? ls.curve.map(([x, s]) => ({ x, y: s / 2 })) : [
    { x: 0, y: ls.shadow_floor / 2 }, { x: ls.shadow_end, y: 0.5 },
    { x: ls.highlight_start, y: 0.5 }, { x: 0.52, y: ls.highlight_floor / 2 },
    { x: 1, y: ls.highlight_floor / 2 },
  ];

  const cstIn = input ? { inputColorSpace: input[0], inputGamma: input[1] } : log ? {} : {
    inputColorSpace: 'REC709_COLORSPACE', inputGamma: 'TWOPOINTFOUR_GAMMA',
  };
  // output_transform: CST Out tone / gamut mapping, enum names as found in Resolve.exe
  // (TM_NONE, TM_CLIP, TM_SIMPLE, TM_DRT_V1, TM_DRT_V2, ...; GM_NONE, GM_CLIP, GM_RCM_1, ...).
  const ot = { ...(p.output_transform || {}), ...(out || {}) };
  const cstOut = {
    ...(ot.tone_mapping && { tmType: ot.tone_mapping }),
    ...(ot.gamut_mapping && { gmType: ot.gamut_mapping }),
    ...(ot.sat_knee !== undefined && { satKnee: ot.sat_knee }),
    ...(ot.sat_max !== undefined && { satMax: ot.sat_max }),
    ...(ot.src_nits !== undefined && { srcLumMax: ot.src_nits }),
    ...(ot.dst_nits !== undefined && { dstLumMax: ot.dst_nits }),
    ...(ot.raw || {}), // other CST params by wire name, e.g. {"isSrcLumMaxCustomEnabled": {"int": 1}}
  };
  const ui = (o) => normalizeGradeParams({ space: 'ui', ...o });
  const zones = {};
  for (const [k, v] of Object.entries(light || {})) {
    if (!HDR_ZONES.includes(k)) throw new Error(`--light: unknown zone "${k}"`);
    zones['hdr' + k[0].toUpperCase() + k.slice(1)] = v;
  }

  // [label, params, enabled, row]
  return [
    ['CST In DWG', { ofx: { pluginId: CST, options: { version: '1.4' }, params: {
      ...cstIn, outputColorSpace: 'DWG_COLORSPACE', outputGamma: 'DAV_INTER_OETF_GAMMA',
      doFwdOOTF: { int: 0 }, doInvOOTF: { int: 0 } } } }, true, 0],
    ['Noise Reduction', null, true, 0],
    ['Light Balance', light ? zones : null, true, 0],
    ['Exposure', exposure ? { hdrGlobal: { exposure } } : null, true, 0],
    ['White Balance', null, true, 0],
    ['Contrast', contrast ? ui({ contrast: contrast.contrast ?? 1, pivot: contrast.pivot ?? PIVOT, lift: [0, 0, 0, contrast.lift ?? 0] })
      : { customCurves: { y: [{ x: 0, y: 0 }, { x: PIVOT, y: PIVOT }, { x: 1, y: 1 }] } }, true, 0],
    ['Subject Lift', null, true, 0],
    ['Color Compression', { ...(m.saturation !== undefined && m.saturation !== 1 && ui({ saturation: m.saturation * 50 })),
      rgbMixer: { rr: R[0], gr: R[1], br: R[2], rg: G[0], gg: G[1], bg: G[2], rb: B[0], gb: B[1], bb: B[2] } }, on('rgb_mixer'), 1],
    ['Warm Midtones', ui({ gamma: { ...rgb(scaled(t.midtone || [0, 0, 0], gamK)), master: 0 }, lumMixSlider: LUM_MIX_ZERO }), on('toning'), 1],
    // Log wheel ranges are the codec's contrastLowRange/HighRange (panel ↓Rng/↑Rng).
    ['Split Tone', tone ? ui({ logShadow: rgb(tone.shadow), logHigh: rgb(tone.highlight),
      ...(lowRange !== undefined && { contrastLowRange: lowRange }),
      ...(highRange !== undefined && { contrastHighRange: highRange }) }) : null, on('toning'), 1],
    // Panel L.S. / H.S. of Custom Curves > Soft Clip.
    ['Highlight Rolloff', ui({ softClipHighSoft: sc.high_soft ?? 50, softClipLowSoft: sc.low_soft ?? 10 }), on('soft_clip'), 1],
    ['Hue Saturation', null, true, 2],
    ['Hero Zone', { hslCurves: { lumVsSat }, hslCurveMeta: { lumVsSat: 2 } }, on('lum_vs_sat'), 2],
    ['Color Slice', null, true, 2],
    ['Glow Halation', null, true, 2],
    ['Film Grain', { ofx: { pluginId: GRAIN, params: {} } }, false, 2],
    ['CST Out Rec709', { ofx: { pluginId: CST, options: { version: '1.4' }, params: {
      inputColorSpace: 'DWG_COLORSPACE', inputGamma: 'DAV_INTER_OETF_GAMMA',
      outputColorSpace: 'REC709_COLORSPACE', outputGamma: 'TWOPOINTFOUR_GAMMA',
      doFwdOOTF: { int: 0 }, doInvOOTF: { int: 0 }, ...cstOut } } }, true, 2],
  ];
}

async function main() {
  const args = process.argv.slice(2);
  const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : undefined; };
  const dir = args[0];
  if (!dir) throw new Error('usage: node tools/build_nodes.mjs <style_dir> [--variant v] [--log | --input cs,gamma] [--tone t.json] [--exposure stops] [--light l.json] [--contrast c.json] [--out f.drx]');
  const variant = opt('--variant') || '';
  const params = JSON.parse(fs.readFileSync(path.join(dir, 'params.json'), 'utf8'));
  const { variants, ...base } = params;
  if (variant && !variants?.[variant]) throw new Error(`no variant "${variant}" in params.json`);
  const p = variant ? merge(base, variants[variant]) : base;

  const t = p.toning || {};
  // toning.log_wheel_scale (or --tone-scale) scales the variant's Log wheel: in Resolve the
  // wheel acts far stronger than the LUT model (UltraMax shadow cast ~17 at scale 1).
  // A --tone file is a per-scene choice and is used as given.
  const ts = Number(opt('--tone-scale') ?? t.log_wheel_scale ?? 1);
  if (Number.isNaN(ts)) throw new Error('--tone-scale takes a number, e.g. 0.4');
  const tone = opt('--tone') === 'none' ? null
    : opt('--tone') ? JSON.parse(fs.readFileSync(opt('--tone'), 'utf8'))
      : t.split_tone ? { shadow: scaled(t.shadow || [0, 0, 0], ts), highlight: scaled(t.highlight || [0, 0, 0], ts) } : null;
  const input = opt('--input')?.split(',');
  if (input && input.length !== 2) throw new Error('--input takes <colorspace>,<gamma>');
  const light = opt('--light') ? JSON.parse(fs.readFileSync(opt('--light'), 'utf8')) : null;
  const exposure = opt('--exposure') !== undefined ? Number(opt('--exposure')) : 0;
  if (Number.isNaN(exposure)) throw new Error('--exposure takes stops, e.g. -0.5');
  const contrast = opt('--contrast') ? JSON.parse(fs.readFileSync(opt('--contrast'), 'utf8')) : null;
  // --tm / --gm override output_transform for tests, e.g. --tm TM_SIMPLE --gm GM_RCM_1
  const outT = { ...(opt('--tm') && { tone_mapping: opt('--tm') }), ...(opt('--gm') && { gamut_mapping: opt('--gm') }),
    ...(opt('--cst-out') && { raw: JSON.parse(opt('--cst-out')) }) };
  const list = nodes(p, { log: args.includes('--log'), input, tone, exposure, light, contrast, out: outT });
  const perRow = [0, 0, 0];
  const graph = list.map(([label, prm, enabled, r]) => ({
    label, params: prm, enabled,
    xPos: 190 + 270 * perRow[r]++, yPos: 180 + 260 * r,
  }));
  const links = graph.slice(1).map((_, i) => ({ from: i + 1, to: i + 2 }));
  const xml = setSpaces(await gen.generateMultiNodeDRX(graph, links, {
    label: `${params.title}${variant ? ' ' + variant : ''}`, resolveVersion: 21,
  }));
  const out = opt('--out') || path.join(dir, `nodes${variant ? '_' + variant : ''}.drx`);
  fs.writeFileSync(out, xml);
  console.log(out);
  graph.forEach((n, i) => console.log(`  ${String(i + 1).padStart(2)} ${n.label}${n.enabled ? '' : ' (tat)'}`));
  const off = graph.flatMap((n, i) => (n.enabled ? [] : [i + 1]));
  if (off.length) console.log(`  tat bang API sau khi ap (set_node_enabled false): ${off.join(', ')}`);
  if (args.includes('--log')) console.log('  node 1 (CST In DWG): editor chon color space cua camera, bat Forward OOTF neu can');
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) await main();
