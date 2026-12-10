
import { FileText, Microscope, ShieldCheck, Database, ArrowRight, Upload, FlaskConical } from "lucide-react";
import StatCard from "../components/StatCard";

export default function Dashboard({ setActivePage }) {
return (
<div className="dashboard">
<div className="welcome-section">
<div>
<span className="eyebrow">RESEARCH WORKSPACE</span>
<h1>Welcome to ReproLab AI</h1>
<p>Analyze research papers. Verify evidence. Evaluate reproducibility.</p>
</div>
<button className="primary-button" onClick={() => setActivePage("Upload Paper")}>
<Upload size={18}/> Upload Research Paper
</button>
</div>

<div className="stats-grid">
<StatCard title="Papers Analyzed" value="0" description="Your research library" icon={FileText}/>
<StatCard title="Research Analyses" value="0" description="Completed analyses" icon={Microscope}/>
<StatCard title="Audits Completed" value="0" description="Reproducibility checks" icon={ShieldCheck}/>
<StatCard title="Datasets Identified" value="0" description="Extracted from papers" icon={Database}/>
</div>

<div className="dashboard-grid">
<div className="panel recent-panel">
<div className="panel-heading">
<div>
<h3>Recent Research Papers</h3>
<p>Your recently analyzed documents will appear here.</p>
</div>
<button className="text-button" onClick={() => setActivePage("History")}>
View history <ArrowRight size={15}/>
</button>
</div>

<div className="empty-state">
<div className="empty-icon"><FileText size={27}/></div>
<h3>No research papers yet</h3>
<p>Upload your first research paper to begin analyzing its methodology, datasets and experimental results.</p>
<button className="secondary-button" onClick={() => setActivePage("Upload Paper")}>
<Upload size={16}/> Upload your first paper
</button>
</div>
</div>

<div className="panel quick-panel">
<h3>Research Pipeline</h3>
<p className="panel-subtitle">Your paper analysis workflow</p>

{[
["01","PDF Extraction","Extract text and sections"],
["02","AI Research Analysis","Identify methods and datasets"],
["03","Evidence Validation","Verify claims against the paper"],
["04","Reproducibility Audit","Find missing experiment details"],
["05","Results Analysis","Compare reported results"]
].map(([number,title,description]) => (
<div className="pipeline-step" key={number}>
<div className="step-number">{number}</div>
<div>
<strong>{title}</strong>
<p>{description}</p>
</div>
</div>
))}
</div>
</div>

<div className="bottom-banner">
<div className="banner-icon"><FlaskConical size={25}/></div>
<div>
<strong>Build reproducible research with AI</strong>
<p>Turn scientific papers into structured, evidence-backed experiments.</p>
</div>
</div>
</div>
);
}
