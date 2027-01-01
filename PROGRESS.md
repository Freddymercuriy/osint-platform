# PROGRESS — Bajarilgan ishlar jurnali

> Bu fayl har sessiyada ishni tez davom ettirish uchun. Yangi sessiya boshlanganda **avval shu faylni o'qing**, so'ng `docs/tasks.md` ni ko'ring.

## Hozirgi holat

**Bosqich:** v2 yangilanishi tugadi (Bosqich 0–9) — tarmoq `feat/v2-upgrade` (`main` ga merge qilinmagan; v1 — `main` da).
GitHub'da **default branch — `feat/v2-upgrade`** (2026-11-16, foydalanuvchi talabi bilan; `main` o'zgarmagan). Spetsifikatsiya: [`docs/upgrade-v2-spec.md`](docs/upgrade-v2-spec.md).
Yon tarmoqlar: `feat/telegram-channel` (kanal, tugamagan), **`feat/remove-checks`** (tekshiruvlar bo'limi olib tashlandi — pastda).
**Oxirgi yangilanish:** 2027-01-01

## ▶️ DAVOM ETISH UCHUN

### LLM-filtr yumshatildi (2027-01-01)
- Egasi: *"llm ni yumshat"*. Oxirgi 14 kunda kanal uchun 135 post chiqdi, 106 takror, 66 LLM-filtr tashlagan. 66 ning
  ko'pi haqiqiy yangilik edi. Sabablar:
  - tarjimasi kechikkan post asl tilda, xulosasiz va "Tarjima hali tayyor emas" izohi bilan keladi, LLM uni
    "placeholder, mazmuni yo'q" deb tashlardi (~20 ta, masalan "Хакеры атаковали банковскую систему…");
  - "iqtisodiy / siyosiy yangilik" deb tashlash (Tojikiston banklariga kiberhujum, €220 mln o'g'irlik);
  - promptdagi "boshqalar ham yozgan bo'lsa ballni tushir" qoidasi ("duplicate copy") — takrorlar `stories.py` da.
- `llm_filter.py`: yangi `SYSTEM` — mavzu sinovi postning o'z sarlavhasi/xulosasi bo'yicha (ro'yxat: hujum, buzish,
  sizib chiqish va shaxsiy ma'lumot oshkorligi, firibgarlik, kiberjinoyat ishlari, qonun/strategiya/statistika va
  h.k.), qisqa / tasdiqlanmagan / "iqtisod" ko'rinishidagi / boshqalar yozgan bo'lsa ham KEEP; sarlavhaning o'zi
  yetarli; tarjima tayyor emasligi normal; kanal sarlavhasi, kategoriya, heshteglar mavzu belgisi emas; shubha bo'lsa —
  KEEP. DROP: siyosat, iqtisod, soliq, sport, madaniyat, bayram, xarid, reklama, chat gaplari, ma'lumotnoma ro'yxatlar.
  `_build_prompt`: `Translated: yes|no …` qatori, bo'sh xulosa — "(none — judge by the title)".
- Tekshiruv (jonli Ollama qwen3.5:9b, oxirgi 14 kun qayta baholandi): tashlanganlar 66 → 20 (46 tasi endi o'tadi),
  chiqqanlardan namuna 41/41 — o'tadi. Axlat tashlanishda davom etadi (futbol, yolka, MDH ro'yxati, bot sovg'asi,
  video/kurs reklamasi). Chegaradagi 4–5 tasi o'tib ketadi (Senat majlisi — kun tartibida kiberxavfsizlik qonuni,
  5G soliq imtiyozi, "Yil AI" yakuni, yopiq chat reklamasi). Testlar: `test_llm_filter.py` (+2), publisher — o'tdi.
  Qayta baholash skripti: skill `osint-platform` → `scripts/llm_replay.py`.

### Yashirin manbali postlar qo'lda tasdiqlanmaydi (2027-01-01)
- Egasi DarkForums'dagi "Kazakhstan Database" (2,38 mln yozuv, 2026-12-31) kanalga chiqmaganini so'radi. Sabab: hodisa
  06:07 da yig'ilgan, post tayyorlangan, lekin `auto` kanalda ham yagona manbasi yashirin kanal bo'lgan post
  `awaiting_approval` bo'lardi, tasdiqlash oqimi (review chat) esa yozilmagan — 8 ta post abadiy qotib qolgan edi.
  Yangilik kanalga faqat @dailydarkweb orqali 07:17 da chiqqan.
- Egasi: *"ularni avtomatik qil, olib tashla qo'lda tasdiqlashni"*. `planner.py`: `awaiting_approval` — faqat `review`
  rejimida; `auto` kanalda yashirin manbali post ham darhol navbatga (matnda "yashirin kanaldagi da'vo, tasdiqlanmagan"
  belgisi va LLM filtri qoladi, reytingdagi `underground_only` −10 ham).
- Migratsiya **`0036_underground_auto`**: `auto` kanallarda qotib qolganlari — 6 soatdan eskisi `expired / stale`,
  qolgani `queued`. Jonli bazaga qo'llandi: 8 ta (2026-12-11 … 12-31) → `expired` (eskirgan, spam/buyruqlar ham bor edi).
- Testlar: `test_underground_only_goes_out_automatically_and_cap_applies`, `test_review_mode_still_waits_for_approval`,
  `test_migration_0036_releases_stuck_underground_posts`; publisher + migratsiya testlari (82) — o'tdi.
- Egasi: *"undan oldin kelgan habarlarni ham chiqar"*. Sender 6 soatdan eski postni qo'lda tasdiqlangan bo'lsa ham
  `expired` qilardi (CLI `approve` ham eski postni chiqara olmasdi) — `sender._human_approved`: `approved_at` bor post
  (va uning `followup` i) eskirmaydi; test `test_sender_sends_old_alert_approved_by_a_human`. 8 ta eskidan 3 tasi
  `channel.py approve` bilan chiqarildi (2027-01-01 13:12, xabar 459–461): CMB Bank (UZ), IDENTITYPS (UZ),
  Id KYRGYZSTAN FREE (KG). Qolgan 5 tasi (2 ta `/s evisa…` bot buyrug'i, "БАЗУКА🔥" reklamasi, BF Chat'dagi gap,
  @dailydarkweb orqali chiqqan "Kazakhstan Database" takrori) avval ushlab qolindi; egasi *"hammasini chiqar"* dedi —
  13:15 da chiqarildi (xabar 462–466). 8 tasi ham kanalda.
- Eslatma: loyiha papkasi endi **`/media/ubuntu/D1/osint`** (disk `D1` ga ulangan; `/media/ubuntu/D/osint/backend` —
  docker yaratgan bo'sh root papka). Frontend konteyneri hali 2026-12-09 obrazida (12-dekabr UI tuzatishlari
  joylanmagan).

### PwnForums: mavzuning birinchi postidan qisqa parcha (`post_excerpt`) (2026-12-29)
- Egasi *"pwn forumdan … u quygan narsani faqat nomini emas yozgan narsasini ham qisqacha chiqarsin"* dedi — mavzu
  sarlavhasi bilan birga muallif yozgan matndan qisqa parcha ham ko'rinsin. Egasi tanladi: **barcha yangi mavzular** +
  **~280 belgi**.
- `onion_feed`: yangi `config.post_excerpt` (bool, default false) va `excerpt_chars` (0..1000, default 280). Yoqilsa,
  dedup'dan keyin har YANGI mavzuning `url` sahifasi ochiladi (`parse_thread_body`: birinchi `.post_body`, iqtibos /
  `blockquote` / kod bloki / imzo / tahrir izohi tashlanadi, `excerpt_chars` belgiga kesiladi) → `summary` ga yoziladi
  (`extra["excerpt"]` ham). Metadata (`site · section`) faqat matn olinmaganda qoladi.
- Har parcha — qo'shimcha so'rov, `max_requests_per_day` ga hisoblanadi; limit tugasa qolgan matnlar matnsiz qoladi
  (xato emas). Blok belgisida (403/429/`_pf_verify` qayta chiqsa) ortiq mavzu ochilmaydi, yig'ilgan metadata saqlanadi.
  **Doxes / shaxsiy bo'lim mavzulari hech qachon ochilmaydi** (index parser ularni allaqachon tashlaydi + ichki himoya).
  "Sinash" (dry-run) da ko'pi bilan 3 mavzu. `pf_entry` cookie qayta ishlatiladi (darvoza har safar yechilmaydi).
- Migratsiya `0034_pwnforums_post_excerpt`: "PwnForums (Tor)" manbasida `post_excerpt=true`, `excerpt_chars=280`.
  Boshqa onion manbalarida (DarkForums) default off — xatti-harakati o'zgarmaydi.
- Testlar: `test_connector_onion_feed.py` (+5: `parse_thread_body`, parcha olinishi, kunlik limit, default off, config
  validatsiya; `onion_thread_mybb.html` fixture). To'liq set — o'tdi.
