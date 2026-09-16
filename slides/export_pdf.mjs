// Export the deck to slides.pdf (16:9 pages, one page per slide).
// Usage: node export_pdf.mjs   (serves this folder and drives headless Chrome)
import { spawn } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { fileURLToPath } from "node:url";
import { setTimeout as sleep } from "node:timers/promises";

const HERE = fileURLToPath(new URL(".", import.meta.url));
const OUT = fileURLToPath(new URL("slides.pdf", import.meta.url));
const SERVE_PORT = 8137;
const URL_ = `http://127.0.0.1:${SERVE_PORT}/index.html?print-pdf`;
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9333;

const server = createServer(async (req, res) => {
  const name = decodeURIComponent(req.url.split("?")[0]).replace(/^\/+/, "") || "index.html";
  try {
    const body = await readFile(HERE + name);
    res.writeHead(200, { "content-type": name.endsWith(".html") ? "text/html" : "text/plain" });
    res.end(body);
  } catch {
    res.writeHead(404).end("not found");
  }
});
await new Promise((res) => server.listen(SERVE_PORT, "127.0.0.1", res));

const chrome = spawn(CHROME, [
  "--headless=new",
  "--disable-gpu",
  `--remote-debugging-port=${PORT}`,
  "--user-data-dir=/tmp/deck-pdf-profile",
  "about:blank",
], { stdio: "ignore" });

async function target() {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/new?${encodeURIComponent(URL_)}`, { method: "PUT" });
      if (r.ok) return r.json();
    } catch {}
    await sleep(250);
  }
  throw new Error("chrome devtools did not come up");
}

const { webSocketDebuggerUrl } = await target();
const ws = new WebSocket(webSocketDebuggerUrl);
await new Promise((res) => (ws.onopen = res));

let id = 0;
const pending = new Map();
ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  if (msg.id && pending.has(msg.id)) {
    pending.get(msg.id)(msg.result);
    pending.delete(msg.id);
  }
};
const send = (method, params = {}) =>
  new Promise((res) => {
    const n = ++id;
    pending.set(n, res);
    ws.send(JSON.stringify({ id: n, method, params }));
  });

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", {
  width: 1280, height: 720, deviceScaleFactor: 1, mobile: false,
});
await send("Page.navigate", { url: URL_ });
await sleep(4000); // fonts + reveal print layout

const probe = await send("Runtime.evaluate", {
  expression: "document.documentElement.className + ' | slides=' + document.querySelectorAll('.slides section').length",
  returnByValue: true,
});
console.log("layout:", probe.result?.value);

const { data } = await send("Page.printToPDF", {
  landscape: false,
  printBackground: true,
  paperWidth: 1280 / 96,
  paperHeight: 720 / 96,
  marginTop: 0,
  marginBottom: 0,
  marginLeft: 0,
  marginRight: 0,
  preferCSSPageSize: false,
});

await writeFile(OUT, Buffer.from(data, "base64"));
console.log(`wrote ${OUT}`);
ws.close();
chrome.kill();
server.close();
process.exit(0);
