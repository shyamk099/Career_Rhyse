"use client";

import { useState } from "react";
import Link from "next/link";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface SkillBreakdown {
  matched: string[];
  missing: string[];
  pct?: number;
}

interface Category {
  score: number;
  checks: Record<string, any>;
}

interface ATSResult {
  overall_score: number;
  rating: string;
  scored_against?: {
    jd_title?: string;
    company?: string;
  };
  score_version?: string;
  categories?: {
    content?: Category;
    skills?: Category;
    format?: Category;
    sections?: Category;
    style?: Category;
  };
  disclaimer?: string;
  ats_compatibility?: {
    score: number;
    structural_score: number;
    structural_issues: string[];
    structural_checks: Record<string, boolean>;
    keyword_alignment: {
      keywords_found: string[];
      keywords_missing: string[];
      keyword_match_pct: number;
      hard_skills: SkillBreakdown;
      soft_skills: SkillBreakdown;
      title_match_pct: number;
      education_match_pct: number;
    };
  };
  content_quality?: {
    score: number;
    quantified_bullets: string;
    weak_bullets: string[];
    grammar_issues: string[];
    flags: {
      gaps: string[];
      date_issues: string[];
      buzzword_stuffing: boolean;
    };
  };
  recommendations: string[];
}

export default function ATSScorePage() {
  const [mode, setMode] = useState<"only" | "jd">("jd");
  const [resumeFile, setResumeFile] = useState<File | null>(null);
  const [resumeText, setResumeText] = useState("");
  const [jdText, setJdText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ATSResult | null>(null);
  const [error, setError] = useState("");
  const [expandedCategories, setExpandedCategories] = useState<Record<string, boolean>>({
    content: true,
    skills: true,
    format: false,
    sections: false,
    style: false
  });

  const toggleCategory = (catKey: string) => {
    setExpandedCategories((prev) => ({ ...prev, [catKey]: !prev[catKey] }));
  };

  const handleSubmit = async () => {
    if (!resumeFile && !resumeText.trim()) {
      setError("Please upload a resume file or paste your resume text.");
      return;
    }
    if (mode === "jd" && !jdText.trim()) {
      setError("Please paste the target job description.");
      return;
    }

    setLoading(true);
    setError("");
    setResult(null);

    const formData = new FormData();
    if (resumeFile) {
      formData.append("resume_file", resumeFile);
    } else {
      formData.append("resume_text", resumeText);
    }

    if (mode === "jd" && jdText.trim()) {
      formData.append("jd_text", jdText);
    }

    try {
      const response = await fetch(`${API}/api/ats-score`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Calculation failed.");
      }

      const data = await response.json();
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Something went wrong. Please check if the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setResumeFile(file);
      setResumeText("");
      setError("");
    }
  };

  const clearFile = () => {
    setResumeFile(null);
  };

  const scoreColor = (score: number) => {
    if (score >= 80) return "#10b981"; // Green
    if (score >= 60) return "#f59e0b"; // Amber
    return "#f43f5e"; // Rose
  };

  const categoryMeta: Record<string, { label: string; icon: string; description: string }> = {
    content: { label: "Content Impact", icon: "📊", description: "Measurable metrics, strong action verbs, and spelling/grammar checks." },
    skills: { label: "Skills Alignment", icon: "🔑", description: "Hard skills, soft skills, and missing keyword coverage from JD." },
    format: { label: "Format & Structure", icon: "📄", description: "Date formatting, estimated page length, bullet point density, and file extension." },
    sections: { label: "Essential Sections", icon: "📋", description: "Presence of Contact, Work Experience, Education, and Technical Skills headers." },
    style: { label: "Style & Voice", icon: "✨", description: "Voice match with JD tone, absence of buzzwords/clichés, and phrase repetition." }
  };

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-primary)", position: "relative", overflow: "hidden" }}>
      {/* Background Orbs */}
      <div className="orb orb-1" style={{ top: "-200px", left: "-200px" }} />
      <div className="orb orb-2" style={{ bottom: "10%", right: "-100px" }} />

      {/* Navigation */}
      <nav className="nav-blur" style={{ position: "fixed", top: 0, left: 0, right: 0, zIndex: 100, padding: "0 32px" }}>
        <div style={{ maxWidth: 1100, margin: "0 auto", display: "flex", alignItems: "center", justifyContent: "space-between", height: 60 }}>
          <Link href="/" style={{ display: "flex", alignItems: "center", gap: 8, textDecoration: "none" }}>
            <div style={{ width: 32, height: 32, borderRadius: 9, background: "linear-gradient(135deg,#6366f1,#06b6d4)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 16 }}>⚡</div>
            <span style={{ fontFamily: "var(--font-space)", fontWeight: 700, color: "var(--text-primary)" }}>Career<span className="gradient-text">Copilot</span></span>
          </Link>
          <div style={{ display: "flex", gap: 8 }}>
            <Link href="/analyze">
              <button className="btn-secondary" style={{ padding: "8px 18px", fontSize: "0.83rem" }}>← Back to Analyze</button>
            </Link>
          </div>
        </div>
      </nav>

      {/* Main Container */}
      <div style={{ paddingTop: 100, maxWidth: 1000, margin: "0 auto", padding: "100px 24px 80px" }}>
        <div style={{ textAlign: "center", marginBottom: 40 }}>
          <h1 style={{ fontSize: "clamp(2.2rem, 5vw, 3.2rem)", fontWeight: 800, marginBottom: 12 }}>
            ⚡ ATS <span className="gradient-text">Resume Matcher</span>
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "1.05rem", maxWidth: 600, margin: "0 auto" }}>
            Comprehensive 5-category evaluation (Content, Skills, Format, Sections, Style) inspired by Cake.me & Jobscan.
          </p>
        </div>

        {/* Mode Selector Toggle */}
        <div style={{ display: "flex", justifyContent: "center", gap: 12, marginBottom: 30 }}>
          <button
            onClick={() => { setMode("jd"); setResult(null); }}
            className={mode === "jd" ? "btn-primary" : "btn-secondary"}
            style={{ padding: "10px 24px", borderRadius: 30 }}
          >
            🔍 Resume + Job Description Match
          </button>
          <button
            onClick={() => { setMode("only"); setResult(null); }}
            className={mode === "only" ? "btn-primary" : "btn-secondary"}
            style={{ padding: "10px 24px", borderRadius: 30 }}
          >
            📄 Resume-Only Health Check
          </button>
        </div>

        {/* Input Interface */}
        {!result && (
          <div className="glass-card" style={{ padding: 32, display: "flex", flexDirection: "column", gap: 24 }}>
            <div style={{ display: "grid", gridTemplateColumns: mode === "jd" ? "1fr 1fr" : "1fr", gap: 24 }}>
              {/* Resume Input */}
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <label style={{ fontWeight: 600, fontSize: "0.95rem" }}>Your Resume</label>
                  <label className="btn-secondary" style={{ padding: "6px 12px", fontSize: "0.78rem", cursor: "pointer", borderRadius: 8 }}>
                    📂 Upload PDF/DOCX
                    <input type="file" accept=".pdf,.docx" onChange={handleFileChange} style={{ display: "none" }} />
                  </label>
                </div>
                
                {resumeFile ? (
                  <div style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    padding: "16px",
                    background: "rgba(99,102,241,0.08)",
                    border: "1px dashed var(--accent-indigo)",
                    borderRadius: 12,
                    minHeight: 260
                  }}>
                    <div>
                      <div style={{ fontWeight: 700, fontSize: "1rem", color: "var(--text-primary)" }}>📄 {resumeFile.name}</div>
                      <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: 4 }}>
                        {(resumeFile.size / 1024).toFixed(1)} KB · File ready for ATS scanning
                      </div>
                    </div>
                    <button onClick={clearFile} className="btn-secondary" style={{ padding: "6px 12px", fontSize: "0.78rem" }}>
                      Clear
                    </button>
                  </div>
                ) : (
                  <textarea
                    className="input-glass"
                    placeholder="Paste raw resume text here, or use the upload button above..."
                    value={resumeText}
                    onChange={(e) => setResumeText(e.target.value)}
                    style={{ minHeight: 260, resize: "vertical", lineHeight: 1.6 }}
                  />
                )}
              </div>

              {/* JD Input (Conditional) */}
              {mode === "jd" && (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  <label style={{ fontWeight: 600, fontSize: "0.95rem" }}>Target Job Description</label>
                  <textarea
                    className="input-glass"
                    placeholder="Paste the target job description here..."
                    value={jdText}
                    onChange={(e) => setJdText(e.target.value)}
                    style={{ minHeight: 260, resize: "vertical", lineHeight: 1.6 }}
                  />
                </div>
              )}
            </div>

            {error && (
              <div style={{ padding: "12px 16px", borderRadius: 12, background: "rgba(244,63,94,0.1)", border: "1px solid rgba(244,63,94,0.25)", color: "#fb7185", fontSize: "0.88rem" }}>
                ⚠️ {error}
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "center" }}>
              <button onClick={handleSubmit} disabled={loading} className="btn-primary" style={{ padding: "16px 60px", fontSize: "1.05rem" }}>
                {loading ? "Calculating ATS Metrics..." : "⚡ Run ATS Analysis"}
              </button>
            </div>
          </div>
        )}

        {/* Results Dashboard */}
        {result && (
          <div className="animate-fade-in" style={{ display: "flex", flexDirection: "column", gap: 32 }}>
            <button onClick={() => setResult(null)} className="btn-secondary" style={{ alignSelf: "flex-start", padding: "8px 16px", fontSize: "0.85rem" }}>
              ← Reset & Analyze Another
            </button>

            {/* Score Summary Header Card */}
            <div className="glass-card glow-indigo" style={{ padding: 32, display: "grid", gridTemplateColumns: "auto 1fr", gap: 32, alignItems: "center" }}>
              <div style={{ position: "relative", width: 140, height: 140 }}>
                <svg width="140" height="140" viewBox="0 0 140 140" style={{ transform: "rotate(-90deg)" }}>
                  <circle cx="70" cy="70" r="58" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="10" />
                  <circle
                    cx="70"
                    cy="70"
                    r="58"
                    fill="none"
                    stroke={scoreColor(result.overall_score)}
                    strokeWidth="10"
                    strokeDasharray={2 * Math.PI * 58}
                    strokeDashoffset={2 * Math.PI * 58 - (result.overall_score / 100) * (2 * Math.PI * 58)}
                    strokeLinecap="round"
                    style={{ transition: "stroke-dashoffset 1s ease" }}
                  />
                </svg>
                <div style={{ position: "absolute", inset: 0, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
                  <span style={{ fontSize: "2rem", fontWeight: 800, color: scoreColor(result.overall_score) }}>{Math.round(result.overall_score)}%</span>
                  <span style={{ fontSize: "0.72rem", color: "var(--text-muted)", textTransform: "uppercase" }}>Score</span>
                </div>
              </div>

              <div>
                <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 8 }}>
                  <span className="chip chip-indigo">{result.rating}</span>
                  {result.scored_against && (
                    <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                      Scored against: <strong>{result.scored_against.jd_title || "Target Role"}</strong> @ <strong>{result.scored_against.company || "Target Employer"}</strong>
                    </span>
                  )}
                </div>
                <h2 style={{ fontSize: "1.8rem", fontWeight: 800, margin: "6px 0 8px" }}>Overall ATS Compatibility</h2>
                <p style={{ color: "var(--text-secondary)", fontSize: "0.92rem", lineHeight: 1.5 }}>
                  {mode === "jd"
                    ? "Evaluated across 5 weighted categories: Content (30%), Skills (30%), Format (20%), Sections (10%), and Style (10%)."
                    : "Evaluated across structural parseability, formatting standards, section completeness, and content quality."}
                </p>
              </div>
            </div>

            {/* 5-Category Display Grid (Cake.me / Jobscan style) */}
            {result.categories && (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                <h3 style={{ fontSize: "1.2rem", fontWeight: 700, margin: "8px 0 4px" }}>📊 5-Category ATS Breakdown</h3>

                {Object.entries(result.categories).map(([key, cat]) => {
                  const meta = categoryMeta[key] || { label: key, icon: "📌", description: "" };
                  const isExpanded = !!expandedCategories[key];
                  const cScore = cat.score ?? 0;

                  return (
                    <div key={key} className="glass-card" style={{ padding: 20, transition: "all 0.2s ease" }}>
                      <div
                        onClick={() => toggleCategory(key)}
                        style={{ display: "flex", alignItems: "center", justifyContent: "space-between", cursor: "pointer" }}
                      >
                        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                          <span style={{ fontSize: "1.4rem" }}>{meta.icon}</span>
                          <div>
                            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                              <h4 style={{ fontSize: "1.05rem", fontWeight: 700 }}>{meta.label}</h4>
                              <span style={{ fontSize: "0.85rem", fontWeight: 800, color: scoreColor(cScore) }}>
                                {cScore}%
                              </span>
                            </div>
                            <p style={{ fontSize: "0.82rem", color: "var(--text-secondary)", marginTop: 2 }}>{meta.description}</p>
                          </div>
                        </div>

                        {/* Progress Bar & Expand Button */}
                        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                          <div style={{ width: 120, height: 8, borderRadius: 4, background: "rgba(255,255,255,0.08)", overflow: "hidden" }}>
                            <div style={{ height: "100%", width: `${cScore}%`, background: scoreColor(cScore), borderRadius: 4, transition: "width 0.6s ease" }} />
                          </div>
                          <span style={{ fontSize: "1rem", color: "var(--text-secondary)", transform: isExpanded ? "rotate(180deg)" : "none", transition: "transform 0.2s" }}>
                            ▼
                          </span>
                        </div>
                      </div>

                      {/* Expandable Sub-checks Detail */}
                      {isExpanded && cat.checks && (
                        <div style={{ marginTop: 18, paddingTop: 16, borderTop: "1px solid var(--border-subtle)", display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                          {Object.entries(cat.checks).map(([checkName, checkVal]) => {
                            const formattedName = checkName.replace(/_/g, " ").replace(/\b\w/g, (l) => l.toUpperCase());
                            let statusText = "Passed";
                            let isSuccess = true;

                            if (typeof checkVal === "boolean") {
                              isSuccess = checkVal;
                              statusText = checkVal ? "Passed" : "Missing / Needs Fix";
                            } else if (checkVal && typeof checkVal === "object") {
                              if ("ok" in checkVal) {
                                isSuccess = !!checkVal.ok;
                                statusText = checkVal.detail || (checkVal.ok ? "Passed" : "Needs Improvement");
                              } else if ("score" in checkVal) {
                                isSuccess = checkVal.score >= 70;
                                statusText = `${checkVal.score}% rating`;
                              } else if ("matched" in checkVal && "missing" in checkVal) {
                                const mCount = checkVal.matched?.length || 0;
                                const missCount = checkVal.missing?.length || 0;
                                isSuccess = missCount === 0;
                                statusText = `${mCount} matched · ${missCount} missing`;
                              } else if ("flagged" in checkVal) {
                                const fCount = checkVal.flagged?.length || 0;
                                isSuccess = fCount === 0;
                                statusText = fCount === 0 ? "Clean (No clichés)" : `Flagged: ${checkVal.flagged.join(", ")}`;
                              }
                            }

                            return (
                              <div key={checkName} style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "8px 12px", background: "rgba(255,255,255,0.03)", borderRadius: 8, fontSize: "0.85rem" }}>
                                <span style={{ color: "var(--text-secondary)" }}>{formattedName}</span>
                                <span style={{ fontWeight: 600, color: isSuccess ? "#10b981" : "#f43f5e" }}>
                                  {isSuccess ? "✓ " : "✗ "} {statusText}
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            {/* Keyword matching detail */}
            {mode === "jd" && result.ats_compatibility?.keyword_alignment && (
              <div className="glass-card" style={{ padding: 24 }}>
                <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: 18 }}>🔑 Keyword Overlap & Sourcing</h3>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
                  <div style={{ borderRight: "1px solid var(--border-subtle)", paddingRight: 20 }}>
                    <h4 style={{ color: "var(--accent-green)", fontSize: "0.9rem", marginBottom: 10, fontWeight: 700 }}>✓ MATCHED KEYWORDS</h4>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                      {result.ats_compatibility.keyword_alignment.keywords_found.length > 0 ? (
                        result.ats_compatibility.keyword_alignment.keywords_found.map((k, index) => (
                          <span key={`${k}-${index}`} className="chip chip-green" style={{ fontSize: "0.75rem" }}>{k}</span>
                        ))
                      ) : (
                        <span style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>No matching keywords detected.</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <h4 style={{ color: "var(--accent-rose)", fontSize: "0.9rem", marginBottom: 10, fontWeight: 700 }}>✗ MISSING KEYWORDS (Click to view gap)</h4>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                      {result.ats_compatibility.keyword_alignment.keywords_missing.length > 0 ? (
                        result.ats_compatibility.keyword_alignment.keywords_missing.map((k, index) => (
                          <span key={`${k}-${index}`} className="chip chip-rose" style={{ fontSize: "0.75rem", cursor: "pointer" }} title="Click to view gap recommendation">
                            {k}
                          </span>
                        ))
                      ) : (
                        <span style={{ color: "var(--accent-green)", fontSize: "0.85rem" }}>Perfect keyword alignment!</span>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Recommendations / Priority Fixes */}
            <div className="glass-card" style={{ padding: 24 }}>
              <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: 16 }}>📋 Top Recommended Fixes to Boost Score</h3>
              <ul style={{ listStyle: "none", padding: 0, display: "flex", flexDirection: "column", gap: 12 }}>
                {result.recommendations && result.recommendations.length > 0 ? (
                  result.recommendations.map((rec, idx) => (
                    <li key={idx} style={{ display: "flex", gap: 12, fontSize: "0.9rem", lineHeight: 1.6, color: "var(--text-secondary)" }}>
                      <span style={{ color: "var(--accent-indigo)" }}>➜</span>
                      <span>{rec}</span>
                    </li>
                  ))
                ) : (
                  <li style={{ color: "var(--accent-green)", fontSize: "0.9rem" }}>🎉 Your resume is optimized and clean! No critical warnings found.</li>
                )}
              </ul>
            </div>

            {/* Standard AI Disclaimer */}
            <div style={{ textAlign: "center", color: "var(--text-muted)", fontSize: "0.82rem", marginTop: 8 }}>
              ⚠️ {result.disclaimer || "AI suggestions can make mistakes. Please review before applying."}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
