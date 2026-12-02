# CDP控件采集器

在自己已登录的Chrome里标注控件用途，交给ZCode先学习前端操作，再探索后端接口。悬停时显示右键命中框，Alt+滚轮或Alt+↑/↓选择内外层。控件每项一行，详情点“编辑”；发送状态持续保留。

**当前源码新增命中预览、独立CDP技能和前端→后端两阶段学习，尚未发布为新安装包。** App 内版本仍为0.3.1；既有候选说明见 [v0.3.1-rc.5](docs/releases/v0.3.1-rc.5.md)，其验收不代表这次源码变更已发布。

源码：[Mikky574/cdp-control-picker](https://github.com/Mikky574/cdp-control-picker)。[0.3.0稳定版Latest](https://github.com/Mikky574/cdp-control-picker/releases/tag/v0.3.0)保留；RC与当前App能力见单独说明，不混用验收结果。

## 第一次怎样接入

1. 设置中点“安装连接桥”，只安装随包“网页能力学习”插件；不会安装/升级ZCode或代你授权。
2. 首次到ZCode命令中心执行“重新加载扩展”一次，无需重启App；再点“连接并授权”，在ZCode原生界面批准会话写入/完全访问。日常不重复安装、重载或重启。
3. 连接成功后，扩展会报告自己的固定学习项目。资料可选Documents等长期目录，也可点“使用 ZCode 学习空间”统一放置；旧资料不自动搬迁。
4. 设置“ZCode 桌面与模型”中点“刷新模型”，选择服务商/本会话模型，或保留“跟随后端当前模型”；最后“保存并完成”。只保存路径与选择，不保存Key/token、不改全局模型。
5. 启动专用Chrome，登录后刷新、选页并开启采集。网页右键标注控件。浮条上的“隐藏”会继续采集。点“×”会停止本页采集、恢复普通右键并解锁桌面的页签选择，Chrome 标签页继续打开。
6. 在“本页控件”点“＋”添加或编辑本页用途、条件和注意事项，也可进入网页采集。“−”可移除选中的控件或在确认后清空本页控件，清空时保留页面说明。每行“编辑”看详情，“⋯”可删除或排序。需要声明先后时，勾选“按此顺序操作”。

缺少浏览器或 CDP 时，见 [Chrome 与 CDP 部署说明](skills/cdp-picker-deploy/references/chrome-cdp.md)。已有可用端点直接复用，没端点可点「启动 Chrome」为专用窗口建立端点。9222 被其他程序占用时，可改用并保存 9223 等空闲本机端口。

当前源码在「设置 → 学习工作区 → Chrome 资料目录」单独保存专用浏览器数据根。已保存目录优先，其次保留启动位置已有的旧目录，新用户才用 `%LOCALAPPDATA%/CDP-Control-Picker/Chrome-User-Data`。移动程序或切换学习目录不改变已保存路径，不自动搬旧资料。日常Edge与专用Chrome登录不同；固定profile不保证解决Google风控，网站登录由本人在专用窗口完成。

细致说明：[人用部署图解](docs/deployment.html)。给AI部署：[部署技能](skills/cdp-picker-deploy/SKILL.md)。原生桥能力不足时明确提示，不自动升级桌面、不静默改走CLI或写索引。

## 发送后，到哪里找对话

到 ZCode 的扩展专属项目打开本次任务。本机 4.0.0 的任务列表显示项目名为 `cdp-picker-bridge`。发送受理后，采集器请求 ZCode 打开原生会话；模型运行期间可查看首条消息和进度。

首条可见消息会带网页标题、脱敏地址和控件用途摘要。新学习包由AI读取全部控件的轻量入口，运行器读取完整定位包；证据不足才扩读原卡。本地任务标签不强制改写ZCode标题，定位以这次打开的原生会话为准。

为页面填写的说明会随下一份控件合集一起交接，作为阅读背景。删除控件会移入本地回收区，过去导出的合集和已发送对话保留原来的内容。

采集器持久显示处理中、用时、完成/失败/未知和公开回执。原生已接纳并确认会话后，可点“在 ZCode 查看”打开原对话，不重新发送、不改历史回执。原生会话创建、发送受理、导航回执、GUI实际可见及实时消息同步分别验证；没有回执不显示“已打开”，没有观察不承诺该build实时直播。未知结果保留原会话和操作，不再造会话重发。

原生已接纳且本机处理中回执保存后，可以关闭采集器；任务仍由ZCode继续，只释放本地采集连接，Chrome保留。保持ZCode和Chrome运行；安装中或未接纳发送仍需等待，关闭采集器不是中断任务。

## 一个学习项目，两个可能不同的目录

推荐长期使用一个学习项目和一个资料目录，方便集中管理。“学习工作区”页签中的学习/记录目录就是资料目录；新默认是Documents/CDP-Picker-Learning，已有旧目录会保留，设置可保存下次沿用。扩展的专属原生项目有稳定目录；资料目录可相同，也可独立放置。不同也能交接，任务用绝对路径读取实际context，不能把资料目录当作会话cwd。

资料目录保存captures、page-bundles（每包内learning）、.capture-kit、.handoffs和.logs。原生聊天正文由ZCode管理，不保证全部在资料目录。切换资料目录不搬旧资料；搬程序、搬资料和迁移原生项目/会话是三件事。具体迁移边界见部署说明。

## AI怎样理解控件

新包taskIntent.actionPolicy=infer-from-purpose：人写用途，AI结合实际DOM、条件和预期推断读取/填写/点击等步骤。旧allowedActions只兼容保留，不阻挡新策略探索；旧无策略学习包仍按原动作约定，旧context-only仍只接收确认。

新包明确使用前端→后端两阶段计划：先核对页面、唯一定位和真实操作结果，再监听一次已理解的动作，关联实际接口并确认业务参数从当前浏览器哪里获取。只在接口与前端结果对照通过后优先复用；未确认的字段必需性与来源保留未知。填写可能自动保存，名称叫“查询”也不保证只读。

learning/只沉淀必要的定位、输入来源、调用与结果判据，迭代小记写发现、修正和复测，原工具证据用路径引用。独立CDP技能处理连接、执行与防重，学习技能不重复其协议。当前直接查询入口限于浏览器内同源只读GET；其它方法可观察结构，调用仍需验证。声明顺序不是已经执行的证明。

## 用命令管理采集器浏览器

源码版可从终端查看或修改浏览器设置、启动浏览器和列出当前页签。修改使用与浮窗相同的设置文件，已打开的浮窗在未连接网页时，下次点「刷新」或「启动 Chrome」就会读取新值。

```powershell
python app.py --cli config show
python app.py --cli config set --chrome 'C:\Path\To\Chrome\chrome.exe' --profile 'D:\Picker\Chrome-User-Data' --endpoint 'http://127.0.0.1:9224'
python app.py --cli browser start
python app.py --cli browser tabs
```

程序可启动 `python app.py --cli serve`，通过该子进程的标准输入和输出交换 UTF-8 JSON，每行一个请求和回执。无需开 HTTP 端口。方法是 `config.get`、`config.set`、`browser.start` 和 `browser.tabs`。配置更新只接受 `chromeExe`、`chromeProfileDir` 和 `cdpEndpoint`，页签 URL 只返回脱敏后的地址。

```json
{"id":1,"method":"browser.tabs","params":{}}
```

无控制台的 Windows EXE 可以用 `CDP-Control-Picker.exe --picker-request request.json --output result.json` 执行同样的一次请求。回执含 `id` 和 `ok`，成功时返回 `result`，失败时返回 `error`。`browser.start` 在已有 CDP 的端口上会复用实例；切换到不同浏览器或资料目录时给它设置另一个空闲端口。具体窗口状态以回执为准。

## 从采集验证到独立服务

探索时，ZCode 使用 [网页学习技能](skills/cdp-learn-and-verify/SKILL.md) 和独立 CDP 执行技能，在采集包里保存最小证据和结论。需要交付独立服务时，使用 [后端交付技能](skills/cdp-service-delivery/SKILL.md) 把已验证能力做成专用进程、固定 HTTP 接口和调用技能。日常调用从服务库查入口，直接请求 HTTP。

本机服务库默认在用户 Documents 下的 `CDP-Service-Library`。每个成品存放到 `services/<id>/<version>/`，从 `registry.json` 查询入口、依赖和调用技能的实际位置。更新要先复测再登记新版本。项目源码的通用入口为 `python service_library.py publish --candidate <服务清单绝对路径>`，可加 `--root` 指定绝对库路径。

## ZCode 的 CLI 兼容诊断

CLI用于首次插件管理安装，独立CLI也保留兼容诊断；默认留空时优先PATH的zcode-cli/zcode，再回退捆绑CLI，也可指定入口。检测实际app-server stdio/session/list，不发模型、不建会话、不改索引。版本只作记录，真实协议决定连通；版本文字未知不单独拒绝。

桌面ZCode.exe的Electron Node方式仅是捆绑CLI兼容入口，独立CLI不需要它。CLI连通和历史索引登记不能代替原生桌面接入、打开对话或实时同步；这条路线的旧验收单独保留在验证记录。

| 版本 | 主要变化 |
|---|---|
| 0.2.3 | 单行/隐藏动作，首轮只接收上下文 |
| 0.3.0 | 保留单行、Chrome和持续反馈，增加实际学习；动作可选，默认桌面捆绑CLI |
| 0.3.1 | 保留学习、隐藏动作，默认原生桌面扩展接入；独立CLI保留诊断兼容 |

技能按职责分开：[部署](skills/cdp-picker-deploy/SKILL.md)、[交接](skills/cdp-picker-handoff/SKILL.md)、[独立CDP执行](skills/cdp-browser-runtime/SKILL.md)、[两阶段学习](skills/cdp-learn-and-verify/SKILL.md)、[最小页面约定](skills/cdp-page-contract/SKILL.md)。原理见[学习图解](docs/cdp-learning.html)，范围见[当前限制](docs/known-issues.md)。

普通主frame DOM适用，iframe/Shadow DOM/Canvas内部对象不承诺支持。Chrome与登录由本人维护；标注、profile、认证、桥token、完整会话和日志留本地，不进Git或发布包。原始证据、旧包和旧会话保留快照；未知动作不自动重发。
