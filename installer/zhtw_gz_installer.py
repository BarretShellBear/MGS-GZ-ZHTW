#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""MGS Ground Zeroes（日文版）繁體中文模組 安裝程式（Windows）。
Usage:
  zhtw_gz_installer.py                          開啟安裝精靈
  zhtw_gz_installer.py --cli --game PATH --accept install|remove|status|jp|zh
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, zipfile

VERSION = "Beta 0.1"
APP = "MGS Ground Zeroes 繁體中文模組"
HERE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
RES = HERE if os.path.isdir(os.path.join(HERE, "payload")) else getattr(sys, "_MEIPASS", HERE)
PAYLOAD = os.path.join(RES, "payload")
QAR_NAME = "MGSV_QAR_Tool.exe"; QAR_NEED = (QAR_NAME, "dictionary.txt")
QAR = {"dir": None}                     # folder holding the player's own MGSV_QAR_Tool (not bundled: no licence)
MANIFEST_NAME = "zhtw_gz_manifest.json"; VERSION_FILE = "zhtw_gz_version.txt"
BAK = ".zhtw_orig"; MOD = ".zhtw_mod"; WORK = ".zhtw_work"
EXE = "MgsGroundZeroes.exe"
DISCLAIMER = [
    "本繁體中文模組為非官方的玩家自製作品，與 Konami 及任何版權方無關。",
    "本繁體中文模組的翻譯、程式與文件由 AI（Anthropic 的 Claude）協助製作，並經製作者逐步檢視與修正；仍可能有誤譯、不通順、用詞不一致或缺字漏字，歡迎回報。",
    "本繁體中文模組只適用於 Steam 日文版（以日文原文為翻譯依據）。本模組不含遊戲本體；使用者須自行擁有正版遊戲。",
    "安裝前請自行備份存檔。本程式會備份被取代的檔案，但製作者對任何資料損失、遊戲無法執行或其他後果不負責任。",
    "安裝時需要約 6 GB 暫存空間與數分鐘，請勿中途關閉；安裝期間請先關閉遊戲。",
    "禁止商用，禁止轉售。遊戲內容與商標的著作權屬於原權利人。",
    "請自行確認所在地區的法律是否允許使用本繁體中文模組。",
    "目前為測試階段，翻譯可能不完整，歡迎回報；不想繼續使用時，重新執行本程式選擇「移除繁體中文模組」即可還原原本的檔案。",
]
FINISH_TEXT = "安裝完成。\n\n版本：%s\n\n回報問題請至 GitHub Issues，並附上版本號（也記錄在遊戲資料夾的 " + VERSION_FILE + "）。"


class Cancel(Exception): pass


def sha256_file(path, cb=None):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
            if cb: cb(len(b))
    return h.hexdigest()


def load_payload():
    with open(os.path.join(PAYLOAD, "manifest.json"), encoding="utf-8") as f: return json.load(f)


# ------------------------------------------------------------ game folder
def _steam_roots():
    roots = []
    try:
        import winreg
        for hive, key, val in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"), (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
            try:
                with winreg.OpenKey(hive, key) as k: roots.append(winreg.QueryValueEx(k, val)[0])
            except OSError: pass
    except ImportError: pass
    roots += [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    return [os.path.normpath(r) for r in roots if r and os.path.isdir(r)]


def resolve_game(path):
    if path and os.path.isfile(os.path.join(path, EXE)) and os.path.isfile(os.path.join(path, "data_02.g0s")): return os.path.normpath(path)
    return None


def find_game():
    libs = []
    for r in _steam_roots():
        libs.append(r); vdf = os.path.join(r, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            for m in re.finditer(r'"path"\s+"([^"]+)"', open(vdf, encoding="utf-8", errors="replace").read()):
                libs.append(os.path.normpath(m.group(1).replace("\\\\", "\\")))
    for lib in dict.fromkeys(libs):
        g = resolve_game(os.path.join(lib, "steamapps", "common", "Metal Gear Solid Ground Zeroes"))
        if g: return g
    return None


def resolve_qar(path):
    """Folder (or the exe itself) of MGSV_QAR_Tool: must contain the exe and dictionary.txt."""
    if not path: return None
    if os.path.isfile(path): path = os.path.dirname(path)
    if all(os.path.isfile(os.path.join(path, n)) for n in QAR_NEED): return os.path.normpath(path)
    return None


def find_qar():
    for c in (QAR["dir"], os.environ.get("MGSV_QAR_TOOL"), os.path.join(HERE, "MGSV_QAR_Tool"), os.path.join(HERE, "tools"), HERE,
              os.path.join(os.path.dirname(HERE), "MGSV_QAR_Tool"), os.path.join(os.path.expanduser("~"), "Downloads", "MGSV_QAR_Tool")):
        r = resolve_qar(c)
        if r: return r
    return None


QAR_HELP = ("安裝需要封存工具 MGSV_QAR_Tool（作者 Sergeanur，免費；因授權未明，本安裝包不內附）。\n"
            "請自行從 Nexus Mods 的 MGSV 模組站下載（搜尋 MGSV_QAR_Tool），解壓縮後，把資料夾放在安裝程式旁（資料夾名 MGSV_QAR_Tool），或在安裝時指定它的位置。\n"
            "資料夾內需有 MGSV_QAR_Tool.exe 與 dictionary.txt。")


def game_running():
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + EXE], capture_output=True, text=True, errors="ignore", creationflags=0x08000000).stdout
        return EXE.lower() in out.lower()
    except Exception: return False


