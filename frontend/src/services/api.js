import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.REACT_APP_API_URL || "/api",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

const PUBLIC_ENDPOINTS = ["/auth/login/", "/auth/register/", "/auth/refresh/"];

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const isPublic = PUBLIC_ENDPOINTS.some((ep) =>
      error.config?.url?.includes(ep)
    );
    if (error.response?.status === 401 && !isPublic) {
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const res = await axios.post(
            `${api.defaults.baseURL}/auth/refresh/`,
            { refresh }
          );
          localStorage.setItem("access_token", res.data.access);
          error.config.headers.Authorization = `Bearer ${res.data.access}`;
          return api(error.config);
        } catch {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          window.location.href = "/login";
        }
      } else {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export default api;

export const authAPI = {
  login: (username, password) =>
    api.post("/auth/login/", { username, password }),
  register: (data) => api.post("/auth/register/", data),
  me: () => api.get("/auth/me/"),
};

export const candidatesAPI = {
  list: (params) => api.get("/candidates/", { params }),
  create: (data) => api.post("/candidates/", data),
  retrieve: (id) => api.get(`/candidates/${id}/`),
  update: (id, data) => api.patch(`/candidates/${id}/`, data),
  delete: (id) => api.delete(`/candidates/${id}/`),
};

export const interviewsAPI = {
  list: (params) => api.get("/interviews/", { params }),
  retrieve: (id) => api.get(`/interviews/${id}/`),
  start: (data) => api.post("/interviews/start/", data),
  retry: (id) => api.post(`/interviews/${id}/retry/`),
};

export const dashboardAPI = {
  stats: () => api.get("/dashboard/stats/"),
  leaderboard: () => api.get("/dashboard/leaderboard/"),
};
