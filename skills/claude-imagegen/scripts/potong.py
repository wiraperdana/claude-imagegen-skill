#!/usr/bin/env python3
"""Memotong satu lembar berisi beberapa adegan menjadi PNG transparan per adegan.

Pemakaian:
    python3 potong.py lembar.png --kisi 3x2 --out potongan/
    python3 potong.py ikon.png --kisi 4x4 --out ikon/ --nama wrench,db,chart,...
    python3 potong.py deret.png --kisi 5x1 --out potongan/ --maks 900 --warna 256

Kisi ditulis kolom x baris. Garis potong dicari di celah putih yang paling dekat dengan garis
kisi, jadi adegan yang sedikit melewati selnya tetap utuh. Latar putih yang tersambung ke tepi
dibuat transparan, sedangkan putih di dalam gambar dipertahankan.

Kode keluar 1 berarti ada potongan yang perlu dilihat. Memerlukan Pillow dan numpy.
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

KEY = (255, 0, 255)


def transparan(im, toleransi):
    im = im.convert("RGB")
    pad = Image.new("RGB", (im.width + 2, im.height + 2), "white")
    pad.paste(im, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), KEY, thresh=toleransi)
    luar = (np.array(pad)[1:-1, 1:-1] == KEY).all(-1)
    alpha = Image.fromarray(np.where(luar, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.7))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    return out


def garis(kosong, n):
    """Batas potong untuk n sel. Mengembalikan batas dan daftar garis yang terpaksa memotong gambar."""
    panjang = len(kosong)
    idx = np.where(kosong)[0]
    runs = np.split(idx, np.where(np.diff(idx) > 1)[0] + 1) if len(idx) else []
    celah = [(int(r[0] + r[-1]) // 2, len(r)) for r in runs if len(r) >= 5 and r[0] > 0 and r[-1] < panjang - 1]
    batas, paksa = [0], []
    for i in range(1, n):
        ideal = i * panjang / n
        dekat = [c for c in celah if abs(c[0] - ideal) < panjang / n * 0.35]
        if dekat:
            # Celah lebar diutamakan, karena celah sempit bisa berada di dalam satu adegan.
            batas.append(min(dekat, key=lambda c: abs(c[0] - ideal) - min(c[1], 60))[0])
        else:
            batas.append(int(ideal))
            paksa.append(i)
    return batas + [panjang], paksa


def rapikan(im, tepi=6):
    isi = np.array(im.getchannel("A")) > 200
    ys, xs = np.where(isi.sum(1) > 2)[0], np.where(isi.sum(0) > 2)[0]
    if not len(ys) or not len(xs):
        return None
    return im.crop((max(0, xs[0] - tepi), max(0, ys[0] - tepi),
                    min(im.width, xs[-1] + tepi), min(im.height, ys[-1] + tepi)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lembar")
    ap.add_argument("--kisi", required=True, help="kolom x baris, misalnya 3x2")
    ap.add_argument("--out", required=True)
    ap.add_argument("--nama", help="nama berkas dipisah koma, urut kiri ke kanan lalu ke bawah")
    ap.add_argument("--maks", type=int, default=900, help="sisi terpanjang dalam piksel, 0 berarti ukuran asli")
    ap.add_argument("--warna", type=int, default=256, help="jumlah warna palet, 0 berarti warna penuh")
    ap.add_argument("--toleransi", type=int, default=42, help="selisih dari putih yang masih dianggap latar")
    a = ap.parse_args()

    try:
        nc, nr = (int(v) for v in a.kisi.lower().split("x"))
    except ValueError:
        sys.exit("--kisi ditulis kolom x baris, misalnya 3x2")
    if nc < 1 or nr < 1:
        sys.exit("--kisi harus berisi angka positif")
    asal = Path(a.lembar)
    nama = [n.strip() for n in a.nama.split(",")] if a.nama else [f"{asal.stem}_{i + 1}" for i in range(nc * nr)]
    if len(nama) != nc * nr:
        sys.exit(f"--nama berisi {len(nama)} nama, sedangkan kisi {a.kisi} punya {nc * nr} sel")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    im = transparan(Image.open(asal), a.toleransi)
    isi = np.array(im.getchannel("A")) > 200
    masalah = []
    ys, paksa = garis(isi.sum(1) <= 2, nr)
    masalah += [f"garis baris {i} memotong gambar" for i in paksa]
    for r in range(nr):
        xs, paksa = garis(isi[ys[r]:ys[r + 1]].sum(0) <= 2, nc)
        masalah += [f"garis kolom {i} di baris {r + 1} memotong gambar" for i in paksa]
        for c in range(nc):
            n = nama[r * nc + c]
            bagian = rapikan(im.crop((xs[c], ys[r], xs[c + 1], ys[r + 1])))
            if bagian is None:
                masalah.append(f"sel {n} kosong")
                continue
            if a.maks:
                bagian.thumbnail((a.maks, a.maks), Image.LANCZOS)
            if a.warna:
                bagian = bagian.quantize(min(a.warna, 256), method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
            bagian.save(out / f"{n}.png", optimize=True)
            print(out / f"{n}.png", f"{bagian.width}x{bagian.height}")
    for m in masalah:
        print("PERIKSA:", m, file=sys.stderr)
    sys.exit(1 if masalah else 0)


if __name__ == "__main__":
    main()
