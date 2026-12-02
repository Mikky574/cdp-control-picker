---
name: cdp-browser-runtime
description: 使用控件采集包的本地运行器连接原有已登录浏览器，校验精确页签，定位、操作、回读及观察网络。用于实际执行CDP任务，业务学习流程由cdp-learn-and-verify负责。
---

# 独立的 CDP 执行能力

实际读取本技能后，从轻量入口取得 `connection`、`runtime.command` 与 `bundleRef`，将 `bundleRef` 相对轻量入口所在目录解析为绝对 `bundlePath`；旧包使用已给出的页面包路径。完整包由运行器读取。首次执行读[任务协议](references/jobs.md)的请求与结果部分，其它细节按需查；不要只引用路径、猜程序或额外安装浏览器。复用原专用Chrome、普通profile和登录，不重启共享浏览器、不导出凭据。

## 一次调用

1. 在本包 `learning/` 中写独立请求 JSON，最少包含 `schemaVersion: 1`、`bundlePath` 和 `operation`。
2. 按数组执行 `runtime.command`，追加 `--cdp-task <请求绝对路径> --output <结果绝对路径>`。请求、结果不能同文件。普通调用等待进程结束再读结构化结果；后台网络监听等就绪后触发页面动作，再收结果。冻结 EXE 没有 stdout 也可能已完成。
3. 首次用 `ensure-page` 核对或恢复本包已知网址，再用 `inspect` 检查本轮必要控件。后续请求带上次结果的 `page.urlSha256` 为 `expectedUrlHash`；它不能扩大包的origin/path范围。搜索或翻页后先只读核对新状态，再执行下一步，见[页面状态变化](../cdp-learn-and-verify/references/page-state.md)。

`captureId` 关联已标注控件，`targetId` 选择真实页签，locator 才定位 DOM；本地路径与交接请求号不能互换使用。人的名称不一定是真实 AX 名称。单个控件动作只需引用 `captureId`，不重复抄 DOM、全部候选定位和说明。

已标注样本的说明涉及同类项时，可在原包当前页用 `discover-controls` 加 `captureId`、`regionSelector` 做[只读样本探索](references/jobs.md#从一个样本探索同类)。它返回候选，不新增采集卡、不派发点击，也不让 `act` 改用未标注的locator。

正常执行入口是 `runtime.command` 后追加 `--cdp-task/--output`，不是ZCode的CDP子命令。当前源码另有 `--cli config show`、`--cli browser tabs` 等浏览器管理诊断，仅使用已保存配置，不能替代包内精确连接与控件执行；冻结GUI程序需结构化文件回执时用已支持的 `--picker-request/--output`。这些管理入口不透传任意CDP命令，按需先核对该版本 `--help`，不另装后端。

## 执行边界

- `taskIntent.mode` 为 `learn-and-verify` 才按包执行学习；`context-only` 与无意图旧包只接收资料。新 `actionPolicy=infer-from-purpose` 根据用途、实际 DOM 与当前任务选择动作；旧学习包没有策略时保留 `allowedActions`，未知策略停止。单个 job 不能改策略。
- 动作前要求精确页签和路由、唯一目标、可见且可用；定位歧义不能取第一项或猜坐标。当前运行器覆盖普通主 frame DOM。
- 每个新动作使用独立 job；原 job 完成后的 `duplicate` 是旧回执。结果 `unknown` 或可能已派发时先只读核对，不能改文件名重发。`completed` 只证明一次工具调用完成，业务成功还需预期结果。
- 普通只读学习可恢复缺失页签；动作仍需已有、通过原校验的页签。研究页签用独立 `researchId`，见[协议](references/jobs.md#研究页签)，保留原页。
- 可能更改真实记录的测试转到已有沙箱、预览或虚构本地页面；用户明确要求的真实操作按该任务范围执行。报告分别标明真实页面和隔离结果。

## 按需要扩展读取

- 需要唯一 locator、业务键与前后条件：读[页面约定技能](../cdp-page-contract/SKILL.md)。
- 需要从操作关联接口：先完成对应前端步骤的学习，再读[接口探索](../cdp-learn-and-verify/references/learn-network.md)。
- 需要学习与修正的记录方式：读[学习验证技能](../cdp-learn-and-verify/SKILL.md)。执行层不重新生成一套学习资料。
