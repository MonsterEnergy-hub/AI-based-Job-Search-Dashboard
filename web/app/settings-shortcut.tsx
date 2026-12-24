"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Settings2 } from "lucide-react";

export default function SettingsShortcut() {
  const pathname = usePathname();
  if (pathname === "/" || pathname.startsWith("/einstellungen")) return null;
  return (
    <Link className="app-settings-shortcut" href="/einstellungen" aria-label="Einstellungen öffnen" title="Einstellungen">
      <Settings2 size={17} aria-hidden="true"/>
      <span>Einstellungen</span>
    </Link>
  );
}
