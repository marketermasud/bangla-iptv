# Bangla IPTV

ইন্ডিয়ান বাংলা ও বাংলাদেশি HD চ্যানেলের M3U প্লেলিস্ট। প্রতি ৬ ঘণ্টায় [iptv-org](https://github.com/iptv-org/iptv) থেকে নিজে থেকে আপডেট হয়।

প্লেয়ারে এই লিঙ্ক বসান:

```
https://raw.githubusercontent.com/marketermasud/bangla-iptv/main/bangla.m3u
```

- প্রতিটি চ্যানেল একবার করে, বাংলা বর্ণানুক্রমে সাজানো। HD থাকলে HD, না থাকলে SD।
- চ্যানেলের নিজস্ব সাইটের স্ট্রিম `official.json`-এ, বাংলা নাম `channels_bn.json`-এ।
- এখনই আপডেট করতে: **Actions → Update playlist → Run workflow**
- কোনো চ্যানেল বাদ দিতে: `config.json`-এর `skip_channels`-এ তার আইডি যোগ করুন।
- এখানে কোনো ভিডিও রাখা নেই, শুধু লিঙ্ক। পেইড চ্যানেল রাখা হয়নি।
