#!/usr/bin/env bash
# backup-claude.sh — 一键备份本机 Claude Code 数据 (~/.claude)
# 打包 对话记录 / 配置 / 记忆 / CLAUDE.md / skills 成带时间戳的 tar.gz。
# 用法:  bash backup-claude.sh  [输出目录，默认 ~/Desktop]
# 项目:  https://github.com/Hype-yolo/apostrophe-check

SELF="$(cd "$(dirname "$0")" 2>/dev/null && pwd)/$(basename "$0")"
SRC="${CLAUDE_DIR:-$HOME/.claude}"
DEST_DIR="${1:-$HOME/Desktop}"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$DEST_DIR/claude-backup-$STAMP.tar.gz"

if [ ! -d "$SRC" ]; then
  echo "❌ 没找到 $SRC —— 你装了 Claude Code 吗？（也可用 CLAUDE_DIR=/path 指定）"
  exit 1
fi
mkdir -p "$DEST_DIR"

echo "📦 备份 $SRC"
echo "   → $OUT"
echo "   (自动跳过 plugins 缓存 / statsig / 日志 / node_modules)"

# 排除体积大或无需备份的东西；tar 遇到读取中变动的文件只告警，不算失败
tar \
  --exclude='.claude/plugins/cache' \
  --exclude='.claude/plugins/*/node_modules' \
  --exclude='.claude/statsig' \
  --exclude='.claude/shell-snapshots' \
  --exclude='.claude/**/node_modules' \
  --exclude='.DS_Store' \
  --exclude='*.log' \
  -czf "$OUT" -C "$(dirname "$SRC")" "$(basename "$SRC")" 2>/dev/null || true

if [ ! -f "$OUT" ]; then
  echo "❌ 备份失败（tar 未生成文件）"
  exit 1
fi

SIZE="$(du -h "$OUT" | cut -f1)"
echo ""
echo "✅ 完成：$OUT  （$SIZE）"
echo ""
echo "⚠️  安全提醒：压缩包里可能含 settings.local.json 中的 API token / 登录凭证。"
echo "   请妥善保管、不要上传到任何公开位置。"
echo ""
echo "🔁 想每天自动备份？运行 crontab -e 加一行（每天凌晨 3 点）："
echo "   0 3 * * * bash \"$SELF\" >/dev/null 2>&1"
