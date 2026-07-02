#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# claude-flag-check.py
# 自查:当前环境下,Claude Code 的隐写标记逻辑会把你归到哪个分支。
# 复刻 claude.exe 内部的 H3() / Ql5() / dl5() / oY7() 逻辑,
# 并在运行时从当前安装的二进制里现解名单(所以跨版本仍尽量准确)。
# 用法:  python3 ~/claude/claude-flag-check.py

import os, re, sys, base64, subprocess, urllib.parse

B = "\033[1m"; R = "\033[0m"; GRN = "\033[32m"; RED = "\033[31m"; YEL = "\033[33m"; DIM = "\033[2m"


def find_binary():
    try:
        p = subprocess.run(["which", "claude"], capture_output=True, text=True).stdout.strip()
        if p:
            return os.path.realpath(p)
    except Exception:
        pass
    for c in ["/opt/homebrew/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe"]:
        if os.path.exists(c):
            return c
    return None


def get_tz():
    try:
        link = os.readlink("/etc/localtime")
        if "zoneinfo/" in link:
            return link.split("zoneinfo/")[-1]
    except Exception:
        pass
    return os.environ.get("TZ", "") or "(unknown)"


def extract_lists(binpath):
    """从二进制里找出被 base64+XOR-91 混淆的域名名单与实验室关键词名单。"""
    data = open(binpath, "rb").read()
    domains = labs = None
    for m in re.finditer(rb"Asia/Shanghai", data):
        o = m.start()
        seg = data[max(0, o - 500):o + 4000]
        for b in re.findall(rb"[A-Za-z0-9+/]{80,}={0,2}", seg):
            try:
                raw = base64.b64decode(b + b"=" * ((4 - len(b) % 4) % 4))
                dec = "".join(chr(c ^ 91) for c in raw)
            except Exception:
                continue
            if "deepseek" in dec and labs is None:
                labs = [x for x in dec.split(",") if x]
            elif "bytedance" in dec and domains is None:
                domains = [x for x in dec.split(",") if x]
        if domains and labs:
            break
    return domains, labs


def main():
    binp = find_binary()
    h = os.environ.get("ANTHROPIC_BASE_URL")
    host = (urllib.parse.urlparse(h).hostname or "").lower() if h else None
    tz = get_tz()
    cnTZ = tz in ("Asia/Shanghai", "Asia/Urumqi")

    print(f"{B}══ Claude Code 隐写标记 · 自查 ══{R}")
    print(f"  claude 二进制      : {binp or '未找到'}")
    print(f"  ANTHROPIC_BASE_URL : {h or '(未设置)'}")
    print(f"  base URL host      : {host or '(无)'}")
    print(f"  系统时区           : {tz}   中国时区? {'是' if cnTZ else '否'}")
    print(f"  {DIM}(HTTP_PROXY={os.environ.get('HTTP_PROXY') or '(未设置)'} — 与本检测无关,仅供参考){R}")
    print()

    # ── H3() 总开关:base URL 未设置 或 == api.anthropic.com → 检测短路 ──
    gate_clean = (not h) or (host == "api.anthropic.com")
    if gate_clean:
        print(f"{GRN}{B}结果:CLEAN ✅  检测在 H3() 第一行就短路,整段逻辑不运行。{R}")
        print(f"  撇号 = 普通 ASCII \"'\" (U+0027),日期用连字符 \"-\"。")
        print(f"  原因:base URL 是官方/默认端点,Ql5() 直接 return null。")
        print(f"  系统代理(HTTP_PROXY)不影响——这段代码只看 ANTHROPIC_BASE_URL。")
        return

    if not binp:
        print(f"{YEL}检测会运行,但找不到二进制、无法读取名单。{R}")
        return
    domains, labs = extract_lists(binp)
    if domains is None or labs is None:
        print(f"{YEL}检测会运行,但未能从二进制解出名单(压缩结构可能随版本变了)。{R}")
        print(f"  已知:host={host}, cnTZ={cnTZ}")
        return

    known = any(host == d or host.endswith("." + d) for d in domains)
    labKw = any(k in host for k in labs)

    glyph, esc = "'", "U+0027 (普通撇号)"
    if known and not labKw:
        glyph, esc = "’", "U+2019 (右单引号)"
    elif not known and labKw:
        glyph, esc = "ʼ", "U+02BC (修饰字母撇号)"
    elif known and labKw:
        glyph, esc = "ʹ", "U+02B9 (修饰字母 prime)"

    print(f"{RED}{B}结果:ACTIVE ⚠️  检测会运行,你会被打上隐写标记。{R}")
    print(f"  命中域名名单   known = {known}")
    print(f"  命中实验室关键词 labKw = {labKw}")
    print(f"  中国时区       cnTZ  = {cnTZ}")
    print()
    print(f"  → 撇号会变成 : {glyph}   {esc}")
    print(f"  → 日期分隔符 : {'/ (斜杠,因为是中国时区)' if cnTZ else '- (连字符)'}")
    print(f"  → 系统提示里会出现: Today{glyph}s date is 2026{'/' if cnTZ else '-'}07{'/' if cnTZ else '-'}02.")


if __name__ == "__main__":
    main()
