#!/usr/bin/env bash
# 用法: build.sh kit | stream [模式] | map <名称> [vis]
# 默认不算可见性，迭代用；LIMIT 为最长秒数，到时中止。NONAV=1 跳过导航，LMRES 为光照贴图边长，VRADQ 为烘焙质量 0–2。光照贴图不压缩，否则窄条面边缘会偏绿偏粉
cd "$(dirname "$0")"
CS2="/c/steam/steamapps/common/Counter-Strike Global Offensive"
ADDON="$CS2/content/csgo_addons/after_the_bell"
WIN='C:\steam\steamapps\common\Counter-Strike Global Offensive\content\csgo_addons\after_the_bell'
RC="$CS2/game/bin/win64/resourcecompiler.exe"
mkdir -p logs "$ADDON/materials" "$ADDON/models"
case "$1" in
kit)
  cp -r content/materials/atb_grey content/materials/atb_kit "$ADDON/materials/"
  cp -r content/models/atb_kit "$ADDON/models/"
  "$RC" -nop4 -i "$WIN\\materials\\atb_grey\\*.vmat" "$WIN\\materials\\atb_kit\\*.vmat" "$WIN\\models\\atb_kit\\*.vmdl" > logs/assets.log 2>&1 ;;
stream)
  cp -r content/materials/stream "$ADDON/materials/"
  cp -r content/models/stream "$ADDON/models/"
  timeout "${LIMIT:-110}" "$RC" -nop4 -i "$WIN\\materials\\stream\\*.vmat" "$WIN\\models\\stream\\${2:-*}.vmdl" > "logs/stream_assets.log" 2>&1 ;;
map)
  cp "content/maps/$2.vmap" "$ADDON/maps/"
  NAV=-nav; [ -n "$NONAV" ] && NAV=
  VIS=; [ "$3" = vis ] && VIS=-vis
  timeout "${LIMIT:-100}" "$RC" -nop4 -threads 14 -fshallow -noassert -i "$WIN\\maps\\$2.vmap" \
    -world -phys $VIS $NAV -bakelighting -lightmapMaxResolution "${LMRES:-1024}" -lightmapDoWeld \
    -lightmapVRadQuality "${VRADQ:-0}" -lightmapLocalCompile -lightmapCompressionDisabled > "logs/$2.log" 2>&1 ;;
esac
