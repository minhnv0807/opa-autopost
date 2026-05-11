import { Film, Image as ImageIcon, Loader2, Upload, X } from "lucide-react";
import { useCallback, useRef, useState } from "react";

import { mediaUrl } from "../../lib/api";
import { formatBytes } from "../../lib/utils";
import { useUpload, type UploadResponse } from "../../hooks/usePostJobs";

interface MediaDropzoneProps {
  value: UploadResponse[];
  onChange: (items: UploadResponse[]) => void;
  acceptVideo?: boolean;
  maxItems?: number;
}

const IMAGE_ACCEPT = "image/jpeg,image/jpg,image/png,image/webp";
const VIDEO_ACCEPT = "video/mp4,video/quicktime,video/x-m4v";

export function MediaDropzone({
  value,
  onChange,
  acceptVideo = true,
  maxItems = 10,
}: MediaDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const upload = useUpload();
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files || files.length === 0) return;
      setError(null);

      const remaining = maxItems - value.length;
      const filesArr = Array.from(files).slice(0, remaining);

      try {
        const results: UploadResponse[] = [];
        for (const f of filesArr) {
          const res = await upload.mutateAsync(f);
          results.push(res);
        }
        onChange([...value, ...results]);
      } catch (e: unknown) {
        const msg =
          e instanceof Error ? e.message : "Upload thất bại";
        setError(msg);
      }
    },
    [maxItems, value, onChange, upload],
  );

  const accept = acceptVideo
    ? `${IMAGE_ACCEPT},${VIDEO_ACCEPT}`
    : IMAGE_ACCEPT;

  const handleRemove = (idx: number) => {
    onChange(value.filter((_, i) => i !== idx));
  };

  return (
    <div className="flex flex-col gap-3">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          void handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
          dragOver
            ? "border-[var(--opa-blue)] bg-[var(--opa-blue)]/5"
            : "border-[var(--border)] hover:bg-[var(--muted)]"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          multiple={maxItems > 1}
          hidden
          onChange={(e) => void handleFiles(e.target.files)}
        />
        {upload.isPending ? (
          <div className="flex items-center justify-center gap-2 text-[var(--muted-foreground)]">
            <Loader2 size={18} className="animate-spin" />
            <span className="text-sm">Đang tải lên…</span>
          </div>
        ) : (
          <>
            <Upload size={28} className="mx-auto text-[var(--muted-foreground)]" />
            <p className="text-sm font-medium text-[var(--foreground)] mt-2">
              Kéo thả hoặc bấm để chọn{" "}
              {acceptVideo ? "ảnh hoặc video" : "ảnh"}
            </p>
            <p className="text-xs text-[var(--muted-foreground)] mt-1">
              {acceptVideo
                ? "JPG/PNG/WEBP · MP4/MOV · tối đa 10 ảnh hoặc 1 video"
                : "JPG/PNG/WEBP · tối đa 10 ảnh"}
            </p>
          </>
        )}
      </div>

      {error && (
        <p className="text-xs text-red-600 px-1">{error}</p>
      )}

      {value.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
          {value.map((item, idx) => {
            const isVideo = item.media_type === "video";
            return (
              <div
                key={`${item.url}-${idx}`}
                className="relative card overflow-hidden p-0 group"
              >
                {isVideo ? (
                  <div className="aspect-square bg-[var(--opa-dark)] flex flex-col items-center justify-center text-white gap-1">
                    <Film size={32} />
                    <span className="text-xs">Video</span>
                  </div>
                ) : (
                  <img
                    src={mediaUrl(item.url)}
                    alt={item.filename}
                    className="aspect-square object-cover w-full"
                  />
                )}
                <button
                  type="button"
                  onClick={() => handleRemove(idx)}
                  className="absolute top-1.5 right-1.5 w-6 h-6 rounded-full bg-black/60 text-white flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                  title="Xoá"
                >
                  <X size={12} />
                </button>
                <div className="px-2 py-1.5 text-xs">
                  <p className="truncate text-[var(--foreground)] font-medium flex items-center gap-1">
                    {isVideo ? <Film size={10} /> : <ImageIcon size={10} />}
                    {item.filename}
                  </p>
                  <p className="text-[10px] text-[var(--muted-foreground)]">
                    {formatBytes(item.size_bytes)}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
