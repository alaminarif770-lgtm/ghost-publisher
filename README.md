# ghost-publisher

YouTube-এ নতুন ভিডিও পাবলিশ হলে সেটা নিজে থেকে Facebook পেজে আপলোড করে।

*English: automatically re-uploads new videos from your own YouTube channels to your Facebook Pages using GitHub Actions.*

> ⚠️ শুধু নিজের চ্যানেলের ভিডিওর জন্য।

| YouTube চ্যানেল | Facebook পেজ | Secret-এর শুরু | তালিকার ফাইল |
|---|---|---|---|
| MONER BHOY | MONER BHOY | (কিছু নেই) | `json/posted.json` |
| Ungrow Gamer | Ungrow Gamer | `GAME_` | `json/posted_game.json` |

## কীভাবে কাজ করে

1. **চালু করা:** cron-job.org প্রতি ১০ মিনিটে GitHub Actions চালু করে।
2. **নতুন ভিডিও খোঁজা:** YouTube API key (`YT_API_KEY`) দিয়ে প্রতি চ্যানেলের শেষ ১৫টা আপলোড দেখে।
3. **ডাউনলোড:** `yt-dlp` আর `ffmpeg` দিয়ে, কুকিজ (`YT_COOKIES`) ব্যবহার করে। API key দিয়ে ডাউনলোড হয় না।
4. **আপলোড:** Facebook Graph API দিয়ে ভিডিও, টাইটেল, ডেসক্রিপশন, থাম্বনেইল যায়।
5. **মনে রাখা:** ভিডিওর ID `json` ফোল্ডারে লিখে রাখে, তাই আবার যায় না।

নিয়ম:
- নতুন চ্যানেলের প্রথম রানে কিছু আপলোড হয় না, পুরোনো ভিডিও "দেখা হয়েছে" ধরা হয়।
- ৭২ ঘণ্টার বেশি পুরোনো ভিডিও আপলোড হয় না।
- লাইভ চলার সময় আপলোড হয় না, শেষ হওয়ার পরে চেষ্টা করে।
- আপলোড ব্যর্থ হলে পরের রানে আবার চেষ্টা করে।
- HD (1080p) কপি তৈরি না হলে অপেক্ষা করে, পাবলিশের পর সর্বোচ্চ ২ ঘণ্টা (`HD_WAIT_HOURS`)। তারপর যা আছে তা-ই পাঠায়।

## ভুল পেজে যাবে না কেন

প্রতিটা চ্যানেলের পেজ ID, token আর তালিকা আলাদা। আপলোডের আগে কোড মিলিয়ে দেখে token-টা ওই পেজ ID-রই কিনা।

**তবে** কোন চ্যানেল কোন পেজে যাবে সেটা Secret থেকেই ঠিক হয়। `GAME_YT_CHANNEL_ID`-তে ভুল চ্যানেল বসালে কোড ধরতে পারবে না।

## GitHub Secrets

Settings → Secrets and variables → Actions → **Secrets** ট্যাব (Variables নয়)।

