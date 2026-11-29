"""可发布 renderer 白名单（写入口判据；纯常量叶子，src 与 tools 共用单源）。

约束来历（2026-11-30，协调会话实机取证）：端上 release 的
``resolveCallStage`` / ``engineIdForRenderer``（feature-companion
``dh/HerEngineChoice.kt``）把服务端 her 的 ``renderer`` 直接映射舞台引擎
（``vrm``→VRM、``spine``→SPINE），**没有「这个引擎是否随 release 分发」的闸**——
线上发一个 renderer=vrm/spine 的 pack，release 通话页就按 WebView 渲染形象
（事故面），spine 还叠一层 spine-webgl 专有运行时的许可风险。

所以「我们发什么」这层闸放在服务端：published 行会经 ``/v1/hers`` 到端上，
白名单之外一律不得 publish。draft 登记不受限（lab 构建照旧）。
端上补掉映射闸之后这里跟着扩——扩之前回看上面两条取证，别只看到词表宽松。
"""

from __future__ import annotations

#: 允许进入 published（生产可见）的 renderer 词（ca_her_pack.renderer 列口径）。
PUBLISHABLE_RENDERERS = frozenset({"simple", "live2d"})
