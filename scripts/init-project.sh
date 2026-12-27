#!/usr/bin/env bash
# 一键初始化新项目：复制全部可复用资产，不产生任何模型生成内容。
# 用法：init-project.sh /path/to/新项目
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${1:-}"

if [ -z "$DEST" ]; then
  echo "用法: init-project.sh <项目根目录>"
  exit 1
fi

if [ -e "$DEST/production/index.html" ]; then
  echo "[abort] $DEST/production/index.html 已存在，拒绝覆盖现有工程。"
  exit 1
fi

mkdir -p "$DEST/production"/audio "$DEST/production"/cover "$DEST/production"/assets "$DEST/production"/vendor "$DEST/production"/scenes

# 工程骨架与脚本
for f in index.base.tpl build_voice.py build_index.py build_align.py build_scenes.py \
         viz_blocks.py check_visual.py theme.py themes.json preview_themes.py check_theme.py \
         check_structure.py check_timing.py check_sync.py check_cover.py check_av.py check_motion.py \
         motion-patterns.json sync_expect.json em.json reveal.json package.json hyperframes.json story_parser.py; do
  cp "$SKILL_DIR/assets/$f" "$DEST/production/$f"
done
cp "$SKILL_DIR/assets/vendor/gsap.min.js" "$DEST/production/vendor/gsap.min.js"
cp "$SKILL_DIR"/assets/scenes/s??.html "$SKILL_DIR"/assets/scenes/s??.js "$DEST/production/scenes/"

# 分镜稿只生成 Markdown（已存在则不覆盖用户的修改）
if [ ! -e "$DEST/分镜稿.md" ]; then
  cp "$SKILL_DIR/assets/storyboard.base.md" "$DEST/分镜稿.md"
fi

# 封面：按需交付（references/cover-spec.md §1）。只创建空目录，不预置任何文件，
# 避免新项目开局就带着别的项目或示例的封面文案。阶段 6 先用封面简报生成非问句标题，不自动读取 source / 分镜稿。

# ChatTTS 能力自包含（脚本 / preset / config / speaker）
mkdir -p "$DEST/production/chattts/speakers"
cp "$SKILL_DIR/chattts"/*.py "$SKILL_DIR/chattts"/*.json "$DEST/production/chattts/"
cp "$SKILL_DIR/chattts/speakers/3_gentle_female_v2.txt" "$DEST/production/chattts/speakers/"

cat <<EOF
[done] 已初始化: $DEST

接下来（模型创作旁白、图示关系与镜头级动效；其余复用资产）:
  1. 把 source.txt / PNG 放进 $DEST
  2. 主题二选一：cd $DEST/production && python3 preview_themes.py
     生成 previews/theme-warm.html + theme-dark.html，让用户选；然后
     python3 preview_themes.py --choose warm|dark    # 写 theme.json
  3. 填 $DEST/分镜稿.md 的 §04 每镜字段 +「视觉」+ 动效六项契约 + 衔接 + §05 连读稿
  4. 跑 python3 $DEST/production/story_parser.py，校验结构、旁白同步、衔接、图示与动效契约
  5. 先设计运动模式，再生成画面：production/motion-patterns.json + skill 的 references/motion-design.md。
     viz_blocks 只提供结构素材；不得把全片写成组件依次 pop/rise。
  6. 依次跑:
       arch -arm64 python3 $DEST/production/build_voice.py
       python3 $DEST/production/build_index.py     # 生成分片、句读对齐并拼装全片
       cd $DEST/production && npm run check        # 结构 / 时间 / 同步 / 语音 / 图文 / 动效 / 主题
       npm run check:visual                       # 「多图少字」硬门禁
       npm run check:motion                       # 首句 / 状态变化 / 连续动作 / 重复签名硬门禁
       npm run check:theme                        # 主题一致性
       npm run lint && npm run validate
     只改分镜时用 python3 $DEST/production/build_scenes.py 重新拼装
  7. 前三镜试片与全片动效分别停下 review；默认不截图、不生成图片。

分镜稿路径可用 EDITORIAL_STORY 覆盖；项目名 EDITORIAL_TITLE；seed EDITORIAL_SEED；tail EDITORIAL_TAIL。
本轮未生成任何音频 / 视频 / 关键帧 / 封面（production/cover/ 为空，阶段 6 按需生成）。
EOF
