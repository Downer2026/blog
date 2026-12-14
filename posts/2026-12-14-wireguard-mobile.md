---
title: "从零搭一张自己的 WireGuard 网：云服务器、电脑和手机"
date: 2026-12-14
desc: "一台云服务器做 Hub，把工作站、Windows 和手机收进同一张加密私有网。重点写手机：Android、HarmonyOS、iPhone 怎么装、怎么扫码、怎么排查 UDP 不通。"
tags: 网络, WireGuard, 教程, 踩坑
---

# 从零搭一张自己的 WireGuard 网：云服务器、电脑和手机

> 本文用示例网段 `10.8.0.0/24` 和文档 IP（`203.0.113.10`），不是任何真实地址；公钥也都是占位符。  
> 目标：让几台分散在 NAT 后面的机器，像在同一个局域网里一样互相访问。

## 一、为什么自己组网

我们常见的需求其实很朴素：

- 在外面想访问家里的电脑；
- 想让几台云服务器、办公室电脑、手机互相 SSH；
- 不想把管理端口直接暴露在公网；
- 不想依赖某个第三方内网穿透服务。

WireGuard 的好处是：内核态、配置短、加密默认、UDP 传输、断线重连快。它不解决“打洞”，所以需要一个有公网 IP 的节点做 Hub。

## 二、拓扑：一个 Hub，多个 Spoke

```
                 ┌────────────────────┐
                 │  Hub（公网云服务器） │
                 │  10.8.0.1:51820/UDP │
                 └───────┬─────┬──────┘
                         │     │
              ┌──────────┘     └──────────┐
              │                           │
     工作站 10.8.0.2               Windows 10.8.0.3
              │                           │
              └─────────── 手机 10.8.0.4 ─┘
```

- Hub 只负责转发，不跑业务；
- 每个 Spoke 主动连 Hub，不需要公网 IP；
- `AllowedIPs` 只写私有网段，不把全部流量绕进 Hub。

## 三、Hub：先把“门”建好

### 1. 安装

```bash
# Debian/Ubuntu
sudo apt update && sudo apt install -y wireguard

# RHEL/Alibaba Cloud Linux 系
sudo dnf install -y wireguard-tools
```

### 2. 生成密钥

```bash
umask 077
wg genkey | tee hub.key | wg pubkey > hub.pub
```

私钥只留在 Hub，公钥可以给别人。

### 3. 配置 `/etc/wireguard/wg0.conf`

```ini
[Interface]
Address = 10.8.0.1/24
ListenPort = 51820
PrivateKey = <HUB_PRIVATE_KEY>
MTU = 1380
PostUp   = iptables -I FORWARD -i %i -j ACCEPT; iptables -I FORWARD -o %i -j ACCEPT
PostDown = iptables -D FORWARD -i %i -j ACCEPT; iptables -D FORWARD -o %i -j ACCEPT

[Peer]
# 工作站
PublicKey = <WORKSTATION_PUBLIC_KEY>
AllowedIPs = 10.8.0.2/32

[Peer]
# Windows
PublicKey = <WINDOWS_PUBLIC_KEY>
AllowedIPs = 10.8.0.3/32

[Peer]
# 手机
PublicKey = <PHONE_PUBLIC_KEY>
AllowedIPs = 10.8.0.4/32
```

启动并设开机自启：

```bash
sudo systemctl enable --now wg-quick@wg0
sudo wg show
```

### 4. 只放行 UDP 51820

云厂商安全组入方向只开：

- 协议：UDP
- 端口：51820
- 来源：按需限制（至少不要长期 `0.0.0.0/0`）

**不要**把 SSH、数据库、面板端口直接开到公网；这些走 VPN 进来。

## 四、电脑接入：最小配置

在工作站上：

```bash
umask 077
wg genkey | tee pc.key | wg pubkey > pc.pub
```

把 `pc.pub` 的内容给 Hub，Hub 加一个 Peer；工作站配置：

```ini
[Interface]
PrivateKey = <PC_PRIVATE_KEY>
Address = 10.8.0.2/24
MTU = 1380

[Peer]
PublicKey = <HUB_PUBLIC_KEY>
Endpoint = 203.0.113.10:51820
AllowedIPs = 10.8.0.0/24
PersistentKeepalive = 25
```

`AllowedIPs` 只写 `10.8.0.0/24`。如果你写 `0.0.0.0/0`，这台机器所有上网流量都会绕到 Hub，通常不是你想要的。

## 五、手机接入：重点在这里

手机是最容易卡住的一环，问题通常不在 WireGuard，而在系统、安装渠道和运营商网络。

### 1. 先确认手机系统

