import { Loader2, LogIn } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useLogin } from "../../hooks/useAuth";
import { useAuthStore } from "../../stores/authStore";

export function Login() {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);
  const login = useLogin();

  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const result = await login.mutateAsync({ username, password });
      setAuth(result.access_token, result.username);
      navigate("/", { replace: true });
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : "Đăng nhập thất bại";
      setError(msg);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--muted)] px-4">
      <form
        onSubmit={handleSubmit}
        className="card w-full max-w-sm flex flex-col gap-5"
      >
        <div>
          <h1 className="text-2xl font-bold text-gradient">OPA Autopost</h1>
          <p className="text-sm text-[var(--muted-foreground)] mt-1">
            Đăng nhập để tiếp tục
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="username" className="text-sm font-medium">
            Tên đăng nhập
          </label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
          />
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="password" className="text-sm font-medium">
            Mật khẩu
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />
        </div>

        {error && (
          <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={login.isPending}
          className="btn-primary w-full justify-center"
        >
          {login.isPending ? (
            <Loader2 size={16} className="animate-spin" />
          ) : (
            <LogIn size={16} />
          )}
          Đăng nhập
        </button>

        <p className="text-xs text-[var(--muted-foreground)] text-center">
          Single-user mode · Mặc định: admin / changeme
        </p>
      </form>
    </div>
  );
}
