# FRXY 联机开发版

[下载 R40 Android 安装包](https://github.com/frekiloeasss/frxy-online/releases/download/r40/FRXY-4.3.100-online-r40.apk) · [查看发布页](https://github.com/frekiloeasss/frxy-online/releases/tag/r40)

该开发版支持 2 名真人和 8 名 AI。两名玩家发送操作，服务端管理房间并由专用模拟器执行战斗逻辑。P2P 和手机托管已停用。联机需要配套服务在线，尚未逐个验证全部英雄和技能。

## 安装前请注意

- R40 为完整 APK，大小 1,957,974,448 字节。已有同签名版本时，可按 Android 系统提示覆盖安装。请先备份重要数据。
- 客户端默认连接预设的联机服务。联机诊断会向服务端发送安装标识、网络地址、系统允许读取的网卡 MAC、延迟、抖动和断线信息，用于排查联机故障。服务端也会记录连接 IP。
- 开发版使用明文 HTTP 和 TCP。请仅在可信环境测试，使用独立测试密码，避免复用其他服务的密码。

在 PowerShell 中核对下载文件

```powershell
Get-FileHash .\FRXY-4.3.100-online-r40.apk -Algorithm SHA256
```

预期 SHA-256 为 `dd649923c49b64a738d560229010d4ff8e950e3c0c828a342f347bcd1d79fbd0`。

## 源码范围

这是基于已有 Android 客户端开发的联机功能源码。原厂游戏引擎、原始服务端源码、签名私钥、私有运行包和玩家数据均未收录。仓库可单独运行下面的测试，完整对局仍需配套资源和模拟器环境。

| 目录 | 内容 |
| --- | --- |
| `client/` | R40 包内 38 个 Python 模块，含房间、世界同步、移动、技能表现、资源、诊断和更新。启动脚本位于 `bootstrap/`，按原顺序用模块文件替换了内嵌字节串。 |
| `local_server/` | 账号、房间、对局、网关、网络诊断、更新接口与测试。入口为 `authority_service.py`。 |
| `worker/` | 运行在服务端专用模拟器中的战斗适配器，含移动停止处理。 |
| `tools/` | 旧版直连协议的回归测试依赖。R40 的玩家端以 `client/` 为准。 |
| `build/` | 客户端源码一致性校验、R40 增量构建及打包脚本。 |
| `development/` | 单独保存的更新弹窗改版及其测试。此版只提示目标版本，尚未包含在签名 R40 中。 |

## 初始化 SQLite 数据库

[账号与角色库](database/accounts.sql) 包含 13 张表，保留 R40 的全英雄和皮肤解锁开关。[联机诊断库](database/network-diagnostics.sql) 包含事件表及时间、对局索引。两个 SQL 文件均不包含玩家数据。

首次部署时，在启动服务前从仓库根目录运行以下命令。

```powershell
python database/init_db.py
```

脚本使用 Python 自带的 SQLite，在 `local_server/data/` 下创建 `accounts.sqlite3` 和 `network-diagnostics.sqlite3`。任一数据库已存在时，脚本会停止，保留原文件。已有部署无需执行此步骤。新建库没有预设账号，请通过客户端注册。

## 运行测试

在仓库根目录使用 Python 3.14 和 PowerShell 运行。测试使用临时数据库，不需要连接线上服务器。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r local_server/requirements.txt
.\.venv\Scripts\python.exe build/verify_client.py
foreach ($suite in 'local_server', 'client', 'worker', 'development') {
    .\.venv\Scripts\python.exe -m unittest discover -s $suite
    if ($LASTEXITCODE -ne 0) { throw $suite }
}
```

`verify_client.py` 在本地重新拼接 8 段启动脚本，逐段比对与正式包对应的 SHA-256。校验时不会执行游戏脚本。单元测试覆盖协议和逻辑，无法代替双端实机验收。

## 运行和构建依赖

- 公开副本将服务端更新目录改为 `local_server/published/`，网络配置默认使用回环地址。正式客户端仍指向发行时的预设服务器，部署本地服务不会自动让手机切换地址。
- 服务端依赖 Windows、MuMu 专用实例 4（名称 `FRXY-ServerRuntime`），以及 `local_server/runtime/` 下经过校验的专用工作包与清单。使用环境变量 `FRXY_MUMU_MANAGER`、`FRXY_ADB` 和 `FRXY_WORKER_CREATED_TIMESTAMP` 配置本地工具和实例身份。请勿将个人使用的模拟器设为托管实例。
- `build/build_test_bundles.py` 依赖 `artifacts/bases/` 中的 R39 客户端包和对应的托管端基线包。`build/build_release.py` 还需要 R18 基础 APK、本地 NeoX 打包工具（`build_single_apk`、`inspect_scripts`）、xdis、cryptography、Android 构建工具及原签名环境。脚本保留了基线和签名校验，公开仓库无法独立重签正式 APK。
- 请勿提交数据库、会话、签名文件、网卡信息、诊断导出或本地配置。公开的测试地址和凭据仅用于测试。
