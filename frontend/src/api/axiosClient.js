
import axios from "axios";

import {
  getAccessToken,
  clearAccessToken,
  getSessionVersion,
  isTokenExpired,
} from "../utils/tokenManager";

import {
  refreshAccessToken,
} from "./authApi";


// ==========================================================
// AXIOS INSTANCE
// ==========================================================

const axiosClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",

  timeout: 15000,

  headers: {
    "Content-Type": "application/json",
  },
});


// ==========================================================
// REQUEST INTERCEPTOR
// ==========================================================

axiosClient.interceptors.request.use(

  async (config) => {

    // Prevent credentials being sent to arbitrary URLs.
    const base = new URL(
      axiosClient.defaults.baseURL,
      window.location.origin
    );

    const target = new URL(
      axiosClient.getUri(config),
      window.location.origin
    );

    if (target.origin !== base.origin) {
      throw new Error("Untrusted API destination");
    }

    config._sessionVersion = getSessionVersion();

    let token = getAccessToken();

    // Refresh proactively when a token is near expiry.
    if (token && isTokenExpired()) {
      token = await refreshAccessToken();
    }

    if (
      config._sessionVersion !== getSessionVersion()
    ) {
      throw new Error("Authentication session changed");
    }

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    config._sentAccessToken = token;

    return config;
  },

  (error) => Promise.reject(error)
);


// ==========================================================
// RESPONSE INTERCEPTOR
// ==========================================================

axiosClient.interceptors.response.use(

  // Preserve existing API response behavior.
  (response) => {
    if (
      response.config._sessionVersion !==
      getSessionVersion()
    ) {
      return Promise.reject(
        new Error("Authentication session changed")
      );
    }

    return response.data;
  },


  async (error) => {

    const originalRequest = error.config;

    const status = error.response?.status;

    // Do not retry requests from an old login session.
    if (
      originalRequest &&
      originalRequest._sessionVersion !==
        getSessionVersion()
    ) {
      return Promise.reject(error);
    }


    // ------------------------------------------------------
    // HANDLE EXPIRED ACCESS TOKEN
    // ------------------------------------------------------

    if (
      status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      originalRequest._sentAccessToken
    ) {
      originalRequest._retry = true;

      try {
        let token = getAccessToken();

        // Another request may already have refreshed it.
        if (
          !token ||
          token === originalRequest._sentAccessToken ||
          isTokenExpired()
        ) {
          token = await refreshAccessToken({
            force: true,
          });
        }

        if (
          originalRequest._sessionVersion !==
          getSessionVersion()
        ) {
          return Promise.reject(error);
        }

        originalRequest.headers.Authorization =
          `Bearer ${token}`;

        return axiosClient(originalRequest);

      } catch (refreshError) {
        return Promise.reject(refreshError);
      }
    }


    // ------------------------------------------------------
    // REPEATED AUTHENTICATION FAILURE
    // ------------------------------------------------------

    if (
      status === 401 &&
      originalRequest?._retry &&
      originalRequest._sentAccessToken ===
        getAccessToken()
    ) {
      clearAccessToken();
    }


    // ------------------------------------------------------
    // SAFE ERROR LOGGING
    // ------------------------------------------------------

    if (import.meta.env.DEV) {
      console.error("API Error:", {
        status: status ?? "NETWORK_ERROR",
        method: originalRequest?.method,
      });
    }

    return Promise.reject(error);
  }
);

export default axiosClient;
