import React, { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { interviewsAPI } from "../../services/api";
import { Plus, Phone, RefreshCw } from "lucide-react";

const STATUS_STYLES = {
  pending: "bg-yellow-100 text-yellow-700",
  in_progress: "bg-blue-100 text-blue-700",
  completed: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
};

export default function InterviewList() {
  const [interviews, setInterviews] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchInterviews = () => {
    setLoading(true);
    interviewsAPI
      .list()
      .then((res) => setInterviews(res.data.results || res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchInterviews();
    const interval = setInterval(fetchInterviews, 5000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Interviews</h1>
          <p className="text-gray-500">Track AI-powered candidate interviews</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={fetchInterviews}
            className="flex items-center gap-2 bg-white border px-4 py-2 rounded-lg hover:bg-gray-50"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
          <Link
            to="/interviews/new"
            className="flex items-center gap-2 bg-indigo-600 text-white px-4 py-2 rounded-lg hover:bg-indigo-700"
          >
            <Plus className="w-4 h-4" /> New Interview
          </Link>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
        </div>
      ) : interviews.length === 0 ? (
        <div className="text-center py-12 text-gray-500">
          <Phone className="w-12 h-12 mx-auto mb-3 opacity-50" />
          <p>No interviews yet</p>
          <Link
            to="/interviews/new"
            className="text-indigo-600 hover:text-indigo-800 mt-2 inline-block"
          >
            Start your first interview
          </Link>
        </div>
      ) : (
        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-5 py-3 text-sm font-medium text-gray-500">
                  Candidate
                </th>
                <th className="text-left px-5 py-3 text-sm font-medium text-gray-500">
                  Phone
                </th>
                <th className="text-left px-5 py-3 text-sm font-medium text-gray-500">
                  Status
                </th>
                <th className="text-left px-5 py-3 text-sm font-medium text-gray-500">
                  Score
                </th>
                <th className="text-left px-5 py-3 text-sm font-medium text-gray-500">
                  Date
                </th>
                <th className="text-right px-5 py-3 text-sm font-medium text-gray-500">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {interviews.map((iv) => (
                <tr key={iv.id} className="hover:bg-gray-50">
                  <td className="px-5 py-3 font-medium text-gray-900">
                    {iv.candidate_name || "Unknown"}
                  </td>
                  <td className="px-5 py-3 text-gray-600">
                    {iv.candidate_phone}
                  </td>
                  <td className="px-5 py-3">
                    <span
                      className={`px-2 py-1 rounded-full text-xs font-semibold ${
                        STATUS_STYLES[iv.status]
                      }`}
                    >
                      {iv.status.replace("_", " ")}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    {iv.score != null ? (
                      <span
                        className={`font-semibold ${
                          iv.score >= 80
                            ? "text-green-600"
                            : iv.score >= 60
                            ? "text-blue-600"
                            : iv.score >= 40
                            ? "text-yellow-600"
                            : "text-red-600"
                        }`}
                      >
                        {iv.score}
                      </span>
                    ) : (
                      <span className="text-gray-400">—</span>
                    )}
                  </td>
                  <td className="px-5 py-3 text-sm text-gray-500">
                    {new Date(iv.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <Link
                      to={`/interviews/${iv.id}`}
                      className="text-indigo-600 hover:text-indigo-800 text-sm font-medium"
                    >
                      View Details
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
