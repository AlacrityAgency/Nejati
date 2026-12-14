"use client";

import { useState, type ReactNode } from "react";
import { CheckIcon, CopyIcon } from "./Icons";

/* ============================================================================
   RichMarkdown — Claude/ChatGPT-grade Persian RTL Markdown Renderer
   Eliminates raw ###, ####, `code`, **bold**, > quote, and | table | syntax.
   ============================================================================ */

function renderInlineTokens(text: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  // Matches: `code`, **bold**, *italic*, [label](url)
  const tokenRegex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\((https?:\/\/[^\s)]+|\/[^\s)]+)\))/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let keyIdx = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const raw = match[0];
    if (raw.startsWith("`") && raw.endsWith("`")) {
      const codeVal = raw.slice(1, -1);
      nodes.push(
        <code
          key={`c-${keyIdx++}`}
          dir="ltr"
          className="ltr-island mx-0.5 inline-flex items-center rounded-md border border-line bg-subtle px-1.5 py-0.5 font-mono text-[11px] font-medium text-ink"
        >
          {codeVal}
        </code>
      );
    } else if (raw.startsWith("**") && raw.endsWith("**")) {
      nodes.push(
        <strong key={`b-${keyIdx++}`} className="font-bold text-ink">
          {raw.slice(2, -2)}
        </strong>
      );
    } else if (raw.startsWith("*") && raw.endsWith("*")) {
      nodes.push(
        <em key={`i-${keyIdx++}`} className="italic text-ink-secondary">
          {raw.slice(1, -1)}
        </em>
      );
    } else if (raw.startsWith("[")) {
      const linkMatch = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(raw);
      if (linkMatch) {
        const [, label, href] = linkMatch;
        const isExternal = href.startsWith("http");
        nodes.push(
          <a
            key={`a-${keyIdx++}`}
            href={href}
            target={isExternal ? "_blank" : undefined}
            rel={isExternal ? "noopener noreferrer" : undefined}
            className="font-medium text-ai underline decoration-ai/40 underline-offset-2 transition-colors hover:text-ai-hover"
          >
            {label}
          </a>
        );
      } else {
        nodes.push(raw);
      }
    }
    lastIndex = tokenRegex.lastIndex;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes;
}

function CodeFence({ lang, code }: { lang: string; code: string }) {
  const [copied, setCopied] = useState(false);

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // ignore
    }
  }

  return (
    <div className="my-2 overflow-hidden rounded-xl border border-line bg-surface">
      <div className="flex items-center justify-between border-b border-line bg-subtle/55 px-3 py-1.5 text-[11px]">
        <span dir="ltr" className="ltr-island font-mono text-[10.5px] font-medium text-ink-muted">
          {lang || "code"}
        </span>
        <button
          type="button"
          onClick={() => void copyCode()}
          className="inline-flex cursor-pointer items-center gap-1 rounded-md px-1.5 py-0.5 text-[10.5px] font-medium text-ink-secondary transition-colors hover:bg-surface hover:text-ink"
        >
          {copied ? (
            <>
              <CheckIcon className="h-3 w-3 text-ok" />
              <span className="text-ok">کپی شد</span>
            </>
          ) : (
            <>
              <CopyIcon className="h-3 w-3" />
              <span>کپی</span>
            </>
          )}
        </button>
      </div>
      <pre dir="ltr" className="ltr-island overflow-x-auto p-3 font-mono text-[11.5px] leading-6 text-ink">
        {code}
      </pre>
    </div>
  );
}

function parseTableRow(line: string): string[] {
  const trimmed = line.trim().replace(/^\|/, "").replace(/\|$/, "");
  return trimmed.split("|").map((c) => c.trim());
}

function isTableSeparator(line: string): boolean {
  const cells = parseTableRow(line);
  return cells.length > 0 && cells.every((c) => /^:?-{2,}:?$/.test(c));
}

