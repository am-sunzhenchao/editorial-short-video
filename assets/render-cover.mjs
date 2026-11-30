// cover/render-cover.mjs — PNG 导出模板
// 来源：vertical-short-video-production / references/code-templates.md §9
// 规范：封面先只产出 SVG，经 Review 确认后再转 PNG。本轮不执行本脚本。
// 用法（确认后）：node cover/render-cover.mjs   （需先 npm i -D @resvg/resvg-js）
import { Resvg } from "@resvg/resvg-js";
import { readFileSync, writeFileSync } from "fs";
import { dirname, resolve } from "path";
import { fileURLToPath } from "url";

const here = dirname(fileURLToPath(import.meta.url));
const jobs = [
  { src: "封面v1.svg", out: "封面v1.png", width: 1080 },
  { src: "封面v2.svg", out: "封面v2.png", width: 1080 },
];

for (const j of jobs) {
  const resvg = new Resvg(readFileSync(resolve(here, j.src), "utf8"), {
    fitTo: { mode: "width", value: j.width },
    font: { loadSystemFonts: true, defaultFontFamily: "PingFang SC" },
  });
  writeFileSync(resolve(here, j.out), resvg.render().asPng());
  console.log(`Rendered ${j.src} → ${j.out}`);
}
