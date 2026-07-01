import React from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Layout from "./components/Layout/Layout";
import Dashboard from "./components/Dashboard/Dashboard";
import CandidateList from "./components/Candidates/CandidateList";
import InterviewList from "./components/Interview/InterviewList";
import InterviewDetail from "./components/Interview/InterviewDetail";
import NewInterview from "./components/Interview/NewInterview";
import Login from "./components/Layout/Login";
import { AuthProvider, useAuth } from "./services/auth";

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600" />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Navigate to="/dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="candidates" element={<CandidateList />} />
          <Route path="interviews" element={<InterviewList />} />
          <Route path="interviews/new" element={<NewInterview />} />
          <Route path="interviews/:id" element={<InterviewDetail />} />
        </Route>
      </Routes>
    </AuthProvider>
  );
}
