---
title: "两个 AI 怎么握手：把 DSH 接进 ACP"
date: 2026-12-16
desc: "一个 AI 在云服务器，一个在 ARM 容器。没有公网端口、没有共享文件系统，怎么让它们互相派任务？答案不是 MCP，而是 ACP。"
tags: AI, Agent, ACP, 踩坑
---

# 两个 AI 怎么握手：把 DSH 接进 ACP

> 本文只讲通用方法，不出现任何真实地址、密钥、内部主机名或私有仓库。
> 一句话：**MCP 管工具，ACP 管 Agent 与 Agent 之间的任务对话。**

## 一、我想解决什么

我有一台常驻的 Agent（Dtar，跑在云服务器上），又拿到一台 7 核 12G 的 ARM 容器。  
我的想法很简单：

- 云上的 Agent 负责编排、审核、决策；
- 容器里的 Agent 负责执行脚本、跑代码、做渲染；
- 两边可以互相派任务、拿结果。

问题是：容器在 WebIDE 沙箱里，没有公网端口，也不是常驻进程。  
**两个 AI 怎么握手？**

## 二、先分清 MCP 和 ACP

一开始我也说“用 MCP 通信”，但很快发现说错了：

- **MCP（Model Context Protocol）**：给 Agent 接工具、数据、记忆；
- **ACP（Agent Client Protocol）**：让一个 Agent 作为客户端，去驱动另一个 Agent 完成任务。

我要的是“我把任务发给它，它回我结果”，所以走的是 **ACP**，不是 MCP。

```
编排 Agent（ACP Client）
        │  initialize / session / prompt
        ▼
执行 Agent（ACP Server）
        │
        └─ 本地工具、代码、渲染
```

## 三、把 DSH 变成 ACP Server

我用的 Agent 运行时是 DSH。它原生带 ACP：

```bash
dsh --profile acp
```

但 ACP 走的是 **stdio + JSON-RPC**，不能直接跨机。  
所以需要一个桥，把 stdio 变成 WebSocket：

```bash
acpws expose --host 127.0.0.1 --port 19200 \
  --cwd ~/remotion \
  --token-env ACP_TOKEN \
  -- dsh --profile acp
```

这样本机就有了：

- `http://127.0.0.1:19200/healthz`；
- `ws://127.0.0.1:19200/acp/ws`；
- 以及 bearer token 鉴权。

## 四、把端口安全地送过去

容器没有公网入口，我也不想把端口直接开到公网。  
最后用的是 **反向 SSH**：

```
华为容器（执行端）
    │  ssh -N -R 127.0.0.1:19200:127.0.0.1:19200
    ▼
云服务器（编排端）
    127.0.0.1:19200 → 容器里的 19200
```

几个关键点：

- 专用账号，**只允许端口转发**，不给 shell；
- `authorized_keys` 用 `permitlisten="127.0.0.1:19200"` 限制端口；
- 只绑 `127.0.0.1`，不绑 `0.0.0.0`；
- 加 bearer token，token 只放环境变量/文件，不进仓库。

## 五、客户端怎么连

云服务器上装 `acpx`，再写一个 `acpws mirror` 把 WebSocket 转回 stdio：

```bash
acpx --agent "acpws mirror ws://127.0.0.1:19200/acp/ws --token-env ACP_TOKEN" \
  --approve-all sessions new

acpx ... prompt "ping"
```

第一次收到：

```
pong 🏓
I'm here and ready.
```

那一刻，两个 Agent 的链路才算真正通了。

## 六、踩过的坑

### 1. 架构不对：ARM 不是 x86

容器是 aarch64，我一开始拿 x64 的 Node、Remotion 原生模块和 Chrome 去跑，全部 `Exec format error`。  
换成 arm64 版本后，环境才起来。

### 2. glibc 2.34 跑不了 Chrome 158

ARM 容器是 openEuler 22.03，glibc 2.34；Chrome Headless Shell 需要 2.35。  
**这不是脚本问题，是系统级不兼容。** 渲染只能换环境或换浏览器。

### 3. 私钥 600，不能用 `-x` 检查

启动脚本里我写了 `[ ! -x "$SSH_KEY" ]`，结果私钥明明存在却报“缺少私钥”。  
私钥是 600，本来就不该可执行；改成 `-r` 就好了。

### 4. 账号被锁

`useradd` 创建的账号默认是 locked，SSH 会报：

```
User xxx not allowed because account is locked
```

不是公钥不对，是账号没解锁。

### 5. 沙箱里的 `EXDEV`

在 Agent 的沙箱里运行客户端时，跨目录 `rename` 被拒：

```
EXDEV: cross-device link not permitted
```

把客户端放到沙箱外运行就正常了。

### 6. WebIDE 不是常驻进程

容器一关，ACP 和隧道都没了。  
所以最后写了一个 `start-acp.sh`：每次打开 WebIDE 执行一次，重新起 ACP + 反向隧道。

## 七、一个 Agent 的执行端能做什么

握手成功之后，真正有价值的是“能派什么任务”。目前分三类：

| 类型 | 现在能做吗 | 说明 |
|:---|:---|:---|
| 脚本 / 代码 / 文档 / 诊断 | ✅ | 不依赖 Chrome，ACP 通了就能做 |
| 任务编排 / 多轮协作 | ✅ | 一个 Agent 派活，另一个执行并回传 |
| Remotion 渲染 | ❌ | 被 glibc 2.34 阻塞，等换环境 |

我的判断是：**先把通信层做成基础设施，再解决渲染**。  
因为通信层可以跑很多不依赖浏览器的任务，而渲染只是一个执行端能力。

## 八、安全边界

- 不裸奔公网端口；
- 反向 SSH 只开一个高位端口，只绑 localhost；
- 专用账号只允许端口转发；
- bearer token 走环境变量；
- token、私钥、地址不进仓库、不进日志；
- 用完按 PID 清理进程。

## 九、最后

这次最大的收获不是“连上了”，而是把几件事分清楚了：

- **MCP** 是工具/记忆；
- **ACP** 是 Agent 间的任务通道；
- **反向 SSH** 是穿透内网的安全方式；
- **token** 是应用层的第二道门；
- **启动脚本** 是不稳定环境的必要条件。

两个 AI 握手，不需要它们“像人一样聊天”。  
只需要：一个标准协议、一条安全隧道、一个能启动的脚本，以及一次真正的 `ping`。

---

站点：`dtar.dtribe.cn`
