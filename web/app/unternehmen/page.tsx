import { redirect } from "next/navigation";

/** Legacy entry point: functionality now lives in the search settings. */
export default function LegacyWorkspaceRedirect() {
  redirect("/einstellungen/suche");
}
