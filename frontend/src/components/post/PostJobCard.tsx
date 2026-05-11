import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Film,
  Image as ImageIcon,
  Layers,
  Loader2,
  Play,
  Send,
  Trash2,
} from "lucide-react";

import { mediaUrl } from "../../lib/api";
import { cn, formatDateTime } from "../../lib/utils";
import type { JobStatus, PostJob } from "../../hooks/usePostJobs";

interface PostJobCardProps {
  job: PostJob;
  pageName?: string;
  onPublishNow?: (id: string) => void;
  onDelete?: (id: string) => void;
  isPublishing?: boolean;
  isDeleting?: boolean;
}

const STATUS_META: Record<
  JobStatus,
  { label: string; className: string; icon: React.ElementType }
> = {
  queued: { label: "Hàng đợi", className: "badge-blue", icon: Clock },
  publishing: { label: "Đang đăng", className: "badge-orange", icon: Loader2 },
  published: { label: "Đã đăng", className: "badge-green", icon: CheckCircle2 },
  failed: { label: "Thất bại", className: "badge-red", icon: AlertCircle },
  cancelled: { label: "Đã huỷ", className: "badge", icon: Trash2 },
};

const MEDIA_META: Record<
  PostJob["media_type"],
  { label: string; icon: React.ElementType }
> = {
  image: { label: "Ảnh", icon: ImageIcon },
  carousel: { label: "Carousel", icon: Layers },
  video: { label: "Video", icon: Film },
  reel: { label: "Reel", icon: Play },
};

export function PostJobCard({
  job,
  pageName,
  onPublishNow,
  onDelete,
  isPublishing,
  isDeleting,
}: PostJobCardProps) {
  const status = STATUS_META[job.status];
  const media = MEDIA_META[job.media_type];
  const StatusIcon = status.icon;
  const MediaIcon = media.icon;

  const thumb = job.media_paths[0];
  const isVideoThumb =
    job.media_type === "video" || job.media_type === "reel";

  return (
    <div className="card-elevated flex gap-4">
      <div className="w-24 h-24 rounded-lg overflow-hidden flex-shrink-0 bg-[var(--muted)]">
        {thumb && !isVideoThumb ? (
          <img
            src={mediaUrl(thumb)}
            alt="thumb"
            className="w-full h-full object-cover"
          />
        ) : (
          <div className="w-full h-full flex flex-col items-center justify-center text-[var(--muted-foreground)] gap-1">
            <MediaIcon size={24} />
            <span className="text-[10px] uppercase tracking-wide">
              {media.label}
            </span>
          </div>
        )}
      </div>

      <div className="flex-1 min-w-0 flex flex-col gap-2">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <span className={cn("badge", status.className)}>
                <StatusIcon
                  size={10}
                  className={job.status === "publishing" ? "animate-spin" : ""}
                />
                {status.label}
              </span>
              <span className="badge">
                <MediaIcon size={10} />
                {media.label}
                {job.media_type === "carousel" &&
                  ` · ${job.media_paths.length}`}
              </span>
              {pageName && (
                <span className="text-xs text-[var(--muted-foreground)] truncate">
                  → {pageName}
                </span>
              )}
            </div>
            <p className="text-sm text-[var(--foreground)] mt-2 line-clamp-2">
              {job.caption || (
                <span className="text-[var(--muted-foreground)] italic">
                  (không có caption)
                </span>
              )}
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between gap-2">
          <p className="text-xs text-[var(--muted-foreground)]">
            {job.scheduled_at ? (
              <>
                <Clock size={10} className="inline mr-1" />
                {formatDateTime(job.scheduled_at)}
              </>
            ) : (
              <>Đăng ngay khi tới lượt</>
            )}
            {job.retry_count > 0 && (
              <span className="ml-2 text-red-600">
                · {job.retry_count} lần thử
              </span>
            )}
          </p>

          {(job.status === "queued" || job.status === "failed") && (
            <div className="flex items-center gap-2">
              {onPublishNow && (
                <button
                  type="button"
                  onClick={() => onPublishNow(job.id)}
                  disabled={isPublishing}
                  className="btn-blue text-xs py-1.5 px-3"
                >
                  {isPublishing ? (
                    <Loader2 size={12} className="animate-spin" />
                  ) : (
                    <Send size={12} />
                  )}
                  Đăng ngay
                </button>
              )}
              {onDelete && (
                <button
                  type="button"
                  onClick={() => onDelete(job.id)}
                  disabled={isDeleting}
                  className="btn-secondary text-xs py-1.5 px-3 text-red-600"
                >
                  <Trash2 size={12} />
                </button>
              )}
            </div>
          )}
        </div>

        {job.publish_error && (
          <div className="flex items-start gap-1.5 rounded-md bg-red-50 border border-red-100 px-2 py-1.5 text-xs text-red-700">
            <AlertCircle size={12} className="flex-shrink-0 mt-0.5" />
            <span className="line-clamp-2">{job.publish_error}</span>
          </div>
        )}
      </div>
    </div>
  );
}
