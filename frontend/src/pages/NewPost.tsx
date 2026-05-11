import {
  AlertCircle,
  CheckCircle2,
  Film,
  Globe,
  Image as ImageIcon,
  Layers,
  Loader2,
  Play,
  Send,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { MediaDropzone } from "../components/post/MediaDropzone";
import { ScheduleForm, type ScheduleMode } from "../components/post/ScheduleForm";
import { useFacebookPages } from "../hooks/useFacebook";
import {
  useCreateJob,
  type MediaType,
  type UploadResponse,
} from "../hooks/usePostJobs";
import { cn } from "../lib/utils";

const MEDIA_OPTIONS: {
  type: MediaType;
  label: string;
  icon: React.ElementType;
  desc: string;
  acceptVideo: boolean;
  maxItems: number;
}[] = [
  {
    type: "image",
    label: "Ảnh đơn",
    icon: ImageIcon,
    desc: "1 ảnh tĩnh",
    acceptVideo: false,
    maxItems: 1,
  },
  {
    type: "carousel",
    label: "Carousel",
    icon: Layers,
    desc: "2–10 ảnh",
    acceptVideo: false,
    maxItems: 10,
  },
  {
    type: "video",
    label: "Video feed",
    icon: Film,
    desc: "Thước phim đăng feed",
    acceptVideo: true,
    maxItems: 1,
  },
  {
    type: "reel",
    label: "Reel",
    icon: Play,
    desc: "Video dọc 9:16, 3-90s",
    acceptVideo: true,
    maxItems: 1,
  },
];

export function NewPost() {
  const navigate = useNavigate();
  const pages = useFacebookPages();
  const createJob = useCreateJob();

  const [pageId, setPageId] = useState<string>("");
  const [mediaType, setMediaType] = useState<MediaType>("image");
  const [media, setMedia] = useState<UploadResponse[]>([]);
  const [caption, setCaption] = useState("");
  const [scheduleMode, setScheduleMode] = useState<ScheduleMode>("now");
  const [scheduledAt, setScheduledAt] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const selectedOption =
    MEDIA_OPTIONS.find((o) => o.type === mediaType) ?? MEDIA_OPTIONS[0];

  const acceptVideo = selectedOption.acceptVideo;

  // Filter media to match expected type
  const validMedia = media.filter((m) =>
    mediaType === "video" || mediaType === "reel"
      ? m.media_type === "video"
      : m.media_type === "image",
  );

  const canSubmit = (() => {
    if (!pageId) return false;
    if (validMedia.length === 0) return false;
    if (mediaType === "carousel" && validMedia.length < 2) return false;
    if ((mediaType === "video" || mediaType === "reel") && validMedia.length !== 1)
      return false;
    if (scheduleMode === "scheduled" && !scheduledAt) return false;
    return !createJob.isPending;
  })();

  const handleSubmit = async () => {
    setError(null);
    try {
      let scheduledIso: string | null = null;
      if (scheduleMode === "scheduled" && scheduledAt) {
        scheduledIso = new Date(scheduledAt).toISOString();
      }
      await createJob.mutateAsync({
        facebook_page_id: pageId,
        media_type: mediaType,
        media_paths: validMedia.map((m) => m.url),
        caption,
        scheduled_at: scheduledIso,
      });
      navigate("/scheduled");
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : "Tạo job thất bại";
      setError(msg);
    }
  };

  const handleMediaTypeChange = (t: MediaType) => {
    setMediaType(t);
    // Clear media if switching between image and video families
    const newIsVideo = t === "video" || t === "reel";
    const oldIsVideo = mediaType === "video" || mediaType === "reel";
    if (newIsVideo !== oldIsVideo) setMedia([]);
  };

  if (pages.isLoading) {
    return (
      <div className="flex items-center justify-center py-24">
        <Loader2 size={20} className="animate-spin" />
      </div>
    );
  }

  if ((pages.data || []).length === 0) {
    return (
      <div className="card text-center py-16">
        <Globe size={36} className="mx-auto text-[var(--muted-foreground)]" />
        <p className="text-sm font-medium mt-3">Chưa có trang Facebook</p>
        <Link
          to="/settings/facebook"
          className="btn-blue mt-4 inline-flex"
        >
          Kết nối Facebook ngay
        </Link>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 max-w-3xl">
      <header>
        <h1 className="text-2xl font-bold">Tạo bài đăng mới</h1>
        <p className="text-sm text-[var(--muted-foreground)] mt-1">
          Upload media → viết caption → chọn lịch đăng
        </p>
      </header>

      {/* 1. Page selector */}
      <section className="flex flex-col gap-2">
        <label className="text-sm font-medium">Trang Facebook</label>
        <div className="flex flex-col gap-2">
          {(pages.data || []).map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => setPageId(p.id)}
              className={cn(
                "flex items-center gap-3 text-left rounded-lg border p-3 transition-colors",
                pageId === p.id
                  ? "border-[var(--opa-blue)] bg-[var(--opa-blue)]/5"
                  : "border-[var(--border)] hover:bg-[var(--muted)]",
              )}
            >
              <div className="w-8 h-8 rounded-full overflow-hidden bg-[var(--muted)] flex items-center justify-center flex-shrink-0">
                {p.page_avatar_url ? (
                  <img
                    src={p.page_avatar_url}
                    alt={p.page_name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <Globe size={14} className="text-[var(--opa-blue)]" />
                )}
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">{p.page_name}</p>
                <p className="text-xs text-[var(--muted-foreground)]">
                  {p.token_status === "active" ? "Sẵn sàng" : "Token hết hạn"}
                </p>
              </div>
              <div
                className={cn(
                  "w-4 h-4 rounded-full border-2 flex-shrink-0",
                  pageId === p.id
                    ? "border-[var(--opa-blue)] bg-[var(--opa-blue)]"
                    : "border-[var(--border)]",
                )}
              />
            </button>
          ))}
        </div>
      </section>

      {/* 2. Media type */}
      <section className="flex flex-col gap-2">
        <label className="text-sm font-medium">Loại bài đăng</label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {MEDIA_OPTIONS.map((opt) => {
            const Icon = opt.icon;
            const active = mediaType === opt.type;
            return (
              <button
                key={opt.type}
                type="button"
                onClick={() => handleMediaTypeChange(opt.type)}
                className={cn(
                  "flex flex-col items-start gap-1 rounded-lg border p-3 text-left transition-colors",
                  active
                    ? "border-[var(--opa-blue)] bg-[var(--opa-blue)]/5"
                    : "border-[var(--border)] hover:bg-[var(--muted)]",
                )}
              >
                <Icon
                  size={18}
                  className={
                    active
                      ? "text-[var(--opa-blue)]"
                      : "text-[var(--muted-foreground)]"
                  }
                />
                <span className="text-sm font-medium">{opt.label}</span>
                <span className="text-xs text-[var(--muted-foreground)]">
                  {opt.desc}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      {/* 3. Media upload */}
      <section className="flex flex-col gap-2">
        <label className="text-sm font-medium">
          Media ({selectedOption.label})
        </label>
        <MediaDropzone
          value={media}
          onChange={setMedia}
          acceptVideo={acceptVideo}
          maxItems={selectedOption.maxItems}
        />
      </section>

      {/* 4. Caption */}
      <section className="flex flex-col gap-2">
        <label htmlFor="caption" className="text-sm font-medium">
          Caption
        </label>
        <textarea
          id="caption"
          value={caption}
          onChange={(e) => setCaption(e.target.value)}
          rows={6}
          placeholder="Viết caption của bạn…"
        />
        <p className="text-xs text-[var(--muted-foreground)]">
          {caption.length.toLocaleString("vi-VN")} ký tự (FB tối đa 63,206)
        </p>
      </section>

      {/* 5. Schedule */}
      <section>
        <ScheduleForm
          mode={scheduleMode}
          onModeChange={setScheduleMode}
          scheduledAt={scheduledAt}
          onScheduledAtChange={setScheduledAt}
        />
      </section>

      {/* Result banners */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-700">
          <AlertCircle size={16} className="flex-shrink-0 mt-0.5" />
          {error}
        </div>
      )}

      {createJob.isSuccess && (
        <div className="flex items-start gap-2 rounded-lg border border-green-200 bg-green-50 px-3 py-2.5 text-sm text-green-700">
          <CheckCircle2 size={16} className="flex-shrink-0 mt-0.5" />
          Đã tạo job thành công. Đang chuyển trang…
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center justify-end gap-2 pt-4 border-t border-[var(--border)]">
        <Link to="/" className="btn-secondary">
          Huỷ
        </Link>
        <button
          type="button"
          onClick={handleSubmit}
          disabled={!canSubmit}
          className="btn-primary"
        >
          {createJob.isPending ? (
            <Loader2 size={16} className="animate-spin" />
          ) : (
            <Send size={16} />
          )}
          {scheduleMode === "now" ? "Đẩy vào hàng đợi" : "Lên lịch đăng"}
        </button>
      </div>
    </div>
  );
}
