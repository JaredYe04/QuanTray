import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useTranslation } from "react-i18next";
import { cn } from "@/lib/utils/cn";

interface SyncTask {
  id: string;
  label: string;
  detail?: string;
  progress: number;
  indeterminate?: boolean;
}

interface SyncProgressContextValue {
  startSync: (label: string) => string;
  updateProgress: (id: string, progress: number) => void;
  updateDetail: (id: string, detail: string) => void;
  finishSync: (id: string) => void;
  runWithProgress: <T>(
    label: string,
    fn: (report: (pct: number) => void, detail: (text: string) => void) => Promise<T>,
  ) => Promise<T>;
}

const SyncProgressContext = createContext<SyncProgressContextValue | null>(null);

export function SyncProgressProvider({ children }: { children: ReactNode }) {
  const [tasks, setTasks] = useState<SyncTask[]>([]);

  const startSync = useCallback((label: string) => {
    const id = crypto.randomUUID();
    setTasks((prev) => [...prev, { id, label, progress: 0, indeterminate: true }]);
    return id;
  }, []);

  const updateProgress = useCallback((id: string, progress: number) => {
    setTasks((prev) =>
      prev.map((t) =>
        t.id === id ? { ...t, progress: Math.min(100, progress), indeterminate: false } : t,
      ),
    );
  }, []);

  const updateDetail = useCallback((id: string, detail: string) => {
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, detail } : t)));
  }, []);

  const finishSync = useCallback((id: string) => {
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, progress: 100 } : t)));
    setTimeout(() => setTasks((prev) => prev.filter((t) => t.id !== id)), 1500);
  }, []);

  const runWithProgress = useCallback(
    async <T,>(
      label: string,
      fn: (report: (pct: number) => void, detail: (text: string) => void) => Promise<T>,
    ) => {
      const id = startSync(label);
      try {
        const result = await fn(
          (pct) => updateProgress(id, pct),
          (detail) => updateDetail(id, detail),
        );
        finishSync(id);
        return result;
      } catch (e) {
        finishSync(id);
        throw e;
      }
    },
    [startSync, updateProgress, updateDetail, finishSync],
  );

  const value = useMemo(
    () => ({ startSync, updateProgress, updateDetail, finishSync, runWithProgress }),
    [startSync, updateProgress, updateDetail, finishSync, runWithProgress],
  );

  return (
    <SyncProgressContext.Provider value={value}>
      {children}
      <SyncProgressToast tasks={tasks} />
    </SyncProgressContext.Provider>
  );
}

export function useSyncProgress() {
  const ctx = useContext(SyncProgressContext);
  if (!ctx) throw new Error("useSyncProgress outside provider");
  return ctx;
}

function SyncProgressToast({ tasks }: { tasks: SyncTask[] }) {
  const { t } = useTranslation();
  if (tasks.length === 0) return null;

  return (
    <div className="fixed bottom-4 right-4 z-[500] flex w-96 flex-col gap-2">
      {tasks.map((task) => (
        <div
          key={task.id}
          className="rounded-lg border border-border bg-card/95 p-3 shadow-lg backdrop-blur"
        >
          <div className="mb-1 text-sm font-medium">{task.label}</div>
          {task.detail && (
            <div className="mb-2 truncate text-xs text-muted-foreground">{task.detail}</div>
          )}
          <div className="h-1.5 overflow-hidden rounded-full bg-secondary">
            <div
              className={cn(
                "h-full bg-primary transition-all duration-300",
                task.indeterminate && "w-full animate-pulse opacity-70",
              )}
              style={task.indeterminate ? undefined : { width: `${task.progress}%` }}
            />
          </div>
          <div className="mt-1 text-xs text-muted-foreground">
            {task.indeterminate ? t("sync.inProgress") : `${Math.round(task.progress)}%`}
          </div>
        </div>
      ))}
    </div>
  );
}
