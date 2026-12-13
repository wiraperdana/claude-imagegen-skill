#!/usr/bin/env bash
# Menjalankan beberapa brief sekaligus lewat gen.sh, lalu melaporkan mana yang jadi dan mana yang gagal.
# Pakai: batch.sh [--jobs 4] [--ulang 1] <a.brief.txt> <b.brief.txt> ... [-- <opsi gen.sh, misalnya --ref gaya.png --no-refine>]
# Hasil a.brief.txt disimpan sebagai a.png di folder yang sama. Gambar yang sudah ada dilewati, jadi perintah aman diulang.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export GEN="${GEN:-$here/gen.sh}"
jobs=4; export ULANG=1; briefs=(); opsi=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --jobs) jobs=$2; shift 2 ;;
    --ulang) ULANG=$2; shift 2 ;;
    --) shift; opsi=("$@"); break ;;
    -h|--help) sed -n '2,4p' "$0"; exit 0 ;;
    -*) echo "Argumen tidak dikenal: $1. Opsi untuk gen.sh ditulis sesudah --" >&2; exit 2 ;;
    *) briefs+=("$1"); shift ;;
  esac
done
[[ ${#briefs[@]} -gt 0 ]] || { echo "Sebutkan minimal satu berkas .brief.txt" >&2; exit 2; }
for b in "${briefs[@]}"; do
  [[ "$b" == *.brief.txt ]] || { echo "Nama brief harus berakhiran .brief.txt: $b" >&2; exit 2; }
  [[ -f "$b" ]] || { echo "Brief tidak ditemukan: $b" >&2; exit 2; }
done

satu() {
  local brief=$1 dasar i=0; shift
  dasar="${brief%.brief.txt}"
  if [[ -f "$dasar.png" ]]; then echo "LEWAT  $dasar.png sudah ada"; return 0; fi
  while (( i <= ULANG )); do
    if "$GEN" --out "$dasar.png" --brief "$brief" "$@" > "$dasar.log" 2>&1 && [[ -f "$dasar.png" ]]; then
      echo "JADI   $dasar.png"; return 0
    fi
    i=$((i + 1))
  done
  echo "GAGAL  $dasar.png, lihat $dasar.log"; return 1
}
export -f satu

printf '%s\0' "${briefs[@]}" | xargs -0 -P "$jobs" -I{} bash -c 'satu "$@"' _ {} "${opsi[@]+"${opsi[@]}"}"
status=$?
[[ $status -eq 0 ]] || { echo "Ada gambar yang gagal. Jalankan ulang perintah yang sama untuk mencoba yang gagal saja." >&2; exit 1; }
