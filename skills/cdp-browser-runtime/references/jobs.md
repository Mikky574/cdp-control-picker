# 本地 CDP 运行协议

## 来自当前包的配置

从本次轻量学习入口取得配置；完整 `page-bundle.json` 由运行器读取，证据不足时才扩读。不要从示例复制端口、路径或页签：

轻量入口的 `bundleRef` 相对该入口所在目录解析；传给job的 `bundlePath` 必须是解析后的绝对页面包路径。`bundleRef` 不是请求文件或CDP地址。

- `taskIntent`：`mode=learn-and-verify`、执行约定版本，以及新包的 `actionPolicy=infer-from-purpose`。策略来自页面包，不能通过在单个job中另写actionPolicy覆盖。
- `connection`：实际 `endpoint`、精确 `targetId`、规范化页面身份 `page`、完整初始 URL 的 `initialUrlSha256`。指纹用于校验页面，不是业务参数，也不需要反解。
- `runtime.command`：命令参数数组；冻结包通常只有 EXE 路径，源码运行可能是 Python 路径加 `app.py`。保留数组中的每个参数，不拼 shell 字符串。
- `learning.directory`：本包学习目录；`learning.skillRef` 为学习流程，`learning.runtimeSkillRef` 为独立CDP技能，`learning.inputRef` 为轻量入口。旧包可能没有后两项。相对路径从页面包所在目录解析。

`context.md` 是本地资料入口，不是 ZCode 服务地址。`handoff-...` 只用于交接日志和协议请求关联。运行器查找原 `connection.targetId` 或本包实际恢复的页签。定位控件使用包内 `captureId` 对应的证据。

## 执行一次请求

在页面包的 `learning/` 目录创建独立的请求 JSON。示例中的路径和编号仅说明格式，必须替换为当前包的实际值：

```json
{
  "schemaVersion": 1,
  "bundlePath": "C:/workspace/page-bundles/page-example/page-bundle.json",
  "operation": "ensure-page"
}
```

调用 `runtime.command` 参数数组，并追加：

```text
--cdp-task <learning/request-001.json绝对路径> --output <learning/result-001.json绝对路径>
```

按程序调用工具的参数数组接口传递。普通调用等进程退出再发下一步；后台网络监听是例外，等 `readyPath` 就绪后执行一次关联页面动作，再等监听结束。读取 `result-001.json`，判断结构化状态和证据。不要仅依据 stdout 或退出码。请求与结果使用不同文件，均留在当前包 `learning/`，不覆盖包、技能或原始采集文件。

浏览器管理用的 `--cli` 或 `--picker-request` 是另一套协议，只支持配置、启动、页签列表；不是本节的控件job。它们读取已保存端点，可能与当前包不同；页签列表还会去掉query/hash，不能用来重建URL指纹。普通学习直接使用本包入口。

每个新的动作步骤使用一个新的job文件，已有job不就地改写。运行器在本包learning/.executions中持久记录act请求语义与执行状态，不保存原value。同一job已completed时，重复调用返回缓存结果并带duplicate=true，不重新连接或执行；同路径内容改变会blocked。原请求结果未知时，不能靠改文件名或另写相同动作绕过防重。inspect/read-page可再次调用以读取当前证据。

## 操作类型

| operation | 用途 | 额外输入 |
|---|---|---|
| `ensure-page` | 原页签仍在时校验；关闭后通过同一个 CDP 端点新开已知网址，验证后绑定给本包 | 可选 `reopenUrl`，用于原始 URL 含查询或片段的已验证无凭证入口 |
| `inspect` | 实际核对当前页的已标注控件 | 可选 `captureId` 只检查一个样本 |
| `discover-controls` | 在原包当前页按样本探索同类，或在研究页发现普通控件 | 样本模式成对传 `captureId`、`regionSelector`，可选 `peerSelector`；研究模式用已准备的 `researchId`，两者互斥 |
| `read-page` | 读取有限、必要的当前页面文本 | 无；不读取输入值、脚本或凭证 |
| `act` | 对一个已标注控件执行一个动作 | `captureId`、`action`、`purposeScope`；需要参数的动作另传 `value` |
| `observe-network` | 限时观察顶层页签同源XHR/fetch；按需额外观察同源顶层Document GET | 可选 `durationMs`、`readyPath`、`includeResponseSchema`、`includeDocument`（后两项默认false） |
| `query-json` | 在当前页面会话发送一次已验证的同源 GET，返回指定 JSON 字段 | `purposeScope` 为 `read-only`，提供 `request` |

两个网络操作需要新包的 `runtime.networkOperations` 声明。见 [网络观察与一次查询](../../cdp-learn-and-verify/references/learn-network.md)。

