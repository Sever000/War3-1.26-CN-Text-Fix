# Windows 图形化修补工具

## 下载

在 GitHub 仓库的 **Releases** 页面下载：

- `War3-1.26-CN-Text-Fix-v1.0.0.exe`
- `War3-1.26-CN-Text-Fix-v1.0.0.sha256`（可选，用于校验下载完整性）

EXE 是由仓库源码使用 PyInstaller 生成的单文件程序，不携带任何游戏文件。

## 一键修复

1. 退出 Warcraft III。
2. 启动 EXE。
3. 点击“选择文件”，选中 Warcraft III 1.26 目录里的 `Game.dll`。
4. 状态显示“可以修复”后，点击“一键修复 Game.dll”。
5. 程序自动创建 `Game.dll.war3-cn-text-fix.bak` 并写入补丁。

如果 EXE 与 `Game.dll` 放在同一目录，程序会自动选中该 DLL。

## 恢复

选择已修补的 `Game.dll`，点击“恢复原始 DLL”。程序只接受其自己生成且 SHA-256 正确的备份。

## WTS 修复

点击“修复 war3map.wts”，选择已经从地图解包出来的 `war3map.wts`。程序会规范为 UTF-8 BOM + CRLF，并在发生修改时保留备份。处理后需使用自己的地图编辑工具将文件导回地图。

## Windows 提示

此项目未购买商业代码签名证书，首次运行时 Windows SmartScreen 可能显示未知发布者。可以先使用 Release 同时提供的 SHA-256 文件核对下载结果，并从仓库源码自行构建。
