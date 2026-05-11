import { Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "./components/layout/AppShell";
import { Dashboard } from "./pages/Dashboard";
import { FacebookConnect } from "./pages/settings/FacebookConnect";
import { Login } from "./pages/auth/Login";
import { NewPost } from "./pages/NewPost";
import { Scheduled } from "./pages/Scheduled";
import { useAuthStore } from "./stores/authStore";

function RequireAuth({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.token);
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="new" element={<NewPost />} />
        <Route path="scheduled" element={<Scheduled />} />
        <Route path="settings/facebook" element={<FacebookConnect />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
