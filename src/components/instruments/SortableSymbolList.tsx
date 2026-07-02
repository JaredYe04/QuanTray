import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils/cn";

export interface SortableItem {
  id: string;
  label: ReactNode;
  subLabel?: ReactNode;
}

interface SortableSymbolListProps {
  items: SortableItem[];
  activeId?: string;
  onSelect?: (id: string) => void;
  onReorder: (ids: string[]) => void;
  onAction?: (id: string, action: "up" | "down" | "top" | "pin" | "unpin") => void;
  className?: string;
}

type MenuState = { id: string; x: number; y: number };

export function SortableSymbolList({
  items,
  activeId,
  onSelect,
  onReorder,
  onAction,
  className,
}: SortableSymbolListProps) {
  const { t } = useTranslation();
  const [dragId, setDragId] = useState<string | null>(null);
  const longPressTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [dragEnabled, setDragEnabled] = useState(false);
  const [menu, setMenu] = useState<MenuState | null>(null);
  const listRef = useRef<HTMLUListElement>(null);

  useEffect(() => {
    if (!menu) return;
    const close = () => setMenu(null);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") close();
    };
    window.addEventListener("mousedown", close);
    window.addEventListener("scroll", close, true);
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("mousedown", close);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("keydown", onKey);
    };
  }, [menu]);

  const reorder = useCallback(
    (from: string, to: string) => {
      if (from === to) return;
      const ids = items.map((i) => i.id);
      const fromIdx = ids.indexOf(from);
      const toIdx = ids.indexOf(to);
      if (fromIdx < 0 || toIdx < 0) return;
      ids.splice(fromIdx, 1);
      ids.splice(toIdx, 0, from);
      onReorder(ids);
    },
    [items, onReorder],
  );

  const openMenu = (e: React.MouseEvent, id: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (!onAction) return;
    setMenu({ id, x: e.clientX, y: e.clientY });
  };

  const runAction = (action: "up" | "down" | "top" | "pin" | "unpin") => {
    if (!menu || !onAction) return;
    onAction(menu.id, action);
    setMenu(null);
  };

  const menuItems: Array<{ action: "up" | "down" | "top" | "pin" | "unpin"; label: string }> = [
    { action: "up", label: t("list.moveUp") },
    { action: "down", label: t("list.moveDown") },
    { action: "top", label: t("list.moveTop") },
    { action: "pin", label: t("list.pin") },
    { action: "unpin", label: t("list.unpin") },
  ];

  return (
    <>
      <ul ref={listRef} className={cn("flex flex-col gap-1", className)}>
        {items.map((item) => (
          <li
            key={item.id}
            draggable={dragEnabled && dragId === item.id}
            onDragStart={() => setDragId(item.id)}
            onDragOver={(e) => e.preventDefault()}
            onDrop={() => {
              if (dragId) reorder(dragId, item.id);
              setDragId(null);
              setDragEnabled(false);
            }}
            onDragEnd={() => {
              setDragId(null);
              setDragEnabled(false);
            }}
            onPointerDown={() => {
              longPressTimer.current = setTimeout(() => setDragEnabled(true), 450);
            }}
            onPointerUp={() => {
              if (longPressTimer.current) clearTimeout(longPressTimer.current);
            }}
            onPointerLeave={() => {
              if (longPressTimer.current) clearTimeout(longPressTimer.current);
            }}
            onContextMenu={(e) => openMenu(e, item.id)}
          >
            <button
              type="button"
              onClick={() => onSelect?.(item.id)}
              className={cn(
                "flex w-full items-baseline gap-2 rounded-lg px-3 py-2.5 text-left transition-colors",
                activeId === item.id
                  ? "bg-primary/10 ring-1 ring-primary/30"
                  : "hover:bg-secondary/80",
                dragEnabled && dragId === item.id && "opacity-60",
              )}
            >
              <span className="min-w-0 flex-1 truncate font-medium">{item.label}</span>
              {item.subLabel && (
                <span className="shrink-0 text-xs text-muted-foreground">{item.subLabel}</span>
              )}
            </button>
          </li>
        ))}
      </ul>

      {menu && (
        <div
          className="fixed z-[300] min-w-[140px] rounded-lg border border-border bg-popover py-1 shadow-lg"
          style={{ left: menu.x, top: menu.y }}
          onMouseDown={(e) => e.stopPropagation()}
        >
          {menuItems.map(({ action, label }) => (
            <button
              key={action}
              type="button"
              className="block w-full px-3 py-1.5 text-left text-sm hover:bg-accent"
              onClick={() => runAction(action)}
            >
              {label}
            </button>
          ))}
        </div>
      )}
    </>
  );
}
