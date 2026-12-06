import fs from 'fs';
import { geoNaturalEarth1, geoPath, geoInterpolate } from 'd3-geo';
import * as topojson from 'topojson-client';
const land = JSON.parse(fs.readFileSync('node_modules/world-atlas/land-110m.json', 'utf8'));
const feat = topojson.feature(land, land.objects.land);
const W = 960, H = 470;
const proj = geoNaturalEarth1().rotate([30, 0]).fitExtent([[10, 10], [W - 10, H - 10]], { type: 'Sphere' });
// crop to the coffee belt + N. America: compute bounds later via viewBox
const path = geoPath(proj).digits(1);
const sites = [
  ['ET 01', 'Guji', [38.55, 6.05], '#5F7891', '$7.40/lb', 'Guji, Ethiopia'], ['KE 02', 'Nyeri', [37.05, -0.38], '#6F4A5C', '$9.10/lb', 'Nyeri, Kenya'],
  ['CO 03', 'Huila', [-75.89, 2.39], '#A4503F', '$6.15/lb', 'Huila, Colombia'], ['GT 04', 'Huehuetenango', [-91.62, 15.52], '#66734F', '$5.80/lb', 'Huehuetenango, Guatemala'],
];
const home = [-82.55, 35.6];
const hp = proj(home);
let arcs = '', pins = '', key = '';
for (const [code, name, ll, col, paid, place] of sites) {
  const ip = geoInterpolate(ll, home); const pts = [];
  for (let i = 0; i <= 64; i++) pts.push(proj(ip(i / 64)));
  // lift the arc a little so it reads as a route
  const d = 'M' + pts.map(([x, y], i) => `${x.toFixed(1)},${(y - Math.sin(Math.PI * i / 64) * 28).toFixed(1)}`).join('L');
  arcs += `<path class="omap__arc" d="${d}" pathLength="1" style="stroke:${col}"/>`;
  const [x, y] = proj(ll);
  const dy = code === 'ET 01' ? -5 : code === 'KE 02' ? 11 : 4;
  pins += `<g class="omap__pin"><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" style="fill:${col}"/><text class="omap__code" x="${(x + 8).toFixed(1)}" y="${(y + dy).toFixed(1)}">${code}</text></g>`;
  key += `<li><span class="code" style="--c:${col}">${code}</span><span>${place}</span><span class="omap__price">${paid}</span></li>`;
}
pins += `<g class="omap__pin omap__pin--home"><circle cx="${hp[0].toFixed(1)}" cy="${hp[1].toFixed(1)}" r="6"/><text x="${(hp[0] + 9).toFixed(1)}" y="${(hp[1] + 4).toFixed(1)}">Asheville</text></g>`;
// coffee belt band (tropics)
const tl = proj([-112, 56]), br = proj([82, -24]); const VX = Math.floor(tl[0]), VY = Math.floor(tl[1]), VW = Math.ceil(br[0] - tl[0]), VH = Math.ceil(br[1] - tl[1]);
const yN = proj([0, 23.44])[1].toFixed(1), yS = proj([0, -23.44])[1].toFixed(1);
const belt = `<rect class="omap__belt" x="${VX}" y="${yN}" width="${VW}" height="${(yS - yN).toFixed(1)}"/><path class="omap__tropic" d="M${VX},${yN}H${VX + VW}M${VX},${yS}H${VX + VW}"/>`;
const svg = `<svg class="omap__svg" viewBox="${VX} ${VY} ${VW} ${VH}" role="img" aria-label="Map: our four origins (Guji, Ethiopia; Nyeri, Kenya; Huila, Colombia; Huehuetenango, Guatemala) and the roastery in Asheville, North Carolina">${belt}<path class="omap__land" d="${path(feat)}"/>${arcs}${pins}<text class="omap__beltlabel" x="${VX + 8}" y="${(proj([0, -20])[1]).toFixed(1)}">The coffee belt, 23° N to 23° S</text></svg>`;
fs.writeFileSync(process.argv[2], `{%- comment -%} Our origins and the roastery. Land: Natural Earth 1:110m (public domain) via world-atlas; Natural Earth projection (tools/brand/map.mjs). {%- endcomment -%}\n<figure class="omap" data-draw>${svg}<figcaption class="omap__cap mono"><span>Four origins, one roastery</span><span>Paid per pound of green coffee, FOB, 2025 harvest</span></figcaption><ul class="omap__key" role="list">${key}</ul></figure>\n`);
console.log('ok', svg.length);
