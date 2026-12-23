
import authClient from "./authClient";

import {
  getAccessToken,
  setAccessToken,
  clearAccessToken,
  getSessionVersion,
  isTokenExpired,
} from "../utils/tokenManager";


// ==========================================================
// REFRESH STATE
// ==========================================================

let refreshPromise = null;

const AUTH_LOCK_NAME = "industrial-iot-auth-session";


// ==========================================================
// CROSS-TAB AUTHENTICATION LOCK
// ==========================================================

async function withAuthLock(callback) {
  if (typeof navigator !== "undefined" && navigator.locks) {
    return navigator.locks.request(
      AUTH_LOCK_NAME,
      callback
    );
  }

  return callback();
}


// ==========================================================
// CROSS-TAB SESSION NOTIFICATIONS
// ==========================================================

const authChannel =
  typeof BroadcastChannel !== "undefined"
    ? new BroadcastChannel("industrial-iot-auth")
    : null;

authChannel?.addEventListener("message", (event) => {
  if (
    event.data?.type === "logout" ||
    event.data?.type === "session-changed"
  ) {
    clearAccessToken();
  }
});


// ==========================================================
// REFRESH ACCESS TOKEN
// ==========================================================

export function refreshAccessToken(
  { force = false } = {}
) {
  if (refreshPromise) {
    return refreshPromise;
  }

  if (!force && !isTokenExpired()) {
    return Promise.resolve(getAccessToken());
  }

  const version = getSessionVersion();

  refreshPromise = withAuthLock(async () => {
    if (version !== getSessionVersion()) {
      throw new Error("Authentication session changed");
    }

    try {
      const response = await authClient.post(
        "/auth/refresh"
      );

      if (version !== getSessionVersion()) {
        throw new Error("Authentication session changed");
      }

      setAccessToken(
        response.access_token,
        response.expires_in
      );

      return response.access_token;

    } catch (error) {
      if (
        version === getSessionVersion() &&
        [401, 403].includes(error.response?.status)
      ) {
        clearAccessToken();
      }

      throw error;
    }
  }).finally(() => {
    refreshPromise = null;
  });

  return refreshPromise;
}


// ==========================================================
// AUTHENTICATION API
// ==========================================================

export const authApi = {

  // --------------------------------------------------------
  // LOGIN
  // --------------------------------------------------------

  login: async (username, password) => {
    return withAuthLock(async () => {
      clearAccessToken();

      const version = getSessionVersion();

      const response = await authClient.post(
        "/auth/login",
        {
          username,
          password,
        }
      );

      if (version !== getSessionVersion()) {
        throw new Error("Authentication session changed");
      }

      setAccessToken(
        response.access_token,
        response.expires_in
      );

      authChannel?.postMessage({
        type: "session-changed",
      });

      return response;
    });
  },


  // --------------------------------------------------------
  // CURRENT USER
  // --------------------------------------------------------

  getCurrentUser: async () => {
    const token = await refreshAccessToken();

    return authClient.get("/auth/me", {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
  },


  // --------------------------------------------------------
  // RESTORE SESSION
  // --------------------------------------------------------

  restoreSession: async () => {
    await refreshAccessToken();

    return authApi.getCurrentUser();
  },


  // --------------------------------------------------------
  // LOGOUT
  // --------------------------------------------------------

  logout: async () => {
    clearAccessToken();

    authChannel?.postMessage({
      type: "logout",
    });

    return withAuthLock(async () => {
      try {
        return await authClient.post("/auth/logout");

      } finally {
        clearAccessToken();

        authChannel?.postMessage({
          type: "logout",
        });
      }
    });
  },


  // --------------------------------------------------------
  // LOGOUT ALL DEVICES
  // --------------------------------------------------------

  logoutAll: async () => {
    const token = await refreshAccessToken();

    return withAuthLock(async () => {
      const response = await authClient.post(
        "/auth/logout-all",
        null,
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      clearAccessToken();

      authChannel?.postMessage({
        type: "logout",
      });

      return response;
    });
  },
};
