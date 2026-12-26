#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""開發用：製作 GZ 繁中模組的 payload（只放「相對原版有改動的內部檔案」）。
用法：python make_payload.py <原版g0s資料夾(含 data_01.g0s data_02.g0s)> <原版解包樹資料夾(含 data_01/ data_02/)> <成品解包樹資料夾(含 data_01/ data_02/)> <成品g0s資料夾> <輸出 payload 資料夾>
輸出：payload/data_01/、payload/data_02/（只含改動檔，散檔不壓縮，避免巢狀壓縮檔）與 payload/manifest.json（原版與成品 g0s 的 SHA-256、各改動檔雜湊）。"""
import hashlib, json, os, shutil, sys
orig_g0s, orig_tree, new_tree, new_g0s, out = sys.argv[1:6]
os.makedirs(out, exist_ok=True)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def tree(r):
    o = {}
    for dp, _, fs in os.walk(r):
        for f in fs:
            p = os.path.join(dp, f); o[os.path.relpath(p, r).replace("\\", "/")] = p
    return o
files = []
for name in ("data_01", "data_02"):
    O = tree(f"{orig_tree}/{name}"); N = tree(f"{new_tree}/{name}")
    ov = []
    for k, p in sorted(N.items()):
        if k.endswith((".before", ".bak")): continue
        if k not in O or os.path.getsize(O[k]) != os.path.getsize(p) or sha(O[k]) != sha(p): ov.append((k, p))
    assert not (set(O) - set(N)), "成品缺少原版檔案"
    d = f"{out}/{name}"; shutil.rmtree(d, ignore_errors=True)
    for k, p in ov:
        os.makedirs(os.path.dirname(f"{d}/{k}"), exist_ok=True); shutil.copyfile(p, f"{d}/{k}")
    g_old = f"{orig_g0s}/{name}.g0s"; g_new = f"{new_g0s}/{name}.g0s"
    files.append({"name": f"{name}.g0s", "dir": name, "old_sha256": sha(g_old), "old_size": os.path.getsize(g_old),
                  "new_sha256": sha(g_new), "new_size": os.path.getsize(g_new),
                  "overlay": [{"path": k, "sha256": sha(p), "size": os.path.getsize(p)} for k, p in ov]})
    print(name, "改動檔", len(ov), sum(os.path.getsize(p) for _, p in ov) // 1024, "KB")
json.dump({"version": sys.argv[6] if len(sys.argv) > 6 else "Beta 0.1", "files": files}, open(f"{out}/manifest.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
