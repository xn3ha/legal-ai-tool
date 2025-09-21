import React, { useState } from "react";
import "./App.css";

const API_BASE_URL = "http://localhost:5000/api";

const LANGUAGES = [
  { code: "en", name: "English" },
  { code: "hi", name: "Hindi" },
  { code: "bn", name: "Bengali" },
  { code: "ta", name: "Tamil" },
  { code: "te", name: "Telugu" },
  { code: "ml", name: "Malayalam" },
  { code: "kn", name: "Kannada" },
  { code: "mr", name: "Marathi" },
  { code: "gu", name: "Gujarati" },
  { code: "pa", name: "Punjabi" },
  { code: "ur", name: "Urdu" },
  { code: "as", name: "Assamese" },
  { code: "or", name: "Odia" },
  { code: "sd", name: "Sindhi" },
  { code: "sa", name: "Sanskrit" },
  { code: "kok", name: "Konkani" },
  { code: "ne", name: "Nepali" },
  { code: "zh-CN", name: "Chinese" },
  { code: "ja", name: "Japanese" },
  { code: "ar", name: "Arabic" },
  { code: "es", name: "Spanish" },
  { code: "fr", name: "French" },
  { code: "de", name: "German" }
];

function App() {
  const [fileName, setFileName] = useState("");
  const [fileText, setFileText] = useState("");
  const [summary, setSummary] = useState("");
  const [translatedSummary, setTranslatedSummary] = useState("");
  const [language, setLanguage] = useState("en");
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [loadingTranslation, setLoadingTranslation] = useState(false);

  // File Upload
  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setFileName(file.name);

    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_BASE_URL}/upload`, {
        method: "POST",
        body: formData,
      });
      const result = await response.json();
      if (result.success) {
        setFileText(result.text);
        setSummary("");
        setTranslatedSummary("");
      } else {
        setFileText("Error: " + result.error);
      }
    } catch (error) {
      setFileText("Error uploading file: " + error.message);
    }
  };

  // Generate Summary
  const generateSummary = async () => {
    if (!fileText || fileText.startsWith("Error")) {
      alert("Upload a valid file first!");
      return;
    }
    try {
      setLoadingSummary(true);
      const response = await fetch(`${API_BASE_URL}/summarize`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: fileText }),
      });
      const result = await response.json();
      setLoadingSummary(false);
      if (result.success) {
        setSummary(result.summary);
        setTranslatedSummary("");
      } else {
        alert("Error generating summary: " + result.error);
      }
    } catch (error) {
      setLoadingSummary(false);
      alert("Error: " + error.message);
    }
  };

  // Translate Summary
  const translateSummary = async () => {
    if (!summary) {
      alert("Generate summary before translating!");
      return;
    }
    try {
      setLoadingTranslation(true);
      const response = await fetch(`${API_BASE_URL}/translate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: summary, language }),
      });
      const result = await response.json();
      setLoadingTranslation(false);
      if (result.success) {
        setTranslatedSummary(result.translated_text);
      } else {
        alert("Error translating: " + result.error);
      }
    } catch (error) {
      setLoadingTranslation(false);
      alert("Error: " + error.message);
    }
  };

  // Read Aloud
  const readAloud = (isTranslation = false) => {
    const text = isTranslation ? translatedSummary : summary;
    if (!text) return;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = isTranslation ? language : "en-US";
    window.speechSynthesis.speak(utterance);
  };

  // Copy to Clipboard
  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    alert("Copied to clipboard!");
  };

  return (
    <div className="App">
      <div className="container">
        <h1>📑 Legal Doc Simplifier</h1>

        {/* File Upload */}
        <div className="section">
          <input type="file" onChange={handleFileChange} />
          {fileName && <p>Uploaded: {fileName}</p>}
        </div>

        {/* Actions */}
        <div className="section">
          <button onClick={generateSummary} disabled={!fileText}>
            {loadingSummary ? "Generating..." : "Generate Summary"}
          </button>

          <select value={language} onChange={(e) => setLanguage(e.target.value)}>
            {LANGUAGES.map((lang) => (
              <option key={lang.code} value={lang.code}>{lang.name}</option>
            ))}
          </select>

          <button onClick={translateSummary} disabled={!summary}>
            {loadingTranslation ? "Translating..." : "Translate"}
          </button>
        </div>

        {/* Extracted Text */}
        {fileText && (
          <div className="section">
            <h2>📂 Extracted Text</h2>
            <textarea value={fileText} readOnly rows={6}></textarea>
          </div>
        )}

        {/* Summary */}
        <div className="section">
          <h2>📝 Summary</h2>
          <textarea value={summary} readOnly rows={4}></textarea>
          <div className="button-group">
            <button onClick={() => readAloud(false)} disabled={!summary}>🔊 Read</button>
            <button onClick={() => copyToClipboard(summary)} disabled={!summary}>📋 Copy</button>
          </div>
        </div>

        {/* Translated Summary */}
        <div className="section">
          <h2>🌍 Translated Summary ({LANGUAGES.find(l => l.code === language)?.name})</h2>
          <textarea value={translatedSummary} readOnly rows={4}></textarea>
          <div className="button-group">
            <button onClick={() => readAloud(true)} disabled={!translatedSummary}>🔊 Read</button>
            <button onClick={() => copyToClipboard(translatedSummary)} disabled={!translatedSummary}>📋 Copy</button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
