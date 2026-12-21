import { memo, useState, Component, type ReactNode } from "react";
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

/** 只在普通文本段做参数高亮，跳过代码块和数学公式，避免注入 ** 破坏 LaTeX 导致 KaTeX 抛错白屏 */
const PROTECTED_SEGMENT = /(```[\s\S]*?(?:```|$)|\$\$[\s\S]*?(?:\$\$|$)|\$[^$\n]*(?:\$|$))/g;

function highlightUnitsSafe(markdown: string): string {
  return markdown
    .split(PROTECTED_SEGMENT)
    .map((part, i) => (i % 2 === 1 ? part : highlightUnits(part)))
    .join("");
}

/** 渲染错误兜底：任何 Markdown/KaTeX 异常只降级为纯文本，绝不让整个页面白屏 */
class MarkdownBoundary extends Component<{ content: string; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  componentDidUpdate(prev: { content: string }) {
    if (prev.content !== this.props.content && this.state.failed) {
      this.setState({ failed: false });
    }
  }
  render() {
    if (this.state.failed) {
      return <pre className="md-fallback">{this.props.content}</pre>;
    }
    return this.props.children;
  }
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
    <MarkdownBoundary content={content}>
      <ReactMarkdown
        remarkPlugins={[remarkMath, remarkGfm]}
        rehypePlugins={[
          [rehypeKatex, { throwOnError: false, strict: false }],
          [rehypeHighlight, { detect: false, ignoreMissing: true }],
        ]}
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
        {highlightUnitsSafe(content)}
      </ReactMarkdown>
    </MarkdownBoundary>
  );
});

export default Markdown;
