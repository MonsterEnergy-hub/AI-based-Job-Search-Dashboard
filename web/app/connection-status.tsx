"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, CircleAlert, LoaderCircle } from "lucide-react";
import { apiRequest } from "../lib/api";

type ConnectionState = "checking" | "online" | "offline";


export default function ConnectionStatus() {
  const [state, setState] = useState<ConnectionState>("checking");

  useEffect(() => {
    let active = true;
    const check = async () => {
      try {
        await apiRequest<{ status: string }>("/health", {}, { timeoutMs: 5000 });
        if (active) setState("online");
      } catch {
        if (active) setState("offline");
      }
    };

    void check();
    const interval = window.setInterval(() => void check(), 15000);
    return () => {
      active = false;
      window.clearInterval(interval);
    };
  }, []);

  const status = {
    checking: { label: "Verbindung wird geprüft", color: "#8a8f98", Icon: LoaderCircle },
    online: { label: "Lokale Verbindung aktiv", color: "#27845d", Icon: CheckCircle2 },
    offline: { label: "Lokale API nicht erreichbar", color: "#b45b4d", Icon: CircleAlert },
  }[state];
  const Icon = status.Icon;

  return (
    <div
      role="status"
      aria-live="polite"
      title={state === "offline" ? "Bitte prüfe, ob CareerOS vollständig gestartet wurde." : status.label}
      style={{
        position: "fixed",
        right: 18,
        bottom: 16,
        zIndex: 50,
        display: "flex",
        alignItems: "center",
        gap: 7,
        padding: "8px 11px",
        border: "1px solid var(--border, #e8e8e5)",
        borderRadius: 999,
        background: "var(--surface, #fff)",
        color: "var(--text-secondary, #62666b)",
        boxShadow: "0 3px 14px rgba(20, 24, 28, 0.07)",
        fontSize: 12,
      }}
    >
      <Icon size={14} color={status.color} className={state === "checking" ? "spin" : undefined} />
      {status.label}
    </div>
  );
}
