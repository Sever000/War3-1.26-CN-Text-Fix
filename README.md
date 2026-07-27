# Warcraft III 1.26 中文叠字 / 错字修复

## Windows 一键修补工具

在 [Releases](https://github.com/Sever000/War3-1.26-CN-Text-Fix/releases) 下载 `War3-1.26-CN-Text-Fix-v1.0.2.exe`。退出游戏后选择 `Game.dll`，点击“一键修复”即可；程序会自动校验版本并备份原文件。详细说明见 [`docs/GUI.md`](docs/GUI.md)。

这是一个面向 **Warcraft III 1.26 特定 `Game.dll` 构建**的可复现修复工具，解决长时间游戏后中文叠字、错字、旧字形残留，并提供自定义地图 `war3map.wts` 的中文帮助页换行修复。

## 修复内容

### 1. `Game.dll` 字形图集修复

最终方案统一修正游戏内部字形图集逻辑：

- 字形图集由 256×256 扩展到 1024×1024；
- 同步修正分配器、纹理 pitch、上传行步长、UV 比例和半纹素采样；
- 槽位复用前清理旧像素，消除旧字形叠加；
- 图集满时持续淘汰可复用字形，避免后续字符错误占位。

### 2. 自定义地图 F9 帮助页修复

对解包后的 `war3map.wts` 统一使用：

- UTF-8 BOM；
- Windows CRLF 换行。

这修复了部分中文地图在 Warcraft III 1.26 中帮助页为空、稍后乱码的问题。

## 支持范围

DLL 补丁使用严格的 SHA-256 白名单：

| 状态 | SHA-256 |
|---|---|
| 支持的原始 `Game.dll` | `6D21BD9A0F9FBC8446F455C9E89AC994FED68174426FE608FCB9BAEFD4DEC53C` |
| 修补后的 `Game.dll` | `510CE98D62E7CD1BF28B98E539CA5ADD8D6AC54B2C52D6038FA02AAA40AC4951` |

支持的文件大小为 `12,042,240` 字节，并进行完整 SHA-256 校验。

## 安装

需要 Python 3.9 或更高版本：

```powershell
python -m pip install .
```

## 使用

关闭 Warcraft III 后运行。

### 检查 DLL

```powershell
war3-cn-text-fix verify-dll "C:\你的魔兽目录\Game.dll"
```

### 原地修补 DLL

```powershell
war3-cn-text-fix patch-dll "C:\你的魔兽目录\Game.dll"
```

原地修补会先创建：

```text
Game.dll.war3-cn-text-fix.bak
```

### 另存修补结果

```powershell
war3-cn-text-fix patch-dll "C:\路径\Game.dll" --output "C:\路径\Game.patched.dll"
```

### 恢复 DLL

```powershell
war3-cn-text-fix restore-dll "C:\你的魔兽目录\Game.dll"
```

### 修复解包后的 WTS

```powershell
war3-cn-text-fix fix-wts "C:\地图工作目录\war3map.wts"
```

之后用你自己的地图编辑/MPQ 工具把 `war3map.wts` 导回地图。建议先备份地图。

## 安全设计

- 严格校验文件大小和完整 SHA-256；
- 每个修改点再次校验原始机器码；
- 补丁后校验最终 SHA-256；
- 原地修改自动备份；
- 使用同目录临时文件和原子替换，降低中断导致文件损坏的概率；

## 技术细节

参见 [`docs/TECHNICAL.md`](docs/TECHNICAL.md) 和 [`patches.json`](patches.json)。

## 测试

```powershell
python -m pip install .
python -m unittest discover -s tests -v
```

## 许可证

MIT。该许可证仅适用于本仓库原创代码与文档；Warcraft、Warcraft III 及相关商标和游戏文件归其权利人所有。
