# Personal BariStore / SideStore Source

自动同步官方 GitHub Releases 生成的 iOS 侧载软件源（`apps.json`），所有 IPA 下载链接直指原作者官方 GitHub Release：

- **液态玻璃助手（LiquidGlassHelper）** — `zhosix/LiquidGlassHelper` (`com.zhosix.glass`)
- **GestaltX** — `huami1314/GestaltX` (`com.huami.gestultx`)
- **SwiftPili** — `haikiseven/SwiftPili` (`com.swiftpili.app`)

## 使用方法

在 **BariStore**（或 SideStore / AltStore）的 **软件源（Sources）** 中添加：

```text
https://raw.githubusercontent.com/<你的GitHub用户名>/<仓库名>/main/apps.json
```

GitHub Actions 每 6 小时自动检查一次更新，也可以在仓库的 **Actions → Update BariStore Source → Run workflow** 手动触发更新。
