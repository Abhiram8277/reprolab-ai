
import { Search, Bell, Command } from "lucide-react";

export default function Topbar({ activePage }) {
return (
<header className="topbar">
<div>
<span className="breadcrumb">Workspace / </span>
<strong>{activePage}</strong>
</div>

<div className="topbar-actions">
<div className="search-box">
<Search size={17}/>
<input placeholder="Search your workspace..."/>
<kbd><Command size={12}/> K</kbd>
</div>
<button className="icon-button"><Bell size={19}/></button>
<div className="top-avatar">A</div>
</div>
</header>
);
}
