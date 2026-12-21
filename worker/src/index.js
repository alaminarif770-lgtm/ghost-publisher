// YouTube (WebSub push) -> GitHub Actions trigger.
// When a new video is published, YouTube's hub calls this Worker,
// and the Worker starts the "Publish to Facebook" workflow immediately.
//
// Secrets needed (Cloudflare dashboard -> Worker -> Settings -> Variables and Secrets):
//   GITHUB_TOKEN   fine-grained token with Actions: Read and write on this repo
//   YT_CHANNEL_ID  YouTube channel ID (UC...)
//   CALLBACK_TOKEN any random word/number string; keeps strangers from calling the Worker
//   WORKER_URL     this Worker's own URL, e.g. https://xxx.yyy.workers.dev (no trailing slash)

const HUB = "https://pubsubhubbub.appspot.com/subscribe";

function topicOf(env) {
  return `https://www.youtube.com/xml/feeds/videos.xml?channel_id=${env.YT_CHANNEL_ID}`;
}

async function subscribe(env) {
  const body = new URLSearchParams({
    "hub.callback": `${env.WORKER_URL}/yt/${env.CALLBACK_TOKEN}`,
    "hub.topic": topicOf(env),
    "hub.verify": "async",
    "hub.mode": "subscribe",
    "hub.lease_seconds": "864000",
  });
  const res = await fetch(HUB, { method: "POST", body });
  return { status: res.status, text: (await res.text()).slice(0, 300) };
}

async function dispatchWorkflow(env) {
  const url = `https://api.github.com/repos/${env.GITHUB_REPO}/actions/workflows/${env.WORKFLOW_FILE}/dispatches`;
  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "yt-to-github-trigger",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: env.GITHUB_REF || "main" }),
  });
  return { status: res.status, text: res.ok ? "" : (await res.text()).slice(0, 300) };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const parts = url.pathname.split("/").filter(Boolean);
    const [route, token] = parts;

    if (!env.CALLBACK_TOKEN || token !== env.CALLBACK_TOKEN) {
      return new Response("not found", { status: 404 });
    }

    // Open this once in a browser to subscribe: /subscribe/<CALLBACK_TOKEN>
    if (route === "subscribe" && request.method === "GET") {
      const r = await subscribe(env);
      return new Response(
        r.status === 202 || r.status === 204
          ? "OK: subscription request sent. Now publish a video or open /test/<CALLBACK_TOKEN> to check."
          : `Hub answered ${r.status}: ${r.text}`,
        { status: 200 },
      );
    }

    // Open to test the GitHub trigger by hand: /test/<CALLBACK_TOKEN>
    if (route === "test" && request.method === "GET") {
      const r = await dispatchWorkflow(env);
      return new Response(
        r.status === 204 ? "OK: workflow started. Check the Actions tab." : `GitHub answered ${r.status}: ${r.text}`,
        { status: 200 },
      );
    }

    if (route === "yt") {
      // Hub verification handshake
      if (request.method === "GET") {
        const mode = url.searchParams.get("hub.mode");
        const topic = url.searchParams.get("hub.topic");
        const challenge = url.searchParams.get("hub.challenge");
        if ((mode === "subscribe" || mode === "unsubscribe") && topic === topicOf(env) && challenge) {
          return new Response(challenge, { status: 200 });
        }
        return new Response("bad request", { status: 400 });
      }

      // New video / update notification
      if (request.method === "POST") {
        const xml = await request.text();
        if (xml.includes("<yt:videoId>")) {
          const r = await dispatchWorkflow(env);
          console.log("dispatch", r.status, r.text);
        }
        return new Response("ok", { status: 200 });
      }
    }

    return new Response("not found", { status: 404 });
  },

  // Re-subscribe automatically so the subscription never expires.
  async scheduled(event, env, ctx) {
    ctx.waitUntil(subscribe(env));
  },
};