export function RichMarkdown({
  content,
  className = "",
}: {
  content: string;
  className?: string;
}) {
  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReactNode[] = [];
  let i = 0;
  let bKey = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Fenced code block ```
    if (trimmed.startsWith("```")) {
      const lang = trimmed.slice(3).trim();
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      blocks.push(<CodeFence key={`blk-${bKey++}`} lang={lang} code={codeLines.join("\n")} />);
      continue;
    }

    // Horizontal rule
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(trimmed)) {
      blocks.push(<hr key={`blk-${bKey++}`} className="my-2.5 border-line" />);
      i += 1;
      continue;
    }

    // Headings (# .. ####)
    const headingMatch = /^(#{1,4})\s+(.+)$/.exec(trimmed);
    if (headingMatch) {
      const level = headingMatch[1].length;
      const headingText = headingMatch[2];
      if (level <= 2) {
        blocks.push(
          <h3
            key={`blk-${bKey++}`}
            className="mt-2 border-b border-line-subtle pb-1.5 text-[13.5px] font-bold text-ink first:mt-0"
          >
            {renderInlineTokens(headingText)}
          </h3>
        );
      } else if (level === 3) {
        blocks.push(
          <h4
            key={`blk-${bKey++}`}
            className="mt-2 flex items-center gap-2 text-[13px] font-bold text-ink first:mt-0"
          >
            <span className="h-3.5 w-1 shrink-0 rounded-full bg-ai" aria-hidden="true" />
            <span>{renderInlineTokens(headingText)}</span>
          </h4>
        );
      } else {
        blocks.push(
          <h5
            key={`blk-${bKey++}`}
            className="mt-2 text-xs font-bold text-ink-secondary first:mt-0"
          >
            {renderInlineTokens(headingText)}
          </h5>
        );
      }
      i += 1;
      continue;
    }

    // Markdown Table
    if (
      trimmed.includes("|") &&
      i + 1 < lines.length &&
      lines[i + 1].trim().includes("|") &&
      isTableSeparator(lines[i + 1])
    ) {
      const headers = parseTableRow(line);
      i += 2;
      const bodyRows: string[][] = [];
      while (i < lines.length && lines[i].trim().includes("|") && lines[i].trim() !== "") {
        bodyRows.push(parseTableRow(lines[i]));
        i += 1;
      }
      blocks.push(
        <div key={`blk-${bKey++}`} className="my-2 overflow-x-auto rounded-xl border border-line bg-surface">
          <table className="w-full text-start text-[11.5px]">
            <thead className="border-b border-line bg-subtle/45 text-ink-secondary">
              <tr>
                {headers.map((h, idx) => (
                  <th key={idx} className="px-3 py-2 text-start font-semibold">
                    {renderInlineTokens(h)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line-subtle">
              {bodyRows.map((row, rIdx) => (
                <tr key={rIdx} className="hover:bg-subtle/35">
                  {headers.map((_, cIdx) => (
                    <td key={cIdx} className="metric-num px-3 py-2 text-ink">
                      {renderInlineTokens(row[cIdx] ?? "—")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    // Blockquote (> ...)
    if (trimmed.startsWith(">")) {
      const quoteLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i += 1;
      }
      blocks.push(
        <blockquote
          key={`blk-${bKey++}`}
          className="my-2 rounded-e-xl border-s-2 border-ai/60 bg-ai-subtle/35 px-3 py-2 text-xs leading-6 text-ink-secondary"
        >
          {quoteLines.map((ql, idx) => (
            <p key={idx}>{renderInlineTokens(ql)}</p>
          ))}
        </blockquote>
      );
      continue;
    }

    // Unordered list (- / * / •)
    if (/^[-*•]\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, ""));
        i += 1;
      }
      blocks.push(
        <ul key={`blk-${bKey++}`} className="my-1.5 space-y-1.5 ps-1">
          {items.map((item, idx) => (
            <li key={idx} className="flex items-start gap-2 text-[12.5px] leading-6 text-ink">
              <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-ai/80" aria-hidden="true" />
              <span className="min-w-0 flex-1">{renderInlineTokens(item)}</span>
            </li>
          ))}
        </ul>
      );
      continue;
    }

    // Ordered list (1. / ۱.)
    if (/^[0-9۰-۹]+[.)]\s+/.test(trimmed)) {
      const items: Array<{ num: string; text: string }> = [];
      while (i < lines.length && /^[0-9۰-۹]+[.)]\s+/.test(lines[i].trim())) {
        const m = /^([0-9۰-۹]+)[.)]\s+(.+)$/.exec(lines[i].trim());
        if (m) items.push({ num: m[1], text: m[2] });
        i += 1;
      }
      blocks.push(
        <ol key={`blk-${bKey++}`} className="my-1.5 space-y-1.5 ps-1">
          {items.map((item, idx) => (
            <li key={idx} className="flex items-start gap-2 text-[12.5px] leading-6 text-ink">
              <span className="metric-num mt-0.5 inline-flex h-5 min-w-5 shrink-0 items-center justify-center rounded-md bg-subtle px-1 text-[10.5px] font-bold text-ink-secondary">
                {item.num}
              </span>
              <span className="min-w-0 flex-1">{renderInlineTokens(item.text)}</span>
            </li>
          ))}
        </ol>
      );
      continue;
    }

    // Paragraph (coalesce contiguous plain lines)
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== "" &&
      !lines[i].trim().startsWith("#") &&
      !lines[i].trim().startsWith(">") &&
      !lines[i].trim().startsWith("```") &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^[0-9۰-۹]+[.)]\s+/.test(lines[i].trim())
    ) {
      paraLines.push(lines[i].trim());
      i += 1;
    }
    blocks.push(
      <p key={`blk-${bKey++}`} className="fa-prose text-[13px] leading-[1.85] text-ink">
        {renderInlineTokens(paraLines.join(" "))}
      </p>
    );
  }

  return <div className={`space-y-2 ${className}`}>{blocks}</div>;
}
