#!/usr/bin/env bash
# Usage: ./escl-scan.sh [host-or-ip] [dpi] [Color|Grayscale] [jpg|pdf|png] [outfile]
set -euo pipefail

HOST="${1:-HP30138B532153.local}"
DPI="${2:-300}"
MODE="${3:-Color}"           # Color | Grayscale | Binary
FMT="${4:-pdf}"            # jpg | pdf | png
OUT="${5:-scan.$FMT}"
PORT=80

# eSCL 文档格式映射
case "$FMT" in
  jpg|jpeg)  MTYPE="image/jpeg" ;;
  png)       MTYPE="image/png" ;;
  pdf)       MTYPE="application/pdf" ;;
  *) echo "Unsupported format: $FMT" >&2; exit 2 ;;
esac

JOB_XML="$(mktemp)"
HDRS="$(mktemp)"
trap 'rm -f "$JOB_XML" "$HDRS"' EXIT

cat >"$JOB_XML" <<XML
<?xml version="1.0" encoding="UTF-8"?>
<scan:ScanSettings xmlns:pwg="http://www.pwg.org/schemas/2010/12/sm"
                   xmlns:scan="http://schemas.hp.com/imaging/escl/2011/05/03">
  <pwg:Version>2.5</pwg:Version>
  <pwg:ScanRegion>
    <pwg:Width>2550</pwg:Width>    <!-- 8.5in * 300dpi = 2550，可按需调整 -->
    <pwg:Height>3300</pwg:Height>  <!-- 11in  * 300dpi = 3300 -->
    <pwg:XOffset>0</pwg:XOffset>
    <pwg:YOffset>0</pwg:YOffset>
  </pwg:ScanRegion>
  <scan:ColorMode>${MODE}</scan:ColorMode>
  <pwg:InputSource>Platen</pwg:InputSource>
  <scan:DocumentFormat>${MTYPE}</scan:DocumentFormat>
  <scan:XResolution>${DPI}</scan:XResolution>
  <scan:YResolution>${DPI}</scan:YResolution>
</scan:ScanSettings>
XML

# 1) 创建作业
curl -sS -i -H "Content-Type: text/xml" \
     --data-binary @"$JOB_XML" \
     "http://${HOST}:${PORT}/eSCL/ScanJobs" > "$HDRS"

# 2) 取 Location（作业 URL）
JOB_URL="$(awk -v IGNORECASE=1 '/^Location:/ {print $2}' "$HDRS" | tr -d '\r\n')"
if [[ -z "${JOB_URL:-}" ]]; then
  echo "No Location header returned, headers:"; cat "$HDRS"; exit 1
fi

# 3) 拉取首个文档（多数设备用 NextDocument）
DOC_URL="${JOB_URL%/}/NextDocument"
echo "Downloading from: $DOC_URL"
curl -sS "$DOC_URL" -o "$OUT"

echo "Saved -> $OUT"