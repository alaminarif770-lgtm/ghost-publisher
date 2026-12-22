# ghost-publisher

MONER BHOY ইউটিউব চ্যানেলের নতুন ভিডিও অটোমেটিক ফেসবুক পেজে আপলোড করে (ভিডিও, টাইটেল, ডেসক্রিপশন, থাম্বনেইল)।

## সেটআপ

### ১. GitHub Secrets
Repo → Settings → Secrets and variables → Actions → New repository secret

| Secret | কী দেবেন |
|---|---|
| `YT_CHANNEL_ID` | চ্যানেল ID (`UC...`)। YouTube Studio → Settings → Channel → Advanced settings |
| `FB_PAGE_ID` | ফেসবুক পেজের ID (পেজ → About → Page transparency) |
| `FB_PAGE_TOKEN` | Page Access Token (নিচে দেখুন) |
| `YT_COOKIES` | (ঐচ্ছিক) YouTube bot-check দেখালে cookies.txt এর পুরো লেখা |

**কখনো token বা cookies কোডে/ফাইলে লিখবেন না, repo পাবলিক।**

### ২. Facebook Page Token
1. developers.facebook.com → My Apps → Create App (Business type)
2. Graph API Explorer খুলে আপনার App সিলেক্ট করুন, User token নিন। Permission: `pages_show_list`, `pages_read_engagement`, `pages_manage_posts`, `publish_video`
3. সেই token দিয়ে Access Token Debugger/Tools থেকে **long-lived user token** বানান
4. `GET /me/accounts` কল করুন। তালিকায় আপনার পেজের `access_token` ও `id` পাবেন। এই Page token সাধারণত expire হয় না, এটাই `FB_PAGE_TOKEN`
5. App Development mode এ থাকলেও আপনি admin হিসেবে নিজের পেজে পোস্ট করতে পারবেন

### ৩. চালু করা
Actions ট্যাব → "Publish to Facebook" → Run workflow।
**প্রথমবার চালালে কিছু আপলোড হবে না**, শুধু বর্তমান ভিডিওগুলো "দেখা হয়েছে" হিসেবে চিহ্নিত হবে। এরপর থেকে নতুন ভিডিও এলেই (প্রতি ~২০ মিনিটে চেক) ফেসবুকে যাবে।

## নোট
- শুধু শেষ ৭২ ঘণ্টার নতুন ভিডিও আপলোড হয় (`MAX_AGE_HOURS` দিয়ে বদলানো যায়)
- ফেল করলে পরের রানে আবার চেষ্টা করবে এবং GitHub আপনাকে ইমেইল দেবে
- YouTube যদি "Sign in to confirm you're not a bot" দেখায়, `YT_COOKIES` secret যোগ করুন
এইটা হচ্ছে সেই ওয়েবসাইট যেটা দিয়ে অটোমেটিক অ্যাকশন চালানো হয় https://console.cron-job.org/jobs
