const http = require("node:http");
const readline = require("node:readline");
const { spawn } = require("node:child_process");

const PORT = 8787;
const KEY_COUNT = 13;
const UPSTREAM_OPENROUTER = "https://openrouter.ai";
const OLLAMA_UPSTREAM = "http://127.0.0.1:11434";
const OLLAMA_MODEL = "qwen3.5-64k:latest";

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

const keys = [];
let currentKey = 0;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function ask(question) {
  return new Promise((resolve) => rl.question(question, resolve));
}

async function collectKeys() {
  console.log("\n=== HYBRIDE BLINDÉ : OPENROUTER (13 CLÉS) + SECOURS OLLAMA ===\n");
  for (let i = 0; i < KEY_COUNT; i++) {
    let key = "";
    while (!key.trim()) {
      key = await ask(`Clé ${i + 1}/${KEY_COUNT} : `);
      if (!key.trim()) console.log("Clé vide. Réessaie.");
    }
    keys.push(key.trim());
  }
  console.log(`\n${KEY_COUNT} clés chargées en mémoire.`);
  rl.close();
}

function nextKey() {
  currentKey = (currentKey + 1) % keys.length;
  return currentKey;
}

// 1. Envoi vers OpenRouter (Blindé : force toujours 'openrouter/free')
function requestOpenRouter(path, bodyStr, headers, keyIndex) {
  const url = new URL("/api" + path, UPSTREAM_OPENROUTER);
  const outgoingHeaders = {
    "Authorization": `Bearer ${keys[keyIndex]}`,
    "Content-Type": "application/json",
    "Accept": headers.accept || "application/json"
  };

  for (const [name, value] of Object.entries(headers)) {
    const lower = name.toLowerCase();
    if (lower.startsWith("anthropic-") || lower.startsWith("x-")) {
      outgoingHeaders[lower] = value;
    }
  }

  // Interception et forçage du modèle gratuit
  let parsedBody = {};
  try {
    parsedBody = JSON.parse(bodyStr);
    parsedBody.model = "openrouter/free";
  } catch (e) {
    parsedBody = bodyStr;
  }

  return fetch(url, {
    method: "POST",
    headers: outgoingHeaders,
    body: typeof parsedBody === "string" ? parsedBody : JSON.stringify(parsedBody)
  });
}

// 2. Secours : Envoi vers Ollama (Blindé : force le modèle Qwen local)
function requestOllama(path, bodyStr, headers) {
  const url = new URL(path, OLLAMA_UPSTREAM);
  
  let parsedBody = {};
  try {
    parsedBody = JSON.parse(bodyStr);
    parsedBody.model = OLLAMA_MODEL;
  } catch (e) {
    parsedBody = bodyStr;
  }

  return fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "Accept": headers.accept || "application/json"
    },
    body: typeof parsedBody === "string" ? parsedBody : JSON.stringify(parsedBody)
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

    let response = null;
    let attempts = 0;
    const RETRYABLE_STATUSES = [401, 402, 403, 429, 500, 502, 503, 504, 529];

    // Étape A : Rotation sur les clés OpenRouter
    while (attempts < keys.length) {
      const index = currentKey;
      console.log(`[OpenRouter] Essai clé ${index + 1}/${KEY_COUNT}...`);

      try {
        response = await requestOpenRouter(req.url, body, req.headers, index);

        if (!RETRYABLE_STATUSES.includes(response.status)) {
          break; // Succès !
        }

        console.log(`[OpenRouter] Clé ${index + 1} refusée (HTTP ${response.status})`);
        await response.body?.cancel();

        if (response.status === 429) await sleep(1500);
        else if (response.status >= 500) await sleep(2000);

      } catch (err) {
        console.error(`[Réseau] Échec clé ${index + 1} :`, err.message);
      }

      attempts++;
      if (attempts < keys.length) nextKey();
    }

    // Étape B : Bascule automatique vers Ollama si OpenRouter est épuisé
    if (!response || RETRYABLE_STATUSES.includes(response.status)) {
      console.log("\n⚠️ [BASCULE OLLAMA] Clés OpenRouter indisponibles.");
      console.log(`[Ollama Local] Redirection de la requête vers ${OLLAMA_MODEL}...`);
      
      response = await requestOllama(req.url, body, req.headers);
    }

    res.writeHead(response.status, {
      "Content-Type": response.headers.get("content-type") || "application/json",
      "Cache-Control": "no-cache"
    });

    if (response.body) {
      const reader = response.body.getReader();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        if (!res.write(value)) {
          await new Promise((resolve) => res.once("drain", resolve));
        }
      }
    }
    res.end();
  } catch (error) {
    console.error("[Proxy Fatal Error] :", error.message);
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
    console.log(`\nProxy Hybride actif : http://127.0.0.1:${PORT}`);
    console.log("Démarrage de Claude Code...\n");

    const env = {
      ...process.env,
      ANTHROPIC_BASE_URL: `http://127.0.0.1:${PORT}`,
      ANTHROPIC_AUTH_TOKEN: "local-proxy-token",
      ANTHROPIC_API_KEY: "",
      ANTHROPIC_MODEL: "openrouter/free"
    };

    const child = spawn("cmd.exe", ["/d", "/s", "/c", "claude"], {
      cwd: process.cwd(),
      env,
      stdio: "inherit"
    });

    child.on("exit", (code) => {
      console.log(`\nClaude Code terminé : ${code}`);
      server.close();
      process.exitCode = code || 0;
    });

    child.on("error", (error) => {
      console.error("Erreur Claude Code :", error.message);
      server.close();
    });
  });
}

main().catch(console.error);
