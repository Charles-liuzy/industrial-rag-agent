import { memo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";
import { Check, Copy } from "lucide-react";

function CodeBlock({ className, children, ...rest }: any) {
  const [copied, setCopied] = useState(false);
  const code = String(children).replace(/\n$/, "");
  const lang = /language-(\w+)/.exec(className || "")?.[1] || "";
  const isInline = !className && !code.includes("\n");

  if (isInline) {
    return (
      <code className="inline-code" {...rest}>
        {children}
      </code>
    );
  }

  return (
    <div className="code-block">
      <div className="code-block-header">
        <span>{lang || "code"}</span>
        <button
          onClick={() => {
            navigator.clipboard.writeText(code);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
          aria-label="复制代码"
        >
          {copied ? <Check size={13} /> : <Copy size={13} />}
          <span>{copied ? "已复制" : "复制"}</span>
        </button>
      </div>
      <pre className={className} {...rest}>
        <code className={className}>{children}</code>
      </pre>
    </div>
  );
}

/** 工业参数高亮：将数字+单位渲染为强调样式 */
const STRONG_UNITS = /(\d+(?:\.\d+)?)\s*(kW|KW|千瓦|V|伏|伏特|A|安培|安|Hz|赫兹|MPa|bar|转\/分|rpm|r\/min|N·m|牛米|%|℃)/g;

function highlightUnits(text: string): string {
  return text.replace(STRONG_UNITS, (m) => (m.startsWith("**") ? m : `**${m}**`));
}

/** 流式渲染保护：截断未闭合的代码围栏，避免闪烁 */
export function sanitizeStreaming(markdown: string): string {
  const fences = (markdown.match(/```/g) || []).length;
  if (fences % 2 !== 0) {
    return markdown + "\n```";
  }
  return markdown;
}

const Markdown = memo(function Markdown({ content }: { content: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkMath, remarkGfm]}
      rehypePlugins={[rehypeKatex, [rehypeHighlight, { detect: false, ignoreMissing: true }]]}
      components={{
        code: CodeBlock,
        strong: ({ children }) => <strong className="param-strong">{children}</strong>,
        a: ({ href, children }) => (
          <a href={href} target="_blank" rel="noreferrer" className="md-link">
            {children}
          </a>
        ),
      }}
    >
      {highlightUnits(content)}
    </ReactMarkdown>
  );
});

export default Markdown;
