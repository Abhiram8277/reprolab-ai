
import {
  FileText,
  CheckCircle2,
  XCircle,
  Layers,
  FlaskConical,
  Database,
  Settings2,
  Target,
  ShieldCheck,
  AlertTriangle,
  BookOpen
} from "lucide-react";

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="report-stat-card">
      <div className={`report-stat-icon ${color}`}>
        <Icon size={21} />
      </div>
      <div>
        <h3>{value ?? 0}</h3>
        <p>{label}</p>
      </div>
    </div>
  );
}

function EvidenceList({ title, items, icon: Icon }) {
  if (!items || items.length === 0) return null;

  return (
    <div className="report-section-card">
      <h3>
        <Icon size={19} />
        {title}
        <span className="report-count">{items.length}</span>
      </h3>

      <div className="evidence-list">
        {items.map((item, index) => (
          <div className="evidence-item" key={`${title}-${index}`}>
            <strong>{item.value || "Extracted information"}</strong>

            {item.evidence && (
              <p className="evidence-quote">"{item.evidence}"</p>
            )}

            <span className="evidence-page">
              Page {item.page_number ?? "Unknown"}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function ResearchReport({ report }) {
  if (!report) return null;

  const extraction = report.research_extraction || {};
  const validation = report.evidence_validation || {};
  const audit = report.reproducibility_audit || {};
  const results = report.experimental_results || [];
  const tables = report.table_analysis || {};
  const sections = report.sections || [];

  const objective = extraction.research_objective;

  return (
    <div className="research-report">

      <div className="report-header">
        <div>
          <span className="report-eyebrow">ANALYSIS COMPLETE</span>
          <h2>Research Intelligence Report</h2>
          <p>
            <FileText size={15} />
            {report.filename}
          </p>
        </div>

        <div className="report-status">
          <CheckCircle2 size={17} />
          Analysis completed
        </div>
      </div>

      <div className="report-stats-grid">
        <StatCard
          icon={BookOpen}
          label="Pages analyzed"
          value={report.total_pages}
          color="blue"
        />

        <StatCard
          icon={Layers}
          label="Sections detected"
          value={report.detected_sections}
          color="purple"
        />

        <StatCard
          icon={CheckCircle2}
          label="Validated claims"
          value={validation.validated_claims}
          color="green"
        />

        <StatCard
          icon={XCircle}
          label="Rejected claims"
          value={validation.rejected_claims}
          color="red"
        />

        <StatCard
          icon={FlaskConical}
          label="Experimental results"
          value={report.experimental_result_count ?? results.length}
          color="orange"
        />

        <StatCard
          icon={Database}
          label="Tables extracted"
          value={tables.total_tables}
          color="cyan"
        />
      </div>

      <div className="report-section-card">
        <h3>
          <Target size={19} />
          Research Objective
        </h3>

        {objective ? (
          <div className="objective-content">
            <strong>{objective.value}</strong>
            {objective.evidence && (
              <p className="evidence-quote">"{objective.evidence}"</p>
            )}
            <span className="evidence-page">
              Page {objective.page_number ?? "Unknown"}
            </span>
          </div>
        ) : (
          <p className="report-empty">
            No research objective was confidently extracted.
          </p>
        )}
      </div>

      <div className="report-section-card">
        <h3>
          <FlaskConical size={19} />
          Research Methodology
        </h3>

        <EvidenceList
          title="Methods and Algorithms"
          items={extraction.methods}
          icon={Settings2}
        />

        <EvidenceList
          title="Datasets"
          items={extraction.datasets}
          icon={Database}
        />

        <EvidenceList
          title="Hyperparameters"
          items={extraction.hyperparameters}
          icon={Settings2}
        />

        <EvidenceList
          title="Evaluation Metrics"
          items={extraction.evaluation_metrics}
          icon={Target}
        />

        <EvidenceList
          title="Reported Results"
          items={extraction.reported_results}
          icon={CheckCircle2}
        />
      </div>

      <div className="report-section-card">
        <h3>
          <Target size={19} />
          Experimental Results
          <span className="report-count">{results.length}</span>
        </h3>

        {results.length > 0 ? (
          <div className="report-table-wrapper">
            <table className="report-table">
              <thead>
                <tr>
                  <th>Model</th>
                  <th>Dataset</th>
                  <th>Metric</th>
                  <th>Score</th>
                  <th>Page</th>
                </tr>
              </thead>

              <tbody>
                {results.map((result, index) => (
                  <tr key={index}>
                    <td>{result.model || "—"}</td>
                    <td>{result.dataset || "—"}</td>
                    <td>{result.metric || "—"}</td>
                    <td className="result-score">
                      {result.score ?? "—"}
                    </td>
                    <td>{result.page_number ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            {results.map((result, index) => (
              <div className="result-evidence" key={`evidence-${index}`}>
                <strong>
                  {result.model} — {result.experimental_setting || "Experiment"}
                </strong>
                <p>{result.evidence || "No evidence available."}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="report-empty">
            No experimental results were extracted.
          </p>
        )}
      </div>

      <div className="report-section-card">
        <h3>
          <ShieldCheck size={19} />
          Reproducibility Audit
        </h3>

        <div className="audit-score">
          <div>
            <span>Reproducibility coverage score</span>
            <strong>
              {audit.reproducibility_score ?? "N/A"}
              {audit.reproducibility_score != null ? "%" : ""}
            </strong>
          </div>

          <div className="audit-progress">
            <div
              style={{
                width: `${Math.min(
                  100,
                  Math.max(0, Number(audit.reproducibility_score) || 0)
                )}%`
              }}
            />
          </div>
        </div>

        <p className="report-disclaimer">
          This score measures extracted evidence coverage. It does not prove
          that the research can be independently reproduced.
        </p>

        <div className="audit-details-grid">
          <div>
            <h4>Available Details</h4>
            {(audit.available_details || []).length > 0 ? (
              (audit.available_details || []).map((item, index) => (
                <p className="audit-item available" key={index}>
                  <CheckCircle2 size={15} />
                  {item}
                </p>
              ))
            ) : (
              <p className="report-empty">No details available.</p>
            )}
          </div>

          <div>
            <h4>Missing Details</h4>
            {(audit.missing_details || []).length > 0 ? (
              (audit.missing_details || []).map((item, index) => (
                <p className="audit-item missing" key={index}>
                  <AlertTriangle size={15} />
                  {item}
                </p>
              ))
            ) : (
              <p className="report-empty">No missing details reported.</p>
            )}
          </div>
        </div>

        {(audit.findings || []).length > 0 && (
          <div className="audit-findings">
            <h4>Audit Findings</h4>

            {audit.findings.map((finding, index) => (
              <div className="finding-item" key={index}>
                <strong>{finding.field || "Finding"}</strong>
                <p>{finding.issue}</p>
                <span>{finding.severity || "Unspecified severity"}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="report-section-card">
        <h3>
          <BookOpen size={19} />
          Detected Paper Sections
          <span className="report-count">{sections.length}</span>
        </h3>

        <div className="detected-sections">
          {sections.map((section, index) => (
            <div className="detected-section" key={index}>
              <div>
                <strong>{section.section_name}</strong>
                <span>Page {section.start_page ?? "Unknown"}</span>
              </div>
              <p>{section.text || "No section text available."}</p>
            </div>
          ))}
        </div>
      </div>

    </div>
  );
}
