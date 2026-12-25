"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Settings } from "lucide-react";

export type Version = "a" | "b";

export default function HeaderControls({ version, onVersion, onAddRule, onEditPrompt, onTemplate, onDeleteIkigai }: {
  version: Version; onVersion: (version: Version) => void; onAddRule: () => void; onEditPrompt: () => void; onTemplate: () => void; onDeleteIkigai: () => Promise<void>;
}) {
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const close = (event: Event) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !box.current?.contains(event.target as Node)) { setOpen(false); setConfirm(false); }
    };
    document.addEventListener("pointerdown", close); document.addEventListener("keydown", close);
    return () => { document.removeEventListener("pointerdown", close); document.removeEventListener("keydown", close); };
  }, [open]);
  const act = (action: () => void) => { setOpen(false); action(); };

  return <div className="header-controls" ref={box}>
    <div className="segmented" role="group" aria-label="Version wählen">
      <button type="button" aria-pressed={version === "a"} onClick={() => onVersion("a")}>A · Lokal</button>
      <button type="button" aria-pressed={version === "b"} onClick={() => onVersion("b")}>B · Claude</button>
    </div>
    <button type="button" className="icon-button gear" aria-label="Einstellungen" aria-expanded={open} onClick={() => { setOpen(!open); setConfirm(false); }}><Settings size={21}/></button>
    {open && <div className="settings-menu">
      <h3>Ikigai</h3>
      <Link href="/ikigai-interview?neu=1">Neu ausfüllen</Link>
      <Link href="/ikigai-interview">Antworten ändern</Link>
      {confirm ? <div className="confirm"><p>Alle Antworten und die Auswertung endgültig löschen, auch aus früheren Profilversionen?</p>
        <div className="button-row"><button type="button" className="danger" onClick={() => void onDeleteIkigai().then(() => act(() => setConfirm(false)))}>Endgültig löschen</button><button type="button" onClick={() => setConfirm(false)}>Behalten</button></div></div>
        : <button type="button" onClick={() => setConfirm(true)}>Löschen</button>}
      <h3>Master-Prompt</h3>
      <button type="button" onClick={() => act(onEditPrompt)}>Ändern</button>
      <button type="button" onClick={() => act(onAddRule)}>Regel ergänzen</button>
      <button type="button" onClick={() => act(onTemplate)}>Kopiervorlage</button>
      <h3>Benutzer</h3>
      <Link href="/karrierepfad">Karriereprofil</Link>
      <Link href="/lebenslauf">Lebenslauf</Link>
      <Link href="/einstellungen/suche">Suche und Gewichtung</Link>
      <Link href="/einstellungen/wissen">Zeugnisse und KI-Gremium</Link>
      <Link href="/einstellungen">Alle Einstellungen</Link>
    </div>}
  </div>;
}
