import { Outlet, Navigate, Link, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const NAV_ITEMS = [
  { path: "/", label: "Dashboard" },
  { path: "/ingresos", label: "Ingresos" },
  { path: "/gastos", label: "Gastos" },
  { path: "/deudas", label: "Deudas" },
  { path: "/inversiones", label: "Inversiones" },
  { path: "/presupuestos", label: "Presupuestos" },
  { path: "/reportes", label: "Reportes" },
  { path: "/cierre-mensual", label: "Cierre mensual" },
] as const;

export function Layout() {
  const { logout, isAuthenticated, user } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div
      style={{
        display: "flex",
        height: "100vh",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <aside
        style={{
          width: "220px",
          background: "#f3f4f6",
          padding: "1.5rem 1rem",
          display: "flex",
          flexDirection: "column",
          gap: "0.5rem",
          borderRight: "1px solid #e5e7eb",
        }}
      >
        <div
          style={{
            fontWeight: "bold",
            fontSize: "1.25rem",
            marginBottom: "1.5rem",
          }}
        >
          FinControl
        </div>
        <nav>
          {NAV_ITEMS.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              style={{
                display: "block",
                padding: "0.5rem 0.75rem",
                color: "#374151",
                textDecoration: "none",
                borderRadius: "0.375rem",
                fontSize: "0.95rem",
              }}
            >
              {item.label}
            </Link>
          ))}
        </nav>
        <div
          style={{
            marginTop: "auto",
            paddingTop: "1.5rem",
            borderTop: "1px solid #e5e7eb",
          }}
        >
          <p
            style={{
              fontSize: "0.85rem",
              color: "#6b7280",
              marginBottom: "0.75rem",
            }}
          >
            {user?.email || "Usuario"}
          </p>
          <button
            onClick={handleLogout}
            style={{
              width: "100%",
              padding: "0.5rem",
              background: "#ef4444",
              color: "white",
              border: "none",
              borderRadius: "0.375rem",
              cursor: "pointer",
              fontSize: "0.9rem",
            }}
          >
            Cerrar sesión
          </button>
        </div>
      </aside>
      <main
        style={{
          flex: 1,
          padding: "2rem",
          overflowY: "auto",
          background: "#ffffff",
        }}
      >
        <Outlet />
      </main>
    </div>
  );
}
