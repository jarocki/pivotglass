"use client";

/**
 * A report as the reader sees it, and as Print / save PDF prints it.
 *
 * The server renders report Markdown to HTML with raw HTML escaped
 * (`markdown_to_html`), so the fragment carries no markup from section text;
 * it is sanitised again here before it reaches the DOM (defence in depth).
 * Mermaid fences arrive as `<pre><code class="language-mermaid">` and are
 * drawn with Mermaid's strict security level (labels HTML-escaped, SVG
 * sanitised). A figure that cannot be drawn keeps its source visible with the
 * reason, rather than disappearing (DEC-REPORT-FIGURES-001).
 *
 * Mermaid runs in a hidden same-origin frame with its own document, not in the
 * cockpit's. Mermaid 12.3's block diagram serialises its layout tree with
 * JSON.stringify, and that tree reaches the document element, which React
 * annotates with circular fiber references in this app; in the cockpit's
 * document every heatmap failed with "Converting circular structure to JSON".
 * The frame also keeps Mermaid's global state and stylesheet out of the page.
 *
 * Mermaid's SVG is sanitised a second time with the cockpit's own DOMPurify
 * (`figure-sanitize.json`) before it enters this document. Mermaid's
 * distribution bundles its own DOMPurify, which the pinned `dompurify`
 * dependency cannot upgrade; the cockpit's pinned copy is the last check
 * (GHSA-hrxw-jjj6-2g2j). The config admits exactly what
 * Mermaid's figures need -- SVG, HTML labels in foreignObject, and `role` --
 * and `scripts/check_report_figures.py` proves every example figure passes
 * through unchanged while scripts and handlers are removed.
 */

import DOMPurify from "dompurify";
import { useEffect, useId, useMemo, useRef } from "react";

import FIGURE_SANITIZE from "./figure-sanitize.json";

type MermaidApi = {
  initialize: (config: Record<string, unknown>) => void;
  render: (id: string, text: string) => Promise<{ svg: string }>;
};

const PIE_COLOURS = ["#3b6ea5", "#e07b39", "#4f9d69", "#c44e52", "#8172b2", "#937860", "#da8bc3", "#8c8c8c", "#ccb974", "#64b5cd", "#2d4b6e", "#a35a24"];

let drawingFrame: Promise<MermaidApi> | null = null;

function mermaidFrame(): Promise<MermaidApi> {
  if (drawingFrame) return drawingFrame;
  drawingFrame = new Promise<MermaidApi>((resolve, reject) => {
    const frame = document.createElement("iframe");
    frame.setAttribute("aria-hidden", "true");
    frame.tabIndex = -1;
    frame.title = "Report figure renderer";
    // Laid out (not display:none) so Mermaid can measure text.
    frame.style.cssText = "position:fixed;left:-12000px;top:0;width:1400px;height:900px;border:0;visibility:hidden;pointer-events:none";
    frame.srcdoc = '<!doctype html><html><head><meta charset="utf-8"></head><body><script src="/vendor/mermaid.min.js"></script></body></html>';
    frame.addEventListener("load", () => {
      const api = (frame.contentWindow as (Window & { mermaid?: MermaidApi }) | null)?.mermaid;
      if (!api) { drawingFrame = null; frame.remove(); reject(new Error("the Mermaid bundle did not load")); return; }
      api.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "neutral",
        fontFamily: "ui-sans-serif, system-ui, sans-serif",
        flowchart: { htmlLabels: false },
        // Room for axis labels such as "Defence evasion and OPSEC", which clip at the default margins.
        radar: { width: 460, height: 460, marginLeft: 170, marginRight: 170, marginTop: 40, marginBottom: 40 },
        // The neutral theme draws pie slices in near-identical greys; give categories distinct hues.
        themeVariables: Object.fromEntries(PIE_COLOURS.map((colour, index) => [`pie${index + 1}`, colour])),
        // Keys an in-diagram %%{init}%% directive may not override: Mermaid's own defaults plus styling and
        // layout, so source-supplied text cannot inject CSS (themeCSS) or restyle a figure. The server also
        // breaks "%%" inside labels.
        secure: [
          "secure", "securityLevel", "startOnLoad", "maxTextSize", "suppressErrorRendering", "maxEdges",
          "theme", "themeCSS", "themeVariables", "fontFamily", "flowchart", "radar", "block", "timeline", "pie", "htmlLabels",
        ],
      });
      resolve(api);
    }, { once: true });
    document.body.appendChild(frame);
  });
  return drawingFrame;
}

export function ReportView({ html }: { html: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const prefix = useId().replace(/[^a-zA-Z0-9]/g, "");
  const clean = useMemo(() => DOMPurify.sanitize(html, { USE_PROFILES: { html: true } }), [html]);

  useEffect(() => {
    const root = ref.current;
    if (!root) return;
    const blocks = [...root.querySelectorAll<HTMLElement>("pre > code.language-mermaid")];
    if (!blocks.length) return;
    let cancelled = false;
    const fail = (pre: HTMLElement, reason: unknown) => {
      console.error("Report figure could not be drawn", reason);
      pre.classList.add("report-figure-error");
      const note = document.createElement("p");
      note.className = "report-figure-error-note";
      note.textContent = `Figure could not be drawn (${reason instanceof Error ? reason.message.split("\n")[0] : "unknown error"}); its Mermaid source is shown instead.`;
      pre.before(note);
    };
    void (async () => {
      let mermaid: MermaidApi;
      try { mermaid = await mermaidFrame(); } catch (reason) {
        if (!cancelled) blocks.forEach((code) => code.parentElement && fail(code.parentElement, reason));
        return;
      }
      for (const [index, code] of blocks.entries()) {
        const pre = code.parentElement;
        if (!pre || cancelled) return;
        try {
          const { svg } = await mermaid.render(`report-figure-${prefix}-${index}`, code.textContent ?? "");
          if (cancelled) return;
          const figure = document.createElement("figure");
          figure.className = "report-figure";
          // Mermaid sanitises at securityLevel "strict"; the cockpit's pinned DOMPurify checks again.
          figure.innerHTML = DOMPurify.sanitize(svg, FIGURE_SANITIZE);
          pre.replaceWith(figure);
        } catch (reason) {
          if (!cancelled) fail(pre, reason);
        }
      }
    })();
    return () => { cancelled = true; };
  }, [clean, prefix]);

  return <div ref={ref} className="report-rendered" dangerouslySetInnerHTML={{ __html: clean }}/>;
}
