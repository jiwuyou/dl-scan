# 为啥用“现场 Agent”，而不是在客户内网直接开 HTTP 端口？

**一句话**：Agent 走“内向外”的安全长连接，更容易穿透 NAT/防火墙、满足零信任与合规要求，也更稳定可运维；直接开内网端口则需要端口映射/公网暴露，安全与可达性都更难控。

**对比要点**

- **可达性/NAT**：Agent 主动向云端发起长期连接（例如 WebSocket/SSE），天然穿越 NAT/防火墙；而“本地开端口+公网访问”需要端口映射或反向隧道，部署复杂且容易被网络策略拦截。[Petrovs](https://petrovs.info/post/2025-03-08-reverse-websocket-connections-in-go-to-reach-services-behind-nat/?utm_source=chatgpt.com)
    
- **安全模型**：零信任推荐最小暴露面与细粒度访问控制，避免在受管网络上开入站端口；Agent 仅出站 TLS，配合 mTLS/细粒度授权更容易达标。[Microsoft Learn+2Microsoft Learn+2](https://learn.microsoft.com/en-us/azure/security/fundamentals/network-best-practices?utm_source=chatgpt.com)
    
- **实时与状态回推**：任务下发/进度回推可用 WebSocket 或 SSE；双向交互选 WebSocket，单向推送可选 SSE。[CSDN博客+1](https://blog.csdn.net/jakeswang/article/details/148260451?utm_source=chatgpt.com)
    
- **设备兼容**：Agent 在现场调用通用扫描协议（eSCL/AirScan、WSD/WS-Scan、或 TWAIN Direct），免驱动、品牌通吃；网页只管下发“扫描任务”。[Mopria+2Microsoft Learn+2](https://mopria.org/spec-download?utm_source=chatgpt.com)
    
- **稳定性/运维**：Agent 可做断点续传、重试、离线缓存与审计；若必须“设备主动推送”，还可让设备走 Scan-to-SFTP/Email 作备通道（由 Agent/后端监听入库），降低耦合与失败面。[GitHub](https://github.com/4ydeen/bh?utm_source=chatgpt.com)
    

> 小结：你这个“网页点扫描 → 客户现场设备动作 → 云端阅卷”的跨公网链路，更契合“现场 Agent（出站）↔ 云端”的拓扑，而不是把客户网络暴露到公网。