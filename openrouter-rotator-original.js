const http = require("node:http");
const https = require("node:https");
const readline = require("node:readline");
const { spawn } = require("node:child_process");

const PORT = 8787;
const KEY_COUNT = 13;
const UPSTREAM = "https://openrouter.ai";

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

const keys = [];
let currentKey = 0;

function ask(question) {
  return new Promise(resolve => rl.question(question, resolve));
}

async function collectKeys() {
  console.log("\n=== OPENROUTER : 13 API KEYS ===\n");

  for (let i = 0; i < KEY_COUNT; i++) {
    let key = "";

    while (!key.trim()) {
      key = await ask(`Clé ${i + 1}/13 : `);
      if (!key.trim()) console.log("Clé vide. Réessaie.");
    }

    keys.push(key.trim());
  }

  console.log("\n13 clés chargées en mémoire.");
  rl.close();
}

function nextKey() {
  currentKey = (currentKey + 1) % keys.length;
  return currentKey;
}

function requestUpstream(path, body, headers, keyIndex) {
  const url = new URL("/api" + path, UPSTREAM);

  const outgoingHeaders = {
    "Authorization": `Bearer ${keys[keyIndex]}`,
    "Content-Type": "application/json",
    "Accept": headers.accept || "application/json"
  };

  for (const name of [
    "anthropic-version",
    "anthropic-beta",
    "x-title"
  ]) {
    if (headers[name]) outgoingHeaders[name] = headers[name];
  }

  return fetch(url, {
    method: "POST",
    headers: outgoingHeaders,
    body
  });
}

const server = http.createServer(async (req, res) => {
  if (req.method !== "POST") {
    res.writeHead(405);
    return res.end("POST required");
  }

  let body = "";

  try {
    for await (const chunk of req) {
      body += chunk;
      if (body.length > 50 * 1024 * 1024) {
        res.writeHead(413);
        return res.end("Request too large");
      }
    }

    let response;
    let attempts = 0;

    while (attempts < keys.length) {
      const index = currentKey;

      console.log(
        `\n[OpenRouter] Essai avec clé ${index + 1}/13`
      );

      response = await requestUpstream(
        req.url,
        body,
        req.headers,
        index
      );

      if (![401, 402, 403].includes(response.status)) {
        break;
      }

      console.log(
        `[OpenRouter] Clé ${index + 1} refusée : HTTP ${response.status}`
      );

      await response.body?.cancel();

      attempts++;

      if (attempts < keys.length) {
        nextKey();
      }
    }

    if (!response) {
      res.writeHead(502);
      return res.end("OpenRouter unavailable");
    }

    if ([401, 402, 403].includes(response.status)) {
      res.writeHead(response.status);
      return res.end("All 13 keys failed authentication or billing checks.");
    }

    console.log(
      `[OpenRouter] Réponse HTTP ${response.status} avec clé ${currentKey + 1}`
    );

    res.writeHead(response.status, {
      "Content-Type":
        response.headers.get("content-type") || "application/json",
      "Cache-Control": "no-cache"
    });

    if (response.body) {
      const reader = response.body.getReader();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!res.write(value)) {
          await new Promise(resolve => res.once("drain", resolve));
        }
      }
    }

    res.end();

  } catch (error) {
    console.error("[Proxy] Erreur :", error.message);

    if (!res.headersSent) {
      res.writeHead(502);
      res.end("Proxy error");
    } else {
      res.destroy();
    }
  }
});

async function main() {
  await collectKeys();

  server.listen(PORT, "127.0.0.1", () => {
    console.log(`\nProxy actif : http://127.0.0.1:${PORT}`);
    console.log("Démarrage de Claude Code...\n");

    const env = {
      ...process.env,
      ANTHROPIC_BASE_URL: `http://127.0.0.1:${PORT}`,
      ANTHROPIC_AUTH_TOKEN: "local-proxy-token",
      ANTHROPIC_API_KEY: "",
      ANTHROPIC_MODEL: "openrouter/free",
      ANTHROPIC_DEFAULT_OPUS_MODEL: "openrouter/free",
      ANTHROPIC_DEFAULT_SONNET_MODEL: "openrouter/free",
      ANTHROPIC_DEFAULT_HAIKU_MODEL: "openrouter/free",
      CLAUDE_CODE_SUBAGENT_MODEL: "openrouter/free"
    };

    const child = spawn(
      "cmd.exe",
      ["/d", "/s", "/c", "claude"],
      {
        cwd: process.cwd(),
        env,
        stdio: "inherit"
      }
    );

    child.on("exit", code => {
      console.log(`\nClaude Code terminé : ${code}`);
      server.close();
      process.exitCode = code || 0;
    });

    child.on("error", error => {
      console.error("Impossible de démarrer Claude :", error.message);
      server.close();
    });
  });
}

main().catch(error => {
  console.error("Erreur de démarrage :", error);
  process.exit(1);
});