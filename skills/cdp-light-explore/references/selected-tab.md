# 用 Node 读取一个已选页签

优先用当前可用的原生 CDP 工具。需要命令时，可在提供 `fetch` 和 `WebSocket` 的 Node 中使用下面的只读例子。传当前 `learning-input.json` 的实际路径、一个已知业务区域及要找的真实控件名称。例子只检查该区域的可见按钮。

```powershell
@'
import {readFileSync} from 'node:fs';
const [file, scope, name] = process.argv.slice(2);
const {cdp, start} = JSON.parse(readFileSync(file, 'utf8'));
const endpoint = new URL(cdp.endpoint);
if (endpoint.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(endpoint.hostname) ||
    endpoint.username || endpoint.password || endpoint.pathname !== '/' || endpoint.search || endpoint.hash)
  throw Error('Expected the selected loopback CDP endpoint');
const listed = await fetch(new URL('/json/list', endpoint), {redirect: 'error', signal: AbortSignal.timeout(3000)});
if (!listed.ok) throw Error('Could not list local CDP targets');
const targets = (await listed.json()).filter(t => t.type === 'page' && t.id === cdp.targetId);
if (targets.length !== 1) throw Error('Selected page is missing or ambiguous');
const socket = new URL(targets[0].webSocketDebuggerUrl);
if (socket.protocol !== 'ws:' || socket.host !== endpoint.host || socket.username || socket.password ||
    socket.pathname !== '/devtools/page/' + cdp.targetId || socket.search || socket.hash)
  throw Error('Debugger socket does not match the selected page');
const live = new URL(targets[0].url);
const origin = start.mode === 'exact-url' ? new URL(start.url).origin : start.origin;
if (!origin) throw Error('Expected page origin needs confirmation');
if (!['http:', 'https:'].includes(live.protocol) || live.origin !== origin)
  throw Error('Selected page is outside the expected origin');

const expression = '(' + ((expectedOrigin, selector, label) => {
  if (location.origin !== expectedOrigin) return {status: 'origin-changed'};
  const roots = document.querySelectorAll(selector);
  if (roots.length !== 1) return {status: 'scope-unresolved', matches: roots.length};
  const candidates = [...roots[0].querySelectorAll('button,[role="button"]')]
    .filter(e => (e.getAttribute('role') || 'button') === 'button' &&
      e.getClientRects().length && getComputedStyle(e).visibility === 'visible' &&
      (e.getAttribute('aria-label') || e.innerText || '').trim() === label);
  return {path: location.pathname, matches: candidates.length,
    candidates: candidates.slice(0, 5).map(e => ({id: e.id || null, role: 'button', name: label}))};
}).toString() + ')(' + [origin, scope, name].map(value => JSON.stringify(value)).join(',') + ')';

const ws = new WebSocket(socket);
let timer;
try {
  const reply = await new Promise((resolve, reject) => {
    timer = setTimeout(() => reject(Error('Read timed out')), 3000);
    ws.addEventListener('error', () => reject(Error('CDP connection failed')), {once: true});
    ws.addEventListener('open', () => ws.send(JSON.stringify({id: 1, method: 'Runtime.evaluate',
      params: {expression, returnByValue: true}})), {once: true});
    ws.addEventListener('message', ({data}) => {
      const message = JSON.parse(data);
      if (message.id === 1) resolve(message);
    });
  });
  if (reply.error || reply.result?.exceptionDetails) throw Error('Page check could not complete');
  console.log(JSON.stringify(reply.result.result.value));
} finally {
  clearTimeout(timer);
  ws.close();
}
'@ | node --input-type=module - 'C:\Example\learning-input.json' '#results' '下一页'
```

结果为一项时仍要核对本轮的业务对象。零项或多项时保留当前卡点。连接错误应报告实际失败，浏览器和其他页签保持原样。
