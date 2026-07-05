import { NavLink, Route, Routes } from "react-router-dom";
import ApprovedPage from "./pages/ApprovedPage";
import DetailPage from "./pages/DetailPage";
import QueuePage from "./pages/QueuePage";
import TrackingPage from "./pages/TrackingPage";

export default function App() {
  return (
    <div className="app">
      <header className="topbar">
        <h1>Job Copilot</h1>
        <nav>
          <NavLink to="/" end>
            Cola
          </NavLink>
          <NavLink to="/approved">Aprobados</NavLink>
          <NavLink to="/tracking">Tracking</NavLink>
        </nav>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<QueuePage />} />
          <Route path="/matches/:id" element={<DetailPage />} />
          <Route path="/approved" element={<ApprovedPage />} />
          <Route path="/tracking" element={<TrackingPage />} />
        </Routes>
      </main>
    </div>
  );
}