网络观察的 `requestBody`、可选 `responseSchema` 只保留字段路径与类型，`required` 为 `unknown`；不返回原值。请求体状态和 `responseSchemaStatus` 说明未完成、不可用或范围限制。`initiator` 给同源发起脚本线索；`credentialKindsObserved` 只说明观察到的凭据类别。`actionAssociation=unverified` 表示关联仍需前端动作与结果对照，不能从这些结构推定必填或业务成功。

默认观察要求URL不变。整页GET导航用显式 `includeDocument: true`，仅接受同一attached页签、原顶层frame和原origin，并验证完成的Document与稳定终页；不读文档正文。成功时有 `documentObservationRequested` 与 `evidence.navigation`，起始/终止地址均脱敏并带完整指纹。跨源返回 `document-origin-mismatch`，未证实导航返回 `document-navigation-unverified`；没有Document的纯hash跳转不能借此放宽。Document的 `navigationUrlSha256` 去fragment，不能代替下一次请求的 `page.urlSha256`。此选项只扩大观察类型，原包后续 `inspect/read-page/act/query-json` 的origin/path范围保持原样。

## 页签关闭后的启动与续接

新版运行器的 `ensure-page` 同样支持之前的 `learn-and-verify` 包。用原 `bundlePath` 和新版 EXE 调用 `ensure-page`。原页签仍在时复用；关闭后在原 CDP 浏览器的普通配置中打开包内 HTTP(S) 地址，核对实际路由。回执包含 `targetId`、`reopened` 和 `page.urlSha256`。后续用同一个包和回执指纹运行 `inspect`、`query-json` 或必要的页面步骤。运行器会找到本包绑定的新页签。

如果 `reopen-url-needed`，使用本次任务给出的原始无凭证网址，或已验证能加载此能力的规范入口。不猜查询参数、不拼身份信息。若旧技能仍指向旧 EXE，迁移调用入口到新版本即可，原标注与结果继续保留。有新版动作策略的旧包即使用原先的 `inspect`、`read-page` 或 `query-json`，在原始规范网址足以恢复时也会自动处理已关闭的页签。复用普通专用配置，不依赖隐身窗口。

遇到登录跳转、站点未就绪或连接失败时按具体错误处理。恢复页面不能证明业务动作已成功，也不能用于自动重发结果不明的动作。整个专用浏览器退出时，先使用采集器“启动 Chrome”唤起原来配置。

首次调用可不写 `expectedUrlHash`，运行器用包内初始URL指纹校验。后续使用上次工具结果的 `page.urlSha256`；同origin/path的query/hash变化后，先只读核对当前状态再继续。path变化仍超出原包范围，改指纹不能放宽。搜索、结果和分页的细节见[页面状态变化](../../cdp-learn-and-verify/references/page-state.md)。

## 从一个样本探索同类

先确认样本唯一、可见，从对应定位证据或只读观察确认一个CSS唯一区域，区域必须包含该样本。示例中的 `#articles` 是虚构容器，要换成实际证据；不是让人逐篇标注文章，也不是把手写名称当网页名称。

```json
{
  "schemaVersion": 1,
  "bundlePath": "C:/workspace/page-bundles/page-example/page-bundle.json",
  "operation": "discover-controls",
  "expectedUrlHash": "上次工具结果中的完整指纹",
  "captureId": "cap-article-title",
  "regionSelector": "#articles",
  "peerSelector": "h3 a"
}
```

样本模式使用原包绑定页签和路由，不传 `researchId/researchUrl`，不自动恢复或猜同址页签。`captureId` 必须属于当前包；`regionSelector` trim后1至512字符、原文不含控制字符或孤立Unicode代理，由页面实际校验CSS、区域唯一性、包含关系与样本状态。缺少成对字段、混入研究模式或字段格式非法会以 `invalid-discovery-scope` 阻断，不静默退成全页搜索；不存在样本为 `capture-not-found`。

返回 `controls`、`sampleCaptureId`、`sampleParentTag`、`regionSelector` 与 `truncated`，最多40项，候选的tag和role都与样本相同且可见。全页唯一id优先成为locator候选；无可用id时，按区域内准确role/name唯一生成，例如上例 `scope: ":is(#articles) a:is(h3 a)"` 的目标集合。无id且同名时 `locator: null`，不取第一项、不造位置selector。候选不证明业务效果，也不能替换 `act` 的包内 `captureId`；只沉淀区域和识别规则，文章明细留在本次工具结果，不反复抄进技能。

## 研究页签

在新版 EXE 中给 `ensure-page` 同时传 `researchId` 和已知的 `researchUrl`。用小写字母、数字、连字符或下划线命名，例如 `order-history`。网址须与采集页同源，可以是已知的其他路径或标签页路由。程序在同一浏览器新开一页，并返回 `researchId`、`targetId` 和 URL 指纹。相同编号和地址的准备请求会复用页签。研究页签关闭后，用原编号和原网址重新准备。切换另一个地址用新编号。

