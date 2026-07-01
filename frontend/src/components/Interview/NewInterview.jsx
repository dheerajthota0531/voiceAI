import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { candidatesAPI, interviewsAPI } from "../../services/api";

export default function NewInterview() {
  const navigate = useNavigate();
  const [candidates, setCandidates] = useState([]);
  const [form, setForm] = useState({
    candidate_id: "",
    candidate_name: "",
    candidate_phone: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    candidatesAPI.list().then((res) => {
      setCandidates(res.data.results || res.data);
    }).catch(console.error);
  }, []);

  const handleCandidateSelect = (e) => {
    const id = e.target.value;
    setForm({ ...form, candidate_id: id, candidate_name: "", candidate_phone: "" });
    if (id) {
      const c = candidates.find((c) => c.id === parseInt(id));
      if (c) {
        setForm({ ...form, candidate_id: parseInt(id), candidate_name: c.name, candidate_phone: c.phone });
      }
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.candidate_phone) {
      setError("Phone number is required");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await interviewsAPI.start({
        candidate_id: form.candidate_id || null,
        candidate_name: form.candidate_name,
        candidate_phone: form.candidate_phone,
      });
      navigate(`/interviews/${res.data.id}`);
    } catch (err) {
      setError("Failed to start interview. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">New Interview</h1>
        <p className="text-gray-500">
          Start an AI-powered interview in Hindi
        </p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl shadow-sm p-6 space-y-5">
        {error && (
          <div className="bg-red-50 text-red-600 px-4 py-3 rounded-lg text-sm">
            {error}
          </div>
        )}

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Select Existing Candidate (optional)
          </label>
          <select
            value={form.candidate_id}
            onChange={handleCandidateSelect}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
          >
            <option value="">— New Candidate —</option>
            {candidates.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name || "Unknown"} — {c.phone}
              </option>
            ))}
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Candidate Name
            </label>
            <input
              type="text"
              value={form.candidate_name}
              onChange={(e) =>
                setForm({ ...form, candidate_name: e.target.value })
              }
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
              placeholder="Enter name"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Phone Number *
            </label>
            <input
              type="text"
              value={form.candidate_phone}
              onChange={(e) =>
                setForm({ ...form, candidate_phone: e.target.value })
              }
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
              placeholder="+91 XXXXX XXXXX"
              required
            />
          </div>
        </div>

        <div className="bg-indigo-50 rounded-lg p-4">
          <p className="text-sm text-indigo-700 font-medium">About this interview</p>
          <p className="text-sm text-indigo-600 mt-1">
            The AI will call the candidate and ask in Hindi about their work
            experience, last working date, current CTC, and expected CTC.
            Results will be scored and ranked automatically.
          </p>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full bg-indigo-600 text-white py-2 px-4 rounded-lg hover:bg-indigo-700 disabled:opacity-50"
        >
          {loading ? "Starting Interview..." : "Start Interview"}
        </button>
      </form>
    </div>
  );
}