| 系统 | 查看路径 | 说明 |
|:---|:---|:---|
| Android | 设置 → 关于手机 → 版本号 / Android 版本 | Android 7.0+ 可装官方 APK |
| HarmonyOS 2/3/4 | 设置 → 关于手机 → HarmonyOS 版本 | 兼容 Android APK |
| HarmonyOS NEXT | 设置 → 关于手机 → 软件版本 | **不能装 Android APK**，官方客户端不可用 |
| iOS | 设置 → 通用 → 关于本机 → 软件版本 | App Store 安装 |

### 2. 安装客户端

**iPhone**：App Store 搜 `WireGuard`，开发者是 `WireGuard Development Team`。

**Android**：Google Play 搜 `WireGuard`；没有 Play 的话，用官方 APK：

```text
https://download.wireguard.com/android-client/
```

**华为 / HarmonyOS 4.x**：华为市场通常没有 WireGuard，需要侧载官方 APK：

1. 设置 → 安全 → 更多安全设置 → 关闭“纯净模式”；
2. 允许浏览器 / 文件管理器“安装未知应用”；
3. 下载 APK，打开安装；
4. 如果提示“未经华为安全检测”，选择继续安装。

> HarmonyOS NEXT 不能侧载 Android APK，这一步会直接失败；不要在这上面浪费时间，换设备或换方案。

### 3. 新建隧道，只把公钥发出去

打开 WireGuard：

1. 右下角 `+` → **新建空隧道**；
2. 名称随便，例如 `home`；
3. 它会生成一对密钥；
4. 复制 **Public key** 发给 Hub 管理员；
5. **私钥不要发**，也不要截图完整配置。

Hub 侧加 Peer：

```ini
[Peer]
# 手机
PublicKey = <PHONE_PUBLIC_KEY>
AllowedIPs = 10.8.0.4/32
```

### 4. 在手机上补 Peer 配置

在 `[Interface]` 下面粘贴：

```ini
[Peer]
PublicKey = <HUB_PUBLIC_KEY>
Endpoint = 203.0.113.10:51820
AllowedIPs = 10.8.0.0/24
PersistentKeepalive = 25
```

如果 App 里能改 `MTU`，填 **1380**。移动网络下 1420 有时会遇到大包不通，1380 更稳。

保存 → 激活。

### 5. 怎么判断通了

不要用“端口扫描 App”扫 UDP，UDP 扫描结果不可靠。正确方式：

1. App 里看 **Latest handshake**，几秒内出现时间 = 通了；
2. 手机浏览器访问 Hub 的内网地址，例如 `http://10.8.0.1:8080/`；
3. Hub 上同时看：

```bash
sudo wg show
# 或
sudo tcpdump -ni any udp port 51820
```

能看到手机 IP 的握手/数据包，就是真的通了。

### 6. 手机常见问题

| 现象 | 原因 | 处理 |
|:---|:---|:---|
| 一直无握手 | 运营商封 UDP 51820 | 换 Wi-Fi / 手机流量对比 |
| 有握手但打不开网页 | `AllowedIPs` 没包含内网段 | 改成 `10.8.0.0/24` |
| 能开 Hub，不能开别的机器 | Hub 的 FORWARD/ACL 没放行 | 检查 `PostUp` 和防火墙 |
| 安装被拦截 | 华为纯净模式 | 关闭纯净模式，允许外部来源 |
| 频繁断 | NAT 超时 | 保留 `PersistentKeepalive = 25` |
| 大包不通、小包正常 | MTU 太大 | 手机和 Hub 都设 1380 |

### 7. 二维码要不要用

WireGuard 支持二维码导入，很方便，但二维码里通常包含**完整配置（含私钥）**。

- 自己给自己导入可以；
- 不要把带私钥的二维码发群、发聊天、贴网页；
- 更稳的流程是：手机生成密钥 → 只发公钥 → 手动粘贴 Peer 配置。

## 六、验证与收尾

在 Hub 上：

```bash
sudo wg show
sudo systemctl status wg-quick@wg0
```

在电脑/手机上：

```bash
ping 10.8.0.1
ssh user@10.8.0.2
```

能 ping 通、能 SSH，才算完成。只看到“接口 active”不算。

## 七、安全清单

- 每台设备一对密钥，不共用；
- 私钥只留在设备，权限 600；
- 设备丢失/离职：Hub 删除对应 Peer；
- 安全组只开 UDP 51820，管理端口不直接暴露；
- `AllowedIPs` 最小化，不要默认 `0.0.0.0/0`；
- 定期 `wg show` 看有没有陌生 Peer；
- 重要配置离线备份，但不要把私钥放进公开仓库。

## 八、最后

WireGuard 本身不复杂，复杂的是：

- 手机系统差异；
- 运营商对 UDP 的处理；
- 安装渠道；
- 以及“以为通了，其实只是接口起来了”。

把 Hub 建好、每台设备只发公钥、手机先用 Wi-Fi 再切流量、用握手和 `tcpdump` 验证——这套流程跑通一次，以后加节点就是几分钟的事。
