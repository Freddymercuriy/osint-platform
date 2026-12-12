"use client";

import { ArrowLeft, Home, SearchX } from "lucide-react";
import { useTranslations } from "next-intl";
import { ButtonLink, Logo } from "@/components/ui";

/**
 * 404 — ilova uslubida, tarjima qilingan; panel va bosh sahifaga yo'l (Next.js'ning inglizcha standart sahifasi o'rniga).
 * Client komponent: `ButtonLink` ga ikonka (funksiya) beriladi — server komponentdan buni uzatib bo'lmaydi.
 */
export default function NotFound() {
  const t = useTranslations("notFound");
  return (
    <main id="main" className="grid min-h-screen place-items-center bg-bg px-4 py-12 text-fg">
      <div className="w-full max-w-md text-center">
        <div className="mb-8 flex justify-center">
          <Logo />
        </div>
        <div className="mx-auto mb-4 grid h-14 w-14 place-items-center rounded-2xl border border-border bg-surface text-fg-muted">
          <SearchX className="h-7 w-7" aria-hidden />
        </div>
        <p className="font-mono text-sm text-fg-subtle">404</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">{t("title")}</h1>
        <p className="mt-2 text-sm text-fg-muted">{t("text")}</p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <ButtonLink href="/dashboard" icon={ArrowLeft}>
            {t("toDashboard")}
          </ButtonLink>
          <ButtonLink href="/" variant="secondary" icon={Home}>
            {t("toHome")}
          </ButtonLink>
        </div>
      </div>
    </main>
  );
}
