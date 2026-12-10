
import { LayoutDashboard, FileUp, Microscope, ClipboardCheck, ChartNoAxesCombined, History, Settings, FlaskConical } from "lucide-react";

const menuItems = [
{ name: "Dashboard", icon: LayoutDashboard },
{ name: "Upload Paper", icon: FileUp },
{ name: "Research Analysis", icon: Microscope },
{ name: "Reproducibility Audit", icon: ClipboardCheck },
{ name: "Experimental Results", icon: ChartNoAxesCombined },
{ name: "History", icon: History }
];

export default function Sidebar({ activePage, setActivePage }) {
return (
<aside className="sidebar">
<div className="brand">
<div className="brand-icon"><FlaskConical size={23}/></div>
<div>
<h2>ReproLab AI</h2>
<span>Research Intelligence</span>
</div>
</div>

<div className="sidebar-label">WORKSPACE</div>

<nav>
{menuItems.map((item) => {
const Icon = item.icon;
return (
<button
key={item.name}
className={`nav-item ${activePage === item.name ? "active" : ""}`}
onClick={() => setActivePage(item.name)}
>
<Icon size={19}/>
<span>{item.name}</span>
</button>
);
})}
</nav>

<div className="sidebar-bottom">
<button className="nav-item" onClick={() => setActivePage("Settings")}>
<Settings size={19}/>
<span>Settings</span>
</button>
<div className="sidebar-footer">
<div className="avatar">RA</div>
<div>
<strong>Research Workspace</strong>
<span>Personal account</span>
</div>
</div>
</div>
</aside>
);
}
