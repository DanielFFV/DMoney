import { BrowserRouter, Routes, Route } from "react-router-dom";

function App() {
  return (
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
  );
}

function Dashboard() {
  return (
    <main>
      <h2>Dashboard</h2>
      <p>Bienvenido a FinControl. Tu plataforma de finanzas personales.</p>
    </main>
  );
}

export default App;
