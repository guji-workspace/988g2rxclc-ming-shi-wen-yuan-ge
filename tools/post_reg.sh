#!/bin/bash
# 对已登记的册：补页面范围旁车 → 压书影传 COS → cos-check。已做的记在 done 文件里跳过。
# 用法：post_reg.sh <书id> <册数> <位宽>
B=$1; N=$2; W=$3; K=${4:-1}; R=${5:-0}
eval "$(python3 /home/user/guji-dev-secret/gsecrets.py export)" >/dev/null 2>&1
export PATH=/opt/guji-venv/bin:$PATH GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_PROD GUJI_ACTOR=WYG
cd /home/user/wsrc; D=/home/user/wsrc/post_done_$B.txt; touch $D
while :; do
  left=0
  reg=$(GUJI_DATA_TOKEN=$GUJI_DATA_TOKEN_READ guji start source list $B 2>/dev/null | sed -n "s#^$B/\([0-9]*\): r.*#\1#p")
  for i in $(seq 1 $N); do
    [ $((i % K)) = $R ] || continue
    v=$(printf "%0${W}d" $i)
    grep -qx "$v" $D && continue
    if ! echo "$reg" | grep -qx "$v"; then left=1; continue; fi
    why="文渊阁拆页登记补页面范围旁车（用户 12-07 同意登记）"
    guji start source pagemeta-check $B $v 2>&1 | grep -q '问题 0' || guji start source pagemeta $B $v --src-sizes src_sizes.json --why "$why" > /dev/null 2>&1
    C=/home/user/wsrc/cache_${B}_$R; mkdir -p $C; ln -f /home/user/wsrc/djvu/*.djvu $C/
    guji start source cos-tier $B $v --upload --cache $C --out cos/$B/$v > /home/user/wsrc/cos_logs/${B}_$v.log 2>&1
    r=$(guji start source cos-check $B $v 2>&1 | tail -n1)
    echo "$(date -u +%T) $B/$v $r" >> /home/user/wsrc/post_$B.log
    case "$r" in ✓*) echo $v >> $D;; esac
  done
  [ $left = 0 ] && break
  sleep 60
done
echo "$(date -u +%T) ALL DONE" >> /home/user/wsrc/post_$B.log
