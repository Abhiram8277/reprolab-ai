import UploadPaper from "./pages/UploadPaper";
import { useState } from "react";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import Dashboard from "./pages/Dashboard";
import "./App.css";

function App() {
const [activePage, setActivePage] = useState("Dashboard");

return (
<div className="app-layout">
<Sidebar activePage={activePage} setActivePage={setActivePage}/>

<main className="main-area">
<Topbar activePage={activePage}/>

{activePage === "Dashboard" && <Dashboard />}

{activePage === "Upload Paper" && <UploadPaper />}

{activePage !== "Dashboard" && activePage !== "Upload Paper" && (
  <div className="coming-soon">
    <h2>{activePage}</h2>
    <p>We're building this workspace next.</p>
  </div>
)}
</main>
</div>
);
}

export default App;
