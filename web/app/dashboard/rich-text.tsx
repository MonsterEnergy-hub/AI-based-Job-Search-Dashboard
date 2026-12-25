import type { ReactNode } from "react";

/** Fett, Überschriften und Listen aus KI-Antworten; alles andere bleibt reiner Text. */
const inline = (text: string): ReactNode[] =>
  text.split(/(\*\*[^*\n]+\*\*)/g).map((part, index) => /^\*\*[^*\n]+\*\*$/.test(part) ? <strong key={index}>{part.slice(2, -2)}</strong> : part);

export default function RichText({ text }: { text: string }) {
  return <>{text.split("\n").map((line, index) => {
    const heading = line.match(/^#{1,6}\s+(.*)$/);
    const item = line.match(/^\s*[-*•]\s+(.*)$/);
    if (heading) return <strong key={index} className="rich-line">{inline(heading[1].replaceAll("**", ""))}</strong>;
    if (item) return <span key={index} className="rich-line rich-item">{inline(item[1])}</span>;
    return <span key={index} className="rich-line">{line ? inline(line) : "\u00a0"}</span>;
  })}</>;
}
