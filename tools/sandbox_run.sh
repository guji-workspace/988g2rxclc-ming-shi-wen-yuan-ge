#!/bin/bash
# 先行册借库首跑（沙箱，WYG 账号 B 2026-12-07）：只读令牌、产物／反馈／字形库都在沙箱，不打包、不回库、不入库。
# 用法：sandbox_run.sh <书仓目录> <cv v0.10.31 检出目录> <沙箱目录> <册> [<册> …]
# 前提：书仓里先 `GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_READ guji db pull -w .`（拉册 yaml、整理本、页钉位、借库 glyph.db），
#       cv 检出里 `PYTHONPATH=<cv> guji model fetch` 取齐模型（glyph_sim_wyg 等）。
# 要点：GUJI_GLYPH_DB 必须是书仓 output/glyph.db 的副本（指一个空路径会得到空库，整页「库里没有这个字」）；
#       反馈目录要先建 events/（新书没人裁，不设 GUJI_ALLOW_NO_EVENTS）。
set -u
R=$1; CV=$2; S=$3; shift 3
export PATH=/opt/guji-venv/bin:$PATH GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_READ PYTHONPATH=$CV
export GUJI_AUTO_BACKFILL=0 GUJI_AUTO_ONLINE_LISTS=0 GUJI_AUTO_PACK=0
mkdir -p $S/fb/events $S/prod
[ -f $S/glyph.db ] || cp $R/output/glyph.db $S/glyph.db
export GUJI_PRODUCTS_DIR=$S/prod GUJI_FEEDBACK_DIR=$S/fb GUJI_GLYPH_DB=$S/glyph.db
cd $R
for V in "$@"; do
  guji start source pull $V -w . > $S/pull_$V.log 2>&1
  guji pipeline guji_default $V -w . --pages all --no-pack > $S/run_$V.log 2>&1
  echo "$(date -u +%FT%T) $V rc=$?" >> $S/progress.log
  guji seg check $V -w . --out $S/segcheck_$V > $S/segcheck_$V.log 2>&1
done
