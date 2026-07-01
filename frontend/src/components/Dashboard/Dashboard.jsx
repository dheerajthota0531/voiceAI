import React, { useState, useEffect } from "react";
import { dashboardAPI } from "../../services/api";
import {
  Phone,
  CheckCircle,
  Clock,
  Users,
  TrendingUp,
  BarChart3,
} from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";

const SCORE_COLORS = {
  excellent: "#22c55e",
  good: "#3b82f6",
  average: "#f59e0b",
  poor: "#ef4444",
};

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dashboardAPI
      .stats()
      .then((res) => setStats(res.data))
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="text-center py-12 text-gray-500">
        Unable to load dashboard data.
      </div>
    );
  }

  const statCards = [
    {
      label: "Total Interviews",
      value: stats.total_interviews,
      icon: Phone,
      color: "bg-blue-500",
    },
    {
      label: "Completed",
      value: stats.completed_interviews,
      icon: CheckCircle,
      color: "bg-green-500",
    },
    {
      label: "In Progress",
      value: stats.in_progress_interviews,
      icon: Clock,
      color: "bg-yellow-500",
    },
    {
      label: "Candidates",
      value: stats.total_candidates,
      icon: Users,
      color: "bg-purple-500",
    },
  ];

  const pieData = [
    { name: "Excellent (80+)", value: stats.score_distribution.excellent, color: SCORE_COLORS.excellent },
    { name: "Good (60-80)", value: stats.score_distribution.good, color: SCORE_COLORS.good },
    { name: "Average (40-60)", value: stats.score_distribution.average, color: SCORE_COLORS.average },
    { name: "Poor (<40)", value: stats.score_distribution.poor, color: SCORE_COLORS.poor },
  ].filter((d) => d.value > 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500">
          Average Score: {stats.average_score} | Weekly Interviews:{" "}
          {stats.weekly_interviews}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card) => (
          <div key={card.label} className="bg-white rounded-xl shadow-sm p-5">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-500">{card.label}</p>
                <p className="text-3xl font-bold text-gray-900 mt-1">
                  {card.value}
                </p>
              </div>
              <div className={`${card.color} p-3 rounded-lg`}>
                <card.icon className="w-6 h-6 text-white" />
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {stats.recent_interviews?.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm p-5">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Recent Interviews
            </h2>
            <div className="space-y-3">
              {stats.recent_interviews.map((iv) => (
                <div
                  key={iv.id}
                  className="flex items-center justify-between py-2 border-b last:border-0"
                >
                  <div>
                    <p className="font-medium text-gray-900">
                      {iv.candidate_name || "Unknown"}
                    </p>
                    <p className="text-xs text-gray-500">
                      {new Date(iv.completed_at).toLocaleDateString()}
                    </p>
                  </div>
                  <span
                    className={`px-2 py-1 rounded-full text-xs font-semibold ${
                      iv.score >= 80
                        ? "bg-green-100 text-green-700"
                        : iv.score >= 60
                        ? "bg-blue-100 text-blue-700"
                        : iv.score >= 40
                        ? "bg-yellow-100 text-yellow-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {iv.score}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {pieData.length > 0 && (
          <div className="bg-white rounded-xl shadow-sm p-5">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">
              Score Distribution
            </h2>
            <ResponsiveContainer width="100%" height={250}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {pieData.map((entry, idx) => (
                    <Cell key={idx} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex flex-wrap gap-3 mt-2 justify-center">
              {pieData.map((entry) => (
                <div key={entry.name} className="flex items-center gap-1 text-sm">
                  <div
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: entry.color }}
                  />
                  <span className="text-gray-600">{entry.name}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