| নাম | কী বসবে |
|---|---|
| `YT_CHANNEL_ID`, `GAME_YT_CHANNEL_ID` | `UC...` চ্যানেল ID ([এখানে](https://www.youtube.com/account_advanced)) |
| `FB_PAGE_ID`, `GAME_FB_PAGE_ID` | পেজের ID (সংখ্যা) |
| `FB_PAGE_TOKEN`, `GAME_FB_PAGE_TOKEN` | পেজ token |
| `YT_API_KEY` | YouTube API key |
| `YT_COOKIES` | YouTube কুকিজ (সেকেন্ডারি অ্যাকাউন্টের) |

সেভ করা Secret আর দেখা যায় না। হারালে নতুন বানিয়ে বসাও। **কোনো token, key বা কুকিজ ফাইলে বা চ্যাটে লিখো না।**

## Facebook token নতুন করে বানানো

1. [Graph API Explorer](https://developers.facebook.com/tools/explorer/) → Meta App: `bhoot-control`, User or Page: **User Token**।
2. Permission: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `business_management`।
3. **Generate Access Token** → পপআপে **সব পেজে** টিক।
4. [Token Debugger](https://developers.facebook.com/tools/debug/accesstoken/) → token পেস্ট → Debug → **Extend Access Token** → বড় token কপি।
5. Explorer-এ বড় token বসিয়ে `me/accounts` → Submit। দুটো পেজ আসবে।
6. **User or Page** থেকে পেজ বাছো → কপি আইকন। Debugger-এ **Expires: Never** দেখে Secret-এ বসাও।

একটাই পেজ এলে: [Business integrations](https://www.facebook.com/settings?tab=business_tools) → `bhoot-control` → View and edit → সব পেজে টিক। Remove করলে সব পেজের token নতুন করে বানাতে হবে।

## Facebook অ্যাপ অবশ্যই Published রাখতে হবে

Unpublished (Development) অবস্থায় আপলোড করা ভিডিও বাইরের মানুষ দেখতে পায় না, ভিউ ০ থাকে। App settings → Basic-এ Privacy policy URL ([PRIVACY.md](PRIVACY.md)-র লিংক) দাও, তারপর বাঁ মেনুর **Publish**।

## YouTube API key

1. [প্রজেক্ট](https://console.cloud.google.com/projectcreate) বানাও।
2. [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) → Enable।
3. [Credentials](https://console.cloud.google.com/apis/credentials) → Create credentials → API key → Show key।

## কুকিজ

সেকেন্ডারি Google অ্যাকাউন্টে প্রাইভেট উইন্ডো থেকে YouTube-এ লগইন করো, কুকিজ এক্সটেনশন দিয়ে এক্সপোর্ট করো (JSON বা txt), পুরো লেখা `YT_COOKIES`-এ বসাও, উইন্ডো বন্ধ করো।

## cron-job.org

1. GitHub → Settings → Developer settings → Fine-grained tokens: শুধু এই রিপো, **Actions: Read and write**।
2. [cron-job.org](https://cron-job.org) → Create cronjob, প্রতি ১০ মিনিটে:
   - URL: `https://api.github.com/repos/alaminarif770-lgtm/ghost-publisher/actions/workflows/publish.yml/dispatches`
   - Method: `POST`, Body: `{"ref":"main"}`
   - Headers: `Authorization: Bearer <GitHub token>`, `Accept: application/vnd.github+json`, `User-Agent: cronjob`, `Content-Type: application/json`
3. Test run-এ `204` এলে ঠিক আছে।

## নতুন আরেকটা চ্যানেল যোগ করা

1. `publisher.py`-র `CHANNELS` তালিকায় একটা লাইন যোগ করো (নাম, Secret-এর শুরু, তালিকার ফাইল)।
2. `publish.yml`-এ ওই শুরুর তিনটা Secret-এর লাইন যোগ করো, আর `Save state` ধাপে নতুন ফাইলের নাম দাও।
3. তিনটা Secret বসাও।

## সমস্যা হলে

Actions → লাল রান → publish → **Run publisher** খোলো।

| লগে লেখা | করণীয় |
|---|---|
| `page token rejected` / code 190 | নতুন পেজ token বানাও |
| `does not match the page ID` | ওই পেজের ID আর token মিলিয়ে বসাও |
| `Sign in to confirm you're not a bot` | নতুন কুকিজ বসাও |
| `YouTube API 400/403` | API key বা API Enable আছে কিনা দেখো |
| `503` | সাধারণত সাময়িক, পরের রান দেখো |
| `skipped, missing secrets` | লগে যে Secret-এর নাম আছে সেটা বসাও |
| নতুন কোনো রানই আসছে না | cron-job.org আর GitHub token দেখো |

`json` ফোল্ডারের ফাইল মুছবে না। মুছলে প্রথম রানের মতো তখনকার সব ভিডিও "দেখা হয়েছে" ধরা হবে। আবার, রান মাঝপথে থেমে ID লেখা না হলে কোনো ভিডিও দুইবার যেতে পারে, তেমন হলে পেজ থেকে একটা ডিলিট করো।

## একই ভিডিও দুইবার যাবে না

- আপলোডের আগেই ভিডিওর আইডি `json/` তালিকায় লিখে GitHub-এ পুশ হয়। পুশ না হলে আপলোড হয় না।
- আপলোডের মাঝপথে ব্যর্থ হলে আইডি সরিয়ে পরের রানে আবার চেষ্টা হয়।
- একদম শেষ ধাপে ব্যর্থ হলে বা রান হঠাৎ বন্ধ হলে আর আপলোড হয় না। রান লাল দেখলে পেজে ভিডিওটা আছে কিনা দেখুন।
- না থাকলে এবং আবার তুলতে চাইলে `json/` ফাইল থেকে ওই আইডি মুছে দিন (ভিডিও ৭২ ঘণ্টার কম পুরনো হতে হবে)।
- Actions-এ পুরনো রানের "Re-run" বাটন চাপবেন না। নতুন রান দরকার হলে "Run workflow" চাপুন।
