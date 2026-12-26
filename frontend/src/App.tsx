import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AuthContext, useAuthState } from "./hooks/useAuth";
import type { ReactNode } from "react";

function AuthProvider({ children }: { children: ReactNode }) {
  const value = useAuthState();
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div style={{ padding: "2rem", fontFamily: "system-ui, sans-serif" }}>
          <header style={{ marginBottom: "2rem" }}>
            <h1>FinControl</h1>
            <p>Plataforma de finanzas personales</p>
          </header>
          <Routes>
            <Route path="/" element={<Dashboard />} />
          </Routes>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}

function Dashboard() {
  return (
    <main>
      <h2>Dashboard</h2>
      <p>Bienvenido. Tu plataforma de finanzas personas.</p>
    </main>
  );
}

export default App;
