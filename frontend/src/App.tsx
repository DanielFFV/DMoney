import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthContext, useAuthState } from "./hooks/useAuth";
import type { ReactNode } from "react";
import { Layout } from "./components/Layout";
import { Dashboard } from "./pages/Dashboard";
import { Ingresos } from "./pages/Ingresos";
import { Gastos } from "./pages/Gastos";
import { Deudas } from "./pages/Deudas";
import { Inversiones } from "./pages/Inversiones";
import { Presupuestos } from "./pages/Presupuestos";
import { Reportes } from "./pages/Reportes";
import { CierreMensual } from "./pages/CierreMensual";
import { Login } from "./pages/Login";

function AuthProvider({ children }: { children: ReactNode }) {
  const value = useAuthState();
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/**
 * App con enrutado de todas las páginas de FinControl.
 *
 * Rutas públicas:
 *   /login  — formulario de autenticación
 *
 * Rutas protegidas (dentro de Layout, requieren autenticación):
 *   /              — Dashboard
 *   /ingresos      — Ingresos
 *   /gastos        — Gastos
 *   /deudas        — Deudas
 *   /inversiones   — Inversiones
 *   /presupuestos  — Presupuestos
 *   /reportes      — Reportes
 *   /cierre-mensual — Cierre mensual
 */
function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/ingresos" element={<Ingresos />} />
            <Route path="/gastos" element={<Gastos />} />
            <Route path="/deudas" element={<Deudas />} />
            <Route path="/inversiones" element={<Inversiones />} />
            <Route path="/presupuestos" element={<Presupuestos />} />
            <Route path="/reportes" element={<Reportes />} />
            <Route path="/cierre-mensual" element={<CierreMensual />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
