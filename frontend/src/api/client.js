/*
 * api/client.js — Axios instance pre-configured for the backend.
 *
 * Every API call in the app imports this instance instead of bare axios,
 * so the base URL and any future interceptors are defined in one place.
 */

import axios from "axios";

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000", // FastAPI dev server
  timeout: 30000,                  // 30 s — generous for ML inference
  headers: {
    "Content-Type": "application/json",
  },
});

// Interceptor for user-friendly network and connection errors
API.interceptors.response.use(
  (response) => response,
  (error) => {
    if (!error.response) {
      // Network error or server offline
      const customError = new Error(
        "Backend unreachable. Please verify that the backend server is running."
      );
      customError.isNetworkError = true;
      customError.originalError = error;
      return Promise.reject(customError);
    }
    return Promise.reject(error);
  }
);

export default API;
