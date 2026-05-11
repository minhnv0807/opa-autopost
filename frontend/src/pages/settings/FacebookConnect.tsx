import {
  AlertCircle,
  CheckCircle2,
  Globe,
  Loader2,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { useState } from "react";

import {
  useBulkConnect,
  useDisconnectPage,
  useDiscoverPages,
  useFacebookPages,
  useTestPage,
} from "../../hooks/useFacebook";

export function FacebookConnect() {
  const pages = useFacebookPages();
  const discover = useDiscoverPages();
  const bulkConnect = useBulkConnect();
  const testPage = useTestPage();
  const disconnect = useDisconnectPage();

  const [token, setToken] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [discovered, setDiscovered] = useState<
    Awaited<ReturnType<typeof discover.mutateAsync>>
  >([]);
  const [selectedDiscovered, setSelectedDiscovered] = useState<Set<string>>(
    new Set(),
  );

  const handleDiscover = async () => {
    setError(null);
    setDiscovered([]);
    setSelectedDiscovered(new Set());
    try {
      const result = await discover.mutateAsync(token);
      setDiscovered(result);
      setSelectedDiscovered(new Set(result.map((p) => p.page_id)));
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Lỗi không xác định";
      setError(msg);
    }
  };

  const handleConnectSelected = async () => {
    setError(null);
    const toConnect = discovered.filter((p) =>
      selectedDiscovered.has(p.page_id),
    );
    if (toConnect.length === 0) return;
    try {
      await bulkConnect.mutateAsync(toConnect);
      setDiscovered([]);
      setSelectedDiscovered(new Set());
      setToken("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Connect thất bại";
      setError(msg);
    }
  };

  const toggleSelected = (pageId: string) => {
    const next = new Set(selectedDiscovered);
    if (next.has(pageId)) next.delete(pageId);
    else next.add(pageId);
    setSelectedDiscovered(next);
  };

  return (
    <div className="flex flex-col gap-8 max-w-3xl">
      <header>
        <h1 className="text-2xl font-bold">Kết nối Facebook</h1>
        <p className="text-sm text-[var(--muted-foreground)] mt-1">
          Quản lý Facebook Pages dùng để đăng bài
        </p>
      </header>

      {/* Discover via user token */}
      <section className="card flex flex-col gap-4">
        <div>
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Plus size={18} />
            Thêm trang qua User Token
          </h2>
          <p className="text-xs text-[var(--muted-foreground)] mt-1">
            Dán user access token (lấy từ extension "Get Token Cookie" hoặc Graph
            API Explorer). System sẽ list các Page bạn quản lý.
          </p>
        </div>

        <textarea
          value={token}
          onChange={(e) => setToken(e.target.value)}
          rows={3}
          placeholder="EAA..."
          className="font-mono text-xs"
        />

        <button
          type="button"
          onClick={handleDiscover}
          disabled={!token || discover.isPending}
          className="btn-blue self-start"
        >
          {discover.isPending ? (
            <Loader2 size={14} className="animate-spin" />
          ) : (
            <RefreshCw size={14} />
          )}
          Tìm danh sách Page
        </button>

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            <AlertCircle size={14} className="flex-shrink-0 mt-0.5" />
            {error}
          </div>
        )}

        {discovered.length > 0 && (
          <div className="flex flex-col gap-2 pt-2 border-t border-[var(--border)]">
            <p className="text-xs text-[var(--muted-foreground)] font-medium uppercase tracking-wide">
              Tìm thấy {discovered.length} trang — chọn để kết nối
            </p>
            {discovered.map((p) => (
              <label
                key={p.page_id}
                className="flex items-center gap-3 rounded-lg border border-[var(--border)] p-2.5 hover:bg-[var(--muted)] cursor-pointer"
              >
                <input
                  type="checkbox"
                  checked={selectedDiscovered.has(p.page_id)}
                  onChange={() => toggleSelected(p.page_id)}
                  className="w-4 h-4"
                />
                {p.picture_url ? (
                  <img
                    src={p.picture_url}
                    alt={p.page_name}
                    className="w-8 h-8 rounded-full object-cover"
                  />
                ) : (
                  <div className="w-8 h-8 rounded-full bg-[var(--muted)] flex items-center justify-center">
                    <Globe size={14} />
                  </div>
                )}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{p.page_name}</p>
                  <p className="text-xs text-[var(--muted-foreground)]">
                    {p.page_id}
                  </p>
                </div>
              </label>
            ))}
            <button
              type="button"
              onClick={handleConnectSelected}
              disabled={
                selectedDiscovered.size === 0 || bulkConnect.isPending
              }
              className="btn-primary self-start mt-2"
            >
              {bulkConnect.isPending ? (
                <Loader2 size={14} className="animate-spin" />
              ) : (
                <CheckCircle2 size={14} />
              )}
              Kết nối {selectedDiscovered.size} trang đã chọn
            </button>
          </div>
        )}
      </section>

      {/* Connected pages */}
      <section className="flex flex-col gap-3">
        <h2 className="text-base font-semibold">
          Trang đã kết nối ({pages.data?.length || 0})
        </h2>

        {pages.isLoading ? (
          <div className="flex items-center justify-center py-8">
            <Loader2 size={18} className="animate-spin" />
          </div>
        ) : (pages.data || []).length === 0 ? (
          <div className="card text-center py-8">
            <p className="text-sm text-[var(--muted-foreground)]">
              Chưa có trang nào
            </p>
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {pages.data!.map((p) => (
              <div
                key={p.id}
                className="card-elevated flex items-center gap-3"
              >
                {p.page_avatar_url ? (
                  <img
                    src={p.page_avatar_url}
                    alt={p.page_name}
                    className="w-10 h-10 rounded-full object-cover flex-shrink-0"
                  />
                ) : (
                  <div className="w-10 h-10 rounded-full bg-[var(--muted)] flex items-center justify-center flex-shrink-0">
                    <Globe size={16} />
                  </div>
                )}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate">{p.page_name}</p>
                  <p className="text-xs text-[var(--muted-foreground)]">
                    {p.page_id} ·{" "}
                    <span
                      className={
                        p.token_status === "active"
                          ? "text-green-700"
                          : "text-red-600"
                      }
                    >
                      {p.token_status === "active"
                        ? "Hoạt động"
                        : "Token hết hạn"}
                    </span>
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => testPage.mutate(p.id)}
                  disabled={testPage.isPending}
                  className="btn-secondary text-xs py-1.5 px-3"
                >
                  {testPage.isPending ? (
                    <Loader2 size={12} className="animate-spin" />
                  ) : (
                    <RefreshCw size={12} />
                  )}
                  Test
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (confirm(`Ngắt kết nối "${p.page_name}"?`)) {
                      disconnect.mutate(p.id);
                    }
                  }}
                  disabled={disconnect.isPending}
                  className="btn-secondary text-xs py-1.5 px-3 text-red-600"
                >
                  <Trash2 size={12} />
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
