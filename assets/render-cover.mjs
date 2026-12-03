// cover/render-cover.mjs — 项目内薄封装；真正依赖集中在 skill tools/cover-render。
// 用法：node cover/render-cover.mjs [--only v1|v2] [--width 1080]
// 默认渲染当前项目 cover/ 下的两版封面；项目内无需安装 @resvg/resvg-js。
import { spawnSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { homedir } from "node:os";

const here = dirname(fileURLToPath(import.meta.url));
const shared = resolve(
  homedir(),
  ".codeflicker/skills/editorial-short-video/tools/cover-render/render-cover.mjs",
);
const result = spawnSync(process.execPath, [shared, here, ...process.argv.slice(2)], {
  stdio: "inherit",
});
if (result.error) throw result.error;
process.exit(result.status ?? 1);
