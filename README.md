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
