import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils/cn";

interface FitTextProps {
  children: ReactNode;
  className?: string;
  minScale?: number;
}

/** Shrinks font size so content stays on one line within its container. */
export function FitText({ children, className, minScale = 0.55 }: FitTextProps) {
  const wrapRef = useRef<HTMLDivElement>(null);
  const textRef = useRef<HTMLSpanElement>(null);
  const [scale, setScale] = useState(1);

  useLayoutEffect(() => {
    const wrap = wrapRef.current;
    const text = textRef.current;
    if (!wrap || !text) return;

    text.style.fontSize = "";
    text.style.transform = "";
    let next = 1;
    const maxW = wrap.clientWidth;
    if (maxW <= 0) return;

    while (next > minScale && text.scrollWidth > maxW) {
      next = Math.round((next - 0.04) * 100) / 100;
      text.style.fontSize = `${next}em`;
    }
    setScale(next);
  }, [children, minScale]);

  return (
    <div ref={wrapRef} className={cn("min-w-0 overflow-hidden", className)}>
      <span
        ref={textRef}
        className="inline-block whitespace-nowrap"
        style={{ fontSize: scale === 1 ? undefined : `${scale}em` }}
      >
        {children}
      </span>
    </div>
  );
}
