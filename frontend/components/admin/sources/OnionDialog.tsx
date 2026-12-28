"use client";

import { useTranslations } from "next-intl";
import { useEffect, useId, useRef, useState } from "react";
import SourceStatusBadge from "@/components/admin/SourceStatusBadge";
import { Button, ErrorBanner, Input, Label, toneClass } from "@/components/ui";
import {
  changeOnionAddress, createOnionSource, discoverOnion,
  type OnionDiscovery, type OnionSection, type Source,
} from "@/lib/adminApi";
import { cn } from "@/lib/cn";
import { useCategories } from "@/lib/useCategories";
import Overlay from "./Overlay";

/** `.onion` havolani tekshirib, forumni manba qilib qo'shadi yoki mavjud manbani yangi manzilga o'tkazadi. */
export default function OnionDialog({
  onClose, onSaved, onOpenSource,
}: {
  onClose: () => void;
  /** Serverda o'zgarish bo'ldi (dialog yopib yuborilgan bo'lsa ham chaqiriladi) */
  onSaved: (s: Source, created: boolean) => void;
  onOpenSource: (id: number) => void;
}) {
  const t = useTranslations("adminSources.onion");
  const tc = useTranslations("common");
  const uid = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  // Havola o'zgarsa yoki dialog yopilsa oshadi — eski so'rovning kech javobi e'tiborsiz qoladi
  const seq = useRef(0);
  const alive = useRef(true);

  const [url, setUrl] = useState("");
  const [checking, setChecking] = useState(false);
  const [found, setFound] = useState<OnionDiscovery | null>(null);
  const [name, setName] = useState("");
  const [picked, setPicked] = useState<ReadonlySet<string>>(new Set());
  const [separate, setSeparate] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      seq.current += 1;
    };
  }, []);

  const onUrl = (value: string) => {
    seq.current += 1;
    setUrl(value);
    setChecking(false);
    setFound(null);
    setSeparate(false);
    setError(null);
  };

  const check = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim() || checking || saving) return;
    inputRef.current?.focus();
    const my = ++seq.current;
    setChecking(true);
    setFound(null);
    setSeparate(false);
    setError(null);
    try {
      const res = await discoverOnion(url.trim());
      if (my !== seq.current) return;
      setFound(res);
      setName(res.name ?? "");
      setPicked(new Set(res.sections.filter((s) => s.selected && s.allowed).map((s) => s.id)));
    } catch (err) {
      if (my === seq.current) setError((err as Error).message);
    } finally {
      if (my === seq.current) setChecking(false);
    }
  };

  const save = async (request: () => Promise<Source>, created: boolean) => {
    const my = seq.current;
    setSaving(true);
    setError(null);
    try {
      const source = await request();
      onSaved(source, created);
      if (alive.current) onClose();
    } catch (err) {
      if (alive.current && my === seq.current) setError((err as Error).message);
    } finally {
      if (alive.current) setSaving(false);
    }
  };

  const existing = found?.existing ?? null;
  const sameAddress = found?.match === "same_address" && existing;
  const sameSite = found?.match === "same_site" && existing;
  const creating = !!found && !sameAddress && (!sameSite || separate);
  const chosen = found?.sections.filter((s) => s.allowed && picked.has(s.id)) ?? [];
  const canAdd = !!found && !!name.trim() && (found.feed_url !== null || chosen.length > 0);

  const add = () => {
    if (!found) return;
    const base = { address: found.address, name: name.trim(), site: found.site };
    save(
      () =>
        createOnionSource(
          found.feed_url !== null
            ? { ...base, feed_url: found.feed_url }
            : { ...base, feed_url: null, sections: chosen.map(({ id, name, category }) => ({ id, name, category })) },
        ),
      true,
    );
  };

  const toggle = (id: string, on: boolean) =>
    setPicked((cur) => {
      const next = new Set(cur);
      if (on) next.add(id);
      else next.delete(id);
      return next;
    });

  return (
    <Overlay
      title={t("title")}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>{tc("cancel")}</Button>
          {sameAddress && <Button onClick={() => onOpenSource(existing.id)}>{t("open")}</Button>}
          {sameSite && !separate && (
            <>
              <Button variant="secondary" disabled={saving} onClick={() => setSeparate(true)}>{t("separate")}</Button>
              <Button loading={saving} onClick={() => found && save(() => changeOnionAddress(existing.id, found.address), false)}>
                {t("move")}
              </Button>
            </>
          )}
          {creating && <Button loading={saving} disabled={!canAdd} onClick={add}>{t("add")}</Button>}
        </>
      }
    >
      <div className="space-y-4">
        <form onSubmit={check} noValidate>
          <Label htmlFor={`${uid}-url`}>{t("url")}</Label>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              ref={inputRef}
              id={`${uid}-url`}
              data-autofocus
              mono
              inputMode="url"
              autoComplete="off"
              spellCheck={false}
              maxLength={2000}
              value={url}
              onChange={(e) => onUrl(e.target.value)}
              aria-describedby={`${uid}-intro`}
            />
            <Button type="submit" variant="secondary" className="shrink-0" loading={checking} disabled={!url.trim() || saving}>
              {t("check")}
            </Button>
          </div>
          <p id={`${uid}-intro`} className="mt-1 text-xs text-fg-muted">{t("intro")}</p>
        </form>

        <p aria-live="polite" className={checking ? "text-sm text-fg-muted" : "sr-only"}>
          {checking ? t("checking") : found ? t("done") : ""}
        </p>

        {error && <ErrorBanner message={error} />}

        {sameAddress && (
          <div className="space-y-2 rounded-lg border border-border bg-surface-2 p-3">
            <p className="break-words text-sm font-medium text-fg">{t("already", { name: existing.name })}</p>
            <SourceStatusBadge status={existing.enabled ? existing.status : "disabled"} />
            <Address label={t("address")} value={found.address} />
          </div>
        )}

        {sameSite && (
          <div className="space-y-3">
            <div className="space-y-2 rounded-lg border border-border bg-surface-2 p-3">
              <p className="break-words text-sm font-medium text-fg">{t("sameSite", { name: existing.name })}</p>
              <SourceStatusBadge status={existing.enabled ? existing.status : "disabled"} />
              <Address label={t("currentAddress")} value={existing.address} />
              <Address label={t("newAddress")} value={found.address} />
            </div>
            <p className={cn("rounded-lg border px-4 py-3 text-sm", toneClass("amber"))}>{t("sameSiteWarning")}</p>
          </div>
        )}

        {creating && (
          <div className="space-y-4">
            {!sameSite && <Address label={t("address")} value={found.address} />}
            <div>
              <Label htmlFor={`${uid}-name`}>{t("name")}</Label>
              <Input
                id={`${uid}-name`}
                autoFocus={separate}
                value={name}
                maxLength={128}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            {found.feed_url !== null ? (
              <div className="space-y-2">
                <p className="text-sm text-fg-muted">{t("wholeFeed")}</p>
                {found.samples.length > 0 && (
                  <div>
                    <div className="mb-1 text-sm font-medium text-fg">{t("samples")}</div>
                    <ul className="list-disc space-y-1 pl-5 text-sm text-fg">
                      {found.samples.map((s, i) => <li key={i} className="break-words">{s}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            ) : (
              <SectionPicker sections={found.sections} picked={picked} count={chosen.length} onToggle={toggle} />
            )}
          </div>
        )}
      </div>
    </Overlay>
  );
}

function Address({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-xs">
      <div className="text-fg-muted">{label}</div>
      <div className="break-all font-mono text-fg">{value}</div>
    </div>
  );
}

type PickerProps = {
  picked: ReadonlySet<string>;
  onToggle: (id: string, on: boolean) => void;
};

/** Tavsiya etilgan bo'limlar yuqorida, qolganlari yig'ilgan ro'yxatda. */
function SectionPicker({ sections, picked, count, onToggle }: PickerProps & { sections: OnionSection[]; count: number }) {
  const t = useTranslations("adminSources.onion");
  const recommended = sections.filter((s) => s.selected && s.allowed);
  const others = sections.filter((s) => !(s.selected && s.allowed));

  return (
    <fieldset className="space-y-3">
      <legend className="mb-1 text-sm font-medium text-fg">{t("sections")}</legend>
      <p className="text-xs text-fg-muted" aria-live="polite">{t("selected", { count })}</p>
      <SectionGroups sections={recommended} picked={picked} onToggle={onToggle} />
      {others.length > 0 && (
        <details open={recommended.length === 0} className="rounded-lg border border-border p-3">
          <summary className="focus-ring cursor-pointer rounded text-sm font-medium text-fg">
            {t("others", { count: others.length })}
          </summary>
          <div className="mt-3">
            <SectionGroups sections={others} picked={picked} onToggle={onToggle} />
          </div>
        </details>
      )}
    </fieldset>
  );
}

/** Bo'limlar forumdagi guruhi bo'yicha. Nomlar begona saytdan — faqat matn sifatida chiqariladi. */
function SectionGroups({ sections, picked, onToggle }: PickerProps & { sections: OnionSection[] }) {
  const groups = new Map<string | null, OnionSection[]>();
  for (const s of sections) groups.set(s.group, [...(groups.get(s.group) ?? []), s]);

  return (
    <div className="space-y-3">
      {Array.from(groups, ([group, items]) => {
        const rows = items.map((s) => <SectionRow key={s.id} section={s} checked={picked.has(s.id)} onToggle={onToggle} />);
        return group ? (
          <fieldset key={group} className="min-w-0 space-y-2">
            <legend className="mb-1.5 break-words text-xs font-medium text-fg-muted">{group}</legend>
            {rows}
          </fieldset>
        ) : (
          <div key="" className="space-y-2">{rows}</div>
        );
      })}
    </div>
  );
}

function SectionRow({ section, checked, onToggle }: { section: OnionSection; checked: boolean; onToggle: PickerProps["onToggle"] }) {
  const t = useTranslations("adminSources.onion");
  const { bySlug } = useCategories();
  const id = useId();
  return (
    <div className="flex items-start gap-2">
      <input
        id={id}
        type="checkbox"
        checked={section.allowed && checked}
        disabled={!section.allowed}
        onChange={(e) => onToggle(section.id, e.target.checked)}
        aria-describedby={`${id}-d`}
        className="focus-ring mt-0.5 h-4 w-4 shrink-0 rounded border-border accent-primary disabled:opacity-50"
      />
      <div className="min-w-0 flex-1 text-sm">
        <label htmlFor={id} className={cn("break-words", section.allowed ? "cursor-pointer text-fg" : "text-fg-muted")}>
          {section.name}
        </label>
        <div id={`${id}-d`} className="text-xs text-fg-muted">
          {!section.allowed ? t("forbidden") : section.category ? bySlug(section.category).name : t("auto")}
        </div>
      </div>
    </div>
  );
}
