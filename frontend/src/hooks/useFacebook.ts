import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import api from "../lib/api";

export interface FacebookPage {
  id: string;
  page_id: string;
  page_name: string;
  page_avatar_url: string | null;
  token_status: string;
  connected_at: string;
}

interface PageInfo {
  page_id: string;
  page_name: string;
  access_token: string;
  picture_url: string | null;
}

export function useFacebookPages() {
  return useQuery({
    queryKey: ["fb-pages"],
    queryFn: async () => {
      const { data } = await api.get<FacebookPage[]>("/api/facebook/pages");
      return data;
    },
  });
}

export function useConnectPage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (input: {
      page_id: string;
      page_name: string;
      access_token: string;
    }) => {
      const { data } = await api.post<FacebookPage>(
        "/api/facebook/connect",
        input,
      );
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["fb-pages"] }),
  });
}

export function useDiscoverPages() {
  return useMutation({
    mutationFn: async (user_token: string) => {
      const { data } = await api.post<{ pages: PageInfo[] }>(
        "/api/facebook/discover-pages",
        { user_token },
      );
      return data.pages;
    },
  });
}

export function useBulkConnect() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (pages: PageInfo[]) => {
      const { data } = await api.post<FacebookPage[]>(
        "/api/facebook/bulk-connect",
        { pages },
      );
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["fb-pages"] }),
  });
}

export function useTestPage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (pageDbId: string) => {
      const { data } = await api.post(`/api/facebook/test/${pageDbId}`);
      return data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["fb-pages"] }),
  });
}

export function useDisconnectPage() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (pageDbId: string) => {
      await api.delete(`/api/facebook/${pageDbId}`);
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ["fb-pages"] }),
  });
}
