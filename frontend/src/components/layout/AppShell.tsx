import { CalendarClock, Globe, LayoutDashboard, LogOut, Plus } from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import { cn } from "../../lib/utils";
import { useAuthStore } from "../../stores/authStore";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/new", label: "Tạo bài đăng", icon: Plus, end: false },
  { to: "/scheduled", label: "Đã lên lịch", icon: CalendarClock, end: false },
  { to: "/settings/facebook", label: "Kết nối Facebook", icon: Globe, end: false },
];

export function AppShell() {
  const username = useAuthStore((s) => s.username);
  const logout = useAuthStore((s) => s.logout);
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen flex bg-[var(--muted)]">
      <aside className="w-64 bg-white border-r border-[var(--border)] flex flex-col">
        <div className="px-5 py-6 border-b border-[var(--border)]">
          <h1 className="text-lg font-bold text-gradient">OPA Autopost</h1>
          <p className="text-xs text-[var(--muted-foreground)] mt-1">
            Lên lịch & đăng bài Facebook
          </p>
        </div>

        <nav className="flex-1 px-3 py-4 flex flex-col gap-1">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors",
                  isActive
                    ? "bg-[var(--opa-blue)] text-white"
                    : "text-[var(--foreground)] hover:bg-[var(--muted)]",
                )
              }
            >
              <item.icon size={16} />
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="px-3 py-3 border-t border-[var(--border)]">
          <div className="flex items-center gap-2 px-3 py-2 rounded-lg">
            <div className="w-7 h-7 rounded-full bg-[var(--opa-blue)] text-white flex items-center justify-center text-xs font-semibold">
              {username?.slice(0, 1).toUpperCase() || "U"}
            </div>
            <span className="text-sm text-[var(--foreground)] flex-1 truncate">
              {username || "—"}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="p-1.5 rounded-md hover:bg-[var(--muted)] text-[var(--muted-foreground)]"
              title="Đăng xuất"
            >
              <LogOut size={14} />
            </button>
          </div>
        </div>
      </aside>

      <main className="flex-1 overflow-auto">
        <div className="max-w-6xl mx-auto px-8 py-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
