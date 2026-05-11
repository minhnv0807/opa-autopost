import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import api from "../lib/api";

export type MediaType = "image" | "carousel" | "video" | "reel";
export type JobStatus =
  | "queued"
  | "publishing"
  | "published"
  | "failed"
  | "cancelled";

export interface PostJob {
  id: string;
  facebook_page_id: string;
  media_type: MediaType;
  media_paths: string[];
  caption: string;
  scheduled_at: string | null;
  status: JobStatus;
  fb_post_id: string | null;
  publish_error: string | null;
  retry_count: number;
  performance_data: Record<string, number> | null;
  created_at: string;
  updated_at: string;
}

export interface UploadResponse {
  url: string;
  media_type: MediaType;
  filename: string;
  size_bytes: number;
}

interface CreateJobInput {
  facebook_page_id: string;
  media_type: MediaType;
  media_paths: string[];
  caption: string;
  scheduled_at?: string | null;
}

export function usePostJobs(filters?: {
  status?: JobStatus;
  facebook_page_id?: string;
}) {
  return useQuery({
    queryKey: ["post-jobs", filters],
    queryFn: async () => {
      const { data } = await api.get<PostJob[]>("/api/jobs", {
        params: filters,
      });
      return data;
    },
  });
}

export function useCreateJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (input: CreateJobInput) => {
      const { data } = await api.post<PostJob>("/api/jobs", input);
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["post-jobs"] }),
  });
}

export function useUpdateJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async ({
      id,
      data: updateData,
    }: {
      id: string;
      data: Partial<Pick<PostJob, "caption" | "scheduled_at" | "media_paths">>;
    }) => {
      const { data } = await api.patch<PostJob>(`/api/jobs/${id}`, updateData);
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["post-jobs"] }),
  });
}

export function useDeleteJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/api/jobs/${id}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["post-jobs"] }),
  });
}

export function usePublishNow() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post<PostJob>(`/api/jobs/${id}/publish-now`);
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["post-jobs"] }),
  });
}

export function useUpload() {
  return useMutation({
    mutationFn: async (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post<UploadResponse>("/api/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
  });
}
