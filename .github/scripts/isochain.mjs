// Renders the last year of GitHub contributions as a 3D isometric "chain" of blocks.
// usage: GITHUB_TOKEN=... node .github/scripts/isochain.mjs [out.svg] [login]
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const out = process.argv[2] ?? "dist/isochain.svg";
const login = process.argv[3] ?? "JACELL100";
const token = process.env.GITHUB_TOKEN;
if (!token) throw new Error("GITHUB_TOKEN is required");

const query = `query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
  totalContributions weeks{contributionDays{contributionCount date weekday}}}}}}`;
const res = await fetch("https://api.github.com/graphql", {
  method: "POST",
  headers: { Authorization: `bearer ${token}`, "Content-Type": "application/json", "User-Agent": "isochain" },
  body: JSON.stringify({ query, variables: { login } }),
});
const json = await res.json();
if (!json.data?.user) throw new Error(JSON.stringify(json));
const cal = json.data.user.contributionsCollection.contributionCalendar;
const weeks = cal.weeks;
const days = weeks.flatMap((w) => w.contributionDays);

// ── stats ────────────────────────────────────────────────────────────────────
const counts = days.map((d) => d.contributionCount);
const max = Math.max(1, ...counts);
let longest = 0, run = 0;
for (const c of counts) { run = c > 0 ? run + 1 : 0; longest = Math.max(longest, run); }
let i = counts.length - 1, current = 0;
if (counts[i] === 0) i--; // today may not have activity yet
for (; i >= 0 && counts[i] > 0; i--) current++;
const active = counts.filter((c) => c > 0).length;
const best = days.reduce((a, b) => (b.contributionCount > a.contributionCount ? b : a));
const nz = counts.filter((c) => c > 0).sort((a, b) => a - b);
const q = (p) => nz[Math.min(nz.length - 1, Math.floor(p * nz.length))] ?? 1;
const cuts = [q(0.25), q(0.5), q(0.75)];
const level = (c) => (c === 0 ? 0 : c <= cuts[0] ? 1 : c <= cuts[1] ? 2 : c <= cuts[2] ? 3 : 4);

// ── drawing ──────────────────────────────────────────────────────────────────
const C = Math.cos(Math.PI / 6);
const BG = [13, 17, 23];
const COLORS = ["#1A222D", "#0B4F63", "#0A8AA6", "#00C2E0", "#00E5FF"];
const FONT = "'JetBrains Mono','Fira Code','SF Mono',Consolas,'Liberation Mono',Menlo,monospace";
const shade = (hex, k) => {
  const rgb = [1, 3, 5].map((j) => parseInt(hex.slice(j, j + 2), 16));
  return "#" + rgb.map((c, j) => Math.round(BG[j] + (c - BG[j]) * k).toString(16).padStart(2, "0")).join("");
};
const P = (ox, oy, x, y, z) => [ox + (x - y) * C, oy + (x + y) * 0.5 - z];
const poly = (pts, fill) =>
  `<polygon points="${pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}" fill="${fill}"/>`;

const W = 1000, H = 470, U = 11, A = 9, OX = 120, OY = 92, MAXH = 64;
const cells = [];
weeks.forEach((w, wi) => w.contributionDays.forEach((d) => cells.push({ wi, di: d.weekday, d })));
cells.sort((a, b) => a.wi + a.di - (b.wi + b.di) || a.wi - b.wi);

let blocks = "";
let bestPos = null;
for (const { wi, di, d } of cells) {
  const c = d.contributionCount;
  const h = c === 0 ? 2 : 5 + Math.sqrt(c / max) * MAXH;
  const col = COLORS[level(c)];
  const x = wi * U, y = di * U;
  const top = [P(OX, OY, x, y, h), P(OX, OY, x + A, y, h), P(OX, OY, x + A, y + A, h), P(OX, OY, x, y + A, h)];
  const left = [P(OX, OY, x, y + A, h), P(OX, OY, x + A, y + A, h), P(OX, OY, x + A, y + A, 0), P(OX, OY, x, y + A, 0)];
  const right = [P(OX, OY, x + A, y, h), P(OX, OY, x + A, y + A, h), P(OX, OY, x + A, y + A, 0), P(OX, OY, x + A, y, 0)];
  blocks += `<g class="b" style="animation-delay:${(wi * 0.025).toFixed(3)}s">${poly(left, shade(col, 0.7))}${poly(right, shade(col, 0.45))}${poly(top, col)}</g>`;
  if (d === best) bestPos = P(OX, OY, x + A / 2, y + A / 2, h);
}

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;");
const t = (x, y, s, size, fill, weight = 400, anchor = "start", extra = "") =>
  `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" font-weight="${weight}" text-anchor="${anchor}" ${extra}>${esc(s)}</text>`;

let marker = "";
if (bestPos && best.contributionCount > 0) {
  const [bx, by] = bestPos;
  marker = `<line x1="${bx.toFixed(1)}" y1="${(by - 4).toFixed(1)}" x2="${bx.toFixed(1)}" y2="${(by - 34).toFixed(1)}" stroke="#A855F7" stroke-dasharray="2 3"/>
<circle class="blink" cx="${bx.toFixed(1)}" cy="${(by - 4).toFixed(1)}" r="3" fill="#A855F7"/>
${t(bx.toFixed(1), (by - 40).toFixed(1), `▲ ${best.contributionCount} on ${best.date}`, 10, "#A855F7", 700, "middle")}`;
}

const stat = (y, label, value, color) =>
  `${t(700, y, label, 10, "#8B949E", 700, "start", 'letter-spacing="2"')}${t(700, y + 30, value, 26, color, 800)}`;

const updated = new Date().toISOString().slice(0, 10);
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" font-family="${FONT}">
<style>
.b{opacity:0;animation:rise .5s ease-out forwards}
@keyframes rise{from{opacity:0;transform:translateY(-14px)}to{opacity:1;transform:none}}
.blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}
</style>
<defs><clipPath id="f"><rect width="${W}" height="${H}" rx="14"/></clipPath>
<pattern id="iso" width="34.64" height="20" patternUnits="userSpaceOnUse"><path d="M0 0 L34.64 20 M34.64 0 L0 20" stroke="#16202C"/></pattern></defs>
<rect x=".5" y=".5" width="${W - 1}" height="${H - 1}" rx="14" fill="#0D1117" stroke="#1F2A37"/>
<g clip-path="url(#f)">
<rect width="${W}" height="${H}" fill="url(#iso)" opacity=".6"/>
${t(28, 34, "⛓ isochain", 13, "#00E5FF", 800)}${t(130, 34, `/ ${login} / last 365 days, one block per day`, 12, "#8B949E")}
${blocks}
${marker}
<rect x="676" y="56" width="300" height="384" rx="10" fill="#0F1620" fill-opacity=".9" stroke="#1F2A37"/>
${stat(90, "BLOCKS MINED", cal.totalContributions.toLocaleString("en-US"), "#00E5FF")}
${stat(160, "CURRENT STREAK", `${current} days`, "#14F195")}
${stat(230, "LONGEST STREAK", `${longest} days`, "#A855F7")}
${stat(300, "ACTIVE DAYS", `${active} / ${days.length}`, "#E6EDF3")}
${stat(370, "BEST DAY", `${best.contributionCount}`, "#FFC857")}
${t(700, 428, `synced ${updated}`, 10, "#8B949E")}
</g>
</svg>
`;

mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, svg);
console.log(`wrote ${out}: ${cal.totalContributions} contributions, streak ${current}, longest ${longest}`);
