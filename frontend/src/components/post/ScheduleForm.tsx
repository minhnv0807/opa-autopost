import { CalendarClock, Send } from "lucide-react";
import { useMemo } from "react";

import { cn } from "../../lib/utils";

export type ScheduleMode = "now" | "scheduled";

interface ScheduleFormProps {
  mode: ScheduleMode;
  onModeChange: (m: ScheduleMode) => void;
  scheduledAt: string;
  onScheduledAtChange: (v: string) => void;
}

function toLocalInput(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return (
    `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}` +
    `T${pad(d.getHours())}:${pad(d.getMinutes())}`
  );
}

export function ScheduleForm({
  mode,
  onModeChange,
  scheduledAt,
  onScheduledAtChange,
}: ScheduleFormProps) {
  const { minDt, maxDt } = useMemo(() => {
    const now = new Date();
    const min = new Date(now.getTime() + 10 * 60_000); // FB requires >= 10 min
    const max = new Date(now);
    max.setMonth(max.getMonth() + 6);
    return { minDt: toLocalInput(min), maxDt: toLocalInput(max) };
  }, []);

  return (
    <div className="flex flex-col gap-2">
      <label className="text-sm font-medium text-[var(--foreground)]">
        Thời gian đăng
      </label>
      <div className="inline-flex rounded-lg border border-[var(--border)] p-1 bg-[var(--muted)] w-fit">
        <button
          type="button"
          onClick={() => onModeChange("now")}
          className={cn(
            "flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
            mode === "now"
              ? "bg-white text-[var(--foreground)] shadow-sm"
              : "text-[var(--muted-foreground)] hover:text-[var(--foreground)]",
          )}
        >
          <Send size={14} />
          Đăng ngay
        </button>
        <button
          type="button"
          onClick={() => onModeChange("scheduled")}
          className={cn(
            "flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
            mode === "scheduled"
              ? "bg-white text-[var(--foreground)] shadow-sm"
              : "text-[var(--muted-foreground)] hover:text-[var(--foreground)]",
          )}
        >
          <CalendarClock size={14} />
          Lên lịch
        </button>
      </div>

      {mode === "scheduled" && (
        <div className="flex flex-col gap-1.5">
          <input
            type="datetime-local"
            value={scheduledAt}
            min={minDt}
            max={maxDt}
            onChange={(e) => onScheduledAtChange(e.target.value)}
          />
          <p className="text-xs text-[var(--muted-foreground)]">
            Facebook yêu cầu cách hiện tại tối thiểu 10 phút, tối đa 6 tháng.
          </p>
        </div>
      )}
    </div>
  );
}
