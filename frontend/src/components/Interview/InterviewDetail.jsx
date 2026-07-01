import React, { useState, useEffect, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import { interviewsAPI } from "../../services/api";
import {
  ArrowLeft,
  RefreshCw,
  MessageSquare,
  Bot,
  User,
  Award,
  Phone,
} from "lucide-react";

export default function InterviewDetail() {
  const { id } = useParams();
  const [interview, setInterview] = useState(null);
  const [loading, setLoading] = useState(true);
  const ws = useRef(null);
  const [wsMessages, setWsMessages] = useState([]);

  const fetchInterview = () => {
    setLoading(true);
    interviewsAPI
      .retrieve(id)
      .then((res) => setInterview(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchInterview();
  }, [id]);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    const wsUrl =
      import.meta.env.REACT_APP_WS_URL ||
      `ws://localhost:8001/ws/interview/${id}/`;
    ws.current = new WebSocket(`${wsUrl}?token=${token}`);

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "interview_update") {
        setInterview((prev) => ({ ...prev, ...data.data }));
      } else if (
        data.type === "ai_message" ||
        data.type === "candidate_message"
      ) {
        setWsMessages((prev) => [...prev, data]);
      } else if (data.type === "interview_complete") {
        setInterview((prev) => ({
          ...prev,
          score: data.score,
          score_breakdown: data.score_breakdown,
          extracted_data: data.extracted_data,
          status: "completed",
        }));
      }
    };

    return () => {
      if (ws.current) ws.current.close();
    };
  }, [id]);

  const handleRetry = async () => {
    try {
      const res = await interviewsAPI.retry(id);
      setInterview(res.data);
      setWsMessages([]);
    } catch (err) {
      console.error(err);
    }
  };

  if (loading && !interview) {
    return (
      <div className="flex justify-center py-12">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }

  if (!interview) {
    return (
      <div className="text-center py-12 text-gray-500">
        Interview not found
      </div>
    );
  }

  const allMessages = [
    ...(interview.messages || []),
    ...wsMessages.filter(
      (m) =>
        !interview.messages?.some(
          (im) => im.content === m.content && im.role === m.role
        )
    ),
  ];

  const extracted = interview.extracted_data || {};

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <Link
            to="/interviews"
            className="text-gray-500 hover:text-gray-700"
          >
            <ArrowLeft className="w-5 h-5" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {interview.candidate_name || "Interview"} 
            </h1>
            <p className="text-gray-500">{interview.candidate_phone}</p>
          </div>
        </div>
        <div className="flex gap-2">
          <button
            onClick={fetchInterview}
            className="flex items-center gap-2 bg-white border px-3 py-2 rounded-lg hover:bg-gray-50"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
          {interview.status === "completed" && (
            <button
              onClick={handleRetry}
              className="flex items-center gap-2 bg-indigo-600 text-white px-3 py-2 rounded-lg hover:bg-indigo-700"
            >
              <Phone className="w-4 h-4" /> Re-run
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          {interview.status === "in_progress" && (
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 flex items-center gap-3">
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-blue-600" />
              <p className="text-blue-700 text-sm">
                Interview in progress... The AI is conducting the interview in Hindi.
              </p>
            </div>
          )}

          {interview.status === "pending" && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-center gap-3">
              <Phone className="w-5 h-5 text-yellow-600" />
              <p className="text-yellow-700 text-sm">
                Interview is queued. It will start shortly...
              </p>
            </div>
          )}

          {allMessages.length > 0 && (
            <div className="bg-white rounded-xl shadow-sm p-5">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <MessageSquare className="w-5 h-5" /> Conversation
              </h2>
              <div className="space-y-4">
                {allMessages.map((msg, idx) => (
                  <div
                    key={idx}
                    className={`flex gap-3 ${
                      msg.role === "ai" ? "" : "flex-row-reverse"
                    }`}
                  >
                    <div
                      className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
                        msg.role === "ai"
                          ? "bg-indigo-100 text-indigo-600"
                          : "bg-green-100 text-green-600"
                      }`}
                    >
                      {msg.role === "ai" ? (
                        <Bot className="w-4 h-4" />
                      ) : (
                        <User className="w-4 h-4" />
                      )}
                    </div>
                    <div
                      className={`max-w-[80%] px-4 py-2 rounded-lg ${
                        msg.role === "ai"
                          ? "bg-indigo-50 text-gray-800"
                          : "bg-gray-100 text-gray-800"
                      }`}
                    >
                      <p className="text-xs font-medium text-gray-500 mb-1">
                        {msg.role === "ai" ? "AI (Hindi)" : "Candidate"}
                      </p>
                      <p>{msg.content}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="space-y-6">
          {interview.score != null && (
            <div className="bg-white rounded-xl shadow-sm p-5 text-center">
              <Award className="w-8 h-8 mx-auto mb-2 text-indigo-600" />
              <p className="text-sm text-gray-500">Overall Score</p>
              <p
                className={`text-4xl font-bold mt-1 ${
                  interview.score >= 80
                    ? "text-green-600"
                    : interview.score >= 60
                    ? "text-blue-600"
                    : interview.score >= 40
                    ? "text-yellow-600"
                    : "text-red-600"
                }`}
              >
                {interview.score}
              </p>
              <div className="w-full bg-gray-200 rounded-full h-2 mt-3">
                <div
                  className={`h-2 rounded-full ${
                    interview.score >= 80
                      ? "bg-green-500"
                      : interview.score >= 60
                      ? "bg-blue-500"
                      : interview.score >= 40
                      ? "bg-yellow-500"
                      : "bg-red-500"
                  }`}
                  style={{ width: `${interview.score}%` }}
                />
              </div>
            </div>
          )}

          {Object.keys(extracted).length > 0 && (
            <div className="bg-white rounded-xl shadow-sm p-5">
              <h3 className="font-semibold text-gray-900 mb-3">
                Extracted Details
              </h3>
              <div className="space-y-2">
                {extracted.name && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Name</span>
                    <span className="font-medium">{extracted.name}</span>
                  </div>
                )}
                {extracted.work_experience_years != null && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Experience</span>
                    <span className="font-medium">
                      {extracted.work_experience_years} years
                    </span>
                  </div>
                )}
                {extracted.last_working_date && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Last Working</span>
                    <span className="font-medium">
                      {extracted.last_working_date}
                    </span>
                  </div>
                )}
                {extracted.current_ctc != null && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Current CTC</span>
                    <span className="font-medium">
                      ₹{extracted.current_ctc} LPA
                    </span>
                  </div>
                )}
                {extracted.expected_ctc != null && (
                  <div className="flex justify-between text-sm">
                    <span className="text-gray-500">Expected CTC</span>
                    <span className="font-medium">
                      ₹{extracted.expected_ctc} LPA
                    </span>
                  </div>
                )}
              </div>
            </div>
          )}

          {interview.score_breakdown &&
            Object.keys(interview.score_breakdown).length > 0 && (
              <div className="bg-white rounded-xl shadow-sm p-5">
                <h3 className="font-semibold text-gray-900 mb-3">
                  Score Breakdown
                </h3>
                <div className="space-y-3">
                  {Object.entries(interview.score_breakdown).map(
                    ([key, scores]) => (
                      <div key={key}>
                        <p className="text-xs text-gray-500 mb-1">
                          {key.replace("_", " ")}
                        </p>
                        <div className="space-y-1">
                          {Object.entries(scores).map(([k, v]) => (
                            <div
                              key={k}
                              className="flex justify-between text-sm"
                            >
                              <span className="text-gray-500 capitalize">
                                {k}
                              </span>
                              <span
                                className={`font-medium ${
                                  v >= 70
                                    ? "text-green-600"
                                    : v >= 50
                                    ? "text-yellow-600"
                                    : "text-red-600"
                                }`}
                              >
                                {v}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )
                  )}
                </div>
              </div>
            )}
        </div>
      </div>
    </div>
  );
}
