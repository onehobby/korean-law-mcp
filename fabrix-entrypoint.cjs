#!/usr/bin/env node

const { existsSync } = require("fs");
const { spawnSync, spawn } = require("child_process");

function run(command, args) {
  console.error(`[fabrix] running: ${command} ${args.join(" ")}`);

  const result = spawnSync(command, args, {
    stdio: "inherit",
    shell: process.platform === "win32"
  });

  if (result.status !== 0) {
    process.exit(result.status || 1);
  }
}

// 1. node_modules 없으면 설치
if (!existsSync("./node_modules")) {
  run("npm", ["install"]);
}

// 2. build/index.js 없으면 빌드
if (!existsSync("./build/index.js")) {
  run("npm", ["run", "build"]);
}

// 3. FabriX에서 검사하는 포트와 실제 서버 포트를 맞춤
const port = process.env.PORT || "8080";

// FabriX가 최신 MCP HTTP 방식을 기대하면 http
// 만약 안 되면 MCP_MODE=sse 로 바꿔서 테스트
const mode = process.env.MCP_MODE || "http";

console.error(`[fabrix] starting korean-law-mcp mode=${mode}, port=${port}`);

const child = spawn(
  process.execPath,
  ["./build/index.js", "--mode", mode, "--port", port],
  {
    stdio: "inherit",
    env: {
      ...process.env,
      PORT: port
    }
  }
);

child.on("exit", (code) => {
  process.exit(code || 0);
});
