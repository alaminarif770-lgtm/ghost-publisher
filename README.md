# ghost-publisher

**বাংলা | [English](#english)**

আপনার YouTube চ্যানেলে নতুন ভিডিও পাবলিশ হলে সেটা (ভিডিও, টাইটেল, ডেসক্রিপশন, থাম্বনেইল) অটোমেটিক আপনার Facebook পেজে আপলোড করে। সম্পূর্ণ ফ্রি, GitHub Actions দিয়ে চলে। কোনো সার্ভার লাগে না।

> ⚠️ **শুধু নিজের চ্যানেলের ভিডিওর জন্য ব্যবহার করুন।** অন্যের ভিডিও আপলোড করবেন না। YouTube-এর নীতিতে ডাউনলোড নিয়ে বিধিনিষেধ আছে, ব্যবহারের দায়িত্ব আপনার।

## কীভাবে কাজ করে

1. cron-job.org প্রতি ১০ মিনিটে GitHub Actions চালু করে
2. স্ক্রিপ্ট আপনার চ্যানেলের RSS ফিডে নতুন ভিডিও খোঁজে
3. পেলে `yt-dlp` দিয়ে নামায়, Facebook Graph API দিয়ে পেজে আপলোড করে
4. ভিডিওর ID `json/posted.json`-এ লিখে রাখে, তাই একই ভিডিও দুইবার যায় না
5. প্রথমবার চালালে পুরোনো ভিডিও আপলোড হয় না, শুধু "দেখা হয়েছে" ধরা হয়। আর শুধু শেষ ৭২ ঘণ্টার ভিডিও আপলোড হয়

## সেটআপ

### ১. এই রিপো কপি করুন
**Use this template → Create a new repository** (পাবলিক বা প্রাইভেট, দুটোই চলে)। কপিতে `json/posted.json` ফাইল থাকলে সেটা মুছে ফেলুন।

### ২. GitHub Secrets
আপনার রিপো → Settings → Secrets and variables → Actions → **Secrets** → New repository secret

| Name | Value |
|---|---|
| `YT_CHANNEL_ID` | চ্যানেল ID, `UC` দিয়ে শুরু ২৪ অক্ষর (YouTube Studio → Settings → Channel → Advanced settings) |
| `FB_PAGE_ID` | Facebook পেজের ID (শুধু সংখ্যা) |
| `FB_PAGE_TOKEN` | Page Access Token (নিচে দেখুন) |
| `YT_COOKIES` | ঐচ্ছিক, YouTube "not a bot" এরর দিলে (নিচে দেখুন) |

**কখনো token বা cookies কোডে বা কোনো ফাইলে লিখবেন না, শুধু Secrets-এ রাখবেন।**

### ৩. Facebook Page Token
1. developers.facebook.com → My Apps → Create App → Business → use case: **Manage everything on your Page**
2. App → Use cases → Customize: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts` যোগ করুন
3. Tools → **Graph API Explorer**: আপনার App সিলেক্ট করুন, তিনটা permission দিন, **Generate Access Token** চাপুন, আপনার পেজ সিলেক্ট করে অনুমতি দিন
4. Tools → **Access Token Debugger**: token পেস্ট করে Debug দিন, নিচে **Extend Access Token** চাপুন
5. বড় token দিয়ে Graph API Explorer-এ `me/accounts` কল করুন। পেজের `id` হবে `FB_PAGE_ID`, `access_token` হবে `FB_PAGE_TOKEN`
6. Debugger-এ Page token দিয়ে দেখুন **Expires: Never** লেখা আছে কি না

App "Unpublished" থাকলেও চলবে, আপনি নিজের পেজের অ্যাডমিন হলে।

### ৪. cron-job.org দিয়ে প্রতি ১০ মিনিটে চালু করা
GitHub-এর নিজস্ব শিডিউল অনির্ভরযোগ্য (দেরি করে বা বাদ দেয়), তাই বাইরের ফ্রি সার্ভিস ব্যবহার করুন।

**ক) GitHub token:** Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate
- Repository access: **Only select repositories** → এই রিপো
- Repository permissions: **Actions → Read and write**
- তৈরি হলে `github_pat_...` token কপি করুন

**খ) cron-job.org:** ফ্রি অ্যাকাউন্ট খুলে **Create cronjob**
- URL: `https://api.github.com/repos/আপনার-ইউজারনেম/আপনার-রিপো/actions/workflows/publish.yml/dispatches`
- Schedule: every 10 minutes
- Advanced → Request method: **POST**
- Headers:
  - `Authorization` = `Bearer আপনার_github_pat_token`
  - `Accept` = `application/vnd.github+json`
  - `User-Agent` = `cronjob`
  - `Content-Type` = `application/json`
- Request body: `{"ref":"main"}`
- **Test run** দিন, `204 No Content` এলে সফল। তারপর **Create**

### ৫. প্রথমবার চালান
Actions → Publish to Facebook → **Run workflow**। প্রথমবার কিছু আপলোড হবে না, শুধু `json/posted.json` তৈরি হবে।

## YouTube "Sign in to confirm you're not a bot" এরর
GitHub-এর সার্ভার থেকে YouTube মাঝে মাঝে ডাউনলোড আটকায়। সমাধান: কুকিজ।
1. একটা **আলাদা (সেকেন্ডারি) Google অ্যাকাউন্ট** দিয়ে ব্রাউজারের প্রাইভেট উইন্ডোতে YouTube-এ লগইন করুন
2. কুকিজ এক্সটেনশন দিয়ে youtube.com-এর কুকিজ এক্সপোর্ট করুন (JSON বা Netscape txt, দুটোই চলে)
3. ফাইলের পুরো লেখা `YT_COOKIES` Secret-এ বসান
4. প্রাইভেট উইন্ডো বন্ধ করে দিন

কুকিজে অ্যাকাউন্টের অ্যাক্সেস থাকে, তাই মূল অ্যাকাউন্টের কুকিজ দেবেন না।

## সমস্যা হলে
| সমস্যা | কারণ |
|---|---|
| `channel_id=` খালি, 404 | `YT_CHANNEL_ID` Secret ভুল বা বসেনি |
| `ffmpeg is not installed` | workflow-তে Install ffmpeg ধাপ নেই |
| "not a bot" | `YT_COOKIES` দিন |
| Facebook error 190/200 | `FB_PAGE_TOKEN` মেয়াদ শেষ বা permission নেই, নতুন বানান |
| শিডিউল রান আসছে না | cron-job.org-র জব চালু আছে কি না, GitHub token ঠিক আছে কি না দেখুন |

ফেল করলে GitHub আপনাকে ইমেইল দেবে, আর পরের রানে আবার চেষ্টা করবে।

---

<a name="english"></a>
## English

Automatically uploads your new YouTube videos (video, title, description, thumbnail) to your Facebook Page. Free, runs on GitHub Actions, no server needed.

> ⚠️ **Use only for videos from your own channel.** YouTube's terms restrict downloading content. You are responsible for how you use this.

**How it works:** cron-job.org triggers the workflow every 10 minutes → the script checks your channel's RSS feed → new videos are downloaded with `yt-dlp` and uploaded through the Facebook Graph API → the video ID is saved in `json/posted.json` so nothing is posted twice. The first run only marks existing videos as seen. Only videos from the last 72 hours are uploaded.

**Setup**
1. **Use this template** to create your own repo. Delete `json/posted.json` if present.
2. Add Secrets: `YT_CHANNEL_ID`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`, optional `YT_COOKIES`. Never put tokens in code, only in Secrets.
3. Create a Meta app (use case: *Manage everything on your Page*) with `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`. Generate a user token in Graph API Explorer, extend it in the Access Token Debugger, call `me/accounts`, and use the page `id` and `access_token`. The page token should show **Expires: Never**.
4. GitHub's own schedule is unreliable. Create a fine-grained GitHub token (this repo only, *Actions: Read and write*), then a cron-job.org job: `POST https://api.github.com/repos/USER/REPO/actions/workflows/publish.yml/dispatches`, every 10 minutes, headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `User-Agent: cronjob`, `Content-Type: application/json`, body `{"ref":"main"}`. Expect `204`.
5. Run the workflow once manually (Actions → Run workflow).

**"Sign in to confirm you're not a bot":** add `YT_COOKIES` from a separate secondary Google account, exported from a private browser window.
