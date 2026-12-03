// skill 级共享封面渲染器。依赖安装在本文件同级 node_modules，所有工程复用。
// 用法：
//   node <skill>/tools/cover-render/render-cover.mjs <项目cover目录> [--only v1|v2] [--width 1080]
import { Resvg } from "@resvg/resvg-js";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { resolve } from "node:path";

const argv = process.argv.slice(2);
let coverDirArg = "";
let only = "all";
let width = 1080;

for (let i = 0; i < argv.length; i += 1) {
  const a = argv[i];
  if (a === "--only") {
    only = (argv[++i] || "").toLowerCase();
  } else if (a.startsWith("--only=")) {
    only = a.slice(7).toLowerCase();
  } else if (a === "--width") {
    width = Number(argv[++i]);
  } else if (a.startsWith("--width=")) {
    width = Number(a.slice(8));
  } else if (!a.startsWith("--") && !coverDirArg) {
    coverDirArg = a;
  }
}

if (!["all", "v1", "v2"].includes(only)) {
  throw new Error(`--only 只支持 all / v1 / v2，当前值：${only}`);
}
if (!Number.isFinite(width) || width <= 0) {
  throw new Error(`--width 必须是正数，当前值：${width}`);
}

const coverDir = resolve(coverDirArg || process.cwd());
const jobs = [
  { key: "v1", src: "封面v1.svg", out: "封面v1.png" },
  { key: "v2", src: "封面v2.svg", out: "封面v2.png" },
].filter(j => only === "all" || only === j.key);

for (const job of jobs) {
  const src = resolve(coverDir, job.src);
  if (!existsSync(src)) {
    throw new Error(`找不到 SVG：${src}`);
  }
  const svg = readFileSync(src, "utf8");
  const renderer = new Resvg(svg, {
    fitTo: { mode: "width", value: width },
    font: { loadSystemFonts: true, defaultFontFamily: "PingFang SC" },
  });
  const out = resolve(coverDir, job.out);
  writeFileSync(out, renderer.render().asPng());
  console.log(`Rendered ${job.src} → ${job.out}`);
}
