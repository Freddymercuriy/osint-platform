import ipaddress
import os
from datetime import UTC, datetime, timedelta, timezone
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# CORS_ALLOW_LAN=true: ichki (RFC 1918, localhost, bir so'zli / .local nomli) host'dagi frontend :3000
LAN_ORIGIN_RE = (
    r"^https?://(?:localhost|127\.0\.0\.1|10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}"
    r"|172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}"
    r"|[A-Za-z0-9-]+(?:\.local)?):3000$"
)

# .env.example va kod ichidagi standart qiymatlar — production'da ishga tushishga yo'l qo'yilmaydi
INSECURE_SECRET_KEYS = frozenset({"change-me", "change-me-to-a-long-random-string", "secret", ""})


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Testlar haqiqiy .env (Telegram, kalitlar) ni o'qimasligi uchun yo'lni almashtirish mumkin
        env_file=os.getenv("OSINT_ENV_FILE", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        env_ignore_empty=True,  # "TG_API_ID=" kabi bo'sh qiymatlar → default (None)
    )

    app_name: str = "OSINT Platform"
    environment: str = "development"  # development | production | test
    debug: bool = True

    database_url: str = "postgresql+asyncpg://osint:osint@localhost:5432/osint"
    db_echo: bool = False  # SQL so'rovlarni logga chiqarish (faqat debug uchun)

    secret_key: str = "change-me"
    access_token_expire_minutes: int = 60
    algorithm: str = "HS256"

    # Rollar: shu manzillar admin bo'ladi (vergul bilan). Bo'sh bo'lsa — eng eski faol foydalanuvchi.
    admin_emails: str = ""
    # Ochiq ro'yxatdan o'tish. Berilmasa: development'da yoqiq, boshqa muhitda o'chiq.
    registration_open: bool | None = None

    cors_origins: str = "http://localhost:3000"
    # true — ichki tarmoq manzillaridagi frontend (:3000) ham ruxsat oladi: localhost, 192.168.x.x, 10.x.x.x,
    # 172.16–31.x.x, kompyuter-nomi(.local). LAN'dan istalgan manzil bilan ochish uchun.
    cors_allow_lan: bool = False

    # Telegram user API (my.telegram.org → API development tools)
    tg_api_id: int | None = None
    tg_api_hash: str | None = None
    tg_session_path: str = "data/tg_session"  # .session fayli — MAXFIY, git'ga tushmaydi
    # Qaysi chatlarni o'qish: bo'sh = a'zo bo'lgan barcha kanal/guruhlar,
    # yoki vergul bilan: "kanal_username,-1001234567890"
    tg_chats: str = ""
    tg_dialog_limit: int = 100  # asosiy ro'yxatdan nechta dialogni ko'rib chiqish
    # true — Telegram "Arxiv" papkasidagi barcha kanal/guruhlar ham kuzatiladi: har biri uchun alohida manba avtomatik
    # yaratiladi (yangi arxivlanganlari ham, ~soatiga bir tekshiruv). O'chirib qo'yilgan (disabled) manba qayta
    # yoqilmaydi (services/events/telegram_archive.py).
    tg_monitor_archived: bool = False
    tg_archive_limit: int = 500  # arxivdan nechta dialogni ko'rib chiqish
    tg_messages_per_chat: int = 30  # har chatdan nechta so'nggi xabar
    tg_uz_filter: bool = True  # faqat O'zbekistonga oid xabarlar
    tg_extra_keywords: str = ""  # qo'shimcha kalit so'zlar, vergul bilan
    # Rasm-asosiy postlarni lokal vision model (Ollama) bilan matnga aylantirish (llm_filter_provider=ollama kerak)
    tg_vision_enabled: bool = False
    # Vision foydali deb topgan rasmni hodisaga manba rasm sifatida biriktirish (sizib chiqqan ma'lumot
    # skrinshoti kanalga chiqishi mumkin — shuning uchun alohida, sukut bo'yicha o'chiq)
    tg_vision_attach_image: bool = False
    tg_leak_chats: str = ""  # shu chatlardagi xabarlar "leak" kategoriyasiga tushadi

    # Fon yig'uvchi (Events)
    events_poll_enabled: bool = True
    # Ogohlantirish: shu kategoriyalardagi yangi hodisalar saytdagi 🔔 da ko'rsatiladi.
    # notify_telegram=True bo'lsa, qo'shimcha ravishda Telegram "Saved Messages" ga ham yuboriladi (ESKI yo'l —
    # yig'uvchi Telethon akkaunti orqali; rahbariyat kanali uchun pastdagi bot / publisher ishlatiladi).
    notify_telegram: bool = False
    notify_categories: str = "leak,ransomware"
    # Retention: shu kundan eski hodisalar bazadan o'chiriladi (0 = o'chirilmaydi).
    # events_retention_keep dagi kategoriyalar hech qachon o'chirilmaydi (kam uchraydigan, muhim hodisalar).
    events_retention_days: int = 90
    events_retention_keep: str = "ransomware,leak"
    # Boshlanish sanasi: shundan OLDINGI hodisalar (barcha kategoriyalar) yig'ilmaydi va bazadan o'chiriladi.
    # "2026-11-14" (kun boshi, Toshkent vaqti UTC+5) yoki to'liq ISO vaqt. Bo'sh = chegara yo'q.
    events_since: str = ""

    # Tashqi manbalar kalitlari (bo'sh — manba `auth_missing` holatida o'chiq turadi). Manba yozuvida faqat
    # o'zgaruvchi NOMI saqlanadi (`sources.api_key_env`), qiymat — shu yerda / muhitda.
    ransomware_live_api_key: str | None = None
    abusech_auth_key: str | None = None
    otx_api_key: str | None = None
    nvd_api_key: str | None = None
    cloudflare_api_token: str | None = None

    # Rate limiting (jarayon xotirasida): urinishlar soni / oyna (soniya)
    rate_limit_enabled: bool = True
    login_rate_ip: int = 20  # bitta IP dan 15 daqiqada
    login_rate_email: int = 10  # bitta email uchun 15 daqiqada
    login_rate_window: int = 900
    refresh_rate: int = 5  # qo'lda yig'ish: foydalanuvchi boshiga 10 daqiqada
    refresh_rate_window: int = 600
    # Ishonchli reverse proxy'lar (IP yoki CIDR, vergul bilan). Faqat so'rov shulardan kelsa `X-Forwarded-For`
    # o'qiladi (o'ngdan birinchi ishonchsiz manzil = mijoz). Bo'sh — sarlavha e'tiborsiz (to'g'ridan-to'g'ri ulanish).
    trusted_proxies: str = ""

    # Rahbariyat Telegram kanali (alohida bot, Bot API). Token MAXFIY: logga, bazaga, API javoblariga tushmaydi.
    # Bo'sh — barcha kanallar faqat dry-run (postlar tayyorlanadi, Telegram'ga yuborilmaydi).
    tg_bot_token: str | None = None
    publisher_enabled: bool = True  # false — publisher (rejalashtiruvchi, yuboruvchi, poller) butunlay o'chiq
    # Kanal tilidagi tarjimani ko'pi bilan shuncha daqiqa kutish, keyin asl matn izoh bilan chiqadi
    publisher_translation_wait_minutes: int = 2
    # `require_translation` (--feed) kanallari uchun ham xuddi shu kutish; tarjima kelmasa post tashlanmaydi — asl
    # matn izoh bilan chiqadi. 6 soatlik eskirish chegarasidan oshmaydi.
    publisher_translation_required_wait_minutes: int = 2
    # Platformaning tashqi manzili (https://...). Bo'sh — postlarda "Platformada ochish" tugmasi yo'q (LAN'da ishlaydi).
    public_app_url: str = ""
    # Kanal postlari rasm bilan (sendPhoto + izoh). false — oldingidek faqat matn.
    publisher_photos: bool = True
    # Rasm tayyor bo'lishini kutish (daqiqa): fon ishchisi maqola rasmini qidiradi; kechiksa — illyustratsiya chiziladi.
    publisher_image_wait_minutes: int = 2

    # LLM-filtr: kanalga chiqadigan postlarni saralaydi. Xato/kalit yo'q/o'chiq bo'lsa — fail-open.
    llm_filter_enabled: bool = False
    llm_filter_model: str = "claude-haiku-5-5"
    llm_filter_min_score: int = 50  # shundan past baho — drop
    # Provayder: "anthropic" (Claude API) yoki "openai" (OpenAI-mos — lokal Ollama yoki DeepSeek bulut)
    llm_filter_provider: str = "anthropic"
    anthropic_api_key: str | None = None  # MAXFIY — anthropic provayder uchun
    # openai provayder: Ollama — http://host.docker.internal:11434/v1 ; DeepSeek — https://api.deepseek.com/v1
    llm_filter_base_url: str | None = None
    llm_filter_api_key: str | None = None  # openai provayder kaliti (Ollama uchun shart emas); MAXFIY

    # Hodisa rasmlari (16:9): maqolaning o'z rasmi (og:image / RSS media) yoki platforma chizgan illyustratsiya.
    media_enabled: bool = True  # fon ishchisi (yangi hodisalar uchun rasm tayyorlash)
    media_dir: str = "media"  # fayllar (nisbiy yo'l — backend papkasidan); git'ga tushmaydi
    # Maqolaning o'z rasmini yuklash (false — faqat illyustratsiya; manba rasmlaridan foydalanish taqiqlangan bo'lsa)
    media_source_images: bool = True

    # Statistika vaqt bo'laklari (soat/kun/hafta) shu zonada
    app_timezone: str = "Asia/Tashkent"

    # Manba shuncha soat davomida down/blocked bo'lsa — adminlarga ogohlantirish
    source_down_alert_hours: int = 3

    # Tarjima — o'z NLLB servisimiz (DeepCore tarjimon API v1, FLORES-200 kodlari). Bo'sh URL yoki token — tarjimalar
    # "pending" da qoladi, hodisalar asl tilda.
    translate_api_url: str = "https://translate.deepcore.uz"
    # `/v1/*` so'rovlari uchun `Authorization: Bearer ...` (token servis administratoridan); MAXFIY — faqat .env
    translate_api_token: str = ""
    # Bitta so'rov (≤16 matn) kutish vaqti: umumiy GPU servisi band paytda 30–40 s javob beradi
    translate_timeout_seconds: float = 90.0
    translate_enabled: bool = True
    # Oylik belgilar chegarasi; 0 — chegarasiz (o'z servisimiz, to'lov yo'q). Hisob statistika uchun baribir yuritiladi.
    translate_monthly_char_limit: int = 0

    # Tor SOCKS proksi — faqat `onion_feed` manbalari (admin qo'shgan .onion saytlar) uchun. docker-compose:
    # socks5h://tor:9050 ("h" — xost nomini Tor o'zi resolve qiladi). Bo'sh — bunday manbalar "auth_missing".
    tor_proxy_url: str = ""

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in ("development", "dev", "local", "test")

    @property
    def registration_allowed(self) -> bool:
        if self.registration_open is not None:
            return self.registration_open
        return self.is_development

    @property
    def admin_emails_list(self) -> list[str]:
        return [e.strip().lower() for e in self.admin_emails.split(",") if e.strip()]

    @property
    def secret_key_is_default(self) -> bool:
        return self.secret_key in INSECURE_SECRET_KEYS or len(self.secret_key) < 32

    @property
    def notify_categories_list(self) -> list[str]:
        return [c.strip() for c in self.notify_categories.split(",") if c.strip()]

    @property
    def events_since_dt(self) -> datetime | None:
        value = self.events_since.strip()
        if not value:
            return None
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:  # sana yoki zonasiz vaqt → Toshkent vaqti
            dt = dt.replace(tzinfo=timezone(timedelta(hours=5)))
        return dt.astimezone(UTC)

    @property
    def events_retention_keep_list(self) -> list[str]:
        return [c.strip() for c in self.events_retention_keep.split(",") if c.strip()]

    @staticmethod
    def _split_chats(value: str) -> list[str]:
        return [c.strip().lstrip("@") for c in value.split(",") if c.strip()]

    @property
    def tg_chats_list(self) -> list[str]:
        return self._split_chats(self.tg_chats)

    @property
    def tg_leak_chats_list(self) -> list[str]:
        return self._split_chats(self.tg_leak_chats)

    @property
    def tg_extra_keywords_list(self) -> list[str]:
        return [k.strip().lower() for k in self.tg_extra_keywords.split(",") if k.strip()]

    @field_validator("trusted_proxies")
    @classmethod
    def _check_trusted_proxies(cls, value: str) -> str:
        """Noto'g'ri IP/CIDR — ishga tushishdayoq xato (birinchi login so'rovida emas)."""
        for part in value.split(","):
            if part.strip():
                ipaddress.ip_network(part.strip(), strict=False)
        return value

    @property
    def cors_origin_regex(self) -> str | None:
        return LAN_ORIGIN_RE if self.cors_allow_lan else None

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