# ------------------------------------------------------------ state
def read_manifest(game):
    p = os.path.join(game, MANIFEST_NAME)
    if os.path.isfile(p):
        try: return json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError): return None
    return None


def active_mode(game): return (read_manifest(game) or {}).get("active", "zh")


def installed_state(game):
    m = read_manifest(game)
    if not m: return "none"
    jp = m.get("active", "zh") == "jp"; ok = 0
    for f in m["files"]:
        p = os.path.join(game, f["name"])
        if jp:
            if os.path.isfile(p) and os.path.isfile(p + MOD): ok += 1
        elif os.path.isfile(p) and os.path.getsize(p) == f["new_size"] and os.path.isfile(p + BAK): ok += 1
    return ("jp" if jp else "installed") if ok == len(m["files"]) else "partial"


def _write_manifest(game, m):
    with open(os.path.join(game, MANIFEST_NAME), "w", encoding="utf-8") as fh: json.dump(m, fh, ensure_ascii=False, indent=1)


def _write_version(game, m, note=""):
    with open(os.path.join(game, VERSION_FILE), "w", encoding="utf-8") as fh: fh.write(APP + " " + str(m.get("version", VERSION)) + note + "\n")


def switch_mode(game, target, log):
    m = read_manifest(game)
    if not m: raise RuntimeError("找不到安裝紀錄（" + MANIFEST_NAME + "），無法切換。請先安裝繁體中文模組。")
    if m.get("active", "zh") == target:
        log("目前已經是" + ("日文原版" if target == "jp" else "繁體中文模組") + "，不需要切換。"); return
    problems = []
    for f in m["files"]:
        p = os.path.join(game, f["name"])
        for q in ([p, p + BAK] if target == "jp" else [p, p + MOD]):
            if not os.path.isfile(q): problems.append("找不到 " + os.path.basename(q))
    if problems: raise RuntimeError("無法切換，檔案不完整（沒有改動任何檔案）：\n" + "\n".join(problems) + "\n建議重新執行安裝程式選「更新／修復」。")
    done = []
    try:
        for f in m["files"]:
            p = os.path.join(game, f["name"]); bak = p + BAK; mod = p + MOD
            if target == "jp":
                if os.path.isfile(mod): os.remove(mod)
                os.replace(p, mod); os.replace(bak, p)
            else:
                if os.path.isfile(bak): os.remove(bak)
                os.replace(p, bak); os.replace(mod, p)
            done.append((p, bak, mod)); log(("切回日文原版 " if target == "jp" else "切換為繁體中文版 ") + f["name"])
    except Exception:
        for p, bak, mod in reversed(done):
            try:
                if target == "jp": os.replace(p, bak); os.replace(mod, p)
                else: os.replace(p, mod); os.replace(bak, p)
            except OSError: pass
        raise
    m["active"] = target; _write_manifest(game, m)
    _write_version(game, m, "（目前使用：日文原版；繁體中文模組已保留，可隨時切回）" if target == "jp" else "")
    log("已切換為" + ("日文原版（繁體中文模組已保留）" if target == "jp" else "繁體中文模組"))


def free_space_ok(game, payload):
    need = max(f["new_size"] for f in payload["files"]) * 3 + (500 << 20)
    free = shutil.disk_usage(game).free
    return free >= need, need, free


