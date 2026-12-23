---
icon: material/newspaper-variant-outline
---

<!-- NOTE FOR SELF: Increment .github/state/latestnews.txt after you're done writing here or else nobody will get the bell indicator -->

# :material-newspaper-variant-outline: News

This page is the changelog for the latest news and updates about IntenseRP Next.

## December 23, 2026 - Update 2.9.8-rev1

A lot happened between the last news blog and today, but updates have been coming consistently. Google retired Argon 😢, released Neon and Helium, Z.ai released GLM-5.4, and recently Kimi released **K3.2 Flash**.

Haven't had the chance to test it yet (partly because it's always over capacity), but it'll be censored anyway so it doesn't really matter.

One of the most important things I did was update how model thinking blocks are handled, so now it uses the modern standard instead of the old `<think></think>` tags (reminds me of the good old days of DeepSeek V3).

We also merged community contributions from **@Axodique** for inline images/audio in Google AI Studio (PR #9) and opt-in XML tool calling behind an off-by-default **Enable Tool Calling** toggle (PR #8).

That's pretty much all — I also started a Ko-fi, btw.

Bye and thanks to everyone for using and contributing to IRN.

**TL;DR**:
- Added **Kimi K3.2 Flash** support for Moonshot (`k3d2-flash`, `k3-2-flash-*` API IDs, search control fix).
- Modernized thinking-block handling (replacing legacy `<think></think>` tags).
- Merged **PR #9** by @Axodique for inline images and audio in Google AI Studio (with hardened macro stripping and a 20 MB remote download cap).
- Merged **PR #8** by @Axodique for XML tool calling behind an off-by-default **Enable Tool Calling** toggle (**API Server** → **Request Controls**).

[Full Release Notes](https://github.com/Lemomation/irn/releases/tag/v2.9.8-rev1){ .md-button .md-button--primary }
[GitHub Repository](https://github.com/Lemomation/irn){ .md-button }

---

## November 13, 2026 - Update 2.9.7

Okay, so this update was actually one of the bigger ones, initially I just wanted to add support for Qwen 4 and dip out, but then, providers changed a few things so I had to fix it too.

To start, I added proper support for **Qwen 4 Max Preview** (`Qwen4-Max-Preview`). I didn't really get the time to test how good the model is for actual RP, but I'm sure we'll have a community consensus in a few days—not to mention, it's still in preview. Also at highest thinking, it thinks a lot, like *a lot*, so if you'll be using it, don't set it to highest thinking mode. We also fixed the auth transition bug where Qwen would briefly flicker the login page and get stuck.

We have also been seeing an influx of DeepSeek account bans for quite some time now; some people say it's just false positives. Even so, I added **Humanize Mouse Movements** to DeepSeek's flow, which does make the requests a bit slower, but is much harder to detect. We've also defaulted DeepSeek to **CDP Teeing** for smoother streaming.

Just last night Google released new models: **Gemini 4 Carbon** and **Gemini 4 Hydrogen** in Google AI Studio. Even though Argon was pretty good for RP, I have seen people say Hydrogen is better since it's much less dry. I added support for both (including Hydrogen's new `Extra High` thinking level), and I might make Hydrogen my daily driver, though again, I have yet to test them.

Finally, on the bad side, Z.ai also added usage limits to their web chat interface. To be fair, those limits are pretty lax, but it takes 1 credit for each new chat we open. So we can still use the GLM models, but much less than before. We added automatic dismissal for Z.ai's new walkthrough and promo popups so your sessions aren't blocked. I'll look into how these limits work; I don't think I'll be able to push a new update till next-to-next week (22–23 November).

Anyways, that's all for today. Bye everyone and thanks for using IRN!

**TL;DR**:
- Support for **Qwen 4 Max Preview** and session login fix.
- **Humanize Mouse Movements** and default **CDP Teeing** for DeepSeek.
- Support for **Gemini 4 Carbon** and **Gemini 4 Hydrogen** (with `Extra High` thinking level) in Google AI Studio.
- Auto-dismissal for Z.ai's new interface walkthrough popup.

[Full Release Notes](https://github.com/Lemomation/irn/releases/tag/v2.9.7){ .md-button .md-button--primary }
[GitHub Repository](https://github.com/Lemomation/irn){ .md-button }

---

## November 3, 2026 - Update 2.9.6

### Xiaomi MiMo: UltraSpeed Mode & Stream Engine Overhaul
Okay so today's update was meant to be a small one to add support for Xiaomi MiMo's ultraspeed chat mode, but it led to finding some outdated code and spending quite some time to fix it. Talking about the UltraSpeed mode, it gets 300–350 tokens/sec while thinking, and in output it easily reaches 700+ TPS (and even touches 1000+ TPS in some tests!).

- **MiMo-V2.6-Pro-Ultraspeed**: Added to the model dropdown (and request-level model IDs). It routes directly to MiMo Studio's dedicated `#/ultra` interface.
- **Provider URL & Stream Overhaul**: Found out the MiMo driver was using outdated endpoint URLs, which broke normal chat too. The completion interception URLs and SSE EventStream parser have been completely updated to match MiMo's latest API schema (`messageType: "assistant"` with `reasoningContent` and `content`). Forwarded assistant text and provider refusals now reach your client reliably, and thinking traces are properly enclosed in `<think>...</think>` tags when **Send Thinking** is enabled. (If anything doesn't work, feel free to open an issue!)
- **UI Language Detection**: Fixed language detection for accounts configured with system/auto language attributes.

*A quick note on MiMo's web UI*: MiMo has a fairly restrictive token limit, so heavy presets might hit limits, and it is heavily filtered/moderated—best used for clean/sterile tasks.

### Looking Ahead
I'm actually kind of really busy almost this entire month (November) so I'm worried I might not be able to push updates as a lot of new models are about to release this month, but I'll try to add support for all new models on weekends. The good news is that I'm free during winter, and I have some Quality of Life (QOL) updates planned for winter so that's good!

**TL;DR**:
- General support for MiMo models, including UltraSpeed (`MiMo-V2.6-Pro-Ultraspeed`).
- Complete stream engine and URL fix for Xiaomi MiMo.
- QOL updates planned for this winter.

[Full Release Notes](https://github.com/Lemomation/irn/releases/tag/v2.9.6){ .md-button .md-button--primary }
[Xiaomi MiMo Behavior](providers/mimo-behavior.md){ .md-button }
[GitHub Repository](https://github.com/Lemomation/irn){ .md-button }

---

## October 17, 2026 - Update 2.9.5

IntenseRP Next v2.9.5 is here!

### Google AI Studio: Gemini 4 Argon Support
Added support for Google AI Studio's newest model, **Gemini 4 Argon** (`gemini-4-argon` / `gemini-4-argon-low` / `gemini-4-argon-med` / `gemini-4-argon-high`).
You can use it if you have a Google Cloud billing account linked or an active Google AI Pro/Ultra subscription. It features adjustable thinking effort levels (`Low`, `Medium`, and `High`) and is accessible directly via the AI Studio provider picker or through the OpenAI-compatible endpoint.

### Active Fork Maintenance & Docs Migration
The original repository was archived by the original author. This repository (`Lemomation/irn`) is now an actively maintained fork with ongoing model additions, provider fixes, and feature updates.

As part of this transition:
- **Hosted Docs**: Documentation is now hosted on GitHub Pages at [https://lemomation.github.io/irn/](https://lemomation.github.io/irn/), complete with updated links and guides.
- **Issue Tracker & Discussions**: For bug reports, troubleshooting, or feature ideas, please use our [GitHub Issues](https://github.com/Lemomation/irn/issues).

[Full Release Notes](https://github.com/Lemomation/irn/releases/tag/v2.9.5){ .md-button .md-button--primary }
[Google AI Studio Behavior](providers/aistudio-behavior.md){ .md-button }
[GitHub Repository](https://github.com/Lemomation/irn){ .md-button }

---

## September 17, 2026 - Update 2.9.3

A provider-fix follow-up with **Kimi K2.8** as its own picker model, **DeepSeek's new radio picker**, and a **GLM Chat** modal-overlay fix.

**Kimi (Moonshot):** Kimi introduced a new **K2.8** model that is a separate entry in the web picker (a tier-gated preview on some accounts) - not a rename of the classic Instant model. IntenseRP now treats it as its own model: `Instant` always selects the **Instant** entry and K2.8 always selects the **K2.8** entry (also matched via `K2.8 Preview` / `Kimi K2.8` labels), and K2.8 appears in the Model dropdown. With Universal Model Names enabled it exposes `k2-8-auto` / `k2-8-chat` / `k2-8-reasoner` API model IDs just like the other Kimi families.

**DeepSeek:** DeepSeek is rolling out a new radio-style model type picker, and its `data-model-type` value for the fast/default ("Instant") option varies between rollouts. IntenseRP now matches the Instant option across those values (`default`, `instant`, `instant-v3`) on both the new radio picker and the legacy inline picker.

**GLM Chat:** z.ai's app can now render a dialog modal overlay (`data-dialog-overlay`) on top of the sidebar after startup; that overlay was intercepting clicks on the **New Chat** button. IntenseRP dismisses dialog-style overlays (Escape-key and close-button cleanup) before clicking New Chat, and **GLM-5.3-Flash** joins the GLM model list.

[GLM Behavior](providers/glm-behavior.md){ .md-button }
[GLM Quirks](advanced/glm-quirks.md){ .md-button }
[Moonshot Behavior](providers/moonshot-behavior.md){ .md-button }

---

## August 22, 2026 - Update 2.9.2

This release is a big catch-up for two providers whose web apps moved under our feet: **GLM Chat (z.ai)** and **Moonshot Kimi (kimi.ai)**.

**GLM Chat works again** after z.ai moved its completion endpoint - IntenseRP now accepts both the old and new paths - and **GLM-5.3** is supported and selected by default, including its Deep Think effort menu (`glm-5-3-auto` / `glm-5-3-reasoner` / `glm-5-3-chat` API model IDs). GLM failures are honest now: structured refusals (`SENSITIVE`, `RISK_CONTROL_BLOCKED`, CAPTCHA codes, generic errors) are logged with their codes and forwarded to your client as proper error events, with a desktop notification when a FeiLin CAPTCHA needs solving in the browser window. Metadata-only "silent refusals" are reported as probable shadow censorship instead of masquerading as success, and CDP Teeing recovers fast-failing response bodies automatically instead of losing them.

**Kimi moved international accounts to kimi.ai**, so IntenseRP follows along: new sessions start on kimi.ai, a **Kimi Site Region** switch covers accounts on either domain, and the model picker gained real support for the K3 generation with label-tolerant matching. With Universal Model Names enabled, Kimi now exposes split API model IDs just like GLM: `kimi-k3-auto`, `kimi-k3-chat`, `kimi-k3-reasoner`, plus `instant-*` and `kimi-k3-swarm-*` variants, alongside the classic `moonshot-auto/chat/reasoner`. The `-reasoner` suffix forwards reasoning where the model produces it; `-chat` strips it.

Kimi's aggressive rate limiting ("Too many people are chatting with Kimi right now") is detected from stream content and HTTP 429/503 responses and surfaced as an at-capacity error to your client instead of silence. The removed Search toolkit menu is handled through Kimi's new Offline Mode switch where present, and skipped cleanly on models that don't render it.

Smaller goodies across both providers: FeiLin's console-wiping anti-debug trick is neutralized so DevTools logs survive challenges, CAPTCHA resource loading is observed and logged, UI reads use bounded timeouts so provider stalls can't freeze requests, and the API worker closes driver generators deterministically (no more `GeneratorExit` noise on retries).

[GLM Behavior](providers/glm-behavior.md){ .md-button }
[GLM Quirks](advanced/glm-quirks.md){ .md-button }
[Moonshot Behavior](providers/moonshot-behavior.md){ .md-button }

---

## July 4, 2026 - Update 2.9.0

IntenseRP Next v2.9.0 is here, and this one is a little special: **IntenseRP Next is turning 1 year old this July**!!! 🎆🎆🎆✨✨✨

Thank you so much to everyone who has used it, reported weird provider breakages, suggested ideas, shared feedback, or just quietly kept the thing running in your own setup. This project would be a much lonelier pile of browser automation without you.

The headline feature is **Xiaomi MiMo support**. MiMo joins the provider list with model selection, thinking output filtering, token usage, prompt-file uploads, chat reuse, Xiaomi account login, and provider-specific proxy settings for regions where MiMo refuses to load. It's still region-dependent and a bit beta-ish, but it is now usable through IntenseRP's normal OpenAI-compatible API.

This update also adds **Dry Run Mode**, a new API debugging workflow that starts the server without launching a provider browser and shows exactly what your client sent plus what IntenseRP's formatting pipeline produced. On the runtime side, **CDP Teeing** is now available across more drivers, browser proxy/viewport controls are better, backups/imports are safer, and the updater has received more polish.

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.9.0-update){ .md-button .md-button--primary }
[Xiaomi MiMo Behavior](providers/mimo-behavior.md){ .md-button }
[Dry Run Mode](features/network-api.md#dry-run-mode){ .md-button }

---

## June 12, 2026 - Update 2.8.8

IntenseRP Next v2.8.8 is a smaller release with two very practical wins: **Google AI Studio is back**, and **Providers in Parallel is no longer tucked Experimental**.

AI Studio is selectable again thanks to the new default **Humanize Mouse Movements** reliability mode. It is slower on purpose, because AI Studio really did not enjoy the instant-move / instant-click treatment, but it makes browser sends much more reliable.

Providers in Parallel now lives under **Browser & Runtime**, and it can do more than keep extra provider lanes warm. Depending on the mode you choose, different provider lanes can answer queued API requests at the same time, and startup can launch active lanes concurrently. If that startup burst is too heavy, batching is there too (still speeds things up, but with more breathing room).

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.8.8-patch){ .md-button .md-button--primary }
[Google AI Studio Behavior](providers/aistudio-behavior.md){ .md-button }
[Providers in Parallel](runtime/providers-in-parallel.md){ .md-button }

---

## June 1, 2026 - Update 2.8.6

IntenseRP Next v2.8.6 is mostly a follow-up to the 2.8.5 provider work, but the headline is simple: **HuggingChat support is finally here**.

If DeepSeek has been giving you trouble lately, HuggingChat gives you another account-backed provider lane and broader access to some models exposed through `huggingface.co/chat`. It includes real model selection, inference provider hints, Thinking Effort, Exa search, prompt uploads, chat reuse, and account rotation.

That said, it's still not a magic solution. HuggingChat is still an early integration that depends on the web UI, and its monthly credits are a little tiny. The [HuggingChat Behavior docs](providers/huggingchat-behavior.md) cover the main things, credit limits, and account rotation setup.

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.8.6-patch){ .md-button .md-button--primary }
[HuggingChat Feedback](https://forms.gle/J7MVdcnorEPE249v8){ .md-button }

---

## April 29, 2026 - Update 2.8.0

IntenseRP Next v2.8.0 is here, and the headline is **Perplexity support**. It works with both free and paid accounts, can stream answer text through the normal OpenAI-compatible API, and includes Perplexity-specific settings for model selection, Thinking, Search, and text-file prompt uploads where the account allows them.

This integration exists thanks to [Yurushia](https://github.com/twgok123), who helped with Perplexity testing during development. Huge thank you to them for making this one possible!!!

This release also includes some recent power-user and maintenance work: Full Parallelization for provider lanes, selective provider restarts when switching loadouts, AI Studio CAARS options, backup/import polish, and a more maintainable Remote Control frontend.

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.8.0-update){ .md-button .md-button--primary }
[Suggest New Features](./vote-for-new-stuff.md){ .md-button }
[Perplexity Behavior](providers/perplexity-behavior.md){ .md-button }

---

## March 28, 2026 - Update 2.6.3

IntenseRP Next v2.6.3 is mostly a quality-of-life update, and the biggest visible change is the **Settings redesign**. The whole thing is meant to feel cleaner, easier to read, and a lot more intuitive to move around in.

This update also brings **Providers in Parallel**, which can keep multiple provider browsers alive at once so different providers can work side by side, plus **Loadouts**, a validated `loadouts.json` system for people who would rather manage formatting and provider behavior through a file and quickly jump between presets instead of clicking through the UI every time.

GLM also gets **GLM-5-Turbo** as a selectable real model option under **Provider Behavior -> GLM Chat -> Model**, alongside the existing GLM model choices.

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.6.3-patch){ .md-button .md-button--primary }
[Suggest New Features](./vote-for-new-stuff.md){ .md-button }

---

## March 20, 2026 - Project Direction Survey

IntenseRP Next opened a community survey to collect feedback about future direction and maintenance preferences.



## March 19, 2026 - Update 2.6.1

IntenseRP Next v2.6.1 is here with two small but useful upgrades.

Moonshot now supports an experimental **Auto Login** flow for its Google popup, so IntenseRP can try to fill the sign-in steps for you before falling back to manual completion if Google decides to be Google.

Multi-Slot Cache is also now available on every current driver except **Google AI Studio**, which means **DeepSeek**, **GLM Chat**, **Moonshot**, and **QwenLM** can now look through older cached chats instead of only remembering the latest one. This is especially useful if you swipe a lot. More about that in the [Multi-Slot Cache docs page](features/multi-slot-cache.md).

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.6.1-patch){ .md-button .md-button--primary }
[Suggest New Features](https://forms.gle/cRGEoTNKxUrjKRJ2A){ .md-button }

---

## 🎉 March 14, 2026 - Update 2.6.0

IntenseRP Next v2.6.0 is out, and the big headline is **Google AI Studio support**. It already includes streaming, Google login handling, model switching, and sampling controls, but it is still a bit beta-ish for now, so please poke it gently and let me know if something feels off.

This update also brings some nice extra polish: Moonshot now gets RP-friendly auto-adjustments just like Qwen, the Settings window loads much faster, mini help buttons were added around settings, the console got its own search, and there is a new v1-style multiline XML-like formatting preset too.

[Full Release Notes](https://github.com/LyubomirT/intense-rp-next/releases/tag/v2.6.0-update){ .md-button .md-button--primary }
[Suggest New Features](https://forms.gle/JCe8FQ27mPgdEGes7){ .md-button }

---

## March 10, 2026 - News / Changelog is open

Welcome to the new News and Changelog page! :material-newspaper:

I've set up this place to keep everyone updated on the latest developments, features, and improvements in IntenseRP Next. Whenever there's a new update or important news, you'll find it here first. Make sure to check back regularly to stay in the loop with all the changes coming your way!
