# -*- coding: utf-8 -*-
"""screenshot-diff.py —— 两帧 PNG 像素差（纯标准库实现，不引 PIL）。

口径（与 browse screenshot_diff 对齐，2026-12-05 官方通道实跑验证）：
  基线帧与当前帧须同尺寸同 scale（css/device 不可混）；逐像素比对 RGB，
  单像素任一通道差 > threshold（默认 0）记为变化像素。
输出 JSON 一行：{ok, matches, changedPixels, totalPixels, changedRatio,
                  width, height, threshold}
matches=true 表示 changedPixels==0（两帧无变化）。

纯标准库：PNG 解码用 zlib + struct，自行处理 color type 2/6（RGB/RGBA
8-bit，非隔行）与 0（灰度 8-bit），过滤器 0-4 全部覆盖。隔行（Adam7）
与 16-bit、不支持的 color type 直接报错，不静默误比。

用法：
  python screenshot-diff.py BASE.png CURRENT.png [--threshold 0]
  python scripts/run.py screenshot-diff BASE.png CURRENT.png
"""
import argparse
import json
import struct
import sys
import zlib


def read_png(path):
    with open(path, 'rb') as f:
        data = f.read()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('不是 PNG 文件: %s' % path)
    pos = 8
    idat = b''
    width = height = bitdepth = colortype = interlace = None
    plte = None
    while pos + 8 <= len(data):
        length = struct.unpack('>I', data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b'IHDR':
            width, height, bitdepth, colortype, _comp, _filt, interlace = struct.unpack('>IIBBBBB', chunk[:13])
        elif ctype == b'PLTE':
            plte = chunk
        elif ctype == b'IDAT':
            idat += chunk
        elif ctype == b'IEND':
            break
        pos += 12 + length
    if interlace != 0:
        raise ValueError('隔行 PNG（Adam7）不支持: %s' % path)
    if bitdepth != 8:
        raise ValueError('仅支持 8-bit PNG，实际 bitdepth=%s: %s' % (bitdepth, path))
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(colortype)
    if channels is None:
        raise ValueError('不支持的 color type=%s: %s' % (colortype, path))
    raw = zlib.decompress(idat)
    stride = width * channels
    out = bytearray(height * stride)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:  # Sub
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:  # Up
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:  # Average
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:  # Paeth
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pp = a + b - c
                pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return width, height, colortype, channels, bytes(out)


def to_rgb(width, height, colortype, channels, px):
    """统一成 RGB 三通道字节串。"""
    if colortype == 2:
        return px
    if colortype == 6:
        out = bytearray(width * height * 3)
        j = 0
        for i in range(0, len(px), 4):
            out[j] = px[i]
            out[j + 1] = px[i + 1]
            out[j + 2] = px[i + 2]
            j += 3
        return bytes(out)
    if colortype == 0:
        out = bytearray(width * height * 3)
        j = 0
        for g in px:
            out[j] = out[j + 1] = out[j + 2] = g
            j += 3
        return bytes(out)
    raise ValueError('color type=%s 未实现 RGB 归一' % colortype)


def diff(base_path, cur_path, threshold=0):
    bw, bh, bt, bch, bpx = read_png(base_path)
    cw, chh, ct, cch, cpx = read_png(cur_path)
    if (bw, bh) != (cw, chh):
        return {'ok': False, 'error': '尺寸不一致（基线 %sx%s，当前 %sx%s）：须同尺寸同 scale 同源'
                % (bw, bh, cw, chh), 'base': [bw, bh], 'current': [cw, chh]}
    a = to_rgb(bw, bh, bt, bch, bpx)
    b = to_rgb(cw, chh, ct, cch, cpx)
    total = bw * bh
    changed = 0
    for i in range(0, len(a), 3):
        if (abs(a[i] - b[i]) > threshold or abs(a[i + 1] - b[i + 1]) > threshold
                or abs(a[i + 2] - b[i + 2]) > threshold):
            changed += 1
    return {'ok': True, 'matches': changed == 0, 'changedPixels': changed,
            'totalPixels': total, 'changedRatio': (changed / total if total else 0),
            'width': bw, 'height': bh, 'threshold': threshold}


def main():
    ap = argparse.ArgumentParser(description='两帧 PNG 像素差（纯标准库；基线与当前同尺寸同 scale）')
    ap.add_argument('base', help='基线帧 PNG 路径')
    ap.add_argument('current', help='当前帧 PNG 路径')
    ap.add_argument('--threshold', type=int, default=0,
                    help='单像素通道容差（默认 0：任一通道不等即算变化）')
    args = ap.parse_args()
    try:
        res = diff(args.base, args.current, args.threshold)
    except Exception as e:
        print(json.dumps({'ok': False, 'error': '%s: %s' % (type(e).__name__, e)}, ensure_ascii=False))
        sys.exit(2)
    print(json.dumps(res, ensure_ascii=False))
    sys.exit(0 if res.get('ok') else 2)


if __name__ == '__main__':
    main()