后续调用复用当前页面包，传 `researchId` 与准备回执的 `page.urlSha256`，省略 `researchUrl`。用 `discover-controls` 获取最多 40 个普通可见控件，结果是候选定位和 DOM 标签线索。结合上下文验证用途，不把找到候选当作能力已实测。研究页可以读取文本、观察网络或执行已有依据的同源只读查询。只有网址完整匹配原采集页时，才可以复用原包的 `inspect` 和 `act`。不同页面的实体控件动作使用对应页面的采集包。

交错运行时按业务任务使用独立的 JSON 请求、结果和监听就绪文件，回读时对照本轮业务对象与对应的 `researchId`、`targetId` 和 URL 指纹。同一页签的填写、提交和读回应串行。不同页签可隔离页面控件状态和网络监听，浏览器账号、站点共享存储和真实业务数据仍然共享。不要顺手关闭原采集页或其他已有研究页。

动作请求示例：

```json
{
  "schemaVersion": 1,
  "bundlePath": "C:/workspace/page-bundles/page-example/page-bundle.json",
  "operation": "act",
  "expectedUrlHash": "上次工具结果中的完整指纹",
  "captureId": "cap-order-number",
  "action": "fill",
  "value": "当前场景适用的查询样本编号",
  "purposeScope": "reversible"
}
```

`action` 支持 `read`、`click`、`fill`、`select`、`check`。包的actionPolicy为infer-from-purpose时，根据用途、当前任务及实时DOM类型选择动作，旧annotation.allowedActions不作门槛；旧包无策略时，动作仍必须包含在原allowedActions中。未知策略会在连接前阻断，不默认为新策略，也不通过修改旧包策略绕过原限制。

`fill`、`select`的`value`是字符串；`check`的`value`是布尔值；`read`、`click`不传 value。AI 自行判断并填写 `purposeScope` 为 `read-only` 或 `reversible`，普通测试不要求用户逐项填写。缺参时优先从当前任务或可见样本提取，或在测试环境构造数据。会改变真实业务状态的测试在沙箱、预览或本地虚构数据上完成。只在有依据时标记只读或可撤销。两种策略都保留精确页签/路由、唯一定位、可见可用、敏感控件、实际 DOM 类型与参数校验。

新策略参与交接内容身份和动作job执行身份，旧策略回执不能证明新策略已执行。同一job路径改变策略会阻断，不能复用旧完成回执或绕过未知结果；应通过采集器导出新的任务包，并先核对原动作是否已经发生。

运行器使用包内候选重新定位；零匹配、多匹配、不可见、不可用、敏感输入或目标身份不符时，不猜坐标、不取第一项、不尝试其他浏览器。执行输入后不依赖原始输入值的回显；以运行器返回的校验信息及后续页面证据判断。

## 读结果与记录证据

结果`schemaVersion=1`；`status`为`completed`、`blocked`、`failed`或`unknown`，错误带`error.code/message`。completed退出码为0，其他状态退出码为2；仍须读结果正文。`completed`只表示本次读取或派发完成，仍不等于业务通过。`unknown`表示不能确定动作结果，不能按失败未执行来重试。

- `page`包含规范化url、origin、path、title与`urlSha256`，不输出原query/hash。
- `inspect`的`controls`逐项给出captureId、定位状态（located、not-found、ambiguous、invalid-locator或sensitive）、matchCount、visible、enabled及可用的tagName/role/name、candidateEvidence。不把采集时的匹配数当当前值。
- `read-page`的`evidence.text`最多3000字符，`truncated`说明是否截断；缺少成功判据时不能从截断文本里推定成功。
- `act`的`evidence.actionDispatched`说明动作是否派发；填写、选择和勾选分别用valueMatchesRequested、selectionMatchesRequested、checkedMatchesRequested返回参数匹配判断，不输出原始输入值。

`actionAttempted`表示是否已经进入动作调用，用于避免结果未知时重发，不代表业务成功。连接成功、定位成功、动作发出、预期结果实际出现分别记录。

动作结果未知时保留请求、结果与执行记录，先用允许的只读检查确认现状。pending或failed记录若可能已尝试动作，再次运行原job会返回unknown，不连接、不重试；不能因为换一个请求文件名就重复提交动作。duplicate回执仍是原次结果，不代表刚刚又执行成功。断开只关闭本次CDP连接，不关闭用户页签或浏览器。

学习报告的每个 `verified` 项引用实际结果文件，写明目标环境与支持结论的证据。`inferred` 说明推断来源；`blocked` 说明已尝试的解决方式及还缺的具体条件。隔离测试的结论只适用于隔离场景。
