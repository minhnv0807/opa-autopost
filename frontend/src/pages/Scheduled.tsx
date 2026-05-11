import { Loader2, Plus } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { PostJobCard } from "../components/post/PostJobCard";
import { useFacebookPages } from "../hooks/useFacebook";
import {
  useDeleteJob,
  type JobStatus,
  usePostJobs,
  usePublishNow,
} from "../hooks/usePostJobs";
import { cn } from "../lib/utils";

const FILTERS: { value: JobStatus | "all"; label: string }[] = [
  { value: "all", label: "Tất cả" },
  { value: "queued", label: "Hàng đợi" },
  { value: "publishing", label: "Đang đăng" },
  { value: "published", label: "Đã đăng" },
  { value: "failed", label: "Thất bại" },
];

export function Scheduled() {
  const [filter, setFilter] = useState<JobStatus | "all">("all");
  const jobs = usePostJobs(
    filter === "all" ? undefined : { status: filter },
  );
  const pages = useFacebookPages();
  const publishNow = usePublishNow();
  const deleteJob = useDeleteJob();

  const pageMap = new Map(
    (pages.data || []).map((p) => [p.id, p.page_name]),
  );

  return (
    <div className="flex flex-col gap-6">
      <header className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Lịch đăng</h1>
          <p className="text-sm text-[var(--muted-foreground)] mt-1">
            Quản lý toàn bộ bài đăng đã tạo
          </p>
        </div>
        <Link to="/new" className="btn-primary">
          <Plus size={16} />
          Tạo bài đăng
        </Link>
      </header>

      <div className="flex items-center gap-2 flex-wrap">
        {FILTERS.map((f) => (
          <button
            key={f.value}
            type="button"
            onClick={() => setFilter(f.value)}
            className={cn(
              "rounded-full px-3 py-1.5 text-sm font-medium transition-colors",
              filter === f.value
                ? "bg-[var(--opa-dark)] text-white"
                : "bg-white border border-[var(--border)] text-[var(--foreground)] hover:bg-[var(--muted)]",
            )}
          >
            {f.label}
          </button>
        ))}
      </div>

      {jobs.isLoading ? (
        <div className="flex items-center justify-center py-12">
          <Loader2
            size={20}
            className="animate-spin text-[var(--muted-foreground)]"
          />
        </div>
      ) : (jobs.data || []).length === 0 ? (
        <div className="card text-center py-12">
          <p className="text-sm text-[var(--muted-foreground)]">
            Chưa có bài đăng nào ở trạng thái này
          </p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {jobs.data!.map((j) => (
            <PostJobCard
              key={j.id}
              job={j}
              pageName={pageMap.get(j.facebook_page_id)}
              onPublishNow={(id) => publishNow.mutate(id)}
              onDelete={(id) => deleteJob.mutate(id)}
              isPublishing={publishNow.isPending}
              isDeleting={deleteJob.isPending}
            />
          ))}
        </div>
      )}
    </div>
  );
}
