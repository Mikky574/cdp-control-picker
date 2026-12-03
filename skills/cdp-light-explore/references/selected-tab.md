# 单次只读起点检查

有原生 CDP 工具时，读取 `/json/list` 按 `cdp.targetId` 精确匹配，再用 `Runtime.evaluate` 观察实时地址和一处业务状态。需要终端时直接运行下面的命令，用实际路径替换占位符。可在末尾加一个已知业务区域的 selector。

```text
node "<Skill 目录>/scripts/read-selected-tab.mjs" "<本次 learning-input.json>" [区域选择器]
```

[脚本](../scripts/read-selected-tab.mjs)只对所选页签做一次只读检查。输出查询是否存在、查询和片段是否匹配、页面加载状态及至多 420 字可见文本。结合页面文案区分等待输入与明确零结果。进一步定位或操作仍用原生 CDP。Node 须支持 `fetch` 和 `WebSocket`。

## 一次观测只读按钮

为已获准的普通按钮传入当前唯一的 CSS 定位和最终业务数据的节点。命令先确认观察已启用，调用一次 DOM 点击，随后返回前后可见文本和同次 Fetch/XHR 的简短候选。`matchesVisibleFields` 表示某个响应字段的值出现在刚读回的可见文本里，仍需结合业务对象判断。

```text
node "<Skill 目录>/scripts/observe-read-click.mjs" "<本次 learning-input.json>" "<实时按钮选择器>" "<结果区域选择器>"
```

结果区会先出现加载文案时，选最终数据的子节点。只能通过内容区分加载和成功时，按页面机制用原生 CDP 读回成功判据。导航、提交、真实指针和较长等待也走原生 CDP。动作结果未知时先看当前状态与已观察请求。[按钮观测脚本](../scripts/observe-read-click.mjs)

## 在脚本里复用连接

需要自己的探查或网络监听时，用 [连接模块](../scripts/selected-tab.mjs)省去 WebSocket 样板。把以下内容写入临时 `.mjs`，用 `node <临时脚本> <selected-tab.mjs 实际路径> <learning-input.json 实际路径>` 执行。回调内直接发原生 CDP 命令。监听、获准动作与读回放在同一个回调内完成。

```js
import {pathToFileURL} from 'node:url';
const [, , helper, input] = process.argv;
const {withSelectedTab} = await import(pathToFileURL(helper).href);
await withSelectedTab(input, async ({call, onEvent}) => {
  const events = [];
  onEvent((method, params) => {
    if (method === 'Network.responseReceived') {
      events.push({id: params.requestId, type: params.type,
        status: params.response.status, path: new URL(params.response.url).pathname});
    }
  });
  await call('Network.enable');
  // 接上本轮实际控件的操作和读回，只留下必要业务证据。
});
```
