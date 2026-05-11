import {
  AlertCircle,
  CalendarClock,
  CheckCircle2,
  Globe,
  Loader2,
  Plus,
  Send,
} from "lucide-react";
import { Link } from "react-router-dom";

import { PostJobCard } from "../components/post/PostJobCard";
import { useFacebookPages } from "../hooks/useFacebook";
import {
  useDeleteJob,
  usePostJobs,
  usePublishNow,
} from "../hooks/usePostJobs";

export function Dashboard() {
  const jobs = usePostJobs();
  const pages = useFacebookPages();
  const publishNow = usePublishNow();
  const deleteJob = useDeleteJob();

  const pageMap = new Map(
    (pages.data || []).map((p) => [p.id, p.page_name]),
  );

  const stats = (() => {
    const list = jobs.data || [];
    return {
      total: list.length,
      queued: list.filter((j) => j.status === "queued").length,
      published: list.filter((j) => j.status === "published").length,
      failed: list.filter((j) => j.status === "failed").length,
    };
  })();

  return (
    <div className="flex flex-col gap-8">
      <header className="flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[var(--foreground)]">
            Dashboard
          </h1>
          <p className="text-sm text-[var(--muted-foreground)] mt-1">
            Tổng quan bài đăng và lịch sử
          </p>
        </div>
        <Link to="/new" className="btn-primary">
          <Plus size={16} />
          Tạo bài đăng
        </Link>
      </header>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard
          label="Tổng job"
          value={stats.total}
          icon={Send}
          color="var(--opa-blue)"
        />
        <StatCard
          label="Hàng đợi"
          value={stats.queued}
          icon={CalendarClock}
          color="var(--opa-orange)"
        />
        <StatCard
          label="Đã đăng"
          value={stats.published}
          icon={CheckCircle2}
          color="#047857"
        />
        <StatCard
          label="Thất bại"
          value={stats.failed}
          icon={AlertCircle}
          color="#b91c1c"
        />
      </div>

      <section className="flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Bài đăng gần đây</h2>
          <Link
            to="/scheduled"
            className="text-sm font-medium text-[var(--opa-blue)] hover:underline"
          >
            Xem tất cả →
          </Link>
        </div>

        {jobs.isLoading ? (
          <div className="flex items-center justify-center py-12">
            <Loader2
              size={20}
              className="animate-spin text-[var(--muted-foreground)]"
            />
          </div>
        ) : (jobs.data || []).length === 0 ? (
          <EmptyState noPages={pages.data?.length === 0} />
        ) : (
          <div className="flex flex-col gap-3">
            {jobs.data!.slice(0, 8).map((j) => (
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
      </section>
    </div>
  );
}

function StatCard({
  label,
  value,
  icon: Icon,
  color,
}: {
  label: string;
  value: number;
  icon: React.ElementType;
  color: string;
}) {
  return (
    <div className="card">
      <div className="flex items-center justify-between">
        <span className="text-xs uppercase tracking-wide text-[var(--muted-foreground)] font-medium">
          {label}
        </span>
        <Icon size={16} style={{ color }} />
      </div>
      <p
        className="text-3xl font-bold mt-2"
        style={{ color }}
      >
        {value}
      </p>
    </div>
  );
}

function EmptyState({ noPages }: { noPages: boolean }) {
  return (
    <div className="card text-center py-12">
      {noPages ? (
        <>
          <Globe
            size={32}
            className="mx-auto text-[var(--muted-foreground)]"
          />
          <p className="text-sm font-medium mt-3">
            Chưa kết nối trang Facebook nào
          </p>
          <p className="text-xs text-[var(--muted-foreground)] mt-1">
            Kết nối ít nhất 1 trang trước khi tạo bài đăng
          </p>
          <Link
            to="/settings/facebook"
            className="btn-blue mt-4 inline-flex"
          >
            <Globe size={14} />
            Kết nối Facebook
          </Link>
        </>
      ) : (
        <>
          <Send size={32} className="mx-auto text-[var(--muted-foreground)]" />
          <p className="text-sm font-medium mt-3">Chưa có bài đăng nào</p>
          <p className="text-xs text-[var(--muted-foreground)] mt-1">
            Tạo bài đăng đầu tiên để bắt đầu
          </p>
          <Link to="/new" className="btn-primary mt-4 inline-flex">
            <Plus size={14} />
            Tạo bài đăng
          </Link>
        </>
      )}
    </div>
  );
}
