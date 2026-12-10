import ResearchReport from "../components/ResearchReport";
import { useState } from "react";
import { FileUp, FileText, X, LoaderCircle, CheckCircle, AlertCircle } from "lucide-react";
import api from "../services/api";

export default function UploadPaper() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];

    setReport(null);
    setError("");
    setProgress(0);

    if (!selectedFile) return;

    if (selectedFile.type !== "application/pdf") {
      setError("Please select a PDF file.");
      setFile(null);
      event.target.value = "";
      return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
      setError("File size must not exceed 10 MB.");
      setFile(null);
      event.target.value = "";
      return;
    }

    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) {
      setError("Please select a research paper first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setLoading(true);
    setError("");
    setReport(null);
    setProgress(0);

    try {
      const response = await api.post("/papers/report", formData, {
        onUploadProgress: (event) => {
          if (event.total) {
            setProgress(Math.round((event.loaded * 100) / event.total));
          }
        }
      });

      setReport(response.data);
      setProgress(100);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        err.response?.data?.message ||
        err.message ||
        "Something went wrong while analyzing the paper."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="upload-page">
      <div className="page-heading">
        <div>
          <h1>Upload Research Paper</h1>
          <p>Upload a PDF and let ReproLab AI analyze its research methodology and reproducibility.</p>
        </div>
      </div>

      <div className="upload-card">
        <div className="upload-icon">
          <FileUp size={32} />
        </div>

        <h2>Upload your research paper</h2>
        <p>Choose a PDF document to generate a research analysis report.</p>

        <label className="upload-dropzone">
          <FileText size={32} />
          <strong>{file ? file.name : "Choose a PDF file"}</strong>
          <span>{file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB` : "PDF files up to 10 MB"}</span>
          <input
            type="file"
            accept=".pdf,application/pdf"
            onChange={handleFileChange}
            disabled={loading}
            hidden
          />
        </label>

        {file && (
          <div className="selected-file">
            <FileText size={20} />
            <span>{file.name}</span>
            <button
              type="button"
              onClick={() => {
                setFile(null);
                setReport(null);
                setError("");
              }}
              disabled={loading}
              aria-label="Remove selected file"
            >
              <X size={18} />
            </button>
          </div>
        )}

        {loading && (
          <div className="upload-progress">
            <div className="progress-label">
              <span>Uploading PDF...</span>
              <span>{progress}%</span>
            </div>
            <div className="progress-track">
              <div className="progress-fill" style={{ width: `${progress}%` }} />
            </div>
            <p>Once uploaded, the backend will process and analyze your paper.</p>
          </div>
        )}

        {error && (
          <div className="upload-error">
            <AlertCircle size={18} />
            <span>{error}</span>
          </div>
        )}

        <button
          className="upload-button"
          onClick={handleUpload}
          disabled={!file || loading}
        >
          {loading ? (
            <>
              <LoaderCircle className="spin" size={19} />
              Analyzing Paper...
            </>
          ) : (
            <>
              <FileUp size={19} />
              Generate Research Report
            </>
          )}
        </button>

        {report && (
          <div className="upload-success">
            <CheckCircle size={20} />
            <div>
              <strong>Research report generated successfully!</strong>
              <p>Your backend has returned the analysis.</p>
            </div>
          </div>
        )}
      </div>

      {report && (
        <ResearchReport report={report} />
      )}
    </div>
  );
}
