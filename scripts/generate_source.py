#!/usr/bin/env python3
"""自动同步 GitHub Releases 并生成适用于 BariStore / SideStore / AltStore 的 apps.json。"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 软件源基础信息
SOURCE_META: dict[str, Any] = {
    "name": "Personal iOS Sideload Source",
    "subtitle": "自动同步官方 GitHub Releases（LiquidGlassHelper / GestaltX / SwiftPili）",
    "description": "通过 GitHub Actions 定时同步原作者官方 Release，下载链接直指 GitHub 官方发布页。",
    "identifier": "com.personal.baristore.source",
    "sourceURL": "",
    "tintColor": "#0A84FF",
}

# 要自动跟踪的仓库配置
APPS_CONFIG: list[dict[str, Any]] = [
    {
        "repo": "zhosix/LiquidGlassHelper",
        "name": "液态玻璃助手",
        "bundleIdentifier": "com.zhosix.glass",
        "developerName": "zhosix",
        "subtitle": "在直板 iPhone 上数据层开启主流 App 液态玻璃界面",
        "localizedDescription": (
            "在非 iPhone Duo 的直板机上，用数据层方式打开微信、QQ、X、微博、淘宝、"
            "小红书、哔哩哔哩、大众点评、TikTok 的液态玻璃界面。不注入、不重签、不越狱，"
            "只改应用本地灰度配置。官方 Release 直链自动同步。"
        ),
        "iconURL": "https://raw.githubusercontent.com/zhosix/LiquidGlassHelper/main/Resources/Assets.xcassets/AppIcon.appiconset/AppIcon-1024.png",
        "tintColor": "#34C759",
        "category": "utilities",
        "ipaPattern": r"^LiquidGlassHelper.*\.ipa$",
        "minOSVersion": "26.0",
    },
    {
        "repo": "huami1314/GestaltX",
        "name": "GestaltX",
        "bundleIdentifier": "com.huami.gestultx",
        "developerName": "huamidev",
        "subtitle": "适用于 iPhone 和 iPad 的 MobileGestalt 编辑器",
        "localizedDescription": (
            "适用于 iOS / iPadOS 26.0 – 27.4 Beta 的 MobileGestalt 编辑工具，"
            "支持显示/设备/智能/地区预设、底层字段编辑以及自动备份与一键还原。"
            "官方 Release 直链自动同步。"
        ),
        "iconURL": "https://raw.githubusercontent.com/huami1314/GestaltX/main/GestaltX/Assets.xcassets/AppIcon.appiconset/AppIcon.png",
        "tintColor": "#0A84FF",
        "category": "utilities",
        "ipaPattern": r"^GestaltX(?!Helper).*\.ipa$",
        "minOSVersion": "26.0",
    },
    {
        "repo": "haikiseven/SwiftPili",
        "name": "SwiftPili",
        "bundleIdentifier": "com.swiftpili.app",
        "developerName": "haikiseven",
        "subtitle": "原生 iOS / iPadOS 哔哩哔哩第三方客户端",
        "localizedDescription": (
            "100% 原生 Swift 6（UIKit / SwiftUI）打造的 iOS 与 iPadOS 哔哩哔哩第三方客户端。"
            "支持 DASH / AV1 硬解、4K AirPlay 与 DLNA 投屏、高能进度条与 AI 视频总结、"
            "互动弹幕与空降助手、自由选区 GIF 制作与离线列表连播。官方 Release 直链自动同步。"
        ),
        "iconURL": "https://raw.githubusercontent.com/haikiseven/SwiftPili/main/docs/images/app-icon.png",
        "tintColor": "#FB7299",
        "category": "entertainment",
        "ipaPattern": r"^SwiftPili.*\.ipa$",
        "minOSVersion": "18.0",
        "skipPrerelease": True,
    },
]


def github_get_json(url: str) -> Any:
    """请求 GitHub REST API 并返回解析后的 JSON。"""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "baristore-auto-source/1.0",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def normalize_version(tag: str) -> str:
    """去掉 tag 前缀 v/V，提取规范版本号。"""
    cleaned = tag.strip()
    if cleaned.lower().startswith("v"):
        cleaned = cleaned[1:]
    return cleaned


def clean_notes(body: str | None, max_len: int = 1200) -> str:
    """整理 Release 说明，避免过长。"""
    text = (body or "").strip()
    if not text:
        return "常规更新与问题修复。"
    if len(text) > max_len:
        return text[: max_len - 3].rstrip() + "..."
    return text


def build_app_entry(cfg: dict[str, Any], max_versions: int = 5) -> dict[str, Any] | None:
    """拉取指定仓库最近的 Releases，构建单个 App 条目。"""
    repo = cfg["repo"]
    url = f"https://api.github.com/repos/{repo}/releases?per_page=15"
    releases = github_get_json(url)
    pattern = re.compile(cfg["ipaPattern"], re.IGNORECASE)

    versions: list[dict[str, Any]] = []
    for rel in releases:
        if rel.get("draft"):
            continue
        if cfg.get("skipPrerelease") and rel.get("prerelease"):
            continue
        assets = rel.get("assets") or []
        ipa_asset = next(
            (a for a in assets if pattern.match(a.get("name", ""))),
            None,
        )
        if not ipa_asset:
            continue

        version_str = normalize_version(rel.get("tag_name") or rel.get("name") or "0.0.0")
        date_str = rel.get("published_at") or rel.get("created_at") or datetime.now(timezone.utc).isoformat()
        versions.append(
            {
                "version": version_str,
                "date": date_str,
                "localizedDescription": clean_notes(rel.get("body")),
                "downloadURL": ipa_asset["browser_download_url"],
                "size": int(ipa_asset["size"]),
                "minOSVersion": cfg["minOSVersion"],
            }
        )
        if len(versions) >= max_versions:
            break

    if not versions:
        print(f"[warn] 未在 {repo} 中找到匹配 {cfg['ipaPattern']} 的 IPA 资产", file=sys.stderr)
        return None

    latest = versions[0]
    return {
        "name": cfg["name"],
        "bundleIdentifier": cfg["bundleIdentifier"],
        "developerName": cfg["developerName"],
        "subtitle": cfg["subtitle"],
        "localizedDescription": cfg["localizedDescription"],
        "iconURL": cfg["iconURL"],
        "tintColor": cfg["tintColor"],
        "category": cfg["category"],
        # 顶层字段兼容旧版解析器，versions 数组符合 AltStore v2 / SideStore / BariStore 规范
        "version": latest["version"],
        "versionDate": latest["date"],
        "versionDescription": latest["localizedDescription"],
        "downloadURL": latest["downloadURL"],
        "size": latest["size"],
        "versions": versions,
        "appPermissions": {
            "entitlements": [],
            "privacy": {},
        },
    }


def main() -> int:
    repo_slug = os.environ.get("GITHUB_REPOSITORY", "").strip()
    meta = dict(SOURCE_META)
    if repo_slug:
        meta["sourceURL"] = f"https://raw.githubusercontent.com/{repo_slug}/main/apps.json"
        meta["identifier"] = f"com.github.{repo_slug.replace('/', '.').lower()}"
    else:
        meta.pop("sourceURL", None)

    apps: list[dict[str, Any]] = []
    for cfg in APPS_CONFIG:
        try:
            entry = build_app_entry(cfg)
            if entry:
                apps.append(entry)
                print(f"[ok] {entry['name']} ({entry['bundleIdentifier']}) -> v{entry['version']}")
        except urllib.error.HTTPError as exc:
            print(f"[error] 拉取 {cfg['repo']} 失败: HTTP {exc.code}", file=sys.stderr)
            return 1

    output = {
        **meta,
        "apps": apps,
        "news": [],
    }

    out_path = Path(__file__).resolve().parent.parent / "apps.json"
    out_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[done] 已生成 {out_path}（共 {len(apps)} 个应用）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