# ------------------------------------------------------------ install / remove
def _run_tool(workdir, arg, log, cancel):
    p = subprocess.Popen([os.path.join(workdir, "MGSV_QAR_Tool.exe"), arg, "-r"], cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
    n = 0
    for _ in iter(p.stdout.readline, b""):
        n += 1
        if n % 2000 == 0: cancel()
    if p.wait() != 0: raise RuntimeError("封存工具執行失敗（" + arg + "）。")


def _unlock(func, p, exc):
    try: os.chmod(p, 0o700); func(p)
    except OSError: pass


def _rmtree(path):
    for _ in range(10):
        if not os.path.exists(path): return
        shutil.rmtree(path, onerror=_unlock)
        if os.path.exists(path): time.sleep(1)


def build_file(game, f, src, log, progress, cancel):
    """unpack the original g0s, overlay our files, repack; returns path of the new g0s (verified)."""
    work = os.path.join(game, WORK)
    _rmtree(work); os.makedirs(work, exist_ok=True)
    try:
        for n in os.listdir(QAR["dir"]):
            q = os.path.join(QAR["dir"], n)
            if os.path.isfile(q): shutil.copyfile(q, os.path.join(work, n))
        stem = f["name"][:-4]
        log("  複製原版檔案"); shutil.copyfile(src, os.path.join(work, f["name"])); cancel()
        progress(0.15); log("  解開封存檔（約需數分鐘）"); _run_tool(work, f["name"], log, cancel)
        os.remove(os.path.join(work, f["name"])); progress(0.45)
        log("  放入繁體中文檔案（%d 個）" % len(f["overlay"]))
        with zipfile.ZipFile(os.path.join(PAYLOAD, f["zip"])) as z:
            for o in f["overlay"]:
                dst = os.path.join(work, stem, *o["path"].split("/"))
                if not os.path.isfile(dst) and "/" not in o["path"] and False: pass
                with z.open(o["path"]) as s, open(dst, "wb") as d: shutil.copyfileobj(s, d)
                if sha256_file(dst) != o["sha256"]: raise RuntimeError("內部檔案驗證失敗：" + o["path"])
        cancel(); progress(0.55); log("  重新封裝（約需數分鐘）"); _run_tool(work, stem + ".inf", log, cancel)
        out = os.path.join(work, f["name"])
        if not os.path.isfile(out): raise RuntimeError("封裝後找不到 " + f["name"])
        progress(0.9); log("  驗證結果")
        if sha256_file(out) != f["new_sha256"]: raise RuntimeError("封裝結果與預期不符，已停止（沒有改動遊戲檔案）：" + f["name"])
        final = os.path.join(game, f["name"] + ".zhtw_new"); os.replace(out, final); return final
    finally:
        _rmtree(work)


def install(game, payload, log, progress, cancel=lambda: None):
    if game_running(): raise RuntimeError("偵測到遊戲正在執行，請先關閉遊戲再安裝。")
    QAR["dir"] = find_qar()
    if not QAR["dir"]: raise RuntimeError("找不到封存工具 MGSV_QAR_Tool。\n" + QAR_HELP)
    if read_manifest(game) and active_mode(game) == "jp": switch_mode(game, "zh", log)
    ok, need, free = free_space_ok(game, payload)
    if not ok: raise RuntimeError("磁碟空間不足：需要約 %.1f GB，目前剩 %.1f GB。" % (need / 2**30, free / 2**30))
    # phase 1: verify every original first
    for f in payload["files"]:
        cancel(); p = os.path.join(game, f["name"]); bak = p + BAK
        if os.path.isfile(p) and os.path.isfile(bak) and os.path.getsize(p) == f["new_size"] and sha256_file(p) == f["new_sha256"]: continue
        log("檢查原始檔 " + f["name"])
        if sha256_file(bak if os.path.isfile(bak) else p) != f["old_sha256"]:
            raise RuntimeError("原始檔案與預期不符，已停止（沒有改動任何檔案）：" + f["name"] +
                               "\n可能原因：遊戲版本不同、檔案已被其他 MOD（含其他繁中包）修改。請以 Steam「驗證遊戲檔案完整性」還原後再試。")
    done = []; nf = len(payload["files"])
    for i, f in enumerate(payload["files"]):
        cancel(); p = os.path.join(game, f["name"]); bak = p + BAK
        base = i / nf; span = 1 / nf
        prog = lambda x, b=base, s=span: progress(b + s * x)
        log("處理 " + f["name"])
        if os.path.isfile(p) and os.path.isfile(bak) and os.path.getsize(p) == f["new_size"] and sha256_file(p) == f["new_sha256"]:
            log("  已是繁體中文模組版，略過"); done.append(f); prog(1); continue
        src = bak if os.path.isfile(bak) else p
        new = build_file(game, f, src, log, prog, cancel)
        if not os.path.isfile(bak): os.replace(p, bak)
        os.replace(new, p); done.append(f); prog(1)
    m = {"version": payload.get("version", VERSION), "installed_at": time.strftime("%Y-%m-%d %H:%M:%S"), "active": "zh",
         "files": [{k: f[k] for k in ("name", "old_sha256", "new_sha256", "old_size", "new_size")} for f in done]}
    _write_manifest(game, m); _write_version(game, m); progress(1.0); log("完成")


def remove(game, log):
    if game_running(): raise RuntimeError("偵測到遊戲正在執行，請先關閉遊戲。")
    m = read_manifest(game)
    if not m: raise RuntimeError("找不到安裝紀錄（" + MANIFEST_NAME + "），沒有可移除的繁體中文模組。")
    if m.get("active", "zh") == "jp":
        for f in m["files"]:
            q = os.path.join(game, f["name"]) + MOD
            if os.path.isfile(q): os.remove(q); log("已刪除保留的繁體中文模組檔 " + f["name"])
    else:
        for f in m["files"]:
            p = os.path.join(game, f["name"]); bak = p + BAK
            if os.path.isfile(bak):
                if os.path.isfile(p): os.remove(p)
                os.replace(bak, p); log("已還原 " + f["name"])
            else: log("警告：找不到備份，未還原 " + f["name"] + "（可用 Steam「驗證遊戲檔案完整性」還原）")
    for n in (MANIFEST_NAME, VERSION_FILE):
        q = os.path.join(game, n)
        if os.path.isfile(q): os.remove(q)
    log("繁體中文模組已移除")


# ------------------------------------------------------------ CLI
def cli(args):
    log = lambda s: print(s, flush=True)
    game = resolve_game(args.game) if args.game else find_game()
    if not game: print("找不到遊戲資料夾（需含 %s 與 data_02.g0s）。請用 --game 指定。" % EXE); return 2
    print("遊戲資料夾：", game)
    if args.qar:
        QAR["dir"] = resolve_qar(args.qar)
        if not QAR["dir"]: print("--qar 指定的資料夾不含 MGSV_QAR_Tool.exe 與 dictionary.txt"); return 2
    payload = load_payload()
    try:
        if args.accept == "status": print("狀態：", installed_state(game)); return 0
        if args.accept == "install":
            last = [-1]
            def prog(x):
                v = int(x * 100)
                if v != last[0] and v % 5 == 0: last[0] = v; print("進度 %d%%" % v, flush=True)
            install(game, payload, log, prog)
        elif args.accept == "remove": remove(game, log)
        elif args.accept in ("jp", "zh"): switch_mode(game, args.accept, log)
        else:
            print("請用 --accept install|remove|status|jp|zh（命令列模式視同已閱讀並同意免責聲明）"); return 2
    except Exception as e:
        print("錯誤：", e); return 1
    return 0


# ------------------------------------------------------------ GUI
def gui(args):
    import threading, tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    payload = load_payload(); root = tk.Tk(); root.title(APP + " 安裝程式 " + VERSION); root.geometry("640x480")
    st = {"game": find_game() or "", "task": None}
    frame = tk.Frame(root); frame.pack(fill="both", expand=True, padx=14, pady=12)
    def clear():
        for w in frame.winfo_children(): w.destroy()
    def head(t): tk.Label(frame, text=t, font=("Microsoft JhengHei", 14, "bold")).pack(anchor="w", pady=(0, 8))
    def page_disclaimer():
        clear(); head("免責聲明（請閱讀）")
        t = tk.Text(frame, wrap="word", height=14); t.insert("1.0", "\n\n".join("%d. %s" % (i + 1, s) for i, s in enumerate(DISCLAIMER))); t.config(state="disabled"); t.pack(fill="both", expand=True)
        v = tk.IntVar(); nxt = tk.Button(frame, text="下一步", state="disabled", command=page_game)
        tk.Checkbutton(frame, text="我已閱讀並同意以上內容", variable=v, command=lambda: nxt.config(state="normal" if v.get() else "disabled")).pack(anchor="w", pady=6); nxt.pack(anchor="e")
    def page_game():
        clear(); head("選擇遊戲資料夾")
        tk.Label(frame, text="Metal Gear Solid Ground Zeroes 的安裝資料夾（內含 " + EXE + "）：", wraplength=600, justify="left").pack(anchor="w")
        var = tk.StringVar(value=st["game"]); tk.Entry(frame, textvariable=var, width=80).pack(anchor="w", pady=4)
        def browse():
            d = filedialog.askdirectory()
            if d: var.set(d)
        tk.Button(frame, text="瀏覽…", command=browse).pack(anchor="w")
        tk.Label(frame, text="封存工具 MGSV_QAR_Tool 的資料夾（需自行下載，本包不內附；放在安裝程式旁可自動偵測）：", wraplength=600, justify="left").pack(anchor="w", pady=(10, 0))
        qv = tk.StringVar(value=find_qar() or ""); tk.Entry(frame, textvariable=qv, width=80).pack(anchor="w", pady=4)
        def qbrowse():
            d = filedialog.askdirectory()
            if d: qv.set(d)
        tk.Button(frame, text="瀏覽…", command=qbrowse).pack(anchor="w")
        tk.Label(frame, text="（只有「安裝／更新」需要；切換與移除不需要）", fg="#666").pack(anchor="w")
        def go():
            if qv.get().strip(): QAR["dir"] = resolve_qar(qv.get().strip())
            g = resolve_game(var.get().strip())
            if not g: messagebox.showerror(APP, "這個資料夾不是遊戲安裝資料夾（找不到 %s 或 data_02.g0s）。" % EXE); return
            st["game"] = g; page_menu()
        tk.Button(frame, text="下一步", command=go).pack(anchor="e", pady=12)
    def page_menu():
        clear(); head("請選擇動作"); state = installed_state(st["game"])
        tk.Label(frame, text="遊戲資料夾：" + st["game"] + "\n目前狀態：" + {"none": "未安裝", "installed": "已安裝（繁體中文）", "jp": "已安裝，目前使用日文原版", "partial": "安裝不完整（建議更新／修復）"}[state], justify="left", wraplength=600).pack(anchor="w", pady=6)
        def b(text, fn): tk.Button(frame, text=text, width=34, command=fn).pack(anchor="w", pady=3)
        if state == "none": b("安裝繁體中文模組", lambda: run("install"))
        else:
            b("更新／修復", lambda: run("install"))
            if state == "jp": b("切換為繁體中文", lambda: run("zh"))
            elif state == "installed": b("切換為日文原版（保留中文）", lambda: run("jp"))
            b("移除繁體中文模組（還原原版）", lambda: run("remove"))
        b("離開", root.destroy)
    def run(action):
        if action in ("install", "remove") and game_running(): messagebox.showerror(APP, "偵測到遊戲正在執行，請先關閉遊戲。"); return
        if action == "install" and not (QAR["dir"] or find_qar()): messagebox.showerror(APP, QAR_HELP); return
        clear(); head("處理中，請勿關閉視窗"); pb = ttk.Progressbar(frame, length=580, maximum=100); pb.pack(pady=6)
        box = tk.Text(frame, height=16, state="disabled"); box.pack(fill="both", expand=True)
        q = []
        def log(s): q.append(("l", s))
        def prog(x): q.append(("p", x))
        def work():
            try:
                if action == "install": install(st["game"], payload, log, prog)
                elif action == "remove": remove(st["game"], log)
                else: switch_mode(st["game"], action, log)
                q.append(("done", None))
            except Exception as e: q.append(("err", str(e)))
        threading.Thread(target=work, daemon=True).start()
        def poll():
            while q:
                k, v = q.pop(0)
                if k == "l": box.config(state="normal"); box.insert("end", v + "\n"); box.see("end"); box.config(state="disabled")
                elif k == "p": pb["value"] = v * 100
                elif k == "done": return page_finish(action)
                elif k == "err": messagebox.showerror(APP, v); return page_menu()
            root.after(200, poll)
        poll()
    def page_finish(action):
        clear(); head("完成")
        msg = {"install": FINISH_TEXT % VERSION, "remove": "已移除繁體中文模組，遊戲檔案已還原。", "jp": "已切換為日文原版（繁體中文模組已保留）。", "zh": "已切換為繁體中文模組。"}[action]
        tk.Label(frame, text=msg, justify="left", wraplength=600).pack(anchor="w"); tk.Button(frame, text="回選單", command=page_menu).pack(anchor="w", pady=8); tk.Button(frame, text="離開", command=root.destroy).pack(anchor="w")
    page_disclaimer(); root.mainloop()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cli", action="store_true"); ap.add_argument("--game"); ap.add_argument("--accept"); ap.add_argument("--qar")
    a = ap.parse_args()
    if a.cli or a.accept: sys.exit(cli(a))
    try: import tkinter  # noqa
    except Exception: sys.exit(cli(a))
    gui(a)


if __name__ == "__main__": main()