- **Jonli tekshiruv (egasi "hozir yig'ib ko'r" dedi): parcha CHIQMADI.** `run_source(124)` — 1 yangi mavzu (CarGurus),
  lekin `summary` metadata bo'lib qoldi. Sabab: PwnForums mavzu sahifasini (`Thread-…`) mehmonga **HTTP 403** qaytaradi
  — *"You are not logged in or registered. Please login"*. Ya'ni post matni faqat login qilgan foydalanuvchiga ochiq,
  platforma esa login/akkaunt ishlatmaydi (qat'iy qoida). Kod to'g'ri ishladi: 403 ni ko'rib xatosiz to'xtadi, metadata
  saqlandi; faqat 1 behuda 403 so'rov. Xulosa: PwnForums'da parcha **jismonan olinmaydi**.
- Migratsiya `0035_pwnforums_excerpt_off`: PwnForums'da `post_excerpt` o'chirildi (behuda 403 / probing xavfi yo'q).
  `onion_feed` dagi `post_excerpt` xususiyati va testlari kodda QOLDI — login talab qilmaydigan, mavzu sahifalari
  mehmonga ochiq forumlar uchun ishlaydi (hozircha bunday manba yo'q). Jonli bazaga 0034+0035 qo'llandi.

### PwnForums: `_pf_verify` ALTCHA darvozasi yechiladi + `mybb_index` (2026-12-28)
- Egasi PwnForums onion manzilini (`pwnfrm…onion`) qo'shishni so'radi: sayt mehmonga `Verify Humanity` ALTCHA v2
  proof-of-work darvozasini (`/_pf_verify/…`) ko'rsatadi, RSS (`misc.php?action=syndication`) esa mehmon uchun 403.
- Yangi `services/connectors/pf_verify.py`: darvoza sahifasini taniydi (`is_pf_verify_page`) va yechadi — challenge
  (`PBKDF2/SHA-256`, cost 5000, nonce, salt, keyLength 32, keyPrefix 16 b) → `counter` (nonce + uint32_be) parallel
  qidiriladi (ThreadPool, hashlib GIL'siz) → `POST /_pf_verify/verify` → `pf_entry` cookie (Max-Age 28800) Tor
  mijozining cookie savatida qoladi. Login / akkaunt yo'q. 429 → `RateLimited`, boshqa xato → `ConnectorError`/blocked.
- `http.py`: `_CHALLENGE_MARKERS` ga `_pf_verify/`, `altcha-widget` (boshqa ulagichlar uchun — to'siq).
- `onion_feed`: darvoza chiqsa `pass_verify` → so'rov qaytariladi (cookie bilan); lenta o'rniga MyBB bosh sahifasi
  bo'lsa `parse_mybb_index` — `Latest Posts` (`.latestposts .lp-item`) + `td.forums__last-post` qatorlari: sarlavha,
  havola (`?action=lastpost` tashlanadi), `span[title]` sanasi (UTC), muallif, bo'lim nomi (`a.forums__forum-name`),
  teg (`span[class]` — "DATABASE" kabi). Doxes bo'limi va boshqa xost havolalari olinmaydi.
- `onion_discover`: darvoza chiqsa yechib probe qaytariladi; MyBB 403 "Board Message" (mehmonga ruxsat yo'q) —
  `onion_blocked` emas → bosh sahifa tekshiriladi → `Discovery(engine="mybb_index", feed_url=base, samples=3)`.
  Admin "Onion havola" dialogi `feed_url` orqali manba qo'shadi (UI o'zgarmadi). `admin_onion.NOTES` yangilandi.
- Jonli: discover 85 s → `mybb_index`, "PwnForums"; manba **id=124 "PwnForums (Tor)"** yaratildi (`feed_url` = bosh sahifa,
  `site=PwnForums`) → scheduler 1-yugurish: `ok`, 62 yozuv (62 yangi), 2-yugurish: 3 yangi (o'sha paytda chiqqan
  mavzular), `pf_entry` cookie qayta ishlatildi (darvoza qayta yechilmadi). Doxes yozuvi yo'q.
- Testlar: `test_pf_verify.py` (9) + `test_connector_onion_feed.py` (+3, `onion_index_mybb.html` fixture) +
  `test_onion_discover.py` (+2). To'liq `pytest` — hammasi o'tdi.
- Eslatma: mehmonga faqat bosh sahifa ochiq (mavzu sahifalari 403) — post matni olinmaydi, faqat sarlavha/bo'lim/
  muallif/vaqt; `interval_seconds` (3600) va `max_requests_per_day` (80) o'zgartirilishi mumkin.

### Onion havolani oson qo'shish (2026-12-28)
- Egasi yangi .onion havola berdi va *"onion linklarni ham qo'shishni osonroq qilib qo'y"* dedi. Berilgan manzil
  (`darkfox…onion`) tekshirildi — jonli bazadagi "DarkForums (Tor)" manbasining **aynan o'sha manzili** (`0024`), shuning
  uchun qayta qo'shilmadi. Ilgari yangi onion forum qo'shish uchun admin qo'lda `config.feeds` JSON yozishi kerak edi.
- Yangi: admin → Manbalar → **"Onion havola"**. Havola qo'yiladi, platforma forumni taniydi va kerakli bo'limlarni
  o'zi belgilaydi; admin "Qo'shish" ni bosadi. JSON yozilmaydi.
- Backend (`services/connectors/onion_discover.py`, `api/admin_onion.py`, 3 endpoint `POST /api/admin/onion/*`):
  - **discover**: Tor orqali (umumiy mijoz, xost navbati va pauza saqlanadi) lentani qidiradi — qo'yilgan havola →
    MyBB `misc.php?action=syndication` → XenForo → phpBB → `feed/`; ko'pi bilan 4 so'rov, redirect'ga ergashmaydi.
    MyBB bo'lim ro'yxati o'qiladi, kiber bo'limlar oldindan belgilanadi, Doxes (shaxsiy ma'lumot) taqiqlanadi
    (`allowed: false`). Login / CAPTCHA / 403 / 429 — darhol to'xtaydi, chetlab o'tilmaydi.
  - Manzil allaqachon ulangan bo'lsa (`same_address`) — tarmoqqa chiqmasdan aytadi. Xuddi shu nomli forum boshqa
    manzilda ulangan bo'lsa (`same_site`) — manzil o'zgargani taxmin qilinib, bitta tugma bilan **ko'chirish**
    taklif qilinadi (lentalar yangi xostga o'tadi, ko'rilgan mavzular `state.seen` saqlanadi — eskilari qayta
    yig'ilmaydi).
  - Yaratilgan manba DarkForums seed'i (`0024/0025`) bilan bir xil: `global`, `underground`, 6 soatlik interval,
    kunlik 80 so'rov, kategoriya bo'yicha lentalar (leak har yig'ishda, credentials/sotuv 2 soat, hacking 12 soat).
- Frontend (`components/admin/sources/OnionDialog.tsx`): tekshirish, uch holat (yangi forum / `same_address` /
  `same_site`), bo'lim tanlash (tavsiyalar yuqorida, qolgani yig'ilgan), xato. `onion_feed` endi JSON o'rniga shu
  dialog bilan qo'shiladi (`config_fields = ("site",)`; `feeds` — JSON'da).
- Tekshiruv: backend `pytest` — `test_onion_discover.py` (73) + butun to'plam **787 passed, 0 failed**; frontend
  `tsc` + i18n (933 × 4) toza. **Ajratilgan muhitda (vaqtinchalik baza, alohida 8011/3011, jonli bazaga tegilmadi)
  haqiqiy DarkForums'da Tor orqali jonli sinaldi:** discover 83 bo'lim (aynan 12 tasi to'g'ri tanlandi, Doxes
  taqiqlandi), yaratilgan manba 74 mavzu yig'di, `same_address` / `same_site` / ko'chirish / xato havola — brauzerda
  (desktop va 380 px) konsol xatosisiz, yon skrollsiz.
- **Jonli bazada hali yo'q:** yangi kod backend qayta ishga tushganda kuchga kiradi (`docker compose restart backend`).

### "Blocked" manbalar: sts.kz va KZ-CERT ishga tushirildi (2026-12-28)
- Egasi: *"blocked qilingan saytlarni ham to'g'irla"*. Bazada ikkita `blocked` manba bor edi — ikkalasi 2026-11-14 dan o'chiq:
  - **sts.kz** — endi platformaning oddiy so'roviga ochiq (captcha chiqmadi). Eski selektorlar sanani topmasdi — to'g'rilandi:
    `html_list`, 6 soatda bitta so'rov, 19 ta yozuv sana va matni bilan.
  - **KZ-CERT** — 403 endi yo'q, lekin cert.gov.kz faqat JavaScript bilan to'ladi, lentasi va sitemap'i yo'q. Hujjatlanmagan ichki JSON
    ishlatilmadi (spetsifikatsiya: faqat ochiq sahifa, lenta, rasmiy API) — `google_news`, `site:cert.gov.kz when:14d`.
- Migratsiya **`0032_kz_official_sources`**: ikkala manba yoqiladi (faqat hali `blocked` + o'chiq bo'lsa; admin o'zgartirgan yozuvga
  tegilmaydi), birinchi yig'ish — baseline. "Google News: KZ-CERT / STS" so'rovidagi noto'g'ri tashkilot nomi ham tuzatildi
  ("Служба технической безопасности" → "Государственная техническая служба").
- `html_list`: bitta ham yozuv topilmasa — xato. Ilgari 200 li captcha yoki o'zgargan sahifa jim "ok, 0 ta yozuv" bo'lardi; endi
  captcha → `blocked`, tuzilma o'zgargan → `degraded`. `http.py` — "firewall captcha" belgisi.
- `google_news`: `config.skip_titles` — Google maqola sarlavhasi o'rniga sayt nomini qo'ygan yozuvlar tashlanadi (KZ-CERT da
  60 kunda ko'rilgan 14 tadan 9 tasi shunday edi, 22-dekabrdan keyingi 4 tasi — to'g'ri sarlavhali; qamrov to'liq emas). `-intitle:"…"` operatori Google News RSS'da ishlamaydi (0 natija).
- Testlar: `test_kz_official_sources.py` (+10); 7 ta mutatsiya tutildi, nazorat nusxasi o'tdi. To'liq `pytest`: 711 ta — 710 o'tdi,
  1 tasi (`test_collector_status`) eski `blocked == 2` holatini kutardi, moslandi va o'tdi. Yangi sozlamalar jonli saytlarda bazaga
  yozmasdan sinaldi: sts.kz — 19 yozuv, KZ-CERT — 4 ta ogohlantirish (22–24-dekabr).
- **Kutilmoqda:** `docker compose restart backend` — 0032 va yangi kod shunda kuchga kiradi (0032 jonli bazaga qo'lda qo'llanmagan:
  eski kod `skip_titles` ni bilmaydi).
- Google News orqali o'qiladigan saytlar bittadan so'rov bilan tekshirildi (2026-12-28): **o'z lentasi yana ochiq** — Daryo.uz, Kursiv.media
  (KZ), BleepingComputer, The Cyber Express; **hali 403** — CyberNews, Turkmenportal. Hammasi `ok` ishlayapti, shuning uchun
  ko'chirilmadi — egasi xohlasa, to'g'ridan-to'g'ri RSS'ga qaytarish mumkin (yana yopilib qolishi mumkin).

### "Degraded" manbalar: sabablari va tuzatish (2026-12-28)
- Egasi: *"degraded dagi muammolarni to'g'irla"*. 11 ta "degraded" manba, uch xil sabab (`source_runs` bo'yicha o'lchandi):
  1. **Hostdagi DNS uzilishlari** (Gazeta.uz, Spot.uz, UZCERT, Xakep, SecurityLab ...): xatolarning 93% i soatning
     :00 / :20 / :40 daqiqasida. Shu payt hostdagi boshqa loyihaning cron ishi (200 parallel ulanish) ishlaydi, asosiy DNS
     qotadi, `systemd-resolved` esa tarmoq profilidagi **xato yozilgan ikkinchi DNS** ga o'tadi (javob bermaydi). Uzilish
     ~30 s (95% — ≤ 57 s), manba esa keyingi yig'ishgacha (~12 daq) "degraded" bo'lib turardi.
  2. **Mintaqa filtri ichida bo'lgan ulagichlar** (RansomLook, OTX): lenta har kuni yangilanadi, lekin oxirgi Markaziy Osiyo
     elementi 14 kundan eski — "eskirgan lenta" deb hisoblanardi.
  3. **Kam yozadigan saytlar** (Bitdefender Labs — 66 kungacha, KG-CERT — 301 kungacha tanaffus): 14 kun ularga mos emas.
- Tuzatildi:
  - `scheduler.run_source`: "ok" manbaning bitta o'tkinchi xatosi (`is_transient`: DNS, ulanish, timeout, 5xx, buzuq javob)
    holatni o'zgartirmaydi va `consecutive_failures` ga qo'shilmaydi; xato tarixda qoladi, 60–90 s dan keyin
    (`RECHECK_DELAY`) qayta tekshiriladi. Yana xato — avvalgi qoidalar (degraded → degraded → down, backoff intervaldan).
    403 / 429 / kalit / 4xx — avvalgidek darhol. "Oxirgi 10 tadan 3 xato" qoidasi saqlangan. Asos: 2026-12-13…28 dagi tarmoq
    xatolari seriyalarining 97% i (1195 / 1229) bitta xatodan iborat edi.
  - `FetchResult.newest` (yangi): RansomLook, ransomware.live v2, OTX, URLhaus, ThreatFox butun lentaning (filtrdan
    oldingi) eng yangi sanasini beradi. ransomware.live PRO va Cloudflare Radar faqat mintaqani so'raydi — `stale_check = False`.
  - Migratsiya **`0031_slow_feed_thresholds`**: `stale_after_days` — Bitdefender Labs 90, KG-CERT 365 (admin qiymati
    bo'lsa tegilmaydi).
- Testlar: +10 funksiya (parametrlar bilan); 9 ta mutatsiya (tuzatish olib tashlangan nusxa) mos testlar bilan tutildi,
  o'zgartirilmagan nazorat nusxasi o'tdi. To'liq `pytest`: 701 ta, hammasi o'tdi. Yangi kod jonli API'larda bazaga yozmasdan
  sinaldi: RansomLook va OTX → `ok`.
- SANS ISC va DarkForums — haqiqiy vaqtinchalik nosozlik (522 / timeout; Tor 275 s), keyingi yurishlarda o'zi tiklanadi.
- **Kutilmoqda (egasi):** `docker compose restart backend` (yangi scheduler / ulagich kodi); hostdagi ikkinchi DNS manzilini
  to'g'rilash; abuse.ch uchun yangi `ABUSECH_AUTH_KEY` (URLhaus, ThreatFox — `auth_missing`); `down` bo'lgan ikki Telegram
  manbasi (72, 104) — akkaunt bu chatlarga a'zo emas: qayta qo'shilish yoki manbani o'chirish.

### Platforma tekshiruvi va tuzatishlar (2026-12-12, kechqurun)
- Egasi: *"osint platformni tekshir va kamchiliklarni bartaraf et"*. Tekshirildi: konteynerlar, backend logi (3 soat),
  manbalar sog'lig'i (bazadan), to'liq `pytest`, frontend `tsc` / i18n / kontrast, UI (brauzerda, alohida QA o'tishi).
- **Tarjima butunlay ishlamas edi:** DeepCore servisi API'ni `/v1/*` ga ko'chirgan va Bearer token talab qiladi
  (`/translate/batch`, `GET /model` → 404; 3 soatda ~2 600 ogohlantirish, 7 884 qator `failed`). Klient
  (`services/i18n/translator.py`) v1 ga o'tkazildi: `POST /v1/translate/batch` → `translations: [...]`,
  `Authorization: Bearer <TRANSLATE_API_TOKEN>` (yangi sozlama, `core/config.py`, `.env.example`; `backend/.env` ga bo'sh
  qator qo'shildi). `GET /model` so'rovi olib tashlandi (v1 da yo'q) — bo'lak chegarasi klientda (512 token).
  Token bo'sh — `configured=false`: navbat servisga umuman murojaat qilmaydi (log toza), hodisalar asl tilda. 401/403 —
  `AuthMissing` (qayta urinilmaydi, worker 1 soat tanaffus, admin panelda "token rad etildi"). Admin → Tizim → Tarjima
  matnlari (4 til) `TRANSLATE_API_TOKEN` ni ko'rsatadi. **Token kutilmoqda** — egasi `backend/.env` ga yozadi, keyin
  `docker compose up -d backend` (env_file o'zgargani uchun konteyner qayta yaratiladi) va admin → Tarjima →
  "Xatolarni qayta urinish" (yoki 6 soat ichida o'zi qayta navbatga).
- **abuse.ch URLhaus / ThreatFox:** kalit rad etilgan — API `403 {"query_status": "unknown_auth_key"}` (host va
  konteynerdan tekshirildi). Endi bu `blocked` emas, `auth_missing` + "https://auth.abuse.ch/ dan yangi Auth-Key oling"
  (`connectors/abusech.py::_send`). Kalitsiz 403 — avvalgidek `blocked`. **Yangi kalit kerak** (`ABUSECH_AUTH_KEY`).
- **Kursiv.media (KZ):** 2026-12-11 dan `/feed/` RSS o'rniga JS proof-of-work tekshiruvi (`__js_p_`, `get_jhash`; 200
  text/html) — manba `down` (SAXParseException) edi. Chetlab o'tilmaydi: migratsiya **`0028_kursiv_google_news`** —
  `google_news` (`site:kz.kursiv.media when:7d`, 1800 s), saytga so'rov yo'q (0026 dagi Daryo kabi). Jonli: 100 ta
  element, 1 tasi filtrdan o'tib mavjud hodisaga qo'shildi.
- **Challenge aniqlash:** `connectors/http.py` — yangi belgilar (`get_jhash(`, `__js_p_`) va base64 `data:` URI'lar
  skanerdan oldin olib tashlanadi (Kursiv sahifasida belgilar 9 KB spinner rasmidan keyin, 6 KB oynadan tashqarida edi).
  `connectors/rss.py::parse_feed` — lenta o'rniga HTML kelsa (feedparser uni ba'zan xatosiz "bo'sh lenta" deb o'qiydi)
  "RSS o'rniga HTML sahifa qaytdi" xatosi; manba jimgina "ok, 0 ta" bo'lib qolmaydi.
- **Flaky test tuzatildi:** `test_schedule_unplanned_spreads` — migratsiyalar 0014/0016 seed'dagi manbalarni
  `now() + random() * 10 min` ga rejalashtirgan, test esa ularni ham interval chegarasida tekshirardi. Test endi hamma
  manbani rejasiz holatdan boshlaydi (kodda xato yo'q edi). 6/6 yurish o'tdi.
- **Frontend `npm run test:i18n`** Node 18 da `ERR_REQUIRE_ESM` bilan yiqilardi (`intl-messageformat` 12 — faqat ESM) —
  `await import(...)`. Host'da endi Node 18.19 bor (Ubuntu ombori); `tsc`, i18n (841 kalit × 4 til), kontrast — OK.
- `backend/.env`: buzilgan qator (`LLM_FILTER_ENABLED=true# Telegram "Arxiv" ...` — izoh bilan yopishib qolgan, pastda
  dublikati bor) izohga aylantirildi; nusxa `.env.bak-20261212-190750`.
- Testlar (+13): tarjima v1 (Bearer, yo'l, javob shakli, token yo'q / rad etilgan, worker tanaffusi), abuse.ch
  `unknown_auth_key`, JS challenge (haqiqiy sahifa o'lchamida), HTML-lenta, Kursiv migratsiyasi; har biri tuzatishsiz
  yiqilishi tekshirildi. To'liq `pytest`: **655 passed**.
- Jonli (restartdan keyin): migratsiya 0028 qo'llandi; tarjima `configured=false`, 404 ogohlantirishlari to'xtadi;
  URLhaus / ThreatFox — `auth_missing`; Kursiv — `google_news`, ok.
- **Ollama (LLM-filtr + TG vision) tiklandi:** OS qayta o'rnatilgach yo'q edi — LLM-filtr fail-open (mavzudan tashqari
  postlar ham o'tardi), vision `ConnectError`. Ollama 0.40.22 sudo'siz `~/.local/ollama` ga; systemd --user unit
  `deploy/ollama.service` (Linger=yes — boot'da o'zi turadi); `OLLAMA_HOST=172.17.0.1:11434` — faqat docker0 (avvalgi
  `0.0.0.0` LAN'ga ham ochardi). Model `qwen3.5:9b` (Q4_K_M, vision bor): RTX 5070, 100% GPU, ~5,6 GB VRAM. Issiq so'rov
  ~0,5–0,8 s (≈98 token/s); sovuq start (yuklash + birinchi CUDA JIT) ~40 s — 90 s timeout ichida. Konteyner ulanishi
  Ollama logida ko'rindi (172.18.0.5 → `/api/chat`; model hali tushmagan paytda 404, endi bor).

### UI QA (brauzer, 4 til × 2 tema × desktop/mobil) va tuzatishlar (2026-12-12, tun)
- Alohida QA o'tishi (faqat o'qish) 18 ta kamchilik topdi; hammasi kod bilan tekshirildi va tuzatildi:
  - **Drawer va tasdiqlash oynasi viewport'da emas, sahifa o'ramida edi** (kategoriya tahriri, Tizim → foydalanuvchilar):
    `animate-fade-in` `fill-mode: both` transform qoldirib, `position: fixed` uchun containing block yaratardi.
    `tailwind.config.ts` → `backwards`; `categories/Drawer.tsx` va `system/shared.tsx::ConfirmDialog` — `createPortal`
    (body), fon aylanmaydi, fokus `preventScroll`.
  - **Filtr variantlari sonlari natijaga mos emas edi** (BugAlerts 1 840 → 0 ta): `/api/events/facets` endi
    `/api/events` bilan bir xil filtrlarni qabul qiladi (standart — regional), har o'lchov o'z filtrisiz sanaladi,
    `categories` faseti qo'shildi, tanlangan manba 0 bilan qoladi. Events va Dashboard filtrlari joriy filtrlarni
    yuboradi (kategoriya soni ham fasetdan, `Category.event_count` emas).
  - Manbalar jadvali: amallar ustuni `sticky` (1280–1920 da ko'rinmas edi); ulagich turlari interfeys tilida
    (`adminSources.kinds.*`); muvaffaqiyatdan keyingi "degraded" sababi ko'rinadi (eskirgan / sekin / beqaror).
  - **O'chiq manba qo'lda ishga tushirilsa sog'lik holatini olardi** (NewsNow — OK, CERT.TJ — Yomonlashgan, o'chiq
    bo'lsa ham): `scheduler._keep_disabled` — o'chiq manbada holat faqat sabab (`auth_missing`, `blocked`) yoki
    `disabled`, rejaga qo'yilmaydi. Migratsiya **`0030_disabled_sources_status`** mavjud qatorlarni tuzatadi.
    Tizim kartasidagi holat chiplari boshqa sahifalardagi tartibda.
  - **Telegram shovqini**: `connectors/tg_text.py` (ikkala TG ulagichi) — bot buyruqlari (`/s evisa.e-gov.kg` "Yuqori /
    sizib chiqish" bo'lib tushardi) va guruh botining kutib olish xabarlari saqlanmaydi; sarlavhada kanal banneri
    ("🕷 mu6tx Bugs Alerts" — 1 841 hodisa) va bezak qatorlari o'tkaziladi, CVE ogohlantirishida `CVE-…: tavsif`.
    Faqat yangi xabarlarga ta'sir qiladi — bazadagi eski shovqinli hodisalar o'zgartirilmadi.
  - Tarjima: kartada `failed` uchun ham izoh ("Tarjima qilib bo'lmadi — asl matn"); migratsiya
    **`0029_requeue_translate_404`** eski API 404 tufayli `failed` bo'lgan ~7 900 qatorni `pending` ga qaytaradi
    (token qo'yilgach o'zi tarjima bo'ladi).
  - Grafiklar: ECharts aria o'chirildi (inglizcha "This is a chart… NaN" tarjima qilingan sarlavhani bosib ketardi),
    nom tashqi o'ramda.
  - Filtrlar: "Asl til" uz'da kod emas nom (`adminSources.langs`); teskari sana oralig'ida xato matni
    (`common.dateRangeInvalid`, `aria-invalid`); dashboard "Hammasini tozalash" o'z sanalarini saqlaydi; dashboard'dan
    nom bilan kelgan manba Events ro'yxatida belgilangan; ochiladigan ro'yxat — checkbox semantikasi + ↓/↑/Home/End.
  - Mayda: admin tablaridagi keraksiz vertikal scrollbar; `app/not-found.tsx` (tarjima qilingan 404); o'z hisobini
    adminlikdan tushirish/o'chirish tugmalari o'chiq + izoh; sessiya bor bo'lsa `/login`, `/register` → `/dashboard`;
    KPI yorliqlari 2 qatorgacha; Telegram nishoni bo'laklarga bo'linmaydi; landing 3 ustun; uz/ru so'zlar
    ("yana N ta hodisa", "Qahrabo", "Все"), kategoriya belgilari nomlari tarjimada (`adminCategories.icons.*`).
- Tekshiruv: backend — yangi testlar (fasetlar, o'chiq manba, 0029/0030 SQL, TG shovqini/sarlavha), har biri
  tuzatishsiz yiqilishi ko'rildi; frontend — `tsc`, i18n (904 kalit × 4 til), kontrast, `next build`; brauzerda dev
  server (:3001) orqali har bir tuzatish ko'rib chiqildi.
- **Host'da backend testlari** (docker exec mavjud bo'lmaganda): `~/.cache/osint-venv312` (Python 3.12 + requirements,
  konteyner bilan bir xil) — `cd backend && ~/.cache/osint-venv312/bin/python -m pytest -q -p no:cacheprovider`
  (conftest standarti `localhost:5432`, alohida `osint_test_*` baza).
- **Joylashtirish kutilmoqda:** `docker compose up -d --build frontend` (yangi UI) va `docker compose up -d backend`
  (0029/0030 migratsiyalari, fasetlar, TG filtri, `.env` dagi `TRANSLATE_API_TOKEN`).

### OS qayta o'rnatildi — yangi muhit (2026-12-09)
- Ubuntu 24.04.5 qayta o'rnatildi (eski tizim diski `nvme0n1` formatlandi). Loyiha — alohida diskda: `/dev/sda1`
  (ext4, label `D`, UUID `3f4ee029-688b-41e7-8351-7311bd9d3987`) → `/media/ubuntu/D/osint`, `osint.zip` dan tiklangan.
- O'rnatildi (Ubuntu omboridan): `docker.io` 29.1.3, `docker-compose-v2` 2.40.3 — **`docker compose`** (`docker-compose`
  buyrug'i yo'q: hujjatlardagi `docker-compose X` → `docker compose X`), `docker-buildx` 0.30.1, `git` 2.43.
  Foydalanuvchi `docker` guruhida; sessiyaga guruh hali tushmagan bo'lsa — `sg docker -c "docker compose ..."`.
- **Baza yangidan:** eski postgres volume va `~/osint-backups` eski disk bilan ketdi, `osint.zip` da faqat kod (dump
  yo'q). Migratsiyalar 0001 → `0027_remove_checks` bo'sh bazaga qo'llandi; 122 manba (116 yoqilgan). Foydalanuvchilar
  0 — admin faqat `ADMIN_EMAILS` dagi email bilan ro'yxatdan o'tgan hisob (ro'yxat bo'sh bo'lsagina birinchi
  foydalanuvchi; `services/admin_roles.py`). `channel_destinations` 0 edi — «osint» kanali qayta ulandi (pastda).
  Housekeeping 10 323 eski hodisa rasmini tozaladi.
- Saqlanib qoldi: `backend/.env`, `backend/data/tg_session.session` — Telegram ishlayapti (arxivdan 21 manba).
- Keyin o'rnatildi: `gh` 2.45 (egasi login qilgan — `git push` ishlaydi).
- ~~Yo'q: Ollama (LLM-filtr fail-open; vision `ConnectError` → rasm-asosiy postlar o'tkazib yuboriladi), Node.js.~~
  2026-12-12: Ollama 0.40.22 o'rnatildi (sudo'siz, `~/.local/ollama`, systemd --user `deploy/ollama.service`,
  `qwen3.5:9b`, RTX 5070 — 100% GPU). Node.js 18.19 bor (Ubuntu ombori).
- `backend/.dockerignore` qo'shildi: `media/` (~1,3 GB), `data/` (TG sessiya), `.env` image'ga tushmaydi (bind-mount
  tufayli ishlab turgan konteynerga ta'siri yo'q).
- Tekshirildi: `/health` 200; token'siz `/api/events` 401, QA token bilan 200 + rasm (`image/jpeg`) 200 (QA hisob
  o'chirildi); frontend `/` va `/login` 200; birinchi daqiqada 86 hodisa.
- ⚠️ D disk `/etc/fstab` da yo'q (udisks, login'dan keyin ulanadi). Compose bind-mount'i `Binds` uslubida — qayta
  yoqilganda Docker disk ulanmasdan backend'ni ko'taradi va `/media/ubuntu/D/osint/backend` ni root diskda bo'sh papka
  qilib yaratadi (backend yiqiladi, udisks diskni `D1` ga ulaydi). Yechim (sudo, `findmnt --verify` bilan tekshirilgan):
  `UUID=3f4ee029-688b-41e7-8351-7311bd9d3987 /media/ubuntu/D ext4 defaults,nofail,x-systemd.before=docker.service 0 2`.

### Tarjima ishlamasa ham yangilik asl tilida chiqadi (2026-12-09)
- Egasi talabi: *"agar translate ishlamasa ham qaysi tilda yangilik bo'lsa shu tilda chiqaraveradigan qilib ber"*.
- **Sayt** — allaqachon shunday (`api/events.py::localize`: so'ralgan til → en → asl matn); tekshirildi: uz/ru/en
  interfeysda 1 212 hodisa, sarlavhasiz 0. O'zgartirilmadi.
- **Kanal** (`publisher/planner.py`): `translation_missing` skip olib tashlandi — tarjima yo'qligi sababli post hech
  qachon tashlanmaydi. Tarjima tayyor bo'lmasa: `require_translation` → `PUBLISHER_TRANSLATION_REQUIRED_WAIT_MINUTES`
  (yangi; o'sha kuni 60 → 2), aks holda `PUBLISHER_TRANSLATION_WAIT_MINUTES` (10 → 2) kutadi (≤ `EXPIRE` 6 soat; pastda
  "Kanal kutishi — 2 daqiqa"); `failed` / `skipped` —
  kutmaydi; keyin asl tilda "Tarjima hali tayyor emas — asl matn." izohi bilan. `channel.py --feed` (`require_translation:
  True`) endi "kanal tilini afzal ko'radi". Sabab: tarjima servisi 404 → 3 urinish (~30 daq) → `failed` → `--feed`
  kanali o'zbekcha bo'lmagan hamma yangilikni tashlardi.
- E'tibor: `skipped` (manba `translate=false` — yopiq TG guruhlar; yoki `TRANSLATE_ENABLED=false`) hodisalar ham endi
  `--feed` kanalida asl tilda chiqadi (oddiy kanalda avvaldan shunday); `underground` manbalilari baribir
  `awaiting_approval`.
- Testlar (`test_publisher_feed.py`): `test_planner_prefers_channel_language_but_never_drops_untranslated` (pending →
  kutadi, done → kanal tilida, failed / skipped / 61 daq → asl matn + izoh, 7 soat → `expired`),
  `test_required_wait_is_clamped_to_expiry`; mutatsiya bilan tekshirildi (clamp yo'q yoki eski skip → mos test
  yiqiladi). To'liq `pytest`: 632 passed. `test_scheduler.py::test_schedule_unplanned_spreads` bir marta flaky
  (o'zgarishga aloqasiz; alohida va keyingi yurishda o'tdi).
- Tarjima servisining o'zi (API `/v1/...`, Bearer token) hali tuzatilmagan — token kutilmoqda.

### «osint» kanali qayta ulandi (2026-12-09)
- Egasi: *"kanalga ma'lumot jo'natmayapti"*. Sabab: yangi bazada `channel_destinations` va `bot_chats` bo'sh. Bot
  (@messageosi_nt_bot, token joyida, `bot_status=ok`) kanalda avvaldan admin — Telegram `my_chat_member` ni qayta
  yubormaydi, kanalga post ham yozilmagan → `channel.py add --chat` "bot_chats da yo'q" deb rad etadi.
- Chat bir martalik skript bilan topildi: `BotClient.get_chat(-1004306867669)` + `updates.discover(..., force=True)`
  (`getChatMember`; ikkalasi faqat o'qish) → `bot_chats`: kanal «Markaziy OSIYO yangiliklari», bot `administrator`,
  `can_post_messages`. Skriptsiz yo'l: kanalning istalgan postini botga shaxsiy chatda forward qilish → `chats`.
- `channel.py add --chat -1004306867669 --name osint --feed` → `set osint lang=uz include_global=false` (2026-11-18
  dagi sozlama: o'zbek lotin, faqat Markaziy Osiyo) → dry_run preview (bugungi 4 hodisa: o'zbekcha — o'zbek tilida,
  ruscha / inglizcha — asl tilda + izoh; dry_run'da rasm qo'shilmaydi, fayllari bor) → egasi tasdig'i bilan
  `set osint mode=auto`. Manzil endi **`[1] osint`** (eskisi `[5]`).
- Jonli: birinchi haqiqiy post — 17:13 (Toshkent), post 5 (hodisa 1251, Emperador ransomware): `sent`, rasm bilan,
  inglizcha asl matn + "Tarjima hali tayyor emas" izohi (tarjima `failed` bo'lgach); kanal `ok`.
- ~~⚠️ Ollama yo'q → LLM-filtr fail-open: mavzudan tashqari postlar ham chiqadi (preview'da "Sploitus Agency" dan
  siyosiy matn `regional` / UZ bo'lib o'tdi; u dry_run'da qoldi, yuborilmaydi).~~ ✅ 2026-12-12 Ollama o'rnatildi.

### Jim Telegram chatlari endi "degraded" emas (2026-12-09)
- Egasi: *"degraded dagi barcha ma'lumot keladiganlarni to'g'irla"*. 11 ta "degraded" manbaning hammasi
  `telegram_user` chatlari (68, 114–123; asosan arxiv papkasidan, `scope=global`): oxirgi 10 yurishda xato 0,
  0,4–2,8 s; sabab faqat eskirish qoidasi — chatga 14 kundan beri yangi xabar yozilmagan (`newest_item_at`
  2025-03-22 … 2026-11-23). Bu RSS uchun mantiqli (to'xtagan lenta — odatda buzilgan havola), chat uchun — yo'q.
- `Connector.stale_check` (yangi, sukut `True`); `TelegramUserConnector.stale_check = False`.
  `scheduler._health_after_success(..., stale_check)`: `False` bo'lsa eskirish qoidasi o'tkaziladi (manbada aniq
  `config.stale_after_days` bo'lsa — baribir qo'llanadi); sekinlik va "oxirgi 10 tadan 3 xato" qoidalari hamma
  ulagichda avvalgidek. RSS / HTML lentalar uchun o'zgarish yo'q.
- Testlar (`test_scheduler.py`, +6): bayroqlar; jim chat → ok; aniq `stale_after_days` → degraded; RSS eski lenta →
  degraded; sekin / 3 xato → degraded; `run_source` bayroqni haqiqatan uzatadi (mutatsiya bilan tekshirildi).
  To'liq `pytest`: 637 passed, 1 failed — `test_schedule_unplanned_spreads` (ma'lum flaky, 417-qator `next_run_at`
  chegarasi; o'zgarishsiz asl kodda ham goh yiqiladi).
- Jonli (backend restartidan keyin): 11/11 manba navbatdagi yurishda `ok`. Qolgan yagona degraded — Krebs on
  Security (bir martalik DNS xatosi, keyingi muvaffaqiyatli yurishda o'zi tiklanadi).

### Kanal kutishi — 2 daqiqa (2026-12-09)
- Egasi: *"tarjimani 30 daqiqa kutishni yo'qot ... 2 daqiqa qil, menga vaqt muhim"*, keyin *"rasm kutishini ham
  2 daqiqaga tushir"*.
- Sukut qiymatlari (`core/config.py`, `.env.example`, README, spec): `PUBLISHER_TRANSLATION_WAIT_MINUTES` 10 → **2**,
  `PUBLISHER_TRANSLATION_REQUIRED_WAIT_MINUTES` 60 → **2**, `PUBLISHER_IMAGE_WAIT_MINUTES` 3 → **2** (`backend/.env`
  ularni bekor qilmaydi). Planner mantig'i o'zgarmadi: ikkala kutish ham `first_seen` dan o'lchanadi va ustma-ust
  tushadi — eng ko'p kechikish ~2 daqiqa (+ planner tick 30 s); keyin asl matn izoh bilan, maqola rasmi tekshirilib
  ulgurmasa — illyustratsiya darhol chiziladi.
- Oldingi ~30 daqiqa sababi: tarjima servisi 404 → 3 urinish (10 + 20 daq) → `failed`, `--feed` kanali shuni kutardi.
  Tarjima ishchisining qayta urinish siyosati o'zgarmadi (sayt uchun tarjima keyinroq kelishi mumkin).
- Testlar (`test_publisher_feed.py`, +2): sukut sozlamalarida 1 daq → kutadi, 3 daq → asl matn + izoh bilan
  `queued`; uchala sukut = 2. To'liq `pytest`: 640 passed.
- Jonli: restartdan keyin sozlamalar `2 / 2 / 2`; kutib turgan 1 post darhol yuborildi (`yuborildi 1, xato 0`).
- Taklif (tasdiqlanmagan): maqola rasmi baribir olinmaydigan hodisalar (Telegram / API manbalari, maxfiy kategoriya,
  .onion / Google News / t.me havolalari) uchun rasm kutishini umuman o'tkazib yuborish.
- Qolgan muammoli manbalar (so'ralmagan, tegilmadi): abuse.ch URLhaus / ThreatFox (CA) — `blocked`, HTTP 403
  (`ABUSECH_AUTH_KEY` `.env` da bor — kalit rad etilgan bo'lishi mumkin); WeLiveSecurity (ESET) RSS — `down`,
  `SAXParseException`; HIBP breaches — `never_run`.

### Yig'uvchi internet uzilishidan keyin to'xtab qolmaydi (2026-12-12)
- Egasi: *"ishga tushir"*. Konteynerlar ishlab turgan edi, lekin yig'uvchi 2026-12-11 11:28 UTC dan beri birorta
  manbani tekshirmagan, oxirgi hodisa 11:23 da, kanalga oxirgi post 10:53 da (~24 soat bo'shliq).
- Sabab: 11:25 da internet/DNS uzildi. Ulanishlar uzoq kutib qoldi va DB pool (5 + 10) to'ldi
  (`QueuePool limit ... reached`, 11:30). Pool'ni asosan Events sahifasining `/api/telegram/status` so'rovlari to'ldirdi:
  ular Telegram'ga ulanishni (~1 daqiqa) kutayotganda ham baza ulanishini ushlab turardi. Bunga Telegram'ni kutayotgan
  manba yurishlari ham qo'shildi. Natijada sikldagi `due_sources` `TimeoutError` berdi, bu xato `_loop` dan chiqib
  ketdi va vazifa butunlay tugadi. Hech narsa uni qayta ishga tushirmadi: yig'uvchining advisory lock'i bo'shab qolgan,
  publisher'niki esa tirik edi. Publisher o'zining `_supervise` i tufayli tirik qoldi.
- Tuzatish (`services/events/scheduler.py`): har qadam o'z `try/except` ida. Xatoli qadam o'tkaziladi, lock saqlanadi
  va keyingi qadamda qayta uriniladi. Logda birinchi xato traceback bilan, keyingilari bir qatorda, tiklanganda
  "Yig'uvchi sikli tiklandi" chiqadi. Lock olish ham himoyalangan, `schedule_unplanned` muvaffaqiyatsiz bo'lsa qayta
  uriniladi. Yangi `_supervise()` (publisher'dagi kabi) sikldan chiqib ketgan har qanday xatoda, hatto hech kim
  so'ramagan `CancelledError` da ham, siklni `LOOP_RESTART_SECONDS` (60 s) dan keyin qayta ishga tushiradi.
  Faqat `stop()` to'xtatadi (`Task.cancelling()`).
- `api/telegram.py` `/status`: hisoblash so'rovidan keyin `await db.commit()` qilinadi va ulanish Telegram'ga
  murojaatdan oldin pool'ga qaytadi.
- Testlar (+5): pool `TimeoutError` dan keyin sikl tirik qoladi va lock'ni ushlab turadi; supervisor `RuntimeError` va
  begona `CancelledError` dan keyin qayta ishga tushiradi, bekor qilinsa to'xtaydi; `start()` / `stop()`;
  `/api/telegram/status` Telegram chaqiruvi paytida DB ulanishini ushlamaydi. Har biri tuzatishsiz yiqilishi
  tekshirildi. To'liq `pytest`: 645 passed.
- Ma'lum flaky test: `test_schedule_unplanned_spreads` taxminan har ikki yurishda bir yiqiladi. Migratsiya 0016
  Telegram manbasiga `now() + random() * 10 min` qo'yadi, test esa ≤ interval (5 min) + 5 s kutadi. Kodga bog'liq
  emas, tegilmadi.
- Jonli: birinchi restartdan keyin 20 daqiqada 116 manba tekshirildi, 278 yangi hodisa, kanalga 5 post. Yangi kod
  bilan restartdan keyin ikkala advisory lock (yig'uvchi + publisher) olingan, manbalar yig'ilmoqda.
- Qolgan imkoniyat (qilinmadi): `run_source` tarmoqdan o'qish paytida ham DB sessiyasini ushlab turadi (8 tagacha
  parallel). Uzilishda bu pool'ni band qiladi, lekin endi yig'uvchini to'xtatmaydi.

### v2 yangilanishi — davom ettirish nuqtasi
- Ish **`feat/v2-upgrade`** tarmog'ida (`main` ga merge qilinmaydi, force-push yo'q). Har bosqich boshida
  `docs/upgrade-v2-spec.md` ni qayta o'qing; bajarilganlar — `docs/tasks.md` ("v2" bo'limi) va pastdagi "v2 — Bosqich N" yozuvlari.
- v2 dan oldingi baza nusxasi: `~/osint-backups/osint-pre-v2-20261114-145705.sql` (to'liq `pg_dump`).
- Testlar: `docker-compose exec backend pytest` (alohida `osint_test` baza, haqiqiy `.env`/Telegram sessiyasi o'qilmaydi).
- Sxema endi **Alembic** bilan: konteyner ishga tushganda `scripts/start.sh` → `scripts/migrate.py` (`upgrade head`).
  Qo'lda: `docker-compose exec backend python scripts/migrate.py [downgrade -1]`.

### Rahbariyat Telegram kanali — davom ettirish nuqtasi (2026-11-17 dan)
- Ish **`feat/telegram-channel`** tarmog'ida (`feat/v2-upgrade` dan; merge qilinmaydi, force-push yo'q — egasi kanalni
  ko'rgandan keyin o'zi merge qiladi). Spetsifikatsiya: [`docs/telegram-channel-spec.md`](docs/telegram-channel-spec.md)
  — har bosqich boshida qayta o'qing; bosqichlar ro'yxati — `docs/tasks.md` ("Rahbariyat Telegram kanali").
- Baza nusxasi (birinchi migratsiyadan oldin): `~/osint-backups/osint-pre-channel-20261117-164127.sql` (to'liq `pg_dump`).
- Qoidalar: post faqat **alohida bot** bilan (Bot API, `TG_BOT_TOKEN` — faqat `backend/.env`; Telethon akkaunti bilan
  hech qachon); token log / baza / API javobi / xato matniga tushmaydi (`publisher/bot.py::redact`); har yangi kanal
  `dry_run` da boshlanadi; egasi o'zi o'zgartirmaguncha haqiqiy xabar faqat `is_test` kanalga.
- Orqaga qaytish (`feat/v2-upgrade` ga): avval `docker-compose exec backend python scripts/migrate.py downgrade
  0017_leak_rules`, keyin `git checkout feat/v2-upgrade` (start.sh topgan head'gacha ko'taradi, v2 kodi yangi
  reviziyalarni bilmaydi).

### Ishga tushirish (shu kompyuterda)
```bash
docker-compose up -d                      # db + backend + frontend (production build) + tor; restart: unless-stopped —
                                          # kompyuter qayta yoqilganda o'zi ko'tariladi. http://localhost:3000
# backend kodi o'zgarsa: docker-compose restart backend  (uvicorn --reload yo'q)
# frontend ishlab chiqish (hot reload): docker-compose stop frontend && (cd frontend && npm run dev)
#   tugagach: docker-compose start frontend   (to'xtatilgan konteyner qayta yoqilganda o'zi ko'tarilmaydi)
# frontend kodi o'zgarsa (production): docker-compose build frontend && docker-compose stop frontend &&
#   docker-compose rm -f frontend && docker-compose up -d frontend
```
3000 va 8000 — `0.0.0.0` da (localhost va LAN: `http://<LAN-IP>:3000`), PostgreSQL 5432 — faqat `127.0.0.1`.

### Boshqa kompyuterda ishga tushirish
Git'da **yo'q** narsalar (qo'lda ko'chirish yoki qayta yaratish kerak):
| Nima | Qayerda | Nima qilish |
|---|---|---|
| `backend/.env` | maxfiy | nusxalash, yoki `cp backend/.env.example backend/.env` va to'ldirish: `SECRET_KEY` (yangi random), `TG_API_ID`, `TG_API_HASH`, `TG_CHATS`, `TG_LEAK_CHATS`, `TG_EXTRA_KEYWORDS`, `TG_MESSAGES_PER_CHAT=100`, `NOTIFY_TELEGRAM=false`, `EVENTS_SINCE=2026-11-10` |
| `backend/data/tg_session.session` | Telegram sessiyasi | nusxalash YOKI qayta login: `docker-compose exec backend python scripts/tg_login.py` |
| Postgres ma'lumotlari | docker volume | ko'chmaydi: foydalanuvchi qayta ro'yxatdan o'tadi, hodisalarni fon yig'uvchi 5 daqiqada o'zi yig'adi |
| `frontend/.env.local` | — | `cp frontend/.env.example frontend/.env.local` |

```bash
git clone https://github.com/Freddymercuriy/osint-platform && cd osint-platform   # yoki: git pull
# backend/.env ni joylashtiring, keyin:
docker-compose build && docker-compose up -d                # db + backend + frontend → http://localhost:3000
# frontend'ni dev rejimida: (cd frontend && npm install && cp .env.example .env.local) va yuqoridagi "ishlab chiqish"
```
Push uchun `gh auth login` kerak. Claude'ga: "PROGRESS.md ni o'qib, davom et" deyish yetarli.

### Tekshiruvlar bo'limi butunlay olib tashlandi (2026-11-24)
- Egasi talabi: *"qara tekshiruvlar bulimini polniy olip tashla"*. Tarmoq **`feat/remove-checks`** (`feat/telegram-channel`
  dan — jonli baza shu qatorda, migratsiya zanjiri uzilmasin; `feat/v2-upgrade` emas). Baza nusxasi (migratsiyadan oldin):
  `~/osint-backups/osint-pre-remove-checks-20261124-152334.sql` (to'liq `pg_dump`, 38M).
- Olib tashlandi — OSINT tekshiruv modullari: Telegram username, email, telefon, domen/IP qidiruvi, qidiruv tarixi,
  hisobot eksporti (JSON/PDF).
  - **Backend:** `api/search.py`, `services/collectors/` (butun papka: `base`, `username`, `telegram_account`, `email`,
    `phone`, `domain`), `models/search.py` (`SearchJob`, `Result`); `main.py` dan router, `models/__init__.py` eksportlari,
    `schemas.py` (SearchRequest/CollectResultOut/SearchResponse/SearchJobOut/Report*/JobReport), `config.py` dan
    `search_rate`/`search_rate_window`. `stats.py` (`/api/stats/overview` dan `searches_total`/`searches_by_kind`) va
    `admin_users.py` (foydalanuvchi ro'yxatidagi qidiruvlar soni) tozalandi.
  - **Migratsiya `0027_remove_checks`:** `results` + `search_jobs` jadvallari tashlanadi (downgrade bo'sh holda qayta
    yaratadi — ma'lumot qaytmaydi). Jonli bazaga qo'llandi: `alembic_version = 0027_remove_checks`, ikkala jadval yo'q.
  - **Frontend:** `app/dashboard/{username,email,phone,domain,history}`, `app/report/`, `components/SearchModule.tsx`,
    `components/ExportButtons.tsx`, `lib/modules.ts`, `lib/report.ts`; sidebar "Tekshiruvlar" bo'limi (`nav.ts`),
    `lib/api.ts` qidiruv funksiya/tiplari, `lib/adminApi.ts` + admin `UsersCard.tsx` dagi "searches" ustuni.
  - **Landing (`app/page.tsx`):** username/email/phone reklama kartalari o'rniga mavjud imkoniyatlar — "Interaktiv
    statistika" va "Markaziy Osiyo qamrovi" (4 tilda, i18n + uz-Cyrl generatsiya).
  - **i18n:** `checks`/`history`/`report` namespace'lari, `nav` ichidagi tekshiruv kalitlari, `adminSystem.users.searches`
    o'chirildi (4 til); uz-Cyrl `gen_uz_cyrl_messages.py` bilan qayta generatsiya → 841 kalit × 4.
  - **Testlar:** `test_ratelimit.py` (search rate testi), `test_i18n_errors.py` (collector testlari), `test_followups.py`
    (`test_history_counts`), `test_admin_area.py` ("searches" tekshiruvi) tozalandi. `core/i18n.py` dagi collector xato
    kodlari (`invalid_username_query` ...) qoldirildi — zararsiz, katalog testi tekshiradi.
- **Tekshirildi:** backend restart — toza import, `/health` 200; `/api/search/*` → 404; frontend `npm run build` EXIT 0
  (route ro'yxatida tekshiruv sahifalari yo'q), `tsc --noEmit` toza (manba), `i18n-check` OK (841 × 4). Backend `pytest` —
  pastda (olib tashlashdan keyin).
- **Orqaga qaytarish:** `docker-compose exec backend python scripts/migrate.py downgrade 0026_daryo_blocked_feeds`,
  keyin `git checkout feat/telegram-channel`.

### "Daryo.uz (UZ) / (RU) — bloklangan: HTTP 403 · qayta urinish 4 soatdan keyin" banneri (2026-11-20)
- Sabab: daryo.uz 2026-11-19 ~07:50 UTC da yangi dvigatelga (Next.js) o'tdi va avtomatik so'rovlarni Cloudflare
  qoidasi bilan yopdi — `/feed/`, `/ru/feed/`, sahifada e'lon qilingan yangi `/oz/rss-full/`, `sitemap.xml`,
  `news-sitemap.xml` va keshlanmagan har qanday sahifa: 403 "Request forbidden by administrative rules" (oddiy curl
  ham). Faqat Cloudflare keshidagi bosh sahifa ochiladi. Brauzerga o'xshab niqoblanish qoidaga zid — chetlab o'tilmadi.
- Yechim (migratsiya `0026_daryo_blocked_feeds`; zaxira: `~/osint-backups/osint-pre-daryo-20261120-153713.sql`):
  **Daryo.uz (UZ)** → tur `telegram`, `t.me/s/Daryo` (sayt sahifasidagi rasmiy kanal, 568K, kuniga o'nlab post,
  har postda maqola havolasi); **Daryo.uz (RU)** → tur `google_news`, `site:daryo.uz when:7d`, rus nashri, 30 daq
  (Google News'da o'zbekcha nashr yo'q — UZ uchun Telegram). Ikkalasida ham daryo.uz'ning o'ziga so'rov yo'q.
  Havolalar boshqa (t.me / news.google.com) — birinchi yig'ish baseline (ogohlantirishsiz). Admin config'ni
  o'zgartirgan bo'lsa — migratsiya tegmaydi; downgrade — eski RSS.
- `telegram` ulagichi (t.me/s) tuzatildi: sarlavha — postning **birinchi qatori** (oldin birinchi gapgacha va
  qatorlar birlashib ketardi: "Sarlavha Matnning birinchi gapi..."), summary — qolgan qatorlar; "Batafsil — havola",
  "👉 Obuna bo'ling — @kanal", "Подробнее:" kabi xizmat qatorlari tashlanadi. `parse_channel` — alohida funksiya.
- **Jonli** (10:43 UTC): UZ — 200, 20 post, 4,2 s; RU — 200, 90 maqola, 1,1 s; baseline: 0 yozildi (bu oynada
  kiber mavzusi yo'q — `cyber_filter`). Banner bo'shadi; holat `degraded` — oxirgi 10 yig'ishda eski 403 lar ≥ 3,
  ular siqib chiqarilgach o'zi `ok` (UZ ~1,5 soat, RU ~4 soat). `next_run_at` — null (scheduler tarqatadi).
- Testlar: `test_connector_telegram_public.py` (4: sarlavha / xizmat qatorlari, sarlavhalar saqlanadi, seed Daryo UZ
  → faqat `t.me/s/Daryo` so'raladi + baseline, Daryo RU → news.google.com `hl=ru`). Fixture sintetik. To'liq: EXIT 0.

### DarkForums (.onion) — Tor orqali yig'ish, `onion_feed` ulagichi (2026-11-20)
- Egasi talabi: *"darkfox...onion — tor orqali kiradigan qilib ber, bundagi ma'lumotlarni ham yig'aylik"*. Qoida
  ".onion o'qilmaydi" edi — egasi tanlovi: **umumiy Tor ulagichi + ro'yxat** (faqat admin qo'shgan .onion manbalar) va
  **faqat kiber bo'limlar, Global**. Qoida yangilandi: `docs/connectors.md`, `docs/upgrade-v2-spec.md` (amendment).
- Sayt — bozor emas, **DarkForums** (MyBB, ma'lumotlar sizishi forumi). Mehmonga ochiq, login / CAPTCHA yo'q;
  `syndication.php?fid=...` RSS lentalari ishlaydi (bo'lim raqamlari — `misc.php?action=syndication`).
- **Tor**: `tor/` (alpine + tor, faqat mijoz, `SocksPolicy` — faqat ichki tarmoqlar), compose xizmati `tor`
  (ports yo'q — hostga / LAN'ga ochilmaydi), backend'da `TOR_PROXY_URL=socks5h://tor:9050`; `httpx[socks]`.
  `HttpFetcher.create_tor` — faqat v3 `.onion` xostlarga (redirect ham tekshiriladi, `trust_env=False`); oddiy
  mijoz `.onion` ni DNS'ga ham so'ramaydi (`assert_public_url` → `BlockedAddress`). `.onion` ga pauza 5–15 s.
- **Ulagich** `onion_feed` (`connectors/onion_feed.py`): config `feeds` [{url, category, section}], `site`,
  `repost_memory`. Faqat metadata — sarlavha, havola, vaqt, bo'lim, muallif taxallusi (`actor`); summary —
  "DarkForums · bo'lim" (post matni / namuna / fayl olinmaydi). Lenta o'rniga HTML (login / challenge) →
  `SourceBlocked`, chetlab o'tilmaydi. Bitta lenta yiqilsa qolganlari yig'iladi. Qayta e'lon qilingan spam
  (sarlavha bir xil, havola boshqa) — `state.seen` (normallashgan sarlavha xeshi). `TOR_PROXY_URL` yo'q →
  `auth_missing`. "Sekin" chegarasi — 180 s (`Connector.slow_ms`). Yangi hodisa kanali **`forum`**
  (Events / dashboard filtrlarida "Darknet forum", 4 til).
- **Manba** (migratsiya `0024_onion_forum_source`; zaxira: `~/osint-backups/osint-pre-onion-20261120-084633.sql`):
  "DarkForums (Tor)", 30 daq, backfill 3 kun, `global`, `underground`, 5 so'rov: leak (Databases, Premium
  Databases, Other Leaks, Premium Other Leaks, Source Codes), credentials (Stealer Logs, Cracked Accounts),
  darkweb-sale (Leaks Market, Access Market), fraud (Sellers Place), hacking (Malware, Exploits — klassifikator).
  Ataylab yo'q: Doxes (xususiy shaxslar), Combolists, o'yinlar, lounge. Hajm (o'lchandi): ~55–60 mavzu / kun.
  Markaziy Osiyo tilga olinsa — mintaqaviy lentaga (pipeline `region_hits`). Kanalga: "osint" kanali faqat
  regional; underground_only → `awaiting_approval` (avtomatik ketmaydi). Rasm — faqat illyustratsiya.
- **Jonli:** birinchi yig'ish 04:16 UTC — `ok`, 219 mavzu → 101 yangi (baseline: leak 46, darkweb-sale 24,
  credentials 16, fraud 15; hammasi global — 3 kunda Markaziy Osiyo yo'q), 12,9 s (pauzalarsiz); summary'larda
  email / parol yo'q; illyustratsiyalar `generated`, `source_url` bo'sh.
- Testlar: `test_connector_onion_feed.py` (17: faqat metadata, qayta e'lon xotirasi, dry-run, HTML / CAPTCHA →
  blocked, qisman xato, config (v2 / clearnet / boshqa xost), Tor mijozi clearnet'ga va redirect'ga yo'q, oddiy
  mijoz .onion'ni resolve qilmaydi, proksi sozlamasi, seed manba + scheduler: auth_missing → ok, takrorsiz).
  Fixture sintetik (haqiqiy forum matni git'da yo'q). Seed soni 79 → 80. Frontend: typecheck, i18n 977 × 4.
- Boshqa .onion forum qo'shish: admin → Manbalar → tur `onion_feed`, `feeds` da faqat bitta v3 .onion xost.
- **Login kerakmi?** Yo'q (egasi so'radi, 2026-11-20): hammasi mehmonga ochiq lentalardan. Tekshirildi: login'siz
  faqat Premium bo'limlar (Premium Databases 47, Premium Other Leaks 51) bo'sh — pullik akkaunt talab qiladi.
  Akkaunt ulanmaydi (tashkilotni forum bilan bog'laydi, bot akkaunti bloklanadi, qoida "login yo'q").
- **Bloklanmaslik qoidalari** (egasi talabi; migratsiya `0025_darkforums_polite`): Premium 47 / 51 olib
  tashlandi; interval 30 → 60 daq; lentalar jadvali — sizishlar har yig'ishda (limit 30), stealer + akkauntlar va
  sotuv 2 soatda, Sellers Place 3 soatda (limit 20), hacking 12 soatda (limit 10); kunlik qat'iy limit 80 so'rov
  (UTC kuni; "Hozir yig'ish" ham hisoblanadi, oshsa — qolgan lentalar ertaga, xato emas); `.onion` ga pauza
  10–30 s; "Sinash" — faqat 1-lenta; 403 / 429 / challenge — qolgan lentalar so'ralmaydi. Niqob yo'q (UA ochiq,
  zanjir almashtirilmaydi, CAPTCHA yechilmaydi). Hisob: so'rovlar ~240 → ~58 / kun, javob hajmi ~5 baravar kam.
  `state`: `seen`, `fetched_at` (lenta → vaqt), `budget` {day, count}; yig'ish izohi `source_runs.error`:
  "lentalar: 1/5 (qolganlari hali navbatda emas)". Jonli: qo'lda yig'ish — 5/5 lenta, budget 5, `ok`.
  Testlar: +9 (jadval, kunlik limit va kun almashishi, dry-run 1 lenta, 429 / 403 da to'xtash, ochiq UA).

### "Sputnik Кыргызстан — ishlamayapti: HTTP 503 · qayta urinish 2 soatdan keyin" banneri (2026-11-19)
- Sabab: saytning o'zida haqiqiy uzilish — 2026-11-18 22:48 UTC dan DNS xatosi → 3 marta timeout → 503 (kamida
  04:28 gacha; 24.kg ham tunda 7 marta 503 bergan — Qirg'iziston saytlari, bizning tarmoq joyida edi). Sayt ertalab
  tiklangan, lekin backoff `interval × 2^(xatolar−1)` 6 soatgacha o'sgan (oxirgi kutish 16 999 s ≈ 4,7 soat) —
  tiklangan sayt soatlab "ishlamayapti" bo'lib turdi.
- Tuzatish (`scheduler.py`): `backoff_cap()` — sayt shunchaki ishlamasa (timeout, DNS, 5xx) kutish ≤ 1 soat
  (`DOWN_MAX_BACKOFF`; soatiga ≤ 1 so'rov), blok / limit (403, 429, CAPTCHA) — avvalgidek ≤ 6 soat va Retry-After;
  ikkalasi ham manbaning o'z intervalidan tez emas (6 soatlik manba — 6 soatda). Uzilish tugagach manba ≤ 1 soatda
  qayta tekshiriladi va banner o'zi yo'qoladi.
- Jonli: Sputnik Кыргызстан darhol qayta tekshirildi — 200, `degraded` (oxirgi 10 urinishda xatolar bor; banner'da
  yo'q), `failing_total = 0`. Manba `cyber_filter` li (kuniga 0–1 hodisa) — tiklanishda yangi hodisa yo'qligi normal,
  RSS arxivi (100 ta) uzilish oralig'ini qamraydi. Testlar: `test_scheduler.py` (+2: chegara qoidasi; DNS → timeout →
  503 × 4 ssenariysi — har kutish ≤ 1 soat, banner'da ko'rinadi, tiklanganda yo'qoladi, 403 esa uzoqroq kutadi;
  eski 6 soatlik chegara bilan test yiqiladi — 21 383 s).

### "BleepingComputer — so'rovlar cheklangan (HTTP 429)" banneri (2026-11-18)
- Sabab: manba `google_news` turi — saytning o'zi emas, Google News RSS so'raladi; 7 ta Google News manbasi bitta
  IP'dan (~13 so'rov / soat) va Google vaqti-vaqti bilan 429 qaytaradi (24 soatda ~4 marta, keyingi urinish o'tadi).
  `RateLimited` `SourceBlocked` dan meros — birinchi 429 dayoq "blocked" → Events banneri "ishlamayapti". Rasm
  ishchisi bunga aloqasi yo'q (BleepingComputer havolali hodisa yo'q, Google News havolalari rasm uchun ochilmaydi).
- Tuzatish: 429 — ketma-ket `DOWN_AFTER` (3) marta yoki sayt ≥ 1 soat kutishni so'rasa (`Retry-After`) "blocked",
  aks holda "degraded" (banner'da yo'q). `http.py`: `news.google.com` ga so'rovlar orasida 20–40 s (bir nechta
  manba bir paytga to'g'ri kelsa ham ketma-ket emas); 429 dan keyin xostga 90–300 s tanaffus (boshqa manbalar ham
  darhol urinmaydi); navbatda kutish (`GATE_WAIT`) manba tezligiga qo'shilmaydi ("sekin" deb belgilanmasin).
- Jonli: BleepingComputer qayta tekshirildi — 200, banner bo'sh. Testlar: `test_scheduler.py` (+3: bitta 429 —
  degraded / 3 marta — blocked va banner, Google oralig'i va 429 tanaffusi, kutish tezlikka qo'shilmaydi).

### Rasmli yangiliklar: dashboard kartalari va Telegram postlari (2026-11-18)
Egasi talabi: har yangilik — mavzuga mos rasm, aniq sarlavha, rubrika, daraja, qisqa matn, tuzilgan ma'lumotlar,
vaqt, manba va havola; kanal — "bot lentasi" emas, professional nashr ko'rinishi.

- **Rasmlar** (`app/services/media/`, migratsiya `0023_event_images`; zaxira:
  `~/osint-backups/osint-pre-media-20261118-151047.sql`). Har hodisa — 16:9 rasm (1280×720 va 640×360 JPEG,
  `backend/media/`, git'da yo'q; jadvalda tur, asl URL, versiya):
  1. maqolaning o'z rasmi — RSS media / og:image / twitter:image (`source.py`): faqat yangilik saytlari;
     Telegram, API-trekerlar, Google News, .onion, maxfiy kategoriyalar (leak, darkweb-sale, credentials,
     defacement, ransomware) va yashirin / jamoat manbalari — hech qachon (sizib chiqqan ma'lumot skrinshoti
     kanalga tushmasin). `HttpFetcher` (SSRF himoyasi, xost bo'yicha pauza), hajm / o'lcham / landshaft / "tekis"
     / shaffof logotip tekshiruvi; bir nechta hodisadagi bir xil rasm — saytning umumiy rasmi → ishlatilmaydi;
     saytlar avtomatik yasaydigan "matnli ijtimoiy karta" (habr.com/share/...) ham;
  2. aks holda — platforma chizgan illyustratsiya (`art.py`, Pillow + numpy, tashqi servis / kalit yo'q):
     rubrika rangidagi gradient, naqsh (tarmoq / mikrosxema / radar / to'r / bokeh), mavzu ikonkasi (24 ta:
     qalqon, qulf, ma'lumotlar bazasi, qarmoq, neyron tarmoq, antenna, bino ...), Markaziy Osiyo — bayroq ranglari
     chizig'i; matn, logotip, odam yo'q; urug' — hodisa ID (har hodisaning o'z rasmi, qayta chizilsa ham bir xil);
  3. chizish xato bersa — rubrika zaxira rasmi. Rasmsiz hodisa / post bo'lmaydi.
  Fon ishchisi (scheduler, alohida vazifa, 12 ta / tick, 90 s): yangi hodisalar eng yangisidan; API so'rovi rasm
  hali yo'q bo'lsa — tarmoqsiz illyustratsiya chizadi (bir vaqtda ≤ 4), ishchi keyin maqola rasmini topsa
  almashtiradi. Housekeeping — o'chirilgan hodisalar fayllari. Kategoriya qo'lda o'zgarsa — illyustratsiya qayta.
- **Rubrika** (`rubric.py`): cyber, vulnerability, ai, tech, telecom, economy, politics — aniq kiber kategoriya →
  cyber / vulnerability; `other` / `advisory` / `ddos-outage` — kalit so'zlar (sarlavha 3 ball, matn 1 ball,
  teng bo'lsa qat'iy tartib). Platforma kategoriyalari o'zgarmadi (batafsil, filtrlar ishlaydi).
- **API**: `/api/events` har elementda `image {url, thumb, kind}` (HMAC-imzoli havola — `<img>` sarlavhasiz
  ochadi; imzosiz 404) va `rubric`; `GET /api/media/events/{id}.jpg?size=s|l&v=&sig=`.
- **Telegram posti** (`render.py`, `planner.py`, `sender.py`): `sendPhoto` + HTML izoh — "🛡 KIBERXAVFSIZLIK |
  🇺🇿 O'ZBEKISTON", daraja (faqat o'rta+), sarlavha, vaqt, 1–2 gap, 📌 asosiy ma'lumotlar (faqat manbada bor
  maydonlar: CVE aynan, CVSS matnda yozilgan bo'lsa, guruh, soha, yozuvlar), ⚠️ nima uchun muhim (ustuvorlik
  sabablari), ✅ tavsiya (kategoriya shabloni), 🔎 manba + ishonchlilik, hashtag, "🌐 Asl manbani ochish" tugmasi.
  Til modeli yozmaydi (spetsifikatsiya qoidasi). Izoh ≤ 1000 (UTF-16; chegara 1024): sig'masa avval "nima uchun
  muhim", ikkinchi gap tushadi, ma'lumotlar 3 qatorga; tavsiya / ma'lumotlar baribir sig'masa — `followup` posti
  (rasmli postga javob, ovozsiz; asl post chiqmaguncha kutadi, asl post yiqilsa tashlanadi). Telegram rasmni
  rad etsa — zaxira rasm bilan bir marta; HTML xatosi — oddiy matn. `PUBLISHER_PHOTOS=false` — oldingidek matn.
  Rasm uchun kutish: `PUBLISHER_IMAGE_WAIT_MINUTES` (3; 2026-12-09 dan 2) — fon ishchisi maqola rasmini qidirib
  ulgursin.
- **Dashboard kartalari** (`EventCard.tsx`, `events/page.tsx`; frontend subagenti, ko'rib chiqildi): to'r — mobil 1,
  `lg` dan 2 ustun; har karta tepasida 16:9 rasm (`image.thumb`, lazy), rasm ustida rubrika (chapda), o'rta+
  jiddiylik / ustuvorlik (o'ngda), pastda "Foto: {nashr}" yoki "Illyustratsiya" (haqiqiy foto deb o'ylanmasin);
  rasm yo'q / yuklanmasa — tokenli o'rinbosar. Sarlavha, 3 qator matn, kategoriya / kanal / davlat filtr chiplari,
  manba, vaqt, aktor, kalit so'zlar, "boshqa manbalar", admin kategoriya tahriri, asl matn, "Manbani ochish" —
  hammasi saqlangan; teng balandlik, pastki qator mahkam. Skeleton yangi kartaga mos. i18n: `events.rubric.*`,
  `events.card.illustration/photoCredit` (uz-Cyrl generatsiya).
- **CLI**: `channel.py preview ID --save media/preview` — postlar rasm turi, uzunligi, javob xabari, rasm fayli.
- **Tekshirildi:** `test_media.py` (40: rubrika va motiv, illyustratsiya — deterministik / noyob / hamma ikonka,
  saqlash va imzo, og:image tahlili, xavfsizlik qoidalari, SSRF — ichki manzilga so'rov ketmaydi, maxfiy
  kategoriya — tarmoqqa chiqilmaydi, saytning umumiy rasmi, zaxira, fon ishchisi, API, RSS rasmi),
  `test_publisher_feed.py` (+10: yangi post tuzilishi, CVE/CVSS aynan, izoh chegarasi va javob xabari, rasmli
  yuborish multipart, javob tartibi, rasmni kutish, rad etilgan rasm, matn rejimi). Jonli: illyustratsiyalar va
  manba rasmlari ko'zdan kechirildi (92 ta maqola rasmi birinchi soatda; Habr matnli kartalari chiqarildi);
  OpenJDK (UZCERT, maqola rasmi) va O'zbekiston ransomware (illyustratsiya) postlari yangi ko'rinishda qurildi.
  **Jonli:** birinchi rasmli post — kanal «osint», post 203 (Telegram message 84, 15:48): sendPhoto qabul
  qilindi, HTML formatlash tanildi (entities bor), illyustratsiya (Google News havolasi — maqola rasmi olinmaydi).
  Shundan keyin `#other` o'rniga rubrika tegi (#economy, #ai ...; kiber rubrikada — tegsiz).
  Frontend: `npm run typecheck`, `npm run test:i18n` (976 kalit × 4 til), production smoke (23 tekshiruv) va `MATRIX=1` (144 tekshiruv: light / dark × uz / uz-Cyrl / ru / en ×
  desktop / 360px) — "Hammasi toza", desktop / 360px, light / dark skrinshotlari ko'zdan kechirildi. Backend: 588 test.
- **Cheklovlar:** illyustratsiya — mavzuli, lekin aniq voqea surati emas (AI-rasm servisi ulanmagan: kalit va
  pul talab qiladi; ulash uchun `media/service.py::_draw` yagona joy). "Murakkab texnik matnni sodda o'zbekchaga"
  — faqat NLLB tarjimasi + shablonlar (til modeli taqiqlangan). Maqola rasmi manba saytniki (muallif belgisi
  bo'lishi mumkin) — `MEDIA_SOURCE_IMAGES=false` bilan o'chiriladi.

### Yangiliklar lentasi kanali (o'zbek kirill) — Bosqich 3/4 ning bir qismi (2026-11-18)
- Egasining talabi: "yangiliklarni https://t.me/+53mtgEkGJhdjMzky kanaliga yuklab borsin, har biri o'zbekcha" →
  tanlov: **hamma hodisa** (global ham, kuniga ~220), **o'zbek kirill**. Spetsifikatsiyadan chetlanish: rahbariyat
  kanali faqat kritik + brifinglar edi; bu kanal — lenta (`scripts/channel.py add --feed`).
- Kod (`services/publisher/`): `render.py` — post (sarlavha qatori: band nuqtasi + yorliq · bayroq + davlat ·
  kategoriya; tarjima qilingan sarlavha, 1–2 gap, Toshkent vaqti, ishonchlilik + manbalar, yuqori/kritikda tavsiya,
  ASCII hashtag, "Manbani ochish" tugmasi; URL / email / telefon / @mention / emoji / reklama qatorlari olib
  tashlanadi, .onion va fayl havolalariga tugma yo'q; kirill — tozalashdan KEYIN, faqat matn maydonlariga; ≤ 900
  belgi). `planner.py` — har 30 s: nomzodlar (enabled_at dan keyin, 24 soat, baseline emas, band / davlat / global /
  kategoriya filtri), `dedup_key=alert:<id>`, tarjimani kutish (`require_translation` — asl matn hech qachon,
  6 soatdan keyin `skipped/translation_missing`), rejim (dry_run → `skipped/dry_run` matni bilan; review / yagona
  manbasi underground → `awaiting_approval`), sokin soatlar, kunlik chegara. `sender.py` — har 5 s, chat bo'yicha
  ≥ 1,1 s va ≤ 18/daqiqa; 429 / parse xatosi (oddiy matn) / 403 (kanal down) / 401 (bot invalid) / tarmoq;
  `sending` → restartda `unknown`; 6 soatda `expired`. `updates.py` — long poll: `my_chat_member` → `bot_chats` va
  kanal sog'lig'i, `/start` → Telegram ID. `runner.py` — o'z advisory lock'i (`72_620_261_115`), token yo'q — faqat
  dry-run (`bot_status=token_missing`); `main.py` lifespan'da.
- Migratsiya `0022_require_translation`: `channel_destinations.require_translation`, `max_instant_per_day` chegarasi
  100 → 1000 (downgrade 100 ga qisqartiradi). `core/i18n.py`: `pub_*` katalogi (avvalgi sessiyadan WIP) + 
  `pub_conf_tracker`, `pub_conf_community`, `pub_start_reply`, `pub_review_unavailable`; `pub_t_outage` uz `{place}`.
  `0021_category_texts` (WIP: `explain_*`, `action_*`) ham shu commit'da.
- 🔔: `channel_down`, `bot_token_invalid`, `post_unknown`, `webhook_conflict` o'z matni bilan (uz/ru/en + uz-Cyrl).
- Tekshirildi: 21 yangi test (soxta Telegram, `httpx.MockTransport`; token xato/log/bazaga tushmaydi); haqiqiy
  baza ustida vaqtinchalik dry-run kanali — 60 post, kirill, ≤ 518 belgi. **Tekshirilmadi:** haqiqiy Telegram
  (token yo'q), Telegram orqali tasdiqlash (review chat), brifing / haftalik hisobot, admin "Kanal" sahifasi.
- **Ulandi (2026-11-18):** bot @messageosi_nt_bot, kanal «osint» (`-1004306867669`, yopiq) → manzil `[5] osint`, `--feed`, sinov xabari yuborildi (message_id 4), `mode=auto`. `my_chat_member` kelmadi (bot token qo'yilishidan oldin qo'shilgan) — zaxira yo'l qo'shildi: kanaldagi istalgan post (`channel_post`) yoki botga forward qilingan kanal posti → `getChatMember` → `bot_chats`.
- Kanal tili egasi talabi bilan **o'zbek lotin** (`set 5 lang=uz`, 2026-11-18): kirillda inglizcha nomlar buzilardi ("PIXELLEAKS" → "ПИХЕЛЛЕАКС").
- Kanal qamrovi egasi talabi bilan **faqat Markaziy Osiyo** (`set 5 countries= include_global=false`, 2026-11-18):
  `scope=regional` hodisalarning hammasi (hudud filtri — 5 davlat; ~17/sutka), jumladan davlati aniqlanmagan
  regional hodisalar (davlat ro'yxati bilan filtr ularni tashlab yuborardi). Navbatdagi 1 ta global post rad etildi.
- **Kanalda takror voqea yo'q** (egasi talabi, 2026-11-18): bitta voqeani bir necha nashr turli tilda yozsa (masalan,
  qozog'istonlik gumonlanuvchining Italiyadan ekstraditsiyasi — 6 ta maqola), yig'ish dedup'i (original sarlavhalar)
  ularni birlashtirmaydi. `publisher/stories.py`: kanal tilidagi tarjima (sarlavha + matn boshi) bo'yicha IDF-kosinus
  (korpus — 14 kunlik tarjimalar, soatiga keshlanadi) + umumiy noyob nomlar (Rezet, Kaspersky, Italiya, "278,3");
  veto — boshqa davlat, 48 soatdan uzoq, bir manba bir tilda (UZCERT'ning turli e'lonlari). Planner: shu kanalga
  48 soatda chiqqan voqea bo'lsa — `skipped / duplicate`, `meta.duplicate_of_event/post`; tashlangan nusxalar ham
  solishtiriladi (guruh tranzitiv). Jonli simulyatsiya: 120 mintaqaviy hodisa → 89 post, 31 takror (hammasi haqiqiy
  takror: Turla/Cereal, 278,3 mlrd, Oliy sud bazasi, Rezet, Kaspersky, Qirg'iziston banklari); noto'g'ri birlashish
  yo'q. Testlar: `test_publisher_feed.py` (+5: tillararo takror, turli voqealar, planner, bir tick ichida, tranzitiv).
- Ishga tushirish (egasi): @BotFather → bot; botni kanalga admin ("Post messages"); `backend/.env` ga
  `TG_BOT_TOKEN=...`; keyin konteynerni qayta yaratish (`docker-compose stop backend && docker-compose rm -f backend
  && docker-compose up -d backend`), so'ng `python scripts/channel.py chats` → `add --chat <id> --name ... --feed`
  → `preview` → `test` → `set <id> mode=auto`.

### Tarjima navbati: "til almashtirdim, kontent o'zgarmadi" (2026-11-18)
- Sabab: NLLB servisi (umumiy GPU, `batch_size=16`) band paytda 15–40 s javob beradi; worker 64 talik paketni 30 s
  kutardi → butun paket timeout, 3 urinishdan keyin `failed` (ru ~37%, uz ~41% qatorlar tarjimasiz; eng yangi
  hodisalar lenta tepasida inglizcha / asl tilda qolardi).
- `services/i18n/worker.py`: paket ≤ 16 matn / 4000 belgi; timeout'da paket ikkiga bo'linib darhol qayta yuboriladi,
  ketma-ket 2-timeout'da navbat 5 daqiqa tanaffus (`stopped="timeout"`); bitta chaqiruv ≤ 150 s (`time_budget`,
  qolgani keyingi tick'da, urinish hisoblanmaydi); backoff ≤ 60 daqiqa; vaqtinchalik xato bilan `failed` qator
  6 soatdan keyin o'zi `pending` ga qaytadi (`requeue_due_failed`; 422 / noma'lum til — `next_attempt_at` siz, qaytmaydi);
  navbat so'rovi `populate_existing` bilan.
- `translator.py`: `TranslationTimeout` (alohida xato turi); `/model` javob bermasa standart chegara 10 daqiqa
  keshlanadi (avval har paket oldidan sekin `/model` kutilardi). `TRANSLATE_TIMEOUT_SECONDS` standarti 30 → 90.
- Frontend `lib/api.ts::currentLocale`: `uz-Cyrl` cookie "uz" deb o'qilardi → backend xabarlari lotinda kelardi.
- Testlar: +7 (paket hajmi, bo'lish, tanaffus, avto-qayta navbat, `/model` keshi).
- Ma'lum: saqlangan tekshiruv natijalari (username/email/telefon/domen) tekshiruv paytidagi tilda qoladi — dizayn
  (`core/i18n.py`), yangi tekshiruv tanlangan tilda.

### Rahbariyat kanali — Bosqich 2: nashr ma'lumot modeli (2026-11-17)
- **Migratsiya `0020_publishing`** (downgrade bor), modellar `models/publisher.py`:
  - `channel_destinations` — nom, `chat_id` (dry-run uchun bo'sh bo'lishi mumkin), chat nomi / turi / `chat_username`
    (bor bo'lsa — ochiq kanal), `topic_id`; `lang` (uz | uz-Cyrl | ru | en), `mode` (dry_run | review | auto,
    standart dry_run), `is_test`; qamrov: `countries` (standart 5 ta), `include_global`, `categories` (bo'sh = hammasi),
    `instant_min_band` (critical), `brief_min_band` (medium); jadval: kunlik (08:30, Du–Ju), haftalik (Du 08:45);
    sokin soatlar 22:00–07:00 va `quiet_policy` (`uz_sound` — faqat O'zbekiston kritik ovozli, boshqa kritik ovozsiz,
    high — brifingga; `all_silent`; `hold`); `max_instant_per_day` (6); `protect_content` (standart **false** —
    rahbarlar postni xodimlariga forward qilib topshiriq beradi), `show_original`, `explain_terms`; holat: `enabled`,
    `enabled_at` (yaratilganda — hozir: yoqish eski hodisalar bilan to'ldirmaydi), pauza + sabab, sog'liq (`status`
    unknown/ok/down, `down_since`, oxirgi muvaffaqiyat / xato, ketma-ket xatolar, `rights` + tekshirilgan vaqt).
  - `channel_posts` — tur (alert, group, daily, weekly, update, correction, test), `event_ids` (GIN indeks),
    `(destination_id, dedup_key)` noyob, 11 holat (check), muzlatilgan `text` + `edited_text` (`final_text`), tugmalar,
    `photo` (haftalik grafik PNG), `silent`, `reply_to_post_id` (SET NULL), yetkazish (`chat_id`, `message_id`,
    `scheduled_at`, urinishlar, keyingi urinish, `last_error` — token yashirilgan, `skip_reason`), tasdiqlovchi (web
    foydalanuvchi yoki Telegram id / ism, vaqt), tekshiruv chatidagi qoralama id, yuborish paytidagi band va manbalar
    soni, `meta`. Tozalanmaydi (≥ 1 yil talabi; hodisalar 90 kunda o'chsa ham post qoladi — `event_ids` FK emas).
  - `bot_chats` (chat_id PK, tur, nom, username, botning holati va huquqlari, kim qo'shgani), `reviewers`
    (`tg_user_id` noyob, platforma foydalanuvchisiga bog'lanishi mumkin), `publisher_state` (id = 1: offset, umumiy
    pauza, tekshiruv chati, bot holati — unknown/missing/ok/invalid/conflict/error).
- `services/publisher/outbox.py` — `insert_post` (`INSERT ... ON CONFLICT DO NOTHING`: restart va ikki marta ishlagan
  tsikl takror post yaratmaydi), `get_state`, `find_post`. Test seed'iga `publisher_settings`, `publisher_state`.
- AdminAlert uchun yangi ustun kerak emas: kanal ogohlantirishlari `data.destination_id` bilan (Bosqich 4).
- **Tekshirildi:** `test_publisher_model.py` (standart qiymatlar, 5 cheklov, dedup idempotentligi, holat / tur
  cheklovlari, `final_text`, javob havolasi SET NULL, kaskad, holat qatori, bot_chats, reviewers noyobligi);
  `test_migrations.py` (up/down/up); jonli baza: 0020 qo'llandi, standart qiymatlar (tranzaksiyada qo'shib, rollback);
  to'liq pytest.
  **Tekshirilmadi:** —

### Rahbariyat kanali — Bosqich 1: ustuvorlik (2026-11-17)
- **Migratsiya `0018_priority`**: `events.priority` (smallint, indeks), `priority_band` (low/medium/high/critical, check),
  `priority_reasons` (JSONB `[{code, points, arg?}]`); `sources.reliability` (official / tracker / media / community /
  underground) — turi va nomidan seed: official 7 (CISA KEV, NVD, UZCERT, KZ-CERT, CERT.TJ, KG-CERT, sts.kz), tracker 9,
  underground 9 (TG_LEAK_CHATS / leak qat'iy kategoriyali chatlar), community 34, media 62; `watchlist` jadvali —
  `TG_EXTRA_KEYWORDS` dan 20 ta tashkilot / brend (joy nomlari olinmadi; umumiy so'zlar "soliq", "mehnat", "ipoteka"
  yolg'iz alias emas — aniq nom bilan); `publisher_settings` (id = 1) — og'irliklar va band chegaralari (spetsifikatsiya
  jadvali). Downgrade bor.
- **Sof funksiya** `services/publisher/priority.py::compute` — ball 0–100, band, sabablar (planner, Events va
  simulyatsiya bir xil natija oladi). `record_count` — `pwn_count` yoki matndan ("8.3M records", "40M-record",
  "44,080-member", "1,2 млн записей"). Manba identifikatori — "X (Google News)" = "X" (nusxa qayta sanalmaydi).
  Global + kuzatuvsiz → ball 39 gacha, band low (`global_cap` sababi manfiy ball bilan — ball va band mos).
  Hodisa `severity` si ishlatiladi (kategoriya jiddiyligi + ulagich ko'targan daraja, masalan KEV) — spetsifikatsiyadagi
  "category severity" bilan bir xil manba.
- **Kuzatuv ro'yxati** (`publisher/watchlist.py`): butun so'z, apostrof variantlari (`filters._kw_regex`), o'zbekcha
  lotin ↔ kirill avtomatik (jaybi); sarlavha, matn, tarjimalar, `matched_keywords`, `extra.victim/domain`.
- **Sohalar**: `dedup._SECTORS` + `geo.SECTOR_NAMES` ga ENERGY / TRANSPORT ("airways", "pipeline", "power" — ataylab
  yo'q: "PowerShell", CI "pipeline" shovqini).
- **Qayta hisoblash** (`publisher/scoring.py`): `store_items` (yangi + boshqa manba qo'shilgan — `touched_ids`),
  tarjima tugaganda (`ProcessStats.done_event_ids`), admin kategoriyani o'zgartirsa, qayta tasniflash, kategoriya
  jiddiyligi / o'chirish, manba ishonchliligi (shu manba, 14 kun), kuzatuv ro'yxati va og'irliklar (14 kun),
  housekeeping — `priority is null` (migratsiyadan keyin 1193 ta hodisa shu yo'l bilan hisoblandi).
- **API**: `GET /api/events?band=...` (va eksport), `EventItemOut.priority/priority_band/priority_reasons`; CSV/JSON
  eksportga `priority`, `priority_band` ustunlari; admin: `/api/admin/publisher/watchlist` (CRUD, `/{id}/test`,
  `POST /watchlist/test` — saqlanmagan yozuvni sinash, 30 kun), `/api/admin/publisher/settings` (GET/PUT, band
  tartibi tekshiriladi); manba formasi / import / eksport / arxiv — `reliability`.
- **Frontend**: Events kartasida `PriorityBadge` ("Yuqori · 65"; bosilganda / ustiga kelganda sabablar ro'yxati —
  telefonda ham), filtr panelida "Ustuvorlik" (band) guruhi va chip; admin manba formasida "Ishonchlilik" tanlovi.
  Tarjimalar uz/ru/en + uz-Cyrl (963 kalit × 4).
- **Jonli tekshiruvda topilgan va tuzatilgan (`0019`)**:
  1. ransomware qoidasidagi `qilin` stem o'zbekcha "jalb **qilin**adi" ga mos kelardi — Kun.uz "Kiberfiribgarlikka
     qarshi tezkor markaz ochiladi" ransomware / critical bo'lib 🔔 bergan. Endi butun so'z; faqat shu stem bilan
     tasniflanganlar qayta tasniflandi (1 ta → other; 3 ta haqiqiy Qilin hodisasi ransomware'da qoldi).
  2. kuzatuvdagi IIV va DXX — 5 ta moslikning 5 tasi ular hodisani **xabar qilgan** yangiliklar edi (pora, markaz
     ochilishi) → o'chirib qo'yildi (izoh bilan; admin yoqa oladi).
- **Jonli taqsimot** (1200 hodisa): regional — critical 3, high 10, medium 21, low 68; global — medium 1, qolgani low.
  Kalibrlash (kunlik tezkor xabarlar soni) — Bosqich 6 da.
- **Tekshirildi:** `test_publisher_priority.py` (30 test: og'irliklar, bandlar, global chegara, yozuvlar soni,
  kuzatuv — lotin/kirill/apostrof/butun so'z/domen, store_items + birlashish, kategoriya o'zgarishi, housekeeping,
  kuzatuv CRUD + qayta hisoblash, sozlamalar PUT + validatsiya, ishonchlilik seed / API, band filtri);
  `test_categories.py` (+3 Qilin misoli); to'liq pytest (5 m 29 s, migratsiyalar up/down/up); typecheck, i18n,
  frontend qayta qurildi, smoke (14 sahifa × 2) toza; CDP: Events `?band=critical,high` — 10 karta, sabablar oynasi
  (desktop va 360 px, gorizontal skroll yo'q).
  **Tekshirilmadi:** kuzatuv / sozlamalar admin UI (Bosqich 5 da).

### Rahbariyat kanali — Bosqich 0: poydevor (2026-11-17)
- Tarmoq `feat/telegram-channel`, baza nusxasi (yuqorida), spetsifikatsiya `docs/telegram-channel-spec.md` (o'zgarishsiz).
- Sozlamalar (`core/config.py`, `.env.example`): `TG_BOT_TOKEN` (bo'sh — faqat dry-run), `PUBLISHER_ENABLED=true`,
  `PUBLISHER_TRANSLATION_WAIT_MINUTES=10`, `PUBLIC_APP_URL` (bo'sh — "Platformada ochish" tugmasi yo'q).
  `NOTIFY_TELEGRAM` hujjatlarda "eski (legacy)" deb belgilandi (o'zgarmadi).
- `services/publisher/bot.py` — httpx ustida Bot API mijozi (getMe, getWebhookInfo, getUpdates, getChat, getChatMember,
  sendMessage, sendPhoto (multipart), editMessageText, editMessageReplyMarkup, deleteMessage, answerCallbackQuery).
  `raise_for_status` yo'q — javob JSON'idan `ok/error_code/description/parameters`. Xato turlari: `BotRateLimited`
  (`retry_after`), `BotUnauthorized` (401/404), `BotForbidden` (403), `BotBadRequest` (`is_parse_error`,
  `chat_not_found`, `too_long`, `not_modified`, `message_gone`), `BotConflict` (409), `BotNetworkError` (tarmoq,
  timeout, 5xx, JSON emas), `BotTokenMissing`. Token: `redact()` har xato matnida, httpx istisnosi zanjirsiz
  (`from None`), `httpx` / `httpcore` / `osint.publisher` loggerlariga yashiruvchi filtr (httpx INFO satri URL'ni token
  bilan yozadi).
- Bot API hujjati 2026-11-17 da o'qildi: versiya **10.4** (2026-11-09; spetsifikatsiyada 10.3). Farqlar: `my_chat_member`
  standart keladi; 409 Conflict hujjatda yozilmagan (himoyaviy ishlov); `sendRichMessage` bor — ishlatilmaydi.
- **Tekshirildi:** `test_publisher_bot.py` (13 test: so'rov shakli, multipart, 8 xato turi + 2 tarmoq xatosi — token
  xato matni, repr, traceback va loglarda yo'q); to'liq pytest; backend qayta ishga tushdi.
  **Tekshirilmadi:** haqiqiy Telegram (token yo'q).

### 2026-11-14, 2-sessiya davomi (Bosqich 12: Markaziy Osiyo + kiber/leak filtri, "bugundan boshlab")
Foydalanuvchi talabi: *"yangiliklar bugundan boshlab ko'rsatilsin, eskilari kerak emas; mazmuni kiberxavfsizlik yoki data leak
bo'yicha, Markaziy Osiyo davlatlari uchun bo'lsin"*.
- **Boshlanish sanasi** — `EVENTS_SINCE` (`backend/.env` da `2026-11-14`; bare sana = Toshkent vaqti bilan kun boshi):
  undan oldingi hodisalar **barcha kategoriyalarda** yig'ilmaydi va har tsiklda bazadan o'chiriladi (`collector.is_expired`,
  `_purge_expired`). `GET /api/events/status` → `since`; Events panelida "14 noy 2026 dan boshlab". Bo'sh qiymat = chegara yo'q.
  ⚠️ Bu 2023-yildan beri yig'ilgan 6 ta ransomware yozuvini ham o'chirdi (foydalanuvchiga aytilgan). Tozalashdan oldingi to'liq nusxa
  (141 qator): `~/osint-events-backup-2026-11-14.sql` (repodan tashqarida; `backend/data/` root'ga tegishli — yozib bo'lmadi).
- **Hudud filtri** — endi 5 davlat (UZ, KZ, KG, TJ, TM): `feeds.REGION_KEYWORDS` (davlat/shahar o'zaklari lotin+kirill, `.uz .kz .kg .tj .tm`
  domenlari, "central asia"...). `UZ_KEYWORDS` — alias. `TG_UZ_FILTER=true` endi "Markaziy Osiyo filtri" (UI'da "MO filtr").
- **Mavzu filtri** — `TOPIC_STEMS` + `TOPIC_PATTERNS` (kontekstli regexlar: "утечка" yolg'iz emas, "мошенничество" faqat online
  kontekst bilan) − `TOPIC_NOISE` (киберспорт, "взлом квартиры", "утечка газа"). uz/ru/en, qisman kk.
- **Feed bayroqlari:** `cyber_filter` (mahalliy saytlar — faqat mavzu) va `region_filter` (xalqaro kiber-saytlar — faqat hudud;
  eski `uz_filter` endi shuning property'si). Mahalliy saytlar uchun qo'shimcha qoida: matnda chet el belgisi
  (`FOREIGN_MARKERS`: AQSH, FQB, KXDR, "global"...) bo'lib, mintaqa so'zi yo'q bo'lsa — yozuv tashlanadi (qayta bosilgan jahon
  yangiligi); manbaning o'z domeni ("...Tengrinews.kz") mintaqa belgisi hisoblanmaydi (`_strip_own`).
- **Manbalar: 5 → 55** (keyin +8 = 63, pastga qarang) (`feeds.py`): UZ (Gazeta, Kun, Spot, Daryo, UzDaily, Nuz, **UZCERT** — filtrsiz), KZ (Tengrinews, Kursiv,
  Profit.kz, DigitalBusiness, Sputnik), KG (24.kg, Kaktus, AKIpress, Kloop, Kabar, Sputnik), TJ (Asia-Plus, Sputnik),
  TM (Turkmen.news, Хроника Туркменистана), CentralAsia.media; xalqaro kiber (The Hacker News, SecurityWeek, The Record,
  DataBreaches, Securelist, Security Affairs, HackRead, Krebs, Dark Reading, ... + Xakep, SecurityLab, Anti-Malware, Habr, Kaspersky).
  403/Cloudflare berganlar qo'shilmadi (BleepingComputer, CyberNews, CISA...). 53 ta RSS parallel (16 tadan) ≈ 5 s.
- **ransomware.live:** endi bitta `/v2/recentvictims` so'rovi (oxirgi ~100 qurbon), `country` ∈ {UZ,KZ,KG,TJ,TM} yoki milliy domen
  bo'yicha filtr (rate limit 1/daq — 5 ta alohida so'rov o'rniga). Sarlavha: `[guruh] Qurbon (KZ)`.
- UI matnlari "O'zbekiston" → "Markaziy Osiyo" (sidebar, Events, landing, login/register, kategoriya tavsiflari).
- Agent: `osint-collector` (manbalar + filtr); sana chegarasi, chet el qoidasi, UI va tekshiruv — asosiy sessiyada.
- **Hozirgi holat:** baza tozalangan, lenta **bo'sh** (bugun mos hodisa chiqmagan — kutilgan holat). Jonli sinov (2117 ta RSS yozuv):
  mavzu filtridan 10 ta o'tdi, 6 tasi chet el qoidasi bilan tashlandi, qolgan 4 tasi 14-noyabrdan oldingi; UZCERT'ning 10 ta
  yozuvi ham 10–12-noyabrga tegishli.
- Tekshirildi: ✅ birlik testlar (hudud/mavzu/chet el/sana, konteyner ichida); ✅ jonli RSS (53 feed, 0 xato); ✅ purge (30 eski yozuv);
  ✅ `tsc`, build, smoke 22/22 (bo'sh lenta bilan).
- ⚠️ Tekshirilmadi: haqiqiy mos hodisaning oxirigacha yo'li (RSS → baza → UI → 🔔) yangi filtr bilan — bugun mos yozuv bo'lmadi;
  ransomware.live'da Markaziy Osiyo qurbonining kelishi (sun'iy javobda sinalgan); Telegram oqimi yangi kalit so'zlar bilan
  (faqat regex darajasida); qozoq/tojik/turkman tilidagi mavzu so'zlari real matnda.
- Sozlash: filtr juda qattiq/yumshoq bo'lsa — `feeds.py` dagi `TOPIC_*`, `FOREIGN_MARKERS`; eski hodisalar kerak bo'lsa —
  `EVENTS_SINCE` ni o'zgartirish/bo'shatish (manbalar hali qaytarayotganlarini yig'uvchi qayta yozadi).

### v2 dan keyin — "manbalar ishlayapti, ma'lumot kelmayapti" tahlili; xalqaro kiber-saytlar Global (2026-11-16)
- Foydalanuvchi: *"107 ishlaydigan manbadan ma'lumot keladiganga o'xshamayapti"*. Tahlil (quruq yurgizish, 48 soat):
  mahalliy yangilik saytlari (31, kiber filtri) — 830 element → 24 o'tdi (510 tasi mintaqa haqida, 27 tasi kiber);
  xalqaro kiber-saytlar (25, hudud filtri) — 168 → 1; `site:` Google News (3) — 0–1; Telegram (43) — kalit so'z
  filtri connector ichida (`source_runs.items` = filtrdan keyingi son), 39 tasidan hech qachon hodisa yo'q; sessiya
  2026-11-16 10:25 UTC gacha `auth_missing` edi. Xato yo'q — filtrlar (Markaziy Osiyo + kiber) kesadi: ~25–30
  regional hodisa / sutka. Sanalar to'g'ri (Dark Reading, ESET va b. — oxirgi maqolalar 11–13 noyabr).
- Foydalanuvchi tanlovi — 2-variant: migratsiya `0014_international_cyber_global` — RSS (`region_filter` yoqiq,
  `cyber_filter` o'chiq; 25 ta) va `site:` Google News (BleepingComputer, CyberNews, The Cyber Express — so'rovdan
  Markaziy Osiyo sharti olindi) → `scope=global`, hudud filtrisiz; `baseline_done=false` + ETag tozalandi —
  birinchi yig'ish ogohlantirishsiz (🔔 oqimi yo'q). `pipeline.store_items`: global manbaning (`it.scope` berilmagan)
  Markaziy Osiyo belgisi bor elementi → `regional` (+ `matched_keywords`) — asosiy lenta avvalgidek to'liq.
  Kutilgan oqim: ~80 global kiber yangilik / sutka ("Global" filtrida). Testlar: `test_global_cyber_sources.py`.
- HTTP 522 (HackRead — sayt serveri, Cloudflare ulana olmayapti): `http.SERVER_ERRORS` / `http_error_text` —
  5xx va Cloudflare 52x uchun izoh ("HTTP 522 — Cloudflare: sayt serveri javob bermadi ..."). `/api/events/status`:
  `failing` (yoqilgan down/blocked manbalar, ≤5: nom, sabab, HTTP, keyingi urinish, Retry-After) + `failing_total`;
  `last_error` endi manba nomi bilan. Events: qizil "Yig'uvchi xatosi" o'rniga sariq `FailingSources` ("N ta manba
  ishlamayapti — yig'uvchining o'zi ishlayapti ...", ro'yxat). `events.collectorError` kaliti olib tashlandi.
- 2026-11-17 tekshiruv: migratsiya jonli bazada qo'llangan (`alembic_version = 0014`). U **26** ta RSS'ni o'zgartirdi
  (25 ta yoqilgan + o'chiq "Have I Been Pwned" RSS — 0007 da API bilan almashtirilgan; zararsiz), test shunga moslandi.
  `downgrade` endi faqat `Global (0014)` belgili qatorlarni qaytaradi (keyin admin qo'shgan global RSS'ga tegmaydi).
  Jonli: 28 ta manba baseline'ni 03:38–04:01 UTC da tugatdi — 541 global (hammasi baseline, 🔔 yo'q) + 4 regional;
  `/api/events/status` → `failing_total=3` (Google News (RU) — 429; 2 ta Telegram chat — "Chat topilmadi yoki akkaunt
  a'zo emas": SecurelyContactingAZRAEL, crackedstatusupdate). The Record RSS'da `pubDate` ertangi (18-noyabr 01:20 GMT) —
  manbaning o'zi; lenta tepasida turib qolardi — pastdagi tuzatish bilan hal qilindi. To'liq pytest (3a67b8d) — hammasi o'tdi.
- **Kelajak sanasi cheklanadi** (foydalanuvchi: *"yes, cap future dates"*): `pipeline.store_items` — `published > now`
  bo'lsa `published = now` (yig'ish vaqti), asl sana `extra.published_original`. Migratsiya `0015_cap_future_published`
  mavjudlarini tuzatdi (`published > first_seen` → `first_seen`; jonli bazada 1 ta — The Record "Uber ... 150,000",
  endi 03:41 UTC); downgrade asl sanani qaytaradi. Test: `test_future_published.py`.
- **Telegram: chegaradan tashqaridagi chatlar** — foydalanuvchi SecurelyContactingAZRAEL va crackedstatusupdate ga qo'shildi,
  lekin xato qolaverdi: akkauntda 698 dialog, bu ikkisi 117- va 138-o'rinda (Telegram tartibi — oxirgi xabar sanasi;
  kam yoziladigan kanal pastda), yig'uvchi esa birinchi `TG_DIALOG_LIMIT=100` tasini ko'radi. Tuzatish:
  `telegram_user._resolve_joined_chat` — dialoglarda topilmasa username / ID bo'yicha aniqlanadi (avval sessiya keshi,
  so'ng `get_entity`), faqat a'zo bo'lingan kanal/guruh (`left`/bot/shaxsiy — rad), natija `_dialog_cache` ga.
  Jonli: ikkala manba `ok` (AZRAEL — 1 ta mos xabar). Test: `test_telegram_resolve.py`.
- **Admin chat tanlash — butun ro'yxat:** `/api/telegram/chats` endi `list_chats(full=True)` (chegarasiz, 5 daq. kesh;
  `?refresh=true` — `refresh_rate` limiti bilan), har chatda `monitored` va `archived`. `SourceForm` → `TelegramPicker`:
  qidiruv (nomi / @username / ID), "Yangilash", "Ko'rsatilgan: N / M", "✓ kuzatilmoqda" belgisi (4 til).
  Jonli: 227 chat (avval 105), birinchi so'rov 3.2 s, keshdan 0.1 s; 43 tasi kuzatilmoqda.
- **Telegram → Global** (foydalanuvchi tanlovi: *"All 43 channels"* + 🔔 *"Keep all"*). Tahlil (sessiya nusxasi bilan,
  faqat o'qish): 43 manbaning so'nggi 2728 xabaridan eski filtr (Markaziy Osiyo + `TG_EXTRA_KEYWORDS`) 31 tasini (~1%)
  o'tkazardi, kiber mavzusi — 460. O'zgarishlar:
  - Telegram ulagichi `scope=global` manbada kalit so'zni talab qilmaydi; kalit so'z topilgan xabar `regional`
    (`RawItem.scope`), `apply_filters` global manbada mintaqaga oid elementni kiber mavzusisiz ham o'tkazadi —
    asosiy lenta kamaymaydi. Regional Telegram manbasi — avvalgidek.
  - "Chet el" qoidasi faqat regional manbalarga (NewsNow 85 kiber yangilikdan 26 tasini — "FBI warns ..." —
    tashlardi). `FilterSource.scope` (yo'q bo'lsa regional).
  - Migratsiya `0016_telegram_global`: barcha `telegram_user` → global + `cyber_filter`, kursor (`state.last_id`)
    olib tashlandi, `baseline_done=false`. Arxivdan avtomatik yaratiladigan manbalar ham global + kiber filtri.
  - `RawItem.ignore_source_category`: "leak" kategoriyali chatning mintaqaga oid bo'lmagan global xabari
    klassifikator bilan (`extra.category_free`, `reclassify` ham hurmat qiladi). Sabab: baseline'da "Hi",
    "yo mb super hacker bro" kabi suhbat "leak" bo'lib qolgan — jonli oqimda Breachforums Databases v2 chati
    (~2300 xabar/kun) yolg'iz ~115 🔔/kun berardi. Mavjud 13 qator belgilandi, `reclassify` 9 tasini o'zgartirdi
    (leak → other 7, credentials 1, ddos-outage 1).
  - Jonli: 43 manba baseline'ni tugatdi, xato 0; 238 global (hammasi baseline, 🔔 yo'q, 21 manbadan; BugAlerts —
    100 tasi), regional Telegram 7 → 8. Testlar: `test_telegram_sources.py`, `test_connector_newsnow.py`.
  - ⚠️ Kuzatish kerak: BugAlerts (~300/kun, asosan `vulnerability` — 🔔 yo'q) Global lentani bosadi; kerak bo'lsa
    admin'da o'chirish yoki `scope=regional` ga qaytarish.
- **Events eksporti (CSV / JSON)** — backlog'dagi ⬜. `GET /api/events/export` (`services/events/export.py`):
  Events ro'yxati bilan bir xil filtrlar (`event_filters`, scope, `range`) va ko'rsatish tili (`localize`), eng yangi
  5000 ta; CSV — BOM + formula injection himoyasi (tashqi matn: Telegram, RSS), ustunlar: id, sanalar, scope,
  kategoriya, daraja, sarlavha/matn, havola, manba, kanal, davlatlar, soha, guruh, kalit so'zlar, also_reported_by,
  til, asl sarlavha; JSON — `filters`, `total`, `truncated`. CORS `expose_headers` (fayl nomi, son). Frontend:
  Events'da "Eksport: CSV · JSON" tugmalari (son yonida), natija matni ("N ta hodisa yuklandi" / chegara), 4 til.
  `statsApi.downloadCsv` ga ham formula himoyasi. Jonli: regional 92, global 959, 7 kun 1023 — fayllar brauzerda
  yuklandi (desktop + 360px). Test: `test_events_export.py`.
- **Telegram belgisi haqiqiy sonni ko'rsatadi:** Events'da "22 ta chat · hudud filtri" (`.env` `TG_CHATS` va
  `TG_UZ_FILTER`) eskirgan edi — kuzatilayotgani 43 ta manba, hammasi Global (0016). `/api/telegram/status` →
  `sources`, `global_sources` (yoqilgan `telegram_user` manbalari); belgi: "43 ta chat · Global: 43"; admin →
  Tizim → Telegram kartasida ham ikki yangi qator. Test: `test_telegram_resolve.py`.
  ⚠️ Ma'lum: manba xato matni (`last_error`) bazada o'zbek lotinida — kirill/rus interfeysda lotin ko'rinadi.
- **Sizish (leak) qoidalari kengaytirildi** (`0017_leak_rules`; foydalanuvchi: *"yes fix the leak rules"*).
  Sabab: `@dailydarkweb` ("TG: Dark Web Intelligence") va yangiliklardagi sizishlar "other" da qolib, 🔔 bermagan —
  "Infoblox confirms a third-party vendor breach", "GUINEA ... 2.8GB DATABASE, 8.3M RECORDS" (ball 0). Bo'shliqlar:
  yolg'iz "breach" (faqat "breached" / "data breach" bor edi), yozuvlar soni / hajm ("8.3M records", "40M-record",
  "2.8GB database"), "stolen ... data" (eski pattern "stole " dan keyin bo'shliq kutardi), "customer / member /
  consumer database", "citizen data", "data dump / theft / exposure", "data ... on dark web / cybercrime forum".
  Ransomware: "ransomware group/gang/operators" pattern — "ransomware group ... stolen data" maqolasi leak'ka o'tmaydi.
  Qoidalar ustidan yozilmaydi (admin tahrirlari saqlanadi) — faqat yo'q stem / pattern qo'shiladi; downgrade aynan
  shularni olib tashlaydi. Hodisalar: faqat shu o'zgarish ta'sir qilganlari (eski qoidalar saqlangan kategoriyani
  bergan) ko'chiriladi, oldingisi `extra.category_before_0017` da. Jonli: **42 ta → leak** (other 30, credentials 4,
  vulnerability 3, fraud 2, malware 2, darkweb-sale 1; ransomware'dan 0); 34 tasi baseline (🔔 yo'q), 8 tasi 🔔
  ro'yxatida, yangi o'qilmagan 0. Muhim topilma: #1262 "Qozog'iston Oliy sudi ma'lumotlari darknetda $50 000" —
  regional, avval "other". Chegaraviy (~6): "exploit X to breach Y" — vulnerability/malware edi; mavjud "breached"
  stem bilan izchil. Test: `test_categories.py` (11 yangi misol + qo'shish/olib tashlash).

### v2 dan keyin — bloklash / rate limit kutishi ko'rinadi; NewsNow doimiy (2026-11-16)
- Foydalanuvchi talabi: *"doimiy kuzatishi kk ... agar sayt bloklasa 5 min rate limitmi yoki qancha vaqt kk bo'lsa
  shunda ko'rinadigan qilib ber"*.
- Avval: 429 / 403 / challenge → `blocked`, kutish = max(backoff, Retry-After) hisoblanardi, lekin saqlanmasdi —
  rate limit va blok farqi va sayt so'ragan vaqt ko'rinmasdi.
- Migratsiya `0013_source_wait_info`: `sources.last_outcome`, `sources.retry_after_seconds`;
  `source_runs.retry_after_seconds`, `source_runs.wait_seconds` (mavjud manbalarga `last_outcome` tarixdan).
  `scheduler.run_source`: har urinishda yoziladi, muvaffaqiyatda `retry_after_seconds` tozalanadi; log'da ham.
  `RunSummary` / `TestResult` / API (`SourceOut`, `RunOut`, `RunNowOut`, `TestOut`) — yangi maydonlar.
- Frontend: `components/admin/sources/WaitInfo.tsx` — "Holat" ustunida (yoqilgan, oxirgi urinish xato bo'lsa):
  sabab + HTTP kodi (masalan "So'rovlar cheklangan · HTTP 429"), "Sayt 5 daq kutishni so'radi (Retry-After)"
  (Telegram — FloodWait), "Qayta urinish 31 daq dan keyin" — har soniya yangilanadi, ustiga olib borilsa aniq vaqt;
  muddat 45 s dan oshsa satr API'dan qayta o'qiladi. Tarix paneli va "Hozir ishga tushirish"/"Sinash" natijasida ham
  "Sayt so'ragan kutish" / "Keyingi urinishgacha". i18n: `adminSources.wait.*`, `runs.retryAfter|wait` (911 kalit × 4).
- Testlar: `test_scheduler.py` — bloklash parametrlari `last_outcome`/`wait_seconds`/`retry_after_seconds` bilan,
  yangi `test_rate_limit_wait_visible_then_cleared` (429 + Retry-After 300 → API → muvaffaqiyatda tozalanadi).
- Admin PATCH: oraliq **qisqarsa** keyingi urinish yangi oraliqqa tortiladi (avval eski uzun reja kutilardi), lekin
  `last_check_at + retry_after_seconds` dan oldin emas; uzaysa — reja o'zgarmaydi. Test: `test_admin_sources.py`.
- NewsNow (id 123) — admin API orqali **yoqildi**, foydalanuvchi talabi bilan oraliq **60 s** (jitter 20%;
  bloklansa backoff + Retry-After, endi panelda ko'rinadi). Birinchi urinish (14:28 UTC): HTTP 200, kartochka yo'q →
  xato. Ulagichga zaxira tahlil (kartochka belgilari bo'lmasa — `/A/<id>` havolalari, ota elementdan nashr/vaqt) va
  xatoga tashxis (`fingerprint`: hajm, `<title>`, `<article>`/`article-card`/`/A/` soni, `<script>`) qo'shildi.
  Keyingi urinish (14:46): 100 element o'qildi, 58 hodisa (baseline) — hammasida nashr va vaqt; kategoriyalar:
  other 26, leak 10, advisory 6 ... Events'da **Global** filtrida ko'rinadi.

### v2 dan keyin — NewsNow ulagichi (2026-11-16)
- Foydalanuvchi talabi: NewsNow'dan yangiliklar olish. Berilgan `newsnow/` papkasida dastur kodi yo'q — faqat boshqa
  loyihaning `pg_dump` nusxasi (2448 sarlavha, 2026-08-07…09-07, asl havola/matn yo'q). Papka `.gitignore` da; dump
  lokal alohida konteynerda: `cd newsnow && docker-compose up -d` (PostgreSQL 17, `127.0.0.1:5433`, parol
  `newsnow/.env`). Platformaga import qilinmadi (`EVENTS_SINCE` dan eski).
- NewsNow robots.txt: `anthropic-ai` (AI botlari) — butun sayt yopiq; `User-agent: *` uchun mavzu sahifalari ochiq,
  `?p=` sahifalash, `/A` (maqolaga o'tish), `/cgi`, `/share` ... yopiq. Sahifa tuzilishi foydalanuvchi brauzerda
  saqlagan sahifadan o'rganildi (Claude saytga kirmadi).
- `connectors/newsnow.py` (`kind=newsnow`, `config.url`): faqat newsnow.com / newsnow.co.uk, https, so'rov qatorisiz,
  yopiq yo'llar taqiqlangan, boshqa xostga redirect — xato. `article.article-card` → sarlavha, nashr
  (`<nashr> (NewsNow)`), `data-timestamp`, havola `c.newsnow.com/A/<id>?...` (saqlanadi, platforma unga kirmaydi),
  `extra.publisher_country`. Takror kaliti `newsnow:<id>` — havola qo'shimchasi ochilishlar orasida o'zgarsa ham
  bitta hodisa. Kartochka topilmasa — `ConnectorError` (challenge — `SourceBlocked`), jim `ok` emas.
- Migratsiya `0012_newsnow_source`: "NewsNow: Cyber Attacks" (`/us/Tech/Cyber+Security/Cyber+Attacks`) — **o'chiq**
  (`disabled`; yoqish — admin qarori), `scope=global` (Events standart ko'rinishi regional — toza qoladi), faqat
  kiber filtri, 30 daq, en, tarjima yoqiq. Saqlangan sahifada: 66 maqola → kiber filtrdan 43; ~9 tasi leak/ransomware
  (🔔 ham beradi). Faqat Markaziy Osiyo kerak bo'lsa — hudud filtri (o'sha sahifada 0).
- Testlar: `test_connector_newsnow.py` (21; fixture — saqlangan sahifadan 4 kartochka) + seed soni 78 → 79
  (`test_admin_sources`, `test_data_model`); migratsiya/scheduler/admin/html_list/followups to'plami ✅.

### v2 dan keyin — Telegram "Arxiv" papkasidagi kanal/guruhlar (2026-11-16)
- Foydalanuvchi talabi: *"telegramdagi archive chats dagi barcha kanal va guruhlarni ham monitoring qilsin"*.
- Avval: yig'uvchi faqat `TG_CHATS` dagi 22 chatni (har biri alohida manba, 0006 migratsiyasi) o'qirdi; dialoglar
  `iter_dialogs(limit=TG_DIALOG_LIMIT)` bilan — arxiv alohida so'ralmasdi.
- `telegram_user.py`: `iter_chat_dialogs()` — asosiy ro'yxat (folder 0, `TG_DIALOG_LIMIT`) + Arxiv (folder 1,
  `TG_ARCHIVE_LIMIT=500`), takrorsiz; `ChatInfo.archived`; `list_archived_chats()`; `_dialog_map` arxivni ham ko'radi
  (arxivdagi chat manbasi "topilmadi" bo'lmaydi). `GET /api/telegram/chats` → `archived` maydoni.
- `services/events/telegram_archive.py`: `TG_MONITOR_ARCHIVED=true` bo'lsa housekeeping'da (muvaffaqiyatdan keyin
  soatiga bir; sessiya yo'q bo'lsa 10 daqiqada qayta) arxivdagi har kanal/guruh uchun `telegram_user` manbasi:
  `Telegram: <nom> [<kalit>]`, 0006 bilan bir xil sozlama (10 daq, ochiq kanal — tarjima yoqiq, yopiq — o'chiq),
  `state.origin = "archive"`. Mavjud manba (username yoki ID bo'yicha, o'chirib qo'yilgani ham) tegilmaydi.
  Kalit so'z filtri (`TG_UZ_FILTER`, `TG_EXTRA_KEYWORDS`) boshqa Telegram manbalari bilan bir xil.
- `backend/.env`: `TG_MONITOR_ARCHIVED=true` (nusxa `.env.bak-*`); `.env.example` — `false` + izoh.
- Jonli: Telegram sessiyasi endi ulangan; arxivda 28 chat (15 kanal, 13 guruh) — 21 tasiga yangi manba, 7 tasi
  `TG_CHATS` da bor edi; 28/28 qamrab olingan. Sinov: ochiq kanal va yopiq guruh manbalari — `ok`, xabarlar o'qildi
  (`last_id` saqlandi), filtrdan o'tgani 0. ⚠️ Telethon sessiya fayli (SQLite) backend jarayonida band — ikkinchi
  jarayondan `get_client()` qilmang (`database is locked`), tekshiruv — `/api/telegram/*` orqali.
- Testlar: `test_telegram_archive.py` (2) + Telegram/manbalar testlari — 85 ✅.

### v2 dan keyin — frontend Docker'da, qayta yoqilganda avtomatik; LAN qaytarildi (2026-11-16)
- Foydalanuvchi talabi: platforma faqat tailnet'dan `https://<mashina>.<tailnet>.ts.net` da ochilsin (Serve, Funnel
  emas); LAN va internetdan 3000/8000 yopiq; localhost ishlab chiqish uchun qoladi. Reja: 1) Tailscale o'rnatish va
  `tailscale up --operator=$USER --hostname=<nom>` (foydalanuvchi o'zi, sudo; login URL'ni o'zi ochadi; sertifikatdan
  oldin nom tasdiqlanadi — CT loglariga tushadi); 2) 127.0.0.1 ga bog'lash; 3) `tailscale serve --bg`: `/` → :3000,
  `/api` → :8000/api (prefiks kesilishi curl bilan tekshiriladi); 4) `NEXT_PUBLIC_API_URL`, `CORS_ORIGINS`,
  `CORS_ALLOW_LAN=false`, `TRUSTED_PROXIES=172.18.0.1` (Docker gateway — X-Forwarded-For); 5) ufw (o'chiq; 22-port
  tegilmaydi); 6) yoqilganda avtomatik ishga tushish.
- ✅ 2-qadam: `docker-compose.yml` backend `127.0.0.1:8000:8000`; `package.json` `next dev|start -H 127.0.0.1`;
  `.env.example` va README LAN o'rniga reverse proxy / Tailscale.
- ✅ 6-qadam (foydalanuvchi OK berdi): compose'da `restart: unless-stopped` (db, backend; mavjud konteynerlarga
  `docker update` bilan ham), yangi `frontend` xizmati — `frontend/Dockerfile` (standalone; `NEXT_PUBLIC_API_URL`
  build arg — loyiha ildizidagi `.env` dan, `.env.local` image'ga kirmaydi; `HOSTNAME=0.0.0.0`, `USER node`,
  `public/` yo'q bo'lsa yaratiladi), port `127.0.0.1:3000:3000`. `docker.service` yoqilgan → qayta yoqilganda ko'tariladi.
- ✖ 1, 3, 4, 5-qadamlar (Tailscale o'rnatish, Serve, ts.net env, ufw) — **bekor**: foydalanuvchi *"menga tailscale ni
  OS dan o'chirish kerak edi, bo'ldi"*. Tailscale kompyuterda yo'q (paket, xizmat, apt manbasi, `tailscale0` — tekshirildi).
  Natija: platforma faqat shu kompyuterdan (localhost); LAN'dan ochish kerak bo'lsa — portlarni `0.0.0.0` ga qaytarish
  (`docker-compose.yml` 3000/8000, `backend/.env` da `CORS_ALLOW_LAN=true` allaqachon bor).
- Keyin foydalanuvchi LAN'ni qaytarishni tanladi: compose `0.0.0.0:3000` va `0.0.0.0:8000`, `next dev|start -H 0.0.0.0`;
  5432 — `127.0.0.1`. Frontend Docker'da va `restart: unless-stopped` qoldi.
  ⚠️ docker-compose 1.29: `up -d backend` `db` konfiguratsiyasi o'zgargani (`restart`) uchun db'ni ham qayta yaratdi va
  `KeyError: 'ContainerConfig'` bilan to'xtadi — eski db `<hash>_osint_db_1` nomida qoldi. Tuzatish: ma'lumot
  `osint_postgres-data` volume'da ekanini tekshirib, `docker rm <hash>_osint_db_1 && docker-compose up -d db backend`.
  Tekshirildi: ✅ ma'lumot joyida (users/events/sources), LAN IP orqali 3000/8000 — 200, 5432 — yopiq, CORS LAN — ruxsat,
  begona — rad; smoke LAN IP orqali (16 sahifa × desktop/360px) — toza.

### v2 dan keyin — API kalitlari tekshiruvi (2026-11-16)
- Foydalanuvchi `backend/.env` ga kalitlarni kiritdi; konteyner qayta yaratildi, kalitli manbalar dry-run qilindi:
  `RANSOMWARE_LIVE_API_KEY` ✅ (200), `OTX_API_KEY` ✅ (200), `CLOUDFLARE_API_TOKEN` ✅ (`/user/tokens/verify` — active),
  `ABUSECH_AUTH_KEY` ❌ — abuse.ch javobi `unknown_auth_key` (kalitning o'zi tanilmadi; auth.abuse.ch dan qayta olish kerak),
  `NVD_API_KEY` — bo'sh (ixtiyoriy; kalitsiz NVD vaqt tugashi bilan javob berdi).
- Tuzatildi: Cloudflare Radar API endi faqat `dateStart` bilan 400 qaytaradi ("The dateEnd must be after dateStart") —
  `cloudflare_radar.py` `dateEnd=now` ham yuboradi (test qo'shildi).
- Kalitli manbalar (86, 90–92, 94, 95) hali **o'chiq** (`enabled=false`) — yoqish admin → Manbalar.
- Eslatma: `.env` dagi kalit o'zgarsa backend konteynerini **qayta yaratish** kerak (`stop && rm -f && up -d`):
  `env_file` qiymatlari `os.environ` da qoladi va `api_key_for` ularni `.env` faylidan ustun qo'yadi.

### v2 dan keyin — "Ўзбекча" interfeysi va `translit_uz` → jaybi dvigateli (2026-11-16)
- Foydalanuvchi talabi: *"ikkalasini ham jaybi dvigateliga o'tkaz"* — (a) eski `translit_uz` o'rniga latin.jaybi.uz
  dvigateli; (b) interfeysda o'zbek kirill tili.
- (a) `text.py`: `translit_uz` olib tashlandi; worker (`plan_rows`, `_fix_uz`) — `uz_to_latin` (сентябрь → sentabr,
  объект → obyekt, ШАҲАР → SHAHAR — eski funksiya "Sentyabr/Ob'ekt/ShAHAR" berardi).
- `uz_to_cyrillic` endi himoyalangan: URL / e-mail / @username, `{placeholder}`, `<code>…</code>` va `` `kod` ``, teglar,
  fayl yo'li va domenlar (`backend/.env`, `kun.uz`), harf+raqam (5G, CVE-2026-1234), qisqartmalar (API, OSINT, UZCERT;
  bosh harfli so'z 6 harfgacha), CamelCase (RansomLook), o'zbek lotinida yo'q harfli so'zlar (`c` — "ch" dan tashqari,
  `w`: Cybercab, Facebook, Twitter) va `KEEP_LATIN` ro'yxati (Google, username, backend, ransomware…) lotinda qoladi.
  O'zbekcha qisqartmalar (`UZ_ABBREVIATIONS`: IIV → ИИВ, BMT, AQSh → АҚШ…) va apostrofli bo'laklar (ID'si → ID'си,
  O'ZBEKISTON) kirillga; so'zlar orasidagi `/` — yo'l emas (ko'rsatish/yashirish → кўрсатиш/яшириш).
- (b) Til `uz-Cyrl` ("Ўзбекча"):
  - Backend: `core/i18n.py` — `UZ_CYRL`, `DISPLAY_LANGS`; `Accept-Language: uz-Cyrl[-UZ]`; `t(code, "uz-Cyrl")` uz
    shablonini o'giradi (parametr qiymatlari tegilmaydi). `/api/events|notifications|stats/latest?lang=uz-Cyrl` —
    o'zbekcha matn kirillga (`display_lang = "uz-Cyrl"`, `translated` o'zgarmaydi); o'zbekcha tarjimasi yo'q hodisa —
    asl matn. Kategoriyalar: `name_uz_cyrl` / `description_uz_cyrl` (hisoblanadi, bazada yo'q). `users.locale` — `uz-Cyrl`.
  - Frontend: `LOCALES = uz, uz-Cyrl, ru, en`; `messages/uz-Cyrl.json` **generatsiya**:
    `python3 backend/scripts/gen_uz_cyrl_messages.py` (ICU plural/select ichidagi matn o'giriladi, kalitlar va `{arg}` —
    yo'q; `--check` — eskirganmi; `npm run test:i18n` ham tekshiradi). Oy/hafta kunlari kirillda (`lib/format.ts`,
    `widgets.tsx`), `isUzbek()`, `categoryText()`.
  - Til tanlagichda har til o'z nomida (O'zbekcha / Ўзбекча / Русский / English) — ru'dagi uzun nomlar
    ("Узбекский (латиница)") 360px da sahifani 50px kengaytirardi.
- Jonli: `/api/events?lang=uz-Cyrl` → "Ўзбекистонда ИИВ ва банклар иштирокида 24/7 режимида…", "Тесла … \"Cybercab\"";
  kategoriyalar "Маълумотлар сизиб чиқиши", "Фишинг"; xato matni "Аутентификация талаб қилинади".
- Tekshirildi: ✅ `test_uz_cyrillic_ui.py` + `test_uztranslit_vendor.py` + `test_translations.py` (57), qoidalar
  tuzatilgach `test_uz_cyrillic_ui` + `test_translations` + `test_followups` + `test_translator_nllb` (117); smoke `uz-Cyrl`
  LAN orqali — 16 sahifa × desktop/360px toza; ochiq sahifalar uz/uz-Cyrl/ru/en × 360px toza; `tsc`; `test:i18n`
  (905 kalit × 4 til, generator dolzarb).

### v2 dan keyin — LAN'dan kirish (2026-11-16)
- Foydalanuvchi talabi: platforma LAN'da `http://<LAN-IP>:3000` da ochilsin, localhost ham ishlasin.
- Frontend: `npm run dev` → `next dev -H 0.0.0.0` (`start` ham `-H 0.0.0.0`). API manzili bitta joyda —
  `frontend/lib/config.ts` (`api.ts`, `adminApi.ts`, `statsApi.ts` dagi qattiq `localhost:8000` olib tashlandi):
  `NEXT_PUBLIC_API_URL`, bo'sh bo'lsa — sahifa ochilgan host'ning 8000-porti. `frontend/.env.local` da LAN IP
  (git'da yo'q), `.env.example` da bo'sh qiymat va misol.
- Backend: konteyner ichida uvicorn allaqachon `0.0.0.0`; compose porti `127.0.0.1:8000` → `0.0.0.0:8000`.
  PostgreSQL porti `127.0.0.1:5432` da qoldi. `backend/.env` → `CORS_ORIGINS` ga LAN origin qo'shildi (nusxa
  `.env.bak-*`); kod standarti (`http://localhost:3000`) o'zgarmadi.
- ⚠️ `0.0.0.0` — kompyuterning barcha tarmoqlari: LAN va VMware tarmoqlari ham. API'ni internetga
  ochish kerak bo'lsa — reverse proxy + HTTPS (`TRUSTED_PROXIES`). Token `localStorage` da — har origin uchun alohida
  login kerak (localhost va LAN IP).
- Tekshirildi: ✅ `0.0.0.0:3000` va `0.0.0.0:8000` tinglaydi, 5432 — faqat 127.0.0.1; `/health` localhost va LAN IP'da;
  CORS preflight: localhost:3000 va LAN:3000 — ruxsat, begona origin — yo'q; bundle'da API = LAN IP; smoke LAN orqali
  (analyst, 13 sahifa × desktop/360px) — toza; `tsc`.
- Keyin (foydalanuvchi: *"lokalda boshqa komplar ko'radigan qilib ber"*): manzil IP'ga bog'liq bo'lmasin —
  `CORS_ALLOW_LAN=true` (`config.LAN_ORIGIN_RE`: localhost, 127.0.0.1, 10/8, 172.16/12, 192.168/16, Tailscale 100.64/10,
  bir so'zli / `.local` nom — faqat `:3000`; `allow_origin_regex`), `frontend/.env.local` da `NEXT_PUBLIC_API_URL=` bo'sh
  (API = sahifa host'i:8000). ufw o'rnatilgan, lekin yoqilmagan (`ENABLED=no`) — port bloklanmagan.
  Frontend sessiyadan mustaqil ishga tushirildi: `setsid nohup npm run dev > frontend/dev.log` (to'xtatish:
  `pkill -f "next dev"`). ⚠️ Kompyuter qayta yoqilsa frontend o'zi ko'tarilmaydi (backend/db — `docker-compose start`).
  Tekshirildi: CORS — localhost / LAN / Tailscale / `pc.local` :3000 ruxsat, begona va boshqa port — rad; smoke
  LAN IP va Tailscale IP orqali — toza; `test_lan_origin_regex` (15 holat).
- Keyin (foydalanuvchi: *"tailscale ni o'chir, VPN'ni tag-tugi bilan"*): Tailscale kompyuterdan olib tashlanadi —
  `LAN_ORIGIN_RE` dan Tailscale/CGNAT `100.64/10` oralig'i chiqarildi (test: `100.67.104.58` endi rad). Tizimdan
  o'chirish `sudo` talab qiladi — foydalanuvchi o'zi bajaradi (`tailscale logout`, `apt purge tailscale
  tailscale-archive-keyring`, `/var/lib/tailscale`, apt manbasi va kalit).

### v2 dan keyin — o'zbek kirill (`uzn_Cyrl`) latin.jaybi.uz dvigateli bilan (2026-11-16)
- Foydalanuvchi talabi: *"uzn_Cyrl ni latin.jaybi.uz dan foydalangan holda lotindan kirillga o'tsin"*.
- latin.jaybi.uz — server API'siz (brauzerda, WASM). Uning dvigateli ochiq: `github.com/kool277/uz-latn-kiril` (MIT,
  Copyright (c) 2026 jaybi.uz). Rasmiy Python porti `core/python/uztranslit.py` v1.3.0 (commit `ba20af5`) **o'zgartirishsiz**
  `backend/app/services/i18n/vendor/` ga ko'chirildi (+ `LICENSE.uztranslit`, `README.md`: manba, commit, SHA-256,
  yangilash tartibi). Faqat `re`; tarmoqqa chiqmaydi — sayt bilan bir xil qoidalar (ye/e, ts → ц, yo'l → йўл,
  o'zlashma so'zlar lug'ati: obyekt → объект, iyul → июль, 15-iyuldagi → 15-июлдаги; URL / e-mail / @username tegilmaydi).
- `text.py`: `uz_to_cyrillic()` (lotin 1995/2026 → kirill), `uz_to_latin()` (kirill → lotin, ASCII `'`).
- `translator.py`: `uz-Cyrl` / `uzn_Cyrl` kodlari (NLLB kodlarining o'zi ham qabul qilinadi) → model `uzn_Latn`; maqsad
  kirill bo'lsa tarjima lotinda olinib kirillga o'giriladi; manba kirill — avval lotinga (endi `translit_uz` o'rniga
  jaybi dvigateli); o'zbek ↔ o'zbek (`uz` ↔ `uz-Cyrl`) — servissiz, faqat yozuv; boshqa bir xil til juftlari — o'zgarishsiz.
- Platformaning saqlanadigan tillari o'zgarmadi (en/ru/uz-lotin); `plan_rows` va worker'dagi `_fix_uz` hali `translit_uz`
  ishlatadi (alohida qaror: ularni ham jaybi dvigateliga o'tkazish / UI'da o'zbek kirill ko'rinishi). → Bajarildi:
  yuqoridagi "Ўзбекча" interfeysi yozuvi.
- Testlar: `tests/test_uztranslit_vendor.py` — yuqori oqim conformance to'plami (224 case, 10 roundtrip, 9 detect,
  3 optional; `tests/fixtures/uztranslit_fixtures.json`, guruhlab — to'plamni sekinlatmaslik uchun) + o'ramlar;
  `test_translator_nllb.py` — `uzn_Cyrl` maqsad/manba, servissiz yozuv almashtirish, kod jadvali.
- Jonli: ru → `uzn_Cyrl` "Хакеры атаковали аккаунты президента Азербайджана в социальных сетях" →
  "Озарбайжон президентининг ижтимоий тармоқлардаги аккаунтларига хакерлар ҳужум қилди".
- Tekshirildi: ✅ vendor conformance + klient + tarjima testlari 65/65; jonli ru → uzn_Cyrl. To'liq to'plam — keyingi yozuvda.

### v2 dan keyin — tarjima servisi: Google → o'z NLLB servisi (2026-11-16)
- **Provayder**: Google Cloud Translation olib tashlandi (`GOOGLE_TRANSLATE_API_KEY` kod, `.env.example`, joriy hujjatlardan;
  tarixiy yozuvlarda izoh bilan qoldi). Yangi: `TRANSLATE_API_URL` (standart `https://translate.deepcore.uz`, kalitsiz,
  `facebook/nllb-200-3.3B`, cuda), `TRANSLATE_TIMEOUT_SECONDS=30`; `TRANSLATE_MONTHLY_CHAR_LIMIT` standarti endi **0 =
  chegarasiz** (hisob yuritiladi; admin kartochkasida "chegarasiz", progress bar yashiriladi).
- **Klient** `services/i18n/translator.py` → `NllbTranslator` (interfeys o'zgarmadi: `translate(texts, source, target)`,
  `configured`, `name`): ISO → FLORES-200 (`uz→uzn_Latn, ru→rus_Cyrl, en→eng_Latn, kk→kaz_Cyrl, ky→kir_Cyrl,
  tg→tgk_Cyrl, tk→tuk_Latn`, hammasi `GET /languages` bilan tekshirilgan). ⚠️ Servisda **`uzn_Cyrl` yo'q** — o'zbek
  kirill matni `translit_uz` bilan lotinga o'girilib `uzn_Latn` sifatida yuboriladi. Manba tili avvaldan ham aniq
  beriladi (`detect_lang`), Google avto-aniqlashiga tayanilmagan edi — yangi aniqlagich kerak bo'lmadi.
  `/translate/batch` ≤ 64 matn; `max_input_length` (`GET /model`, 512 token, bir marta keshlanadi) − 8 belgidan uzun
  matn gaplar bo'yicha bo'linadi va qayta birlashtiriladi. Ulanish xatosi / 5xx — 2 marta qayta urinish (1 s, 2 s +
  jitter); timeout (GPU yukini takrorlamaslik uchun), 422 (`detail[].loc/msg` bilan aniq xato) va noma'lum til — yo'q;
  429 → `RateLimited`. `translate_or_original()` — navbatdan tashqari chaqiruvlar uchun (warning + asl matn).
- **Navbat** (`worker.py`): xatoda klient istisno ko'taradi → qator `pending`, warning logi, 3 urinish (asl matn
  tarjima sifatida keshga yozilmaydi — foydalanuvchi bilan kelishildi); 422 / noma'lum til → darhol `failed`; har
  qatorga o'z xatosi; provayder nomi `translator.name` (`nllb`).
- **HTTP**: tarjima uchun alohida `HttpFetcher` (`scheduler.state._tr_http`) — SSRF filtri yo'q (URL operator
  sozlamasi) va `pause_range=(0, 0)` (yangi parametr; ulagichlar uchun 1–4 s pauza o'zgarmadi).
- Testlar: `tests/test_translator_nllb.py` (27 holat: kodlar, 64 lik bo'lish, uzun matn, kirill o'zbek, bo'sh matnlar,
  noma'lum til, 422, 5xx qayta urinish/taslim, ulanish xatosi, timeout, 429, `/model` ishlamasa, fallback, worker:
  pending / darhol failed / 0 = chegarasiz, scheduler fabrikasi); Google testlari olib tashlandi; conftest testlarni
  haqiqiy servisdan ajratadi (`translate_api_url=""`).
- Jonli: backend qayta ishga tushgach navbat o'zi ishladi — 9 so'rovda 98 qator `nllb` (29 465 belgi), xatosiz;
  namunalar ru→en/uz, uz→en/ru to'g'ri (bitta ru→en sarlavhada "В Ташкенте" tushib qolgan — NLLB xususiyati).
  `/health` → ok/cuda; `/translate` "Toshkentda kiberjinoyatchilar qo'lga olindi." → "В Ташкенте были задержаны
  киберпреступники.".
- `backend/.env`: avval qo'shilgan bo'sh `GOOGLE_TRANSLATE_API_KEY=` qatori olib tashlandi (nusxa `.env.bak-*`);
  `TRANSLATE_*` qatorlari shart emas (standartlar).
- Tekshirildi: ✅ backend **314 pytest** (to'liq to'plam, 19.5 daq, xatosiz); ✅ `tsc`, i18n 904 kalit × 3 til.

### v2 dan keyin — kichik ishlar (2026-11-16)
"Keyingi qadamlar" 4-bandidan (Next 15 ga ko'chish — alohida ish, qilinmadi):
- **Events davri soat aniqligida**: `GET /api/events?range=24h|7d|30d|90d` (hozirdan orqaga). Ilgari "24 soat" tugmasi
  `date_from=kecha` yuborardi — kecha kun boshidan, ya'ni 24–48 soat ko'rsatardi. `date_from`/`date_to` berilsa `range`
  e'tiborsiz (statistika bilan bir xil qoida); `RANGES` endi `api/events.py` da, `stats_v2` undan oladi.
  Frontend: Events tez tugmalari `range` yozadi (chip "Davr: 24 soat"), qo'lda sana tanlansa `range` olib tashlanadi;
  dashboard → Events havolasi ham `range` uzatadi (ilgari kunga yaxlitlanardi).
- **Proxy ortida mijoz IP'si**: `TRUSTED_PROXIES` (IP/CIDR, vergul bilan; noto'g'ri qiymat — ishga tushishda xato).
  Faqat ishonchli proxy'dan kelgan so'rovda `X-Forwarded-For` o'qiladi: zanjir o'ngdan, ishonchli hop'lar o'tkaziladi,
  birinchi ishonchsiz manzil — mijoz; buzilgan zanjirda proxy IP'si. Bo'sh (standart) — sarlavha e'tiborsiz.
- **Tarix hisoblagichi**: `GET /api/search/history/counts` → `{total, by_kind}`; tarix sahifasi endi butun
  `/api/stats/overview` ni (hodisalar bo'yicha 5 ta so'rov) chaqirmaydi. Ishlatilmay qolgan `frontend/lib/stats.ts`
  o'chirildi (backend'dagi v1 `/api/stats/overview` endpoint'i saqlandi).
- Testlar: `tests/test_followups.py` — range (23s/25s chegarasi, sana ustunligi, 422), `client_ip` 11 holat
  (soxta chap hop, ichki zanjir, bir nechta sarlavha, port, IPv6, buzilgan zanjir), sozlama validatsiyasi, proxy ortida
  login limiti mijoz bo'yicha, tarix sonlari (begona foydalanuvchi hisoblanmaydi, 401).
- Tekshirildi: ✅ jonli API (`range=24h` → 4, `7d` → 53); ✅ brauzerda preset → URL/chip/aria-pressed, chip'ni olib
  tashlash, `?range=7d` to'g'ridan-to'g'ri, dashboard havolalari `range=24h`, tarix sahifasi; ✅ smoke 26/26
  (desktop + 360px); ✅ `tsc`; ✅ backend **288 pytest** (to'liq to'plam, xatosiz).

### v2 — Bosqich 9: mustahkamlash va topshirish (2026-11-15)
- **Rate limiting** (`core/ratelimit.py`, jarayon xotirasida, sirpanuvchi oyna; Redis yo'q): login — IP bo'yicha 20 va
  email bo'yicha 10 urinish / 15 daq; tekshiruvlar (`/api/search/*`) — foydalanuvchiga 30 / daq; `POST /api/events/refresh`
  — 5 / 10 daq; manbani "hozir yig'ish" — 30 / 10 daq. Oshsa: 429, `Retry-After`, `code: too_many_requests` (3 tilda).
  Sozlamalar `.env` da (`RATE_LIMIT_*`, `LOGIN_RATE_*`, `SEARCH_RATE*`, `REFRESH_RATE*`).
- Events qidiruvida `%` va `_` ekranlanadi (Bosqich 4 da qilingan, testi bor).
- **QA hisobi o'chirildi**: `test@example.com` bazadan o'chirildi (35 ta QA qidiruvi bilan; nusxa
  `~/osint-backups/osint-pre-phase9-20261115-011527.sql`), parol hujjatlardan olib tashlandi. ⚠️ Parol git tarixida
  qolgan (repo ochiq) — hisob endi mavjud emas, shuning uchun parol yaroqsiz. Testlar o'z foydalanuvchilarini yaratadi;
  smoke uchun `backend/scripts/qa_token.py --role admin|analyst [--delete]` (parolsiz, qisqa muddatli JWT).
  `.claude/agents/qa-tester.md` yangilandi.
- Testlar: `tests/test_ratelimit.py` — sirpanuvchi oyna, login (email/IP), tekshiruvlar va refresh limitlari, o'chirish;
  **har bir admin route** (`app.routes` dan avtomatik yig'iladi, 30+) analyst uchun 403 `admin_only`, tokensiz 401.
  Qolgan talab qilingan testlar oldingi bosqichlarda: klassifikator (Bosqich 4), rejalashtiruvchi — jitter, backoff,
  baseline (Bosqich 2), sog'liq holatlari (2), tarjima navbati soxta provayder bilan (5), statistika (8),
  migratsiyalar base↔head vaqtinchalik bazada (0).
- Hujjatlar: `README.md` (v2: imkoniyatlar, ishga tushirish, kalitlar jadvali, migratsiya va orqaga qaytarish, testlar),
  `docs/architecture.md` (kategoriyalar, tarjima, statistika, admin API, xatolar, rate limiting, rollar),
  `backend/.env.example` (APP_TIMEZONE, SOURCE_DOWN_ALERT_HOURS, rate limit, eski sozlamalar izohi), `docs/tasks.md`.
  Ishlatilmay qolgan `EVENTS_POLL_SECONDS` sozlamasi olib tashlandi.
- Maxfiy qiymatlar tekshiruvi: `backend/.env` dagi SECRET_KEY / TG_API_ID / TG_API_HASH na kuzatiladigan fayllarda, na git
  tarixida yo'q; `.env` va `*.session` git'da emas.
- Tekshirildi: ✅ backend **273 pytest** (to'liq to'plam, 16.5 daq); ✅ jonli: rate limit bilan backend qayta ishga tushdi;
  ✅ smoke — analyst tokeni (qa_token) bilan dark/en barcha sahifalar 26/26, admin bilan light/ru 28/28, Bosqich 8 dagi
  matritsa 108/108; ✅ `tsc`, production build, i18n (903 kalit × 3 til), kontrast.
- ⚠️ Tekshirilmadi: bir nechta uvicorn worker (rate limit va advisory lock bitta jarayon uchun mo'ljallangan — README'da);
  proxy ortida ishlaganda haqiqiy mijoz IP'si (`X-Forwarded-For` hozir o'qilmaydi).

### v2 — Bosqich 8: interaktiv statistika dashboard'i (2026-11-15)
- **Backend** (`api/stats_v2.py`, commit f04c7ef da kiritilgan): hamma endpoint `/api/events` bilan bir xil filtrlar +
  davr (`range` = 24h | 7d | 30d | 90d yoki `date_from`/`date_to` Toshkent kuni); oldingi davr — xuddi shu uzunlikdagi.
  `GET /api/stats/kpis` (jami va o'zgarish %, kritik+yuqori, ransomware, davlatlar, manbalar, bir necha manbada),
  `/timeseries` (`bucket` hour|day|week|month — `APP_TIMEZONE`=Asia/Tashkent bo'yicha; `group_by` category|country|source|
  channel|severity; bo'sh bo'laklar 0; top-N + `__other__`, davlatsiz — `__none__`), `/breakdown` (category, country,
  source, channel, severity, actor, sector), `/heatmap` (hafta kuni × soat), `/source-health`, `/latest` (≥ high,
  `?lang=`). `0011_stats_indexes`: `coalesce(published, first_seen)`, severity, channel, (scope, vaqt).
  Eski `/api/stats/overview` qoldi — faqat tarix sahifasidagi qidiruvlar soni uchun (tekshiruv modullariga tegilmadi).
- **Frontend** (`/dashboard`): bitta filtr paneli (davr, kategoriya, davlat, kanal, manba, jiddiylik, qamrov) — URL'da;
  faol filtr chiplari, "Hammasini tozalash", "Shu filtrlar bilan hodisalar" (Events'ga o'tish). Kesishma filtr: ustun,
  qator, segment yoki legenda bosilsa filtr qo'shiladi. Vidjetlar: asosiy ko'rsatkichlar (oldingi davrga nisbatan),
  vaqt bo'yicha (kategoriyalar bo'yicha yig'ilgan, zoom), kategoriyalar, davlatlar, jiddiylik trendi, hafta×soat issiqlik
  xaritasi, eng faol manbalar, ransomware guruhlari, nishondagi sohalar, so'nggi muhim hodisalar, manbalar sog'lig'i.
  Har vidjetda: tooltip, jadval ko'rinishi, CSV, yashirish; "Vidjetlarni sozlash" — ko'rsatish/yashirish va tartib
  (localStorage'da). Har 60 s yangilanadi, yashirin tabda to'xtaydi. Bo'sh vidjet — halol bo'sh holat.
- ECharts 6.1: `lib/echarts.ts` (Bar, Line, Heatmap + Grid/Tooltip/Legend/DataZoom/VisualMap/Aria, SVG), dinamik import —
  ~700 KB alohida bo'lak, faqat dashboard'da; `/dashboard` birinchi yuklanish 136 kB. Palitra dataviz validatoridan o'tdi
  (tafsilot: `docs/design-system.md` → Grafiklar); 8 rangdan ko'p emas (barqaror 7 kategoriya + "Boshqa").
  Eski `ColumnChart`/`HBarList` olib tashlandi.
- Tekshirildi: ✅ 7 stats testi (KPI va oldingi davr, top va "Other", davlat bo'yicha (bitta hodisa ikki davlatda) va
  `__none__`, soatlik bo'laklar, **Toshkent kuni** (20:30 UTC → ertangi kun), breakdown actor/sector/limit, heatmap,
  source-health, latest, 401); ✅ jonli API; ✅ brauzerda: light/en va dark/ru/uz — 11 vidjet haqiqiy ma'lumot bilan,
  konsol xatosiz, kesishma filtr URL'ga yoziladi, jadval ko'rinishi (31 qator), yashirilgan vidjet qayta yuklashda
  eslab qolinadi, 360px'da skrollsiz; ✅ `tsc`, production build; ✅ smoke matritsasi 108/108
  (dashboard ham: light/dark × uz/ru/en × desktop/360px).
- ⚠️ Cheklov: Events sahifasi sanalari kun aniqligida — dashboard'dan "24 soat" bilan o'tilganda Events kechagi sanadan
  boshlab ko'rsatadi; vaqt grafigida zoom faqat ko'rinishni o'zgartiradi (filtrga aylanmaydi).

### v2 — Bosqich 7: admin bo'limi va Events sahifasi (2026-11-15)
- **Backend**: `GET|PATCH /api/admin/users` (rol admin/analyst, faollik; oxirgi faol adminni pasaytirish/o'chirish — 409
  `last_admin`); `admin_alerts` jadvali (`0010_admin_alerts`) — manba `SOURCE_DOWN_ALERT_HOURS` (3) soatdan beri
  down/blocked bo'lsa housekeeping bir marta ogohlantirish yaratadi, manba tiklanganda yopiladi; `/api/notifications`
  adminlarga `system` ro'yxatini qaytaradi (o'qilmaganlarga qo'shiladi); `GET /api/events/facets` — filtr paneli uchun
  manbalar, davlatlar, asl tillar, kanallar, jiddiylik, scope (soni bilan).
- **Frontend** (`lib/adminApi.ts` — tiplangan admin mijozi; `/dashboard/admin` qobig'i — faqat admin, tablar):
  - **Manbalar** (`/dashboard/admin/sources`): holatlar bo'yicha xulosa qatori (bosilsa filtr), filtrlar URL'da (status,
    kind, enabled, nom), jadval (tur, kategoriya, til, interval, holat + izoh, oxirgi muvaffaqiyat, kechikish, 24 soatlik
    elementlar, 7 kunlik uptime, keyingi yig'ish), kalit yo'q bo'lsa o'zgaruvchi nomi bilan ishora; "Sinash" (dry run:
    HTTP, kechikish, elementlar, filtrdan o'tganlar, 3 namuna), "Hozir yig'ish", tarix (xato matni bilan), yoqish/o'chirish
    (tasdiq bilan), o'chirish (hodisalar qolishi aytiladi), yaratish/tahrirlash paneli (ulagichning config maydonlari +
    "Advanced JSON", saqlashdan oldin sinash, server xatolari maydon yonida; `telegram_user` uchun akkaunt chatlaridan
    tanlash), JSON eksport/import.
  - **Kategoriyalar**: tartiblash (Up/Down, klaviatura), yaratish/tahrirlash (slug faqat yaratishda, nom/tavsif uz/ru/en,
    jiddiylik, 18 rang — nom va belgi bilan, ikon tanlash, notify, saqlash muddati, yoqilganlik), qoidalar muharriri
    (stem'lar tillar bo'yicha, pattern/exclude — har qator brauzerda tekshiriladi, weight, min_score), o'chirish
    ("Other" ga o'tadi), qayta tasniflash — avval dry run (o'tishlar jadvali, namunalar), keyin alohida "Qo'llash".
  - **Tizim**: yig'uvchi (lock, tsikl, urinishlar, holatlar → manbalar sahifasiga havola, 30 s da yangilanadi), tarjima
    (kalit yo'qligi tushuntiriladi, oylik belgilar, holat × til jadvali, xatolar, "Qayta urinish", "Navbatni ishlatish"),
    Telegram (sessiya bekor qilingan bo'lsa qayta login buyrug'i nusxalanadigan ko'rinishda), foydalanuvchilar (rol,
    faollik — tasdiq bilan, 409 xabari ko'rsatiladi).
  - **Events** qayta qurildi: filtr paneli — kategoriyalar, jiddiylik, davlatlar, kanal, manba (qidiriladigan), scope,
    asl til, sana (24 soat / 7 / 30 / 90 kun / ixtiyoriy), matn; hammasi URL'da (API bilan bir xil nomlar), faol filtr
    chiplari + "Hammasini tozalash", kartadagi kategoriya/jiddiylik/davlat/manba chipi bosilsa filtr qo'shiladi;
    adminlar uchun kartada "Kategoriyani o'zgartirish" (qayta tasniflashdan qulflanishi aytiladi); mobil — "Filtrlar (N)" paneli.
  - Qo'ng'iroq: adminlarga "Tizim" bo'limi (manba N soatdan beri ishlamayapti / bloklangan).
- 4 ta `ui-designer` subagent parallel (manbalar, kategoriyalar, tizim, Events); backend, API mijozi, admin qobig'i,
  qo'ng'iroq va integratsiya — asosiy sessiyada. Subagentlar haqiqiy manba/kategoriya/foydalanuvchini o'zgartirmadi —
  vaqtinchalik "QA test" obyektlarida sinab, keyin o'chirdi.
- Tekshirildi: ✅ backend testlar (users: ro'yxat, rol, oxirgi admin 409, 404; ogohlantirish: 4 soatlik down → 1 ta,
  takrorlanmaydi, analyst ko'rmaydi, tiklanishda yopiladi; fasetlar); ✅ `tsc`; ✅ i18n 825 kalit × 3 til;
  ✅ subagentlar brauzerda: manba yaratish → sinash → hozir yig'ish → tarix → tahrirlash → o'chirish; kategoriya
  yaratish/regex xatosi/tartib/o'chirish, qayta tasniflash dry run (57 hodisa, 0 o'zgarish); Events URL filtrlari
  (`?category=leak&severity=high,medium` → 6 hodisa, 3 chip; 360px skrollsiz); ✅ backend 235 pytest;
  ✅ smoke matritsasi 108/108 (6 asosiy + 3 admin sahifa × light/dark × uz/ru/en × desktop/360px), analyst bilan 28/28
  (admin sahifalari analyst'ga "faqat adminlar" holatini ko'rsatadi).
- Shu commitga Bosqich 8 uchun tayyorlangan statistika backend'i ham kirgan (`api/stats_v2.py`, `0011_stats_indexes`,
  `tests/test_stats.py`) — tafsilotlari Bosqich 8 yozuvida.
- ⚠️ Tekshirilmadi: Telegram chat tanlagich (sessiya bekor — 409 xabari ko'rsatiladi), JSON import brauzerda,
  "Kategoriyani o'zgartirish" haqiqiy hodisada (ataylab), Events sana filtri kun aniqligida ("24 soat" = kechagi sanadan).

### v2 — Bosqich 6: interfeys — Light / Dark / System, uz / ru / en (2026-11-15)
- Avval `docs/design-system.md` va `.claude/agents/ui-designer.md` qayta yozildi (faqat qorong'i / faqat o'zbekcha
  qoidalar olib tashlandi); `frontend.md`, `backend.md`, `database.md`, `osint-collector.md` v2 ga moslandi.
- **Tokenlar**: `app/globals.css` — `:root` (light) va `.dark` qiymatlari (bg, surface, surface-2, border, fg, fg-muted,
  fg-subtle, primary (yagona aksent), ring, success/warning/danger/info, chart-1..8); `app/tones.css` — 18 ta `.tone-*`
  (`scripts/gen-tones.mjs` Tailwind palitrasidan yaratadi); `tailwind.config.ts` tokenlarni bog'laydi, `darkMode: class`.
  `ink-*`, `slate-*`, `white/…`, `brand-*`, `dark:` — kodda qolmadi (grep bilan tekshirildi; istisno: `/report` qog'ozi
  ataylab yorug'). `scripts/contrast-check.mjs`: barcha token juftliklari va 36 tone ≥ 4.5:1 ikkala temada.
- **Tema**: `next-themes` (standart System, miltillashsiz), `ThemeToggle` (3 holat) yuqori panelda, login/register va
  landingda. Bezak olib tashlandi: aurora, to'r fon, radar, scramble/reveal, tilt/magnit/float, spotlight, sheen,
  harakatlanuvchi gradient, count-up; `framer-motion` bog'liqligi o'chirildi.
- **Til**: `next-intl` 4.15 (URL prefikssiz): `i18n/request.ts` — cookie `NEXT_LOCALE` → `Accept-Language` → uz;
  `users.locale` bilan sinxron (`LocaleSwitcher` → cookie + `PATCH /api/auth/me`; boshqa qurilmada tanlangan til kirishda
  qo'llanadi). `messages/{uz,ru,en}.json` — 349 kalit × 3 til (ICU ko'plik, rus tili one/few/many);
  `npm run test:i18n` kalitlar bir xilligini va ICU sintaksisini tekshiradi. `lib/format.ts` (`useFormat`) — o'zbekcha oy
  nomlari qo'lda, ru/en `Intl`, vaqt Toshkent zonasida. Kategoriya nomlari bazadan (`useCategories`), hodisa matni
  `?lang=` bilan interfeys tilida + "Asl matn" tugmasi; bildirishnomalar ham (`/api/notifications?lang=`).
- **Navigatsiya**: Umumiy ko'rinish · Hodisalar · Tekshiruvlar · Admin (faqat admin; sahifalari Bosqich 7 da).
  Har sahifa: sarlavha + bitta gap + asosiy amal; bo'sh holatlar nima chiqishini va nega bo'shligini aytadi.
  Kirish: "asosiy mazmunga o'tish" havolasi, fokus halqalari, Esc bilan yopiladigan menyu/oyna.
- **Backend** (subagent): `core/i18n.py` (160 kod × uz/ru/en, `Accept-Language` middleware), `core/errors.py` —
  javob `{"detail": <tarjima>, "code": ...}` (422 da `code: validation_error`); `app/api/*` dagi barcha `HTTPException`
  koddli xatoga o'tdi (statuslar o'zgarmadi); tekshiruv modullari natija yorliqlari so'rov tilida (mantiq o'zgarmagan,
  saqlangan natijalar tegilmagan); Telegram ogohlantirish matni admin tilida. Frontend har so'rovda `Accept-Language`
  yuboradi va `ApiError(code)` o'qiydi.
- Sahifalarni 5 ta `ui-designer` subagent parallel o'tkazdi (landing/auth, tekshiruvlar, tarix/hisobot, dashboard, Events);
  umumiy komponentlar, qobiq, i18n/tema infratuzilmasi va integratsiya — asosiy sessiyada.
- Tekshirildi: ✅ backend 223 pytest (yangi 36: Accept-Language, coded xatolar 3 tilda, katalog to'liqligi va
  placeholder'lar, tekshiruv yorliqlari ru/en); ✅ jonli: login xatosi uz/ru/en, telefon tekshiruvi ruscha yorliqlar;
  ✅ `tsc`, `NEXT_DIST_DIR=.next-build npm run build` (13 route); ✅ smoke matritsasi 72/72 (6 asosiy sahifa × light/dark ×
  uz/ru/en × desktop/360px) va dark/en'da barcha 22 sahifa; ✅ kontrast; ✅ i18n kalitlari.
  360px'dagi gorizontal skroll (landing/login yuqori paneli, dashboard to'ri) topilib tuzatildi.
- ⚠️ Tekshirilmadi / cheklov: ekran o'qigichlar bilan haqiqiy sinov; dashboard "kritik hodisalar" sarlavhalari hali asl tilda
  (statistika API Bosqich 8 da yangilanadi); admin formalaridagi Pydantic validator xatolari (api_key_env, rang, qoida)
  422 ro'yxati sifatida — matni o'zbekcha; ulagich `ConfigError` matnlari ru/en da o'zbekcha qism bilan.

### v2 — Bosqich 5: tarjima — en / ru / uz (2026-11-14)
> 2026-11-16: Google Cloud Translation o'z NLLB servisi bilan almashtirildi — pastdagi Google'ga oid qismlar (`translator.py`,
> `GOOGLE_TRANSLATE_API_KEY`, 450 000 belgi chegarasi) tarixiy. Joriy holat: "v2 dan keyin — tarjima servisi" yozuvi.
- Jadvallar (`0009_translations`): `event_translations` (hodisa × til: title, summary, provider
  `source|template|translit|google|cache|none`, status `done|pending|failed|skipped`, xato, urinishlar, keyingi urinish),
  `translation_cache` (sha256(manba til | maqsad til | matn) → tarjima), `translation_usage` (oy bo'yicha belgilar).
- `services/i18n/text.py`: til aniqlash API'siz (yozuv + o'ziga xos harflar: uz-kirill ў қ ғ ҳ, qozoq ә ұ і һ,
  tojik ҷ ӣ ӯ, qirg'iz ң ө ү; lotinda o'zbekcha so'zlar va UZCERT'ning ş/ç/ö) — `events.lang` aniqlangan tilga
  yangilanadi (asli `extra.feed_lang`); o'zbek kirill → lotin rasmiy jadval bilan (ye/ts qoidalari); apostroflar ' ga.
- `templates.py`: ransomware qurboni, CVE, breach, indikator, uzilish sarlavhalari uch tilda shablondan — Google'ga
  yuborilmaydi (faqat erkin matn — summary).
- `translator.py`: rasmiy Cloud Translation **Basic v2** (`POST …/language/translate/v2`, `q` ≤128, `format=text`,
  kalit `X-Goog-Api-Key` sarlavhasida — URL/loglarda ko'rinmaydi); xato javoblari → kalit rad etildi / limit / xato.
  `googletrans` kabi qiruvchi kutubxonalar ishlatilmadi. `FakeTranslator` — testlar uchun.
- `worker.py`: `ensure_rows` (yangi va eski hodisalar uchun reja, har tsiklda), `process_pending` — jiddiylik bo'yicha
  navbat, paketlar (≤128 satr, ≤25k belgi), kesh, sarlavha 300 / matn 600 belgigacha, oylik chegara
  `TRANSLATE_MONTHLY_CHAR_LIMIT` (450 000), 3 urinish (5→10 daq), kalit rad etilsa 1 soat pauza, 429 da Retry-After;
  o'zbekcha javob kirillda kelsa — lotinga. Manba `translate=false` bo'lsa — `skipped` (yopiq Telegram guruhlari).
- API: `GET /api/events?lang=en|ru|uz` — sarlavha/matn shu tilda, zanjir: so'ralgan → en → asl; qo'shimcha
  `original_title/summary`, `source_lang`, `display_lang`, `translated`, `translation_status`; matn qidiruvi tarjimalarda ham.
  ⚠️ Bosqich 4 dagi asl til filtri `lang` → **`source_lang`** ga o'zgardi (`lang` endi ko'rsatish tili, spetsifikatsiya bo'yicha).
  Admin: `GET /api/admin/translations` (navbat holati til bo'yicha, oy belgilari, chegara, kesh, oxirgi xatolar),
  `POST …/retry-failed`, `POST …/run`.
- Jonli (`~/osint-backups/osint-pre-phase5-*.sql`): 56 hodisa → reja: asl til nusxasi 40, shablon 11 (en), qolgani
  `pending` (kalit yo'q); aniqlangan tillar: en 19, ru 18, uz 14, kk 5.
- Tekshirildi: ✅ 187 pytest (til aniqlash 8 holat, transliteratsiya, normallashtirish, 5 shablon, reja: nusxa / translit /
  shablon / skipped; navbat: jiddiylik tartibi, kesh (2-marta provayderga bormaydi), byudjet to'xtatadi, 3 urinishdan keyin
  failed va retry, kalit rad etilganda pauza, 429; Google so'rov shakli va xato turlari (MockTransport), API: til zanjiri,
  qidiruv tarjimada, admin endpointlar).
- ⚠️ Tekshirilmadi: haqiqiy Google tarjimasi (kalit yo'q — `GOOGLE_TRANSLATE_API_KEY` kerak); `X-Goog-Api-Key` sarlavhasi
  Google tomonidan qabul qilinishi (Google API'larining umumiy qoidasi, jonli sinalmagan).

### v2 — Bosqich 4: kategoriyalar va klassifikator (2026-11-14)
- `services/events/classifier.py` — qoidalar ma'lumot sifatida (`categories.rules`: `stems` {til: [...]},
  `patterns`, `exclude`, `weight`, `min_score`); ball: sarlavhadagi stem 2, matndagi 1, pattern 3, × weight; tengda —
  jiddiyroq kategoriya. Normallashtirish: kichik harf, ё→е, apostroflar, TOPIC_NOISE, UZCERT'ning turkcha harflari
  (ş→sh, ç→ch, ö→o', ğ→g'). Tartib: manbaning qat'iy kategoriyasi → ulagich bilgani → qoidalar → `other`.
  Hodisada `extra.fixed_category` yoki `extra.classifier` {score, hits}; ulagich ko'targan jiddiylik — `extra.severity_floor`.
- `0008_category_rules` — 14 kategoriya uchun boshlang'ich qoidalar (`TOPIC_STEMS`, `TOPIC_PATTERNS`, `dedup._TOPICS`
  asosida, en/ru/uz/kk) va eski news/telegram/tg_group yozuvlarini tasniflash; ransomware/leak o'z kategoriyasida qoladi.
- API: `GET /api/categories` (hamma; nomlar en/ru/uz, rang, ikon, hodisalar soni), admin:
  `GET|POST /api/admin/categories`, `GET|PATCH|DELETE /api/admin/categories/{id}` (o'chirishda hodisalar `other` ga,
  tizim kategoriyalari faqat disable, `other` ni o'chirib bo'lmaydi; jiddiylik o'zgarsa hodisalarga qo'llanadi),
  `POST /api/admin/categories/reorder`, `POST /api/admin/categories/reclassify?dry_run=true|false` (o'tishlar soni va
  namunalar), `PATCH /api/events/{id}` (qo'lda kategoriya → `category_locked`).
- `GET /api/events` filtrlari (hammasi birlashadi, ro'yxatlar vergul yoki takror bilan): `category`, `severity`,
  `country`, `channel`, `source` (ID yoki nom), `scope` (standart `regional`; `global`, `all`), `lang`, `date_from`,
  `date_to` (Toshkent kuni), `q` (sarlavha/matn/manba/guruh; `%` va `_` ekranlanadi). v1 `category=news|telegram|tg_group`
  → kanal filtri (eski Events tablari ishlaydi).
- Jonli: 0008 qo'llandi (`~/osint-backups/osint-pre-phase4-*.sql`); qoidalar admin API orqali kuchaytirildi (hujjat
  o'g'irlash → leak/espionage), qayta tasniflash: dry-run 3 o'tish → qo'llandi. ❗ Shu qo'llashda 8 ta KEV hodisasining
  jiddiyligi `high` → `medium` ga tushdi (0008 dan oldin ulagich darajasi saqlanmagan edi) — SQL bilan tiklandi,
  0008 ga himoya qo'shildi (kategoriyadan yuqori daraja `severity_floor` ga yoziladi) va regressiya testi.
  Hozirgi taqsimot: vulnerability 18, other ~12, fraud 6, leak 8, espionage 7, law-enforcement 3, malware 2.
- Mobil: bildirishnoma nishoni 1px chetga chiqib gorizontal skroll berardi — tuzatildi.
- Tekshirildi: ✅ 164 pytest (22 ta haqiqiy sarlavha bo'yicha klassifikator, qoidalar validatsiyasi, CRUD/422/409,
  reorder, o'chirishda `other`, qayta tasniflash dry-run/apply va lock, qo'lda o'zgartirish, jiddiylik "floor", barcha
  filtrlar kombinatsiyasi, pipeline tasnifi, 0008 upgrade/downgrade); ✅ `tsc`, smoke (admin, analyst) toza.
- ⚠️ Cheklov: umumiy "xakerlar hujum qildi" xabarlari (aniq tur aytilmagan) `other` ga tushadi — 15 kategoriyada umumiy
  "hujum" yo'q; qoidalarni admin panelida (Bosqich 7) sozlash mumkin.

### v2 — Bosqich 3: manbalar (2026-11-14)
- **Telegram** (`0006_telegram_sources`): `TG_CHATS ∪ TG_LEAK_CHATS` dagi har chat — alohida manba `Telegram: <kalit>`
  (22 ta), `config.chat`, kursor `state.last_id` (faqat yangi xabarlar), leak chatlar — qat'iy kategoriya `leak`.
  `translate`: ochiq kanal (username) yoqiq, raqamli ID (yopiq chat) o'chiq. Dialoglar ro'yxati soatiga bir marta
  olinadi (har chat uchun GetDialogs chaqirilmaydi). Yagona "Telegram (akkaunt)" o'chirildi; eski TG yozuvlari
  per-chat manba o'sha xabarni qayta ko'rganda avtomatik bog'lanadi. ⚠️ Sessiya bekor qilingani sabab hammasi `auth_missing`.
- **Yangi ulagichlar** (5 ta subagent parallel yozdi, men birlashtirdim; har biri joriy hujjat bo'yicha tekshirilgan):

  | Manba (kind) | Kalit | Holat | Izoh |
  |---|---|---|---|
  | ransomware.live PRO (`ransomware_live_pro`) | `RANSOMWARE_LIVE_API_KEY` | auth_missing | `/victims/?country&year&month`, `X-API-KEY`, 60/daq; v2 zaxira sifatida yoqiq, takrorlar `dedup_key` bilan birlashadi |
  | RansomLook (`ransomlook`) | — | ✅ ok | `/api/recent/100`, davlat maydoni yo'q → sarlavhadagi domen / matn |
  | HIBP breaches (`hibp_breaches`) | — | ✅ ok (3 yangi) | `/api/v3/breaches`, HIBP RSS o'rniga (RSS o'chirildi); domen/matnga qarab regional/global |
  | CISA KEV (`cisa_kev`) | — | ✅ ok (8 yangi) | `cisagov/kev-data` (develop), ETag/304, scope global |
  | NVD critical CVEs (`nvd_cves`) | `NVD_API_KEY` (ixtiyoriy) | disabled (shovqinli) | 2.0 API, CRITICAL, ≤120 kun oyna, kalitsiz 6 s pauza |
  | URLhaus, ThreatFox (`urlhaus`, `threatfox`) | `ABUSECH_AUTH_KEY` | auth_missing | faqat .uz .kz .kg .tj .tm; defang; havola — abuse.ch hisobot sahifasi |
  | OpenPhish (`openphish`) | — | ✅ ok (0 mos) | mintaqa domeni yoki `config.brands` (aniq brendlar ro'yxati); query string saqlanmaydi; havola — urlscan.io domen sahifasi |
  | LevelBlue OTX (`otx_pulses`) | `OTX_API_KEY` | auth_missing | `pulses/subscribed`, `modified_since` kursor, TLP red/amber tashlanadi |
  | Cloudflare Radar (`cloudflare_radar`) | `CLOUDFLARE_API_TOKEN` | auth_missing | `radar/annotations/outages` davlat bo'yicha |
  | KG-CERT (`html_list`) | — | degraded (eng yangisi 2025-11) | RSS yo'q — server-rendered yangiliklar sahifasi, umumiy `html_list` ulagichi |
  | CERT.TJ (rss) | — | disabled | lentada faqat WordPress namunasi |
  | sts.kz, kz-cert.kz | — | **blocked** (2026-12-28 dan yoqilgan — 0032) | Firewall CAPTCHA / 403 — chetlab o'tilmaydi; "Google News: KZ-CERT / STS" ikkilamchi manbasi |

  UZCERT — `default_countries: ["UZ"]`. cert.gov.kz — JS ilova, ochiq lenta yo'q; uning hujjatlanmagan ichki JSON
  endpoint'i ataylab ishlatilmadi. Turkmaniston — ochiq CERT sayti topilmadi (cert.gov.tm/cert.tm DNS yo'q).
- `docs/connectors.md` — ulagich yozish shartnomasi (qoidalar, `RawItem`, `extra.template`: ransomware_victim, cve,
  breach, indicator, outage). Yangi tur = bitta fayl + `connectors/__init__.py` importi.
- Pipeline: `config.default_countries` (matnda davlat topilmasa), `sector` — `geo.detect_sector()` (davlat, moliya,
  sog'liqni saqlash, telekom, ta'lim). SSRF tekshiruvidagi DNS javoblari 5 daqiqa keshlanadi.
- Testlar parallel ishlay oladi: har pytest jarayoni o'z bazasida (`<db>_test_<pid>`, oxirida o'chiriladi).
- Tekshirildi: ✅ 126 pytest (har ulagich: yozib olingan haqiqiy javob — UZCERT, Google News, ransomware.live, RansomLook,
  HIBP, KEV, NVD, OpenPhish, KG-CERT sahifasi; kalitli API'lar — hujjatdagi namuna shaklida; mintaqa filtri, kursor,
  304, 401/403, defang, query string olib tashlanishi, dedup_key mosligi; per-chat seed va downgrade; Telegram kursori);
  ✅ jonli: 0006–0007 qo'llandi (`~/osint-backups/osint-pre-phase3-*.sql`), kalitsiz yangi manbalar "hozir yig'ish" bilan:
  RansomLook, HIBP (3), KEV (8), OpenPhish, KG-CERT, Google News KZ-CERT — hammasi 200; baseline yozuvlar ogohlantirmadi.
- ⚠️ Tekshirilmadi: kalitli manbalar jonli (PRO, URLhaus, ThreatFox, OTX, Radar — kalit yo'q); OTX `targeted_countries`
  formati va tartibi; ransomware.live PRO `/victims/` qator chegarasi; Telegram per-chat jonli (sessiya bekor).

### v2 — Bosqich 2: yig'uvchi dvigatel (2026-11-14)
- `services/events/scheduler.py` — bitta 300 s tsikl o'rniga **har manba o'z jadvali**: `next_run_at = now + interval ×
  random(1 ± jitter)`; rejasiz manbalar ishga tushganda bir interval ichida tasodifiy taqsimlanadi; tsikl har 15–30 s,
  bir vaqtda ≤ 8 yig'ish. Jadval, ETag/Last-Modified va kursor holati bazada (restart qayta yuklamaydi).
  Xato → eksponensial backoff (±20%, ≤ 6 soat), 429/503 `Retry-After` va Telegram `FloodWaitError` hurmat qilinadi;
  muvaffaqiyatda avtomatik tiklanadi. PostgreSQL advisory lock — ikkinchi worker ikkinchi rejalashtiruvchini ochmaydi.
- Holatlar: `ok`, `degraded` (sekin >15 s / oxirgi 10 urinishda ≥3 xato / lentaning eng yangi elementi >14 kun —
  `config.stale_after_days`), `down` (ketma-ket ≥3 xato), `blocked` (403, 429, challenge/CAPTCHA sahifasi),
  `auth_missing` (kalit/login yo'q yoki 401), `disabled`, `never_run`. Har urinish — `source_runs` qatori (30 kun saqlanadi).
- `services/connectors/` — tur bo'yicha ulagichlar (`@register`): `rss`, `google_news`, `ransomware_live`, `telegram`
  (t.me/s), `telegram_user`. `connectors/http.py`: bir xostga bittadan so'rov + 1–4 s tasodifiy pauza, shartli so'rov
  (304 = sog'lom, yangisiz), holat kodlari → xato turlari, **SSRF** (har so'rov va redirect oldidan DNS: xususiy, loopback,
  link-local, reserved manzillar rad etiladi). User-Agent endi ochiq: `OSINT-Platform/2.0 (+repo)` (brauzerga o'xshatilmaydi) —
  52 manbadan hech biri bu sabab bloklamadi.
- `services/events/pipeline.py`: URL faqat http(s); `EVENTS_SINCE` va kategoriya `retention_days`; **baseline** — manbaning
  birinchi muvaffaqiyatli yig'ishi faqat `backfill_days` (≥ `EVENTS_SINCE`) oynasini yozadi, `is_baseline=True`, 🔔 da
  ko'rinmaydi; oynadan eski yangi elementlar yoziladi, lekin ogohlantirmaydi. Takrorlar endi tashlanmaydi:
  mavjud hodisaning `also_reported_by` ro'yxatiga qo'shiladi (yangilik imzosi + manbalararo `dedup_key`, masalan
  ransomware qurboni domeni). `services/events/filters.py` — eski `aggregator.py` dagi matn/filtr yordamchilari.
  `aggregator.py`, `collector.py` va kodidagi `FEEDS` ro'yxati olib tashlandi.
- `0005_event_uid_v2`: uid = sha256(manba nomi | URL | sarlavha) — kategoriyasiz (klassifikator o'zgartirsa ham barqaror).
- Admin API (`/api/admin/*`, faqat admin): `connectors`, `sources` (ro'yxat + filtr status/kind/enabled, 24 soatlik elementlar,
  7 kunlik uptime, kalit bormi), yaratish/tahrirlash/o'chirish (hodisalar manba nomi bilan qoladi), enable/disable,
  `test` (dry run — bazaga, ETag'ga, kursorga hech narsa yozilmaydi; saqlanmagan qoralama uchun ham), `run` (hozir),
  `runs` (tarix), `export`/`import` (JSON, nom bo'yicha upsert), `collector`. `api_key_env` — faqat `..._API_KEY/_KEY/_TOKEN`
  nomi (SECRET_KEY, DATABASE_URL, TG_* rad etiladi). `POST /api/events/refresh` — backoff'da bo'lmagan va oxirgi tekshiruvi
  intervalining yarmidan eski manbalarni yig'adi (Google News / ransomware.live ortiqcha so'ralmaydi).
- Bildirishnomalar: kategoriyalar `categories.notify` dan, baseline hodisalar hisoblanmaydi.
- `telegram_user.get_client()`: sessiya tekshiruvi xatosi endi logga turi bilan yoziladi va mijoz qayta yaratiladi
  (Telethon `is_user_authorized()` bitta vaqtinchalik xatoni jarayon umri bo'yi keshlardi).
- Tekshirildi: ✅ 74 pytest (jitter chegaralari, backoff o'sishi/cheki/Retry-After, baseline → 304 → yangi element,
  500×3 → degraded/degraded/down va tiklanish, 403/429/challenge/401, kalitsiz manba tarmoqqa chiqmaydi, SSRF (ichki DNS),
  sekin va eskirgan lenta, yangilik va ransomware takrori → also_reported_by, yozib olingan UZCERT/Google News/ransomware.live
  javoblari, advisory lock, 15 admin route × 401/403, CRUD, ichki URL'lar 422, dry run hech narsa yozmaydi, run now + tarix,
  eksport/import, FloodWait → RateLimited); ✅ jonli: 63 manba taqsimlandi, ~15 daqiqada 56 urinish — 52 `ok`, 0 `blocked`,
  15 ta takror `also_reported_by` ga tushdi; ✅ `tsc`, smoke (admin va analyst) toza.
- ❗ **Telegram sessiyasi bekor qilingan**: `AuthKeyUnregisteredError` (Telegram kalitni o'z tomonida o'chirgan — akkaunt
  sozlamalarida sessiya tugatilgan yoki Telegram o'zi chiqargan). 10:33 UTC da ishlagan, 14:20 UTC da bekor; aniq vaqt noma'lum
  (eski yig'uvchi xatoni yutib, keshdagi xabarlarni qaytarib turgan). Testlar Telegram'ga ulanmaydi (muhit tozalanadi,
  `TG_SESSION_PATH` vaqtinchalik). **Qayta login kerak**: `docker-compose exec backend python scripts/tg_login.py`.
  Manba `auth_missing`, soatiga bir qayta tekshiriladi va login'dan keyin o'zi tiklanadi.
- ⚠️ Tekshirilmadi: Telegram ulagichi jonli (sessiya yo'q); bir nechta uvicorn worker bilan advisory lock (faqat testda,
  ikki ulanish bilan); `Retry-After` HTTP-sana ko'rinishi jonli manbada.

### v2 — Bosqich 1: ma'lumot modeli (2026-11-14)
- Modellar: `models/category.py` (`Category`: slug, nom/tavsif en/ru/uz, severity, rang tokeni, Lucide ikon, notify,
  retention_days, tartib, enabled, is_system, `rules` JSONB), `models/source.py` (`Source`: kind, `config` JSONB, til,
  qat'iy kategoriya, scope, region/cyber filtr, translate, interval/jitter/backfill, `api_key_env` — faqat o'zgaruvchi NOMI,
  ETag/Last-Modified, `next_run_at`, `state` JSONB, `baseline_done`, sog'liq maydonlari; `SourceRun` — har urinish).
  `events` ga: source_id, category_id, category_locked, channel, scope, severity, countries[], sector, actor,
  matched_keywords[], extra, also_reported_by, is_baseline (+ GIN indeks countries). `events.category` — slug (48).
- Migratsiyalar: `0003_v2_data_model` (jadvallar + 15 kategoriya; notify/retention — `NOTIFY_CATEGORIES`,
  `EVENTS_RETENTION_KEEP`, `EVENTS_RETENTION_DAYS` dan bir marta), `0004_seed_sources` (v1 `FEEDS` ning **muzlatilgan nusxasi**
  — 63 manba, `interval_seconds = max(ttl, min_interval)`; eski qatorlar: `🔎 … ·` → `matched_keywords`, channel, source_id
  nom bo'yicha, countries matndan, ransomware/leak → category_id + severity). Downgrade `🔎` prefiksini qaytaradi.
- `services/events/geo.py` — `detect_countries()`; `feeds.REGION_KEYWORDS` endi `COUNTRY_KEYWORDS` (davlat bo'yicha) +
  `REGIONWIDE_KEYWORDS` dan yig'iladi (so'zlar to'plami o'zgarmadi — diff bilan tekshirildi).
- Hozirgi yig'uvchi (Bosqich 2 da almashtiriladi) yangi ustunlarni to'ldiradi; kalit so'zlar endi summary'ga yopishtirilmaydi.
  `GET /api/events` — `category` hamon slug satr, yonida yangi maydonlar. Frontend kalit so'zlarni `matched_keywords` dan oladi.
- Tekshirildi: ✅ 26 pytest (seed: 15 kategoriya / 63 manba; eski qatorlarni ko'chirish va downgrade'da tiklash — vaqtinchalik
  bazada; davlatlarni aniqlash 6 holat; API maydonlari); ✅ jonli baza: `0004_seed_sources`, 38 hodisa: prefiksli summary 0 ta,
  25/38 manbaga bog'landi, 21/38 da davlat; ✅ `tsc`, smoke toza. Bosqichdan oldingi nusxa:
  `~/osint-backups/osint-pre-phase1-20261114-153919.sql`.
- ⚠️ Cheklov: Google News orqali kelgan 13 ta eski yozuv `source_id` siz (nashr nomi qaysi GN so'rovidan kelgani noma'lum);
  17 hodisada davlat yo'q (UZCERT kabi milliy manbalar matnda davlat nomini yozmaydi — Bosqich 3 da manba bo'yicha standart davlat).

### v2 — Bosqich 0: poydevor (2026-11-14)
- Tarmoq `feat/v2-upgrade`; baza nusxasi `~/osint-backups/osint-pre-v2-20261114-145705.sql` (6 jadval, 37 hodisa).
- **Alembic**: `backend/alembic.ini`, `backend/migrations/` (async env, URL — `settings.database_url`).
  `0001_baseline` — v1 sxemasi qo'lda yozilgan; `0002_user_roles` — `users.role` (`admin`|`analyst`, CHECK) va `users.locale`.
  `scripts/migrate.py`: `alembic_version` yo'q, lekin jadvallar bor bo'lsa → avval `stamp 0001_baseline`, keyin `upgrade head`
  (eski o'rnatmalar ham avtomatik o'tadi). `create_all` `main.py` dan olib tashlandi. Dockerfile `CMD` → `scripts/start.sh`.
- **Rollar**: `ADMIN_EMAILS` (backend/.env ga egasining manzili yozildi) → admin; ro'yxat bo'sh va admin yo'q bo'lsa — eng eski faol
  foydalanuvchi; ro'yxatdan o'tgan birinchi foydalanuvchi ham admin. Hech kim avtomatik pastga tushirilmaydi.
  `require_admin` (`AdminUser`) → `POST /api/events/refresh`, `/api/telegram/*` (keyin `/api/admin/*`). `GET/PATCH /api/auth/me`
  endi `role`, `locale`. `GET /api/auth/config` → `registration_open`. Nofaol akkaunt login qila olmaydi.
- `REGISTRATION_OPEN` (bo'sh = faqat development'da ochiq). `ENVIRONMENT` development/test emas va `SECRET_KEY` standart yoki
  <32 belgi bo'lsa — backend **ishga tushmaydi**.
- `python-jose 3.3.0` (CVE-2024-33663) → **PyJWT 2.15.1**; Alembic 1.14 → 1.20.1.
- **pytest**: `backend/tests/` (pytest 9.2, pytest-asyncio 1.5, httpx `ASGITransport`), `requirements-dev.txt`, image `DEV=1`
  build argumenti bilan. `conftest.py`: barcha muhit o'zgaruvchilari tozalanadi, `OSINT_ENV_FILE` → mavjud bo'lmagan fayl
  (haqiqiy `.env` va Telegram sessiyasi testga tushmaydi), `<baza>_test` har sessiyada qayta yaratiladi va migratsiya qilinadi,
  har testdan oldin jadvallar bo'shatiladi; testda `NullPool`.
- Frontend: `Me` turiga `role`/`locale`; `/me` bir sahifada bir marta so'raladi (kesh); Sidebar va Events Telegram holatini faqat
  admin uchun so'raydi (analyst'da 403 konsol xatosi bo'lardi).
- Tekshirildi: ✅ 17 pytest (ro'yxat/login/me, 409, yopiq ro'yxat, locale, nofaol foydalanuvchi, admin route'lar 401/403/200,
  rol tayinlash ikki yo'li, SECRET_KEY bilan production ishga tushmasligi — subprocess, JWT buzilgan/muddati o'tgan,
  migratsiyalar base↔head); ✅ baseline: zaxira nusxadan tiklangan baza (stamp+upgrade) va bo'sh bazadan qurilgan sxema
  `pg_dump --schema-only` da bir xil; ✅ jonli baza: `0002_user_roles`, egasi admin, test akkaunti analyst, 37 hodisa joyida,
  yig'uvchi 67 element yig'di (Telegram ham), Telegram sessiya fayli joyida; ✅ jonli 403/200 (analyst/admin);
  ✅ `tsc`; ✅ smoke 22/22 analyst va admin tokenlari bilan.
- ⚠️ Tekshirilmadi: `REGISTRATION_OPEN` o'chiqligida frontend register sahifasining xabari (backend 403 matnini ko'rsatadi);
  Events sahifasidagi "Yangilash" tugmasi analyst uchun hali ko'rinadi (bosilsa 403 xabari) — Bosqich 7 da yashiriladi.

### 2026-11-14, 3-sessiya davomi (Bosqich 13: username moduli → faqat Telegram)
Foydalanuvchi talabi: *"username bo'yicha qidirish faqat Telegram orqali bo'lsin; ID'ni bilgan holda username qachon
o'zgartirilganini topish; qaysi guruhlarga a'zo ekanini chiqarish"*.
- **`POST /api/search/username`** endi `services/collectors/telegram_account.py` (`TelegramAccountCollector`) — foydalanuvchining
  o'z Telegram akkaunti (Telethon) orqali. Kirish: `@nom`, `nom`, `t.me/nom` yoki raqamli ID (`93372553`, `id93372553`,
  `-100…`). 13 saytli eski `collectors/username.py` repoda qoldi, lekin **ulanmagan**.
- Natija qatorlari: **Telegram akkaunt** (ID, tur: foydalanuvchi/bot/kanal/guruh, ochiq ism, belgilar: premium/tasdiqlangan/
  scam/fake/o'chirilgan) · **Username** (barcha faol usernamelar) · **Bio / Tavsif** · **Shaxsiy kanal** ·
  **Username tarixi** · **Username avvalgi egasi** · **Guruh: …** (har bir umumiy guruh: ochiq/yopiq, a'zolar soni, shu akkaunt
  yozgan xabarlar soni va birinchi/oxirgi sanasi — dastlabki 15 guruh uchun).
- **Username tarixi** — Telegram o'tgan o'zgarishlarni **bermaydi**. Yangi jadval `tg_observations` (`models/telegram.py`): har
  qidiruvda ID + usernamelar holati yoziladi; o'zgarmagan bo'lsa `last_seen` yangilanadi, o'zgargan bo'lsa yangi qator.
  O'zgarish vaqti = ikki kuzatuv oralig'i ("@eski → @yangi: 12 noy va 14 noy oralig'ida"). Shuning uchun tarix **faqat birinchi
  qidiruvdan boshlab** va qidiruvlar orasidagi aniqlikda. ID bo'yicha qidiruv username o'zgargan bo'lsa ham akkauntni topadi
  (sessiya keshidagi access_hash orqali) — o'zgarishni aynan shu aniqlaydi. Jurnalda ism/telefon/bio **saqlanmaydi**.
- **Guruhlar** — faqat `messages.GetCommonChats`: sizning akkauntingiz ham a'zo bo'lgan guruhlar. Boshqa odamning barcha guruhlari
  ro'yxatini Telegram hech kimga bermaydi.
- **Ataylab qilinmadi** (foydalanuvchi "unsensured versiya" so'ragan): sizib chiqqan bazalar va odamlarni ommaviy kuzatib yig'ilgan
  uchinchi tomon bazalari/botlari ulanmadi ("faqat ochiq manbalar" qoidasi); telefon raqami va "oxirgi marta ko'rilgan" o'qilmaydi.
  "Margaret" → Maigret deb tushunildi; u Telegram uchun faqat `t.me/<nom>` borligini tekshiradi, shuning uchun ishlatilmadi.
- ID cheklovi: Telegram ID bo'yicha faqat akkaunt avval "ko'rgan" obyektni ochadi (umumiy guruhda uchragan yoki username bilan
  qidirilgan). Noma'lum ID → "Noaniq" qatori va tushuntirish.
- UI: `/dashboard/username` sarlavha/tavsif/namunalar, `lib/modules.ts`, landing kartasi. Natijalar to'ri mobil ekranda
  gorizontal skroll berardi (uzun bio) → `grid-cols-1` (`SearchModule.tsx`); bio endi karta matnida.
- Tekshirildi: ✅ jonli API — bot (`botfather`), kanal (`t.me/telegram`), ID (uch xil yozuvda), bo'sh username, yaroqsiz kirish
  (422), noma'lum ID; ✅ umumiy guruhlar va xabar sanoqlari (guruh moderator botlari bilan: 15 / 2 / 5 guruh, 0.9–4.2 s);
  ✅ username o'zgarishi, avvalgi egasi, "username boshqa akkauntda" — jurnalga sun'iy yozuvlar bilan (keyin jurnal tozalandi);
  ✅ `tsc`, smoke 22/22, brauzerda qidiruv → natija (desktop + mobil 360px).
- ⚠️ Tekshirilmadi: haqiqiy username o'zgarishi (faqat sun'iy yozuv bilan); oddiy foydalanuvchi akkaunti (faqat bot va kanalda
  sinaldi — umumiy guruhlar yo'li bir xil); Telegram flood-wait holati (kodi bor, yuzaga kelmadi); 100 dan ko'p umumiy guruh.
- Keyingi qadam (foydalanuvchi qarori kerak): **kuzatuv ro'yxati** — qidirilgan ID'larni fon yig'uvchi kuniga bir marta qayta
  tekshirsa, username o'zgarish vaqti bir kun aniqligida chiqadi. Hozir faqat qo'lda qidirilganda yoziladi.

### 2026-11-14, 3-sessiya (lenta sayqali: takror voqealar va shovqin)
Oldingi sessiyada qayd etilgan ikki kamchilik yopildi (kod: `events/dedup.py`, `feeds.FOREIGN_MARKERS`):
- **Takror voqealar** — yangi modul `services/events/dedup.py`: sarlavha "imzo"ga aylanadi — muhim so'zlar til va sinonimdan
  qat'i nazar tushunchaga keltiriladi (`хакеры`/`hackers`/`взломали` → `#HACK`, `Таджикистана`/`Tajik` → `#TJ`,
  `украли`/`похитили`/`steal` → `#STEAL`, `ИИ`/`AI` → `#AI` ...), qolganlari 5 harfli o'zak, bog'lovchilar tashlanadi.
  Bitta voqea = barcha tokenlar bo'yicha Jaccard ≥ 0.5 **yoki** ≥ 4 umumiy tushuncha va tushunchalar Jaccard ≥ 0.5
  (ruscha ↔ inglizcha sarlavhalar ham birlashadi). **Veto:** ikkalasida davlat bor, umumiysi yo'q (UZ ≠ KZ); ikkalasida soha bor,
  umumiysi yo'q (bank ≠ klinika) — avvalgi qoida bularni birlashtirib yuborardi. Oyna (3 kun) va tartib (to'g'ridan-to'g'ri manba,
  keyin eng eski) o'zgarmadi. Sozlash: `dedup.py` dagi `_TOPICS`/`_SECTORS`/`_COUNTRIES`, `*_THRESHOLD`.
- **Bazadagi eski takrorlar** — `backend/scripts/dedup_events.py` (`docker-compose exec backend python scripts/dedup_events.py`
  — faqat ko'rsatadi; `--apply` — o'chiradi). Ishlatildi: 40 yangilikdan **12 tasi o'chirildi** (Tojikiston hujjatlari voqeasi
  13 → 2, Turla/KZ pochta 2 → 1, Zamin.uz EN/RU 2 → 1). Oldingi holat nusxasi (46 qator):
  `~/osint-events-backup-2026-11-14-dedup.sql` (repodan tashqarida).
- **Shovqin** — `FOREIGN_MARKERS` ga jahon miqyosidagi shaxs/kompaniyalar qo'shildi (Дуров, Binance, Bybit, Coinbase, Маск,
  OpenAI, Трамп): mahalliy sayt bosgan jahon yangiligi, mintaqa so'zi bo'lmasa tashlanadi. `telegram`/`google`/`apple` ataylab
  qo'shilmadi (mahalliy firibgarlik va zaiflik xabarlarida uchraydi). Bazadagi 2 ta shunday yozuv (Дуров, Binance) o'chirildi.
  "Russian hackers breach Romania emails" (CyberNews) **qoldirildi** — bu Turla voqeasi, Qozog'iston davlat pochtasi ham nishon.
- Hozir bazada: 26 yangilik + 6 Telegram. Restartdan keyingi yig'ish: 62 element, **0 yangi** (o'chirilgan takror va shovqin qaytmadi).
- Tekshirildi: ✅ haqiqiy 40 sarlavhada quruq yurgizish (noto'g'ri birlashgan juftlik yo'q); ✅ 12 ta juftlik testi (bank/klinika,
  UZ/KZ, UZCERT zaiflik e'lonlari birlashmaydi; RU↔EN bir voqea birlashadi); ✅ shovqin filtri 9 ta holat; ✅ yig'uvchi xatosiz.
- ⚠️ Tekshirilmadi / cheklov: yangi voqea kelgandagi jonli yo'l (bu tsiklda yangi yozuv bo'lmadi); bir davlatda 3 kun ichida
  deyarli bir xil yozilgan ikki XIL voqea (soha so'zisiz) hamon birlashishi mumkin; butunlay boshqacha yozilgan nusxalar qoladi
  (Forbes Kazakhstan — 3 ta, Tojikiston — 2 ta); Telegram postlari yangiliklar bilan solishtirilmaydi; o'chirilgan takrorlar
  soni saqlanmaydi ("N ta manba yozdi" ko'rsatkichi yo'q — kerak bo'lsa `events` ga ustun qo'shish kerak).
- Eslatma: sessiya boshida backend konteyneri o'chiq edi (`Exit 255`, kompyuter qayta yoqilgan) → `docker-compose start backend`.

### 2026-11-14, 2-sessiya davomi-3 (`EVENTS_SINCE` → 2026-11-10)
- Foydalanuvchi: "11.10.2026 dan boshlab yig'sin" → **10-noyabr** deb tushunildi (assistent taklif qilgan `2026-11-10` ga javob edi;
  agar 11-oktabr nazarda tutilgan bo'lsa — `backend/.env` da `EVENTS_SINCE=2026-10-11` + `docker-compose restart backend`).
- `backend/.env`: `EVENTS_SINCE=2026-11-10`, backend restart → birinchi yig'ishda **46 ta hodisa** (40 yangilik, 6 Telegram), xatosiz.
  Yangi filtr + Google News + takror kesish yo'li endi haqiqiy ma'lumotda oxirigacha ishladi (manba → baza → Events sahifasi);
  smoke: dashboard va events (desktop + mobil) toza.
- Lentada sezilgan shovqin (filtrni sozlash uchun namunalar): "Павел Дуров предложил ... взломать его аккаунт" (Kursiv),
  "Binance возместила ... при взломе" (Turkmenportal), "Russian hackers breach Romania emails" (CyberNews — Qozog'iston faqat matn ichida).
  Tojikiston hujjatlari voqeasi turlicha sarlavhalar bilan ~12 marta qolgan (takror kesish faqat o'xshash sarlavhalarni birlashtiradi).

### 2026-11-14, 2-sessiya davomi-2 (bloklangan saytlar uchun ikkilamchi manbalar)
Foydalanuvchi so'radi: Cloudflare/403 beradigan saytlardan (BleepingComputer, CyberNews, Cyber Express, camonitor.kz, turkmenportal,
breached/cracked/darkforums) qanday ma'lumot olish mumkin → saytning o'ziga kirmasdan, ochiq ikkilamchi manbalar orqali:
- **Yangi feed turi `google_news`** (`aggregator._fetch_google_news`): `Feed.url` = Google News qidiruv so'rovi. Faqat sarlavha, nashr
  nomi, sana va Google havolasi olinadi; manba nomi `"<Nashr> (Google News)"`. Google to'liq matn bo'yicha qidiradi → mintaqa sharti
  so'rovning o'zida. 6 ta feed: BleepingComputer, CyberNews, The Cyber Express (`site:` + 5 davlat, filtrsiz), Turkmenportal
  (`site:` + kiber so'zlar + `cyber_filter`), umumiy **Google News (EN)** va **(RU)** (5 davlat × kiber so'zlar + `cyber_filter`;
  Reuters, The Record va boshqa istalgan nashr). `Feed.min_interval=1800` — fon yig'uvchi ham 30 daqiqada bir martadan ko'p so'ramaydi.
- **Leak kuzatuvchilar** (forumlarning o'zi emas, faqat xulosa/metadata; kategoriya `leak` → 🔔): Dark Web Informer RSS,
  Have I Been Pwned RSS — `region_filter` bilan.
- **Takror yangiliklar** (`collector.drop_similar`; qoida keyin kuchaytirildi — yuqorida "3-sessiya"): `news` kategoriyasida sarlavhalar so'z to'plami (4+ harfli so'zlarning birinchi
  5 harfi) bo'yicha solishtiriladi — Jaccard ≥ 0.5 va sanalar farqi ≤ 3 kun bo'lsa takror; bazadagi so'nggi 14 kunlik sarlavhalar bilan
  ham. To'g'ridan-to'g'ri manba Google nusxasidan, eski sana yangisidan ustun. Sinovda 44 → 26.
  ⚠️ Cheklov: deyarli bir xil sarlavhali ikki XIL voqea (masalan "xakerlar bank saytini buzdi" / "...vazirlik saytini buzdi", 3 kun ichida)
  bittaga birlashib ketishi mumkin; turlicha yozilgan bir voqea esa alohida qoladi.
- RSS sanalari endi `calendar.timegm` bilan (avval `mktime` — faqat konteyner UTC bo'lgani uchun to'g'ri chiqardi).
- Ishlamadi / qo'shilmadi: camonitor.kz (Google News indeksida yo'q), DailyDarkWeb RSS (ulanmadi), Mastodon @BleepinComputer (404),
  CISA (AQShga qaratilgan — kerak emas). breached.st / cracked.st / darkforums.as ga to'g'ridan-to'g'ri murojaat qilinmaydi.
- Tekshirildi: ✅ jonli sinov — Google News (EN) 18 → 17, (RU) 27 → 24 filtrdan o'tdi (Tojikiston hujjatlari o'g'irlanishi, Forbes Kazakhstan'ga
  hujum, O'zbekiston o'rmon xo'jaligi tizimiga hujum...), hammasi 10–13-noyabr → `EVENTS_SINCE` sabab lentaga tushmadi;
  ✅ takror kesish birlik testlari; ✅ yig'uvchining yozish yo'li sun'iy yozuvlar bilan (Google nusxasi va eski sana tashlanadi,
  bazadagi o'xshash sarlavha qayta yozilmaydi), sinov yozuvlari o'chirildi; ✅ restartdan keyin yig'uvchi xatosiz.
- ⚠️ Tekshirilmadi: Google News havolasining brauzerda asl maqolaga yo'naltirishi; Google'ning tez-tez so'rovda cheklashi
  (30 daq oraliq qo'yilgan); haqiqiy bugungi yozuvning UI'da ko'rinishi.

### 2026-11-14, 2-sessiya (Bosqich 11: hisobot eksporti + Events retention)
- **Hisobot eksporti** — tarix sahifasidagi har qatorda va qidiruv natijasi kartasida `JSON` / `PDF` tugmalari
  (`components/ExportButtons.tsx`):
  - API: `GET /api/search/jobs/{id}/export` → `JobReport` (`report` meta, `job`, `summary` {checked/found/not_found/error},
    `results` — holat bo'yicha saralangan). `Content-Disposition: attachment`. Faqat o'z yozuvi (begona/yo'q → 404, tokensiz → 401).
  - JSON: `lib/report.ts` `downloadReportJson()` — fayl nomi `osint-hisobot-<modul>-<so'rov>-<id>.json`.
  - PDF: alohida sahifa **`/report/[id]`** (dashboard qobig'idan tashqarida, oq "qog'oz" varaq) → «Chop etish / PDF» tugmasi
    `window.print()`; brauzerda «PDF sifatida saqlash». `globals.css` da `@media print` + `@page A4`; asboblar paneli va Aurora
    foni chop etishda yashiriladi; `document.title` = fayl nomi (PDF shu nom bilan saqlanadi).
    PDF kutubxonasi (jsPDF/reportlab) ataylab ishlatilmadi: qo'shimcha paket yo'q, kirill/o'zbek harflari muammosiz.
  - Tor ekranda hisobot jadvalida "Holat" ustuni yashirinib, nishon manba nomi ostiga tushadi.
- **Events retention** — `EVENTS_RETENTION_DAYS=90` (0 = o'chiq), `EVENTS_RETENTION_KEEP=ransomware,leak`:
  - har yig'ishdan keyin `coalesce(published, first_seen)` muddatdan eski hodisalar o'chiriladi; `KEEP` dagi kategoriyalar
    **hech qachon o'chirilmaydi** (ransomware yozuvlari 2023 yildan beri — tarixiy qiymati bor);
  - muddati o'tgan element bazaga umuman yozilmaydi (`is_expired`) — aks holda manba uni qaytargan sari har tsiklda
    "yangi" bo'lib qayta paydo bo'lardi;
  - `GET /api/events/status` ga `retention_days`, `retention_keep`, `last_purged`, `purged_total` qo'shildi; Events holat
    panelida "saqlash 90 kun" (tooltip'da tafsilot).
  - ⚠️ `.env` da bu kalitlar yo'q bo'lsa default (90 kun) ishlaydi. Hozir bazada 90 kundan eski news/telegram yo'q — hech narsa o'chmadi.
- **Events sahifalash** allaqachon bor edi ("Ko'proq yuklash", `offset`) — ro'yxatdan olib tashlandi.
- Smoke-test endi `/report/<oxirgi qidiruv>` ni ham tekshiradi (`API=` muhit o'zgaruvchisi, default `http://localhost:8000`).
- Tekshirildi: ✅ `tsc --noEmit`; ✅ `NEXT_DIST_DIR=.next-build npm run build` (13 route); ✅ smoke 22/22;
  ✅ eksport API (200 / 401 / 404); ✅ brauzerda JSON yuklanishi (tarix va qidiruv natijasidan), `/report` desktop + mobil 360px,
  headless Chrome `printToPDF` bilan A4 PDF (domen va username hisobotlari), xato holatlari (yo'q id, noto'g'ri id);
  ✅ retention: sun'iy 2025-yilgi news yozuvi o'chdi, 80 kunlik yozuv va 2023-yilgi ransomware qoldi, mantiq testi (naive sana, 0 = o'chiq).
- ⚠️ Tekshirilmadi: haqiqiy printerda chop etish va Firefox/Safari'ning print ko'rinishi (faqat Chrome); ko'p sahifali
  (50+ qatorli) hisobotning sahifa bo'linishi.

### 2026-11-14 sessiyasida qilingan (Bosqich 9 yopildi + Bosqich 10)
- **Kechagi ⚠️ tekshiruvlar bajarildi:** qidiruv sahifalari (natija kartalari, filtr almashishi — username/phone), register,
  mobil 360px, framer-motion bilan production build — hammasi o'tdi. Topilgan va tuzatilgan kamchiliklar:
  - mobil dashboard: KPI yorlig'i ikonka ustiga chiqardi → `StatTile` ga `stacked` prop (tor to'rda ikonka yorliq ustida);
  - mobil "Muhim hodisalar": sarlavha 3-4 harfga qisilardi → nishon + vaqt birinchi qatorda, sarlavha to'liq kenglikda;
  - sanalar `2026 M09 22` ko'rinishida chiqardi (brauzerda `uz-UZ` lokali to'liq emas) → `formatDate` / `formatTime` /
    `formatDateTime` (`components/ui`, o'zbekcha oy nomlari). **`toLocaleDateString("uz-UZ")` ishlatmang**;
  - `favicon.ico` 404 → `app/icon.svg`.
- **Domen / IP / WHOIS moduli** (`/dashboard/domain`, `POST /api/search/domain`): `services/collectors/domain.py` —
  - domen: DNS A/AAAA, NS, MX, SPF, DMARC; WHOIS/RDAP (rdap.org → rasmiy RDAP; ishlamasa port 43 WHOIS, serverni IANA'dan oladi;
    .uz ham ishlaydi); domen muddati (30 kundan kam qolsa ogohlantirish); subdomenlar (crt.sh, Certificate Transparency);
    hosting/ASN (Team Cymru DNS);
  - IP (v4/v6): PTR, ASN, RDAP tarmoq; xususiy/loopback manzillarga tashqi so'rov yuborilmaydi;
  - **maxfiylik:** WHOIS/RDAP'dan registrant/admin/tech ismi, email, telefon, manzil o'qilmaydi va saqlanmaydi — faqat
    registrator, sanalar, holat, NS. **SSRF:** foydalanuvchi kiritgan host'ga hech qachon to'g'ridan-to'g'ri ulanilmaydi
    (faqat DNS, rdap.org, crt.sh, WHOIS serverlari); kirish regex bilan tekshiriladi;
  - ⚠️ crt.sh tez-tez sekin/502 → o'sha qator "Noaniq" chiqadi va qidiruv ~12 s davom etadi (qolgan qatorlar ishlayveradi).
- **Qidiruv tarixi** (`/dashboard/history`): modul bo'yicha filtr (sanoq bilan), matn bo'yicha qidiruv (server tomonda, debounce),
  natijalarni qator ichida ochish, "Qayta" (modul sahifasiga `?q=` bilan — so'rov oldindan to'ldiriladi), bitta yozuvni o'chirish
  va tarixni tozalash (ikki bosqichli tasdiq), "Yana yuklash".
  API: `GET /api/search/history?kind=&q=&limit=&offset=` (har yozuvda `checked`/`found`), `DELETE /api/search/jobs/{id}`,
  `DELETE /api/search/history?kind=`. Natijalar DB ustun uzunligiga kesiladi (`_clip`).
- `lib/modules.ts` — modullar ro'yxati (nom/rang/ikon) bitta joyda: dashboard, tarix, sidebar shundan oladi.
- `SearchModule` natija kartasi: manba nomi 2 qatorgacha, uzun izoh bosilganda to'liq ochiladi.
- **UI smoke-test repoda:** `frontend/scripts/qa/` (headless Chrome + CDP, qo'shimcha paket shart emas):
  `cd frontend && TOKEN=<JWT> node scripts/qa/smoke.js` — 10 sahifa × desktop/mobil: konsol xatolari, gorizontal skroll,
  ko'rinmay qolgan kontent; skrinshotlar `frontend/.qa-shots/` (gitignored).
- Agentlar ishlatildi: `osint-collector` (domain.py), `frontend` (history sahifasi); qolgani va ko'rib chiqish — asosiy sessiyada.

### Tekshirilgan / tekshirilMAGAN
- ✅ `npx tsc --noEmit`; `NEXT_DIST_DIR=.next-build npm run build` (12 route); smoke-test 20/20 toza (konsol xatosiz).
- ✅ API jonli sinovi: domen (`kun.uz`, `gov.uz`), IP (`8.8.8.8`), yaroqsiz kirish → 422, tokensiz → 401, tarix filtri/sahifalash,
  o'chirish (204 → 404, natijalar CASCADE bilan ketadi), boshqa foydalanuvchi begona yozuvni ko'rmaydi/o'chira olmaydi (404).
- ✅ Brauzerda: domen qidiruvi (skan → natija), `?q=` oldindan to'ldirish, tarix filtri/qidiruvi/ochish, o'chirish (bekor + tasdiq).
- ⚠️ **Tekshirilmadi:** "Tarixni tozalash" tugmasining tasdiq yo'li brauzerda (test hisobining tarixini o'chirmaslik uchun; API'ning o'zi
  sinalgan); WHOIS port-43 parseri faqat `.uz` da sinalgan (boshqa ccTLD formatlari tanilmasa qator "Noaniq" bo'ladi);
  `next lint` (ESLint sozlanmagan).

### Keyingi qadamlar (v2 dan keyin)
1. **Telegram'ga qayta login** (sessiya Telegram tomonidan bekor qilingan): `docker-compose exec backend python scripts/tg_login.py`
   — 22 ta Telegram manbasi `auth_missing` holatidan o'zi chiqadi.
2. Kalitlarni olish va `backend/.env` ga qo'yish: `RANSOMWARE_LIVE_API_KEY`, `ABUSECH_AUTH_KEY`,
   `OTX_API_KEY` (ixtiyoriy: `NVD_API_KEY`, `CLOUDFLARE_API_TOKEN`); backend konteynerini qayta yaratish; admin panelda manbani yoqish.
3. v2 ni `main` bilan solishtirib, qaror qilinsa merge (egasi qiladi).
4. ✅ (2026-11-16) `X-Forwarded-For` (`TRUSTED_PROXIES`), tarix hisoblagichi, Events `range` (soat aniqligida).
   Qolgan ixtiyoriy: Next 15 ga ko'chish (alohida ish; 2 ta npm audit ogohlantirishi shu bilan yopiladi).

## Stack (tasdiqlangan)

- Frontend: Next.js + TypeScript + Tailwind
- Backend: Python FastAPI
- Database: PostgreSQL
- Infra: Docker Compose

## Bajarilgan ✅

- [x] Git repo init, `.gitignore`, `README.md`
- [x] `PROGRESS.md`, `docs/architecture.md`, `docs/tasks.md`
- [x] `.claude/agents/` — 5 ta agent ta'rifi (frontend, backend, database, osint-collector, devops)
- [x] GitHub repo (private): https://github.com/Freddymercuriy/osint-platform
- [x] Backend FastAPI skeleti: config, async DB, JWT auth (register/login/me), User modeli
- [x] OSINT collector interfeysi (`BaseCollector`, `CollectResult`)
- [x] Docker: `backend/Dockerfile`, `docker-compose.yml` (db + backend) — test qilindi, ishlayapti
- [x] Frontend Next.js 14 + TS + Tailwind: home, login, register, dashboard
- [x] `lib/api.ts` — backend bilan ishlash (register/login/me, token localStorage'da)
- [x] Frontend build + type-check o'tdi, dev server `/login` → 200 ✅
- [x] `frontend/Dockerfile` (standalone, kelajak uchun)
- [x] **Username qidiruv moduli (Bosqich 4):**
  - `SearchJob` + `Result` modellar (qidiruv tarixi DB da)
  - `UsernameCollector` — 13 ta ochiq saytni async tekshiradi (GitHub, GitLab,
    Twitch, Telegram, Medium, Dev.to, Replit, SoundCloud, Pinterest, Steam,
    HackerNews, Keybase, Reddit). Bloklovchi saytlar "error" sifatida qaytadi.
  - `/api/search/username`, `/api/search/history`, `/api/search/jobs/{id}` endpointlar
  - Frontend: `/dashboard/username` qidiruv sahifasi (status badge, saralash)
  - To'liq test: "torvalds" → 13 tekshirildi, 5 topildi ✅
- [x] **Email / telefon modullari (Bosqich 5):**
  - `Result` modeliga `detail` ustuni qo'shildi (CollectResult, schema ham)
  - `EmailCollector`: sintaksis (email-validator), MX (dns.asyncresolver), Gravatar (md5 avatar)
  - `PhoneCollector`: `phonenumbers` — yaroqlilik, format, davlat, operator, tur, vaqt mintaqasi (offline)
  - `/api/search/email`, `/api/search/phone` endpointlar (`_run_and_save` umumiy yordamchi)
  - Frontend: umumiy `components/SearchModule.tsx`; `/dashboard/email`, `/dashboard/phone`,
    `/dashboard/username` (barchasi shu komponentni ishlatadi, `detail` ko'rsatiladi)
  - Test: email torvalds@linux.com → MX topildi; telefon +998901234567 → Uzbekistan/Beeline/Mobil ✅

- [x] **Events moduli skeleti (Bosqich 6):**
  - `services/events/feeds.py` — manbalar ro'yxati (`Feed` dataclass). Hozir seed: Gazeta.uz (UZ/RU), Kun.uz (UZ) — ishlaydi
  - `services/events/aggregator.py` — RSS'larni async yig'adi (httpx + feedparser), kalit so'z filtri, sanasi bo'yicha saralash
  - `GET /api/events?limit=&q=` endpoint
  - Frontend: `/dashboard/events` (kartalar, "N soat oldin", filtr)

- [x] **Events → threat intel (Bosqich 6b):**
  - `Feed.kind`: `rss` | `telegram` | `ransomware_live`; `uz_filter` (UZ_KEYWORDS bo'yicha), `ttl` kesh
  - ransomware.live API `/v2/countryvictims/UZ` (rate limit 1/min → 15 daq kesh; .onion havolalar berilmaydi)
  - Telegram ochiq kanallar `t.me/s/<kanal>` (BeautifulSoup parser) — test: kunuzofficial ✅
  - `/api/events?category=` ; frontend tablar: Hammasi / Ransomware / Leak / Telegram / Yangiliklar

- [x] **Telegram user API (Bosqich 6c)** — foydalanuvchining o'z akkaunti orqali (Telethon 1.45):
  - `services/telegram_user.py` — yagona klient, `list_chats()`, `fetch_messages()` (faqat kanal/guruh, shaxsiy chatlar o'qilmaydi;
    yuboruvchi ismi/telefoni saqlanmaydi)
  - `scripts/tg_login.py` — BIR MARTA interaktiv login → `backend/data/tg_session.session` (gitignored!)
  - Feed `kind="telegram_user"` → kategoriyalar `telegram` (kanal) / `tg_group` (guruh); UZ filtr + `TG_EXTRA_KEYWORDS`
  - `GET /api/telegram/status`, `GET /api/telegram/chats`
  - `.env`: TG_API_ID, TG_API_HASH, TG_CHATS, TG_UZ_FILTER, TG_EXTRA_KEYWORDS ... (`env_ignore_empty=True`)
  - Frontend: Events'da TG holat paneli + "TG guruhlar" tabi
  - ✅ Akkaunt ulandi (2026-11-13), 70 chat (41 kanal / 29 guruh) ko'rinadi
  - `TG_CHATS` = 22 ta xavfsizlik/leak chat (foydalanuvchi tasdiqlagan), `TG_LEAK_CHATS` = 9 ta leak chat → "leak" kategoriyasi
  - `TG_MESSAGES_PER_CHAT=100`; birinchi yuklash ~25 s, keyin 5 daq kesh
  - Filtr: `_kw_regex` — UZ o'zaklar prefiks bo'yicha (uzbek→uzbekistan), `TG_EXTRA_KEYWORDS` butun so'z
    (payme≠payment), `.uz` domen chegarasi (day.uz ✓, .uzum ✗). Snippet topilgan joy atrofidan + "🔎 kalit so'zlar"; takror postlar olib tashlanadi
  - ⚠️ `TG_EXTRA_KEYWORDS` ga "leak/db/database" kabi UMUMIY so'z qo'ymang — "YOKI" bilan ulanadi, chet el leaklari to'lib ketadi.
    U yerda faqat O'zbekistonni bildiruvchi nomlar (uzcard, humo, payme, ucell, kapitalbank, viloyatlar...)
  - Test natijasi: 24 ta UZ xabar (masalan Azrael Group: "SYSTEM BREACH — TARGET: day.uz"); leak chatlarning so'nggi 100 xabarida UZ yo'q

- [x] **Fon yig'uvchi + ogohlantirish (Bosqich 7):**
  - `models/event.py` → `events` jadvali (`uid` = sha256(category|source|title|url), unique → takror yozilmaydi; `notified`)
  - `services/events/collector.py` — lifespan'da ishga tushadigan asyncio task, har `EVENTS_POLL_SECONDS` (300) da
    `collect_all()` → yangi yozuvlar → `NOTIFY_CATEGORIES` (leak,ransomware) bo'yicha Telegram **Saved Messages** ga ogohlantirish
    (foydalanuvchining o'z akkaunti `send_message("me")`, bot shart emas)
  - Bootstrap: jadval bo'sh bo'lsa eski yozuvlar uchun ogohlantirilmaydi, faqat "monitoring boshlandi"
  - API: `GET /api/events` endi DB'dan (0.01 s; avval ~25 s), `GET /api/events/status`, `POST /api/events/refresh`
  - Frontend: yig'uvchi holati paneli, "↻ Yangilash", "N tadan M tasi"
  - `DB_ECHO` alohida (avval DEBUG=true SQL bilan loglarni to'ldirardi); `osint.events` logger INFO
  - Test: bootstrap 85 yozuv; refresh → new=0 (dedup ✓); ransomware yozuvini o'chirib qayta topish → ogohlantirish yuborildi, notified=t ✓

- [x] **Saytdagi ogohlantirishlar 🔔 (Bosqich 7b)** — foydalanuvchi talabi: Telegram Saved Messages'ga EMAS, saytga chiqsin
  - `NOTIFY_TELEGRAM=false` (default ham false). Telegram'ga yuborish kodi qoldi, lekin o'chiq
  - `notification_state` jadvali (user_id → seen_at); o'qilmagan = `NOTIFY_CATEGORIES` dagi, `first_seen > seen_at`
  - `GET /api/notifications`, `POST /api/notifications/read`
  - Frontend: `components/NotificationBell.tsx` (har 60 s tekshiradi, qizil hisoblagich, ochiladigan ro'yxat,
    "Hammasini o'qildi", sahifa sarlavhasida "(N)"); `app/dashboard/layout.tsx` — umumiy yuqori panel barcha dashboard sahifalarida

- [x] **UI to'liq qayta dizayn (Bosqich 8)** — foydalanuvchi: "platforma yomon chiqqan, wow bo'lsin"
  - Agentlar 5 → 9: `ui-designer`, `qa-tester`, `security-auditor`, `docs-writer` qo'shildi (`.claude/agents/`)
    ⚠️ Bu sessiyada `.claude/agents` dagi turlar Agent tool'da ro'yxatda yo'q edi → `general-purpose` agentlarga
    rol faylini o'qish buyurildi. Yangi sessiyada ular to'g'ridan-to'g'ri mavjud bo'lishi mumkin.
  - Dizayn tizimi: `docs/design-system.md` (uslub, ranglar, qoidalar), `tailwind.config.ts` (ink/brand ranglar, animatsiyalar),
    `globals.css` (kiber-to'r fon, `.glass`, `.text-gradient`...), `components/ui/index.tsx` (Card, Button, Input, Badge,
    CategoryBadge, StatusBadge, IconBox, PageHeader, StatTile, EmptyState, ErrorBanner, Skeleton, LiveDot, Logo, timeAgo),
    `lib/categories.ts` (kategoriya nom/rang/ikon), shriftlar Inter + JetBrains Mono, ikonlar `lucide-react`
  - Qobiq: `app/dashboard/layout.tsx` + `components/shell/Sidebar.tsx` (bo'limlar, tizim holati, foydalanuvchi) + yuqori panel (🔔)
  - Dashboard: hero + radar, 5 KPI, kunlik ustunli grafik (+jadval ko'rinishi), kategoriyalar, muhim hodisalar, faol manbalar, modullar.
    Grafik rangi `#3987e5` dataviz validatoridan o'tgan (navy fonda ham). `components/charts/{ColumnChart,HBarList}.tsx`
  - Backend: `GET /api/stats/overview` (kunlik taqsimot, kategoriyalar, top manbalar, muhim hodisalar, qidiruvlar)
  - Agentlar qilgan: landing + login/register (agent A), SearchModule + username/email/phone (agent B), Events vaqt chizig'i (agent C)
  - Tuzatishlar: HTML entity'lar (`&nbsp;`) — `_unescape()` + bazadagi 39 yozuv tozalandi (uid qayta hisoblandi, takror 0);
    TG akkaunt yorlig'ida `(@None)`; sidebar yorlig'i sig'masligi
  - Tekshiruv: headless Chrome (CDP) skrinshotlari — landing, login, dashboard, events, username (skan + natija) ✅

- [x] **Domen / IP / WHOIS + Qidiruv tarixi (Bosqich 10, 2026-11-14)** — tafsilotlar yuqorida ("2026-11-14 sessiyasida qilingan")

- [x] **Hisobot eksporti (JSON / PDF) + Events retention (Bosqich 11, 2026-11-14)** — tafsilotlar yuqorida ("2-sessiya")

- [x] **Events: Markaziy Osiyo + kiber/leak filtri, `EVENTS_SINCE` (Bosqich 12, 2026-11-14)** — tafsilotlar yuqorida ("2-sessiya davomi", "3-sessiya")

- [x] **Username moduli → faqat Telegram (Bosqich 13, 2026-11-14)** — tafsilotlar yuqorida ("3-sessiya davomi")

### Publisher LLM-filtr
- `services/publisher/llm_filter.py` (`judge`, `evaluate`): faqat chiqadigan postga (queued/awaiting_approval) chaqiriladi;
  `drop` yoki `score < LLM_FILTER_MIN_SCORE` → `skipped / llm_filter`, `meta.llm` har doim yoziladi. Fail-open.
- Provayderlar: `anthropic` (Claude API), `ollama` (lokal Ollama native `/api/chat`, `think:false`+`format:json` —
  tez, bepul, maxfiy), `openai` (OpenAI-mos `/chat/completions` — DeepSeek bulut va b.). Clearnet (Tor'siz), 90s timeout.
- Env: `LLM_FILTER_ENABLED` (default false), `LLM_FILTER_MIN_SCORE`, `LLM_FILTER_PROVIDER`, `LLM_FILTER_MODEL`,
  `LLM_FILTER_BASE_URL`, `LLM_FILTER_API_KEY`, `ANTHROPIC_API_KEY`.
- Lokal Ollama: `docker-compose.yml` → backend `LLM_FILTER_PROVIDER=ollama`,
  `LLM_FILTER_BASE_URL=http://host.docker.internal:11434`, `LLM_FILTER_MODEL=qwen3.5:9b`, `extra_hosts: host-gateway`.
  Host Ollama — systemd --user `deploy/ollama.service` (o'rnatish yo'riqnomasi fayl boshida), `OLLAMA_HOST=172.17.0.1:11434`
  (faqat docker0 — konteynerlar ulanadi, LAN'ga ochilmaydi). qwen3.5 "thinking" modeli — `think:false` shart,
  aks holda butun budjet reasoning'ga ketib, JSON bo'sh qoladi.

## ⚠️ Docker eslatmasi (muhim)
- `docker-compose.yml` dagi `env_file` qiymatlari konteyner **yaratilganda** muhrlanadi. `.env` dagi MAVJUD kalitni o'zgartirsangiz
  (masalan CORS_ORIGINS), `restart` yetmaydi → konteynerni qayta yaratish kerak:
  `docker-compose build backend && docker-compose stop backend && docker-compose rm -f backend && docker-compose up -d backend`
  (avval `rm` qilish v1 dagi `ContainerConfig` bug'ini chetlab o'tadi). Ma'lumotlar (postgres volume, backend/data) saqlanadi.
- 2026-11-13: image qayta qurildi — barcha paketlar (phonenumbers, feedparser, bs4, telethon) endi image ichida.
- `CORS_ORIGINS` ga `http://localhost:3001` qo'shilgan (skrinshot uchun alohida prod server).
- Frontend `npm run build` foydalanuvchining ishlab turgan `npm run dev` (3000) ni buzadi (.next almashadi) → dev'ni qayta ishga tushirish kerak.

## Foydalanuvchi bergan manbalar holati (2026-11-13 tekshirildi)
| Manba | Holat | Qaror |
|---|---|---|
| ransomware.live | ochiq API | ✅ ulandi |
| Telegram kanallar | ochiq preview | ✅ tayyor — kanal nomlari kutilmoqda |
| intelforums.cc | 200, ochiq | ⏳ ochiq bo'limlar sarlavhalarini UZ filtr bilan kuzatish mumkin (kelishilmagan) |
| breached.st, cracked.st | Cloudflare 403 | ❌ himoyani chetlab o'tmaymiz |
| darkforums.as | JS challenge | ❌ |
| altenens.is, exploit.in | login'ga redirect | ❌ avtomatik login/scrape qilinmaydi |
| reddit | 403/429 | ⏳ rasmiy API (client_id/secret) kerak |

Qoida: leak'larning **o'zi (PII, dumplar) yuklanmaydi/saqlanmaydi** — faqat hodisa metadata (kim, qachon, guruh, manba).

## Jarayonda 🔄

- Foydalanuvchidan: Telegram kanal nomlari; Reddit API kaliti (ixtiyoriy); intelforums bo'yicha qaror.

## Keyingi qadamlar ⏭️

Yuqoridagi "Keyingi qadamlar (tartib bilan)" bo'limiga qarang. Qo'shimcha (ixtiyoriy):
- Ogohlantirish uchun alohida bot / boshqa kanal (email)
- Collector'larni `name` bo'yicha registry orqali ulash

## Yangi dep eslatmasi ⚠️
- `phonenumbers` requirements.txt da bor, lekin hozir faqat konteynerga `pip install` bilan
  qo'shilgan (v1 rebuild bug'i sabab). To'liq rebuild bo'lsa avtomatik o'rnatiladi.

## Muhit eslatmalari ⚙️

- **2026-12-09 dan (OS qayta o'rnatildi):** faqat **`docker compose` v2** (2.40). Eski `docker-compose` v1.29 va uning
  rebuild'dagi `KeyError: ContainerConfig` bug'i endi yo'q. Batafsil — yuqorida "OS qayta o'rnatildi (2026-12-09)".
- `gh` CLI hozir yo'q (eski `~/.local/bin/gh` OS bilan ketdi) — push uchun qayta o'rnatib `gh auth login`.
  GitHub user: `Freddymercuriy`.
- `sudo` parol so'raydi — assistant ishlata olmaydi.
- Frontend — Docker'da (production build). Host'da Node.js yo'q (2026-12-09) — dev rejimi uchun Node 20 kerak.
- Next.js 14.2.35 (eng so'nggi 14.x). 2 ta npm audit ogohlantirishi qoldi —
  faqat Next 15 da tuzaladi, ishlatilmaydigan funksiyalarga tegishli.

## Eslatmalar

- Har bosqichdan keyin: kod → `PROGRESS.md` yangilash → git commit + push.
- Commit xabarlari qisqa va aniq (ingliz tilida), prefiks bilan: `feat:`, `fix:`, `docs:`, `chore:`.

## Telegram vision (rasm-asosiy postlar) — 2026-12-07
- `TG_VISION_ENABLED` (sukut false): rasm-asosiy (izohi < 20 belgi) postlar yuklanadi (yurishda ≤ 15 ta, ≤ 6 MB),
  `app/services/vision.py::describe_image` (Ollama `/api/chat`, `think:false`, `images`) rasmni matnga aylantiradi;
  `NONE`/xato -> post tashlanadi (fail-open). Matn `m.text` ga tushadi -> oddiy item (kalit so'z, fingerprint, sarlavha).
- `TG_VISION_ATTACH_IMAGE` (sukut false): `RawItem.image` (baytlar, bazaga yozilmaydi) -> `store_items` yangi hodisa
  commitidan keyin `media.service.attach_source_bytes` -> `EventImage(kind="source")` + fayl (16:9 pad).
  Alohida bayroq: `media/source.py` Telegram/leak rasmini ataylab olmaydi (sizib chiqqan namuna kanalga chiqmasin).
- Test: `backend/tests/test_vision.py`.
