"use client";

import { CSSProperties, ReactNode, useEffect, useRef, useState } from "react";
import {
  BarChartIcon,
  PanelRightCloseIcon,
  PanelRightOpenIcon,
  SparklesIcon,
} from "./Icons";
import { SegmentedControl } from "./ui/Primitives";

interface SplitViewportProps {
  primaryReport: ReactNode;
  assistantPanel: ReactNode;
}

type MobilePane = "assistant" | "report";

const STORAGE_KEY = "bim_split_width";
const SSR_FALLBACK_WIDTH = 440;
const MIN_CHAT_WIDTH = 360;
const MAX_CHAT_WIDTH = 680;

function clampChatWidth(width: number): number {
  return Math.min(MAX_CHAT_WIDTH, Math.max(MIN_CHAT_WIDTH, Math.round(width)));
}

function getDefaultChatWidth(): number {
  if (typeof window === "undefined") return SSR_FALLBACK_WIDTH;
  return clampChatWidth(Math.round(window.innerWidth * 0.33));
}

function persistChatWidth(width: number): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, String(width));
  } catch {
    // Ignore storage errors in restricted contexts
  }
}

export function SplitViewport({ primaryReport, assistantPanel }: SplitViewportProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [chatWidth, setChatWidth] = useState(SSR_FALLBACK_WIDTH);
  const [isDragging, setIsDragging] = useState(false);
  const [mobilePane, setMobilePane] = useState<MobilePane>("assistant");

  const containerRef = useRef<HTMLDivElement>(null);
  const dragCleanupRef = useRef<(() => void) | null>(null);
  const latestWidthRef = useRef(SSR_FALLBACK_WIDTH);

  useEffect(() => {
    let initial = getDefaultChatWidth();
    try {
      const savedRaw = window.localStorage.getItem(STORAGE_KEY);
      if (savedRaw !== null) {
        const parsed = Number(savedRaw);
        if (Number.isFinite(parsed) && parsed > 0) {
          initial = clampChatWidth(parsed);
        }
      }
    } catch {
      // Ignore storage read errors
    }
    latestWidthRef.current = initial;
    setChatWidth(initial);

    return () => {
      dragCleanupRef.current?.();
    };
  }, []);

  function updateAndPersistWidth(nextWidth: number) {
    const clamped = clampChatWidth(nextWidth);
    latestWidthRef.current = clamped;
    setChatWidth(clamped);
    persistChatWidth(clamped);
  }

  function handleDividerPointerDown(e: React.PointerEvent<HTMLDivElement>) {
    if (e.button !== 0) return;
    e.preventDefault();

    const container = containerRef.current;
    const isRtl = container ? getComputedStyle(container).direction === "rtl" : true;
    const startX = e.clientX;
    const startWidth = chatWidth;

    setIsDragging(true);
    const prevCursor = document.body.style.cursor;
    const prevSelect = document.body.style.userSelect;
    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";

    const handleMove = (moveEvent: PointerEvent) => {
      const delta = isRtl ? startX - moveEvent.clientX : moveEvent.clientX - startX;
      const next = clampChatWidth(startWidth + delta);
      latestWidthRef.current = next;
      setChatWidth(next);
    };

    const cleanup = () => {
      window.removeEventListener("pointermove", handleMove);
      window.removeEventListener("pointerup", cleanup);
      window.removeEventListener("pointercancel", cleanup);
      document.body.style.cursor = prevCursor;
      document.body.style.userSelect = prevSelect;
      setIsDragging(false);
      persistChatWidth(latestWidthRef.current);
      dragCleanupRef.current = null;
    };

    dragCleanupRef.current = cleanup;
    window.addEventListener("pointermove", handleMove);
    window.addEventListener("pointerup", cleanup);
    window.addEventListener("pointercancel", cleanup);
  }

  function handleDividerKeyDown(e: React.KeyboardEvent<HTMLDivElement>) {
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      updateAndPersistWidth(chatWidth + 24);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      updateAndPersistWidth(chatWidth - 24);
    } else if (e.key === "Home") {
      e.preventDefault();
      updateAndPersistWidth(getDefaultChatWidth());
    }
  }

  const splitStyle = {
    "--split-chat-w": `${chatWidth}px`,
  } as CSSProperties;

  return (
    <div
      ref={containerRef}
      style={splitStyle}
      className="relative flex h-[calc(100dvh-52px)] min-h-[540px] flex-col gap-2.5 p-2.5 lg:flex-row lg:gap-0 lg:p-3"
    >
      {/* نوار جابجایی موبایل و تبلت (< lg) */}
      <div className="flex shrink-0 items-center justify-center lg:hidden">
        <SegmentedControl<MobilePane>
          isTablist
          ariaLabel="انتخاب نمای فضای کاری"
          value={mobilePane}
          onChange={setMobilePane}
          className="w-full max-w-sm"
          options={[
            {
              value: "assistant",
              label: "دستیار هوشمند",
              icon: <SparklesIcon className="h-3.5 w-3.5 text-ai" />,
            },
            {
              value: "report",
              label: "داشبورد گزارش",
              icon: <BarChartIcon className="h-3.5 w-3.5 text-teal" />,
            },
          ]}
        />
      </div>

      {/* پنل دستیار هوشمند (در RTL سمت راست) */}
      <aside
        className={`min-h-0 w-full flex-col lg:h-full lg:w-[var(--split-chat-w)] lg:shrink-0 ${
          mobilePane === "assistant" ? "flex flex-1 lg:flex-none" : "hidden"
        } ${collapsed ? "lg:hidden" : "lg:flex"}`}
      >
        {assistantPanel}
      </aside>

      {/* دستگیره تغییر عرض قابل کشیدن (۶ پیکسل با خط میانی هوشمند) */}
      {!collapsed && (
        <div
          role="separator"
          tabIndex={0}
          aria-orientation="vertical"
          aria-label="تغییر عرض پنل دستیار (برای بازنشانی دوبار کلیک کنید)"
          aria-valuemin={MIN_CHAT_WIDTH}
          aria-valuemax={MAX_CHAT_WIDTH}
          aria-valuenow={chatWidth}
          onPointerDown={handleDividerPointerDown}
          onDoubleClick={() => updateAndPersistWidth(getDefaultChatWidth())}
          onKeyDown={handleDividerKeyDown}
          title="برای تغییر عرض بکشید یا برای بازنشانی به یک‌سوم صفحه دوبار کلیک کنید"
          className="group relative hidden w-[14px] shrink-0 cursor-col-resize select-none touch-none items-center justify-center focus-visible:outline-none lg:flex"
        >
          <div className="flex h-full w-[6px] items-center justify-center">
            <span
              className={`h-full rounded-full transition-all duration-150 ${
                isDragging
                  ? "w-[2px] bg-ai shadow-[0_0_0_2px_rgba(200,100,67,0.18)]"
                  : "w-px bg-line group-hover:w-[2px] group-hover:bg-ai group-focus-visible:w-[2px] group-focus-visible:bg-ai"
              }`}
            />
          </div>

          <button
            type="button"
            onPointerDown={(e) => e.stopPropagation()}
            onClick={(e) => {
              e.stopPropagation();
              setCollapsed(true);
            }}
            aria-label="جمع کردن پنل دستیار"
            title="جمع کردن پنل دستیار"
            className="absolute top-1/2 z-10 flex h-8 w-5 -translate-y-1/2 cursor-pointer items-center justify-center rounded-full border border-line-strong bg-surface text-ink-secondary shadow-sm transition-all duration-150 hover:border-ai hover:text-ai focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ai/45"
          >
            <PanelRightCloseIcon className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* بوم گزارش Power BI (در RTL سمت چپ؛ پیش‌فرض حدود دو سوم صفحه) */}
      <section
        className={`relative min-h-0 min-w-0 flex-1 flex-col lg:h-full ${
          mobilePane === "report" ? "flex" : "hidden lg:flex"
        }`}
      >
        {isDragging && (
          <div
            aria-hidden="true"
            className="absolute inset-0 z-30 cursor-col-resize bg-transparent"
          />
        )}

        {collapsed && (
          <button
            type="button"
            onClick={() => setCollapsed(false)}
            aria-label="باز کردن پنل دستیار"
            className="fixed bottom-5 start-5 z-30 hidden cursor-pointer items-center gap-2 rounded-full border border-ai/30 bg-surface px-3.5 py-2 text-xs font-semibold text-ink shadow-popover transition-all duration-150 hover:border-ai hover:bg-ai-subtle hover:text-ai active:scale-[0.98] lg:inline-flex"
          >
            <PanelRightOpenIcon className="h-4 w-4 text-ai" />
            <span>دستیار هوشمند</span>
          </button>
        )}

        <div className="h-full min-h-0 flex-1">{primaryReport}</div>
      </section>
    </div>
  );
}
