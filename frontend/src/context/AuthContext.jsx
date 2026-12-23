
import {
  createContext,
  useState,
  useEffect,
  useCallback,
  useMemo,
  useRef,
} from "react";

import { authApi } from "../api/authApi";

import {
  getAccessToken,
  clearAccessToken,
  getSessionVersion,
  subscribeToTokenChanges,
} from "../utils/tokenManager";

import { ROLES } from "../utils/permissions";


export const AuthContext = createContext(null);


// ==========================================================
// SHARED SESSION RESTORATION
// ==========================================================

let restorePromise = null;

function restoreSessionOnce() {
  if (!restorePromise) {
    restorePromise = authApi.restoreSession()
      .finally(() => {
        restorePromise = null;
      });
  }

  return restorePromise;
}


// ==========================================================
// AUTHENTICATION PROVIDER
// ==========================================================

export function AuthProvider({ children }) {

  const [user, setUser] = useState(null);

  const [initializing, setInitializing] = useState(true);

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState(null);

  const operationRef = useRef(0);

  const busyRef = useRef(false);


  // ========================================================
  // CLEAR LOCAL AUTHENTICATION STATE
  // ========================================================

  const clearAuthState = useCallback(() => {
    setUser(null);
  }, []);


  // ========================================================
  // MONITOR TOKEN CHANGES
  // ========================================================

  useEffect(() => {

    const unsubscribe = subscribeToTokenChanges(() => {

      const token = getAccessToken();

      if (!token) {
        clearAuthState();
      }
    });

    return unsubscribe;

  }, [clearAuthState]);


  // ========================================================
  // RESTORE SESSION ON APPLICATION START
  // ========================================================

  useEffect(() => {

    let active = true;

    const operation = operationRef.current;

    const version = getSessionVersion();

    async function initializeAuth() {

      try {

        const profile = await restoreSessionOnce();

        if (
          !active ||
          operation !== operationRef.current ||
          version !== getSessionVersion() ||
          !getAccessToken()
        ) {
          return;
        }

        setUser(profile);

        setError(null);

      } catch (err) {

        if (
          !active ||
          operation !== operationRef.current
        ) {
          return;
        }

        setUser(null);

        const status = err.response?.status;

        if (status === 401) {

          setError(null);

        } else {

          setError(
            "Unable to restore the session. Please sign in."
          );
        }

      } finally {

        if (
          active &&
          operation === operationRef.current
        ) {
          setInitializing(false);
        }
      }
    }

    initializeAuth();

    return () => {
      active = false;
    };

  }, []);


  // ========================================================
  // LOGIN
  // ========================================================

  const login = useCallback(
    async (username, password) => {

      if (busyRef.current) {
        throw new Error(
          "Authentication operation already in progress"
        );
      }

      busyRef.current = true;

      const operation = ++operationRef.current;

      setLoading(true);

      setError(null);

      setUser(null);

      try {

        await authApi.login(username, password);

        const version = getSessionVersion();

        const profile = await authApi.getCurrentUser();

        if (
          operation !== operationRef.current ||
          version !== getSessionVersion() ||
          !getAccessToken()
        ) {
          throw new Error(
            "Authentication session changed"
          );
        }

        setUser(profile);

        return profile;

      } catch (err) {

        if (operation === operationRef.current) {

          clearAccessToken();

          setUser(null);

          const status = err.response?.status;

          let message = "Unable to sign in.";

          if (status === 401) {

            message =
              "Invalid credentials or account unavailable.";

          } else if (status === 403) {

            message =
              "Authentication request was rejected.";

          } else if (status === 422) {

            message =
              "Please enter valid login credentials.";

          } else if (!err.response) {

            message =
              "Unable to connect to the authentication server.";
          }

          setError(message);
        }

        throw err;

      } finally {

        busyRef.current = false;

        if (operation === operationRef.current) {

          setLoading(false);

          setInitializing(false);
        }
      }
    },
    []
  );


  // ========================================================
  // LOGOUT
  // ========================================================

  const logout = useCallback(async () => {

    if (busyRef.current) {
      throw new Error(
        "Authentication operation already in progress"
      );
    }

    busyRef.current = true;

    ++operationRef.current;

    setLoading(true);

    setError(null);

    setUser(null);

    try {

      await authApi.logout();

    } catch (err) {

      setError(
        "Signed out locally, but server logout could not be confirmed."
      );

      throw err;

    } finally {

      clearAccessToken();

      setUser(null);

      setLoading(false);

      setInitializing(false);

      busyRef.current = false;
    }

  }, []);


  // ========================================================
  // LOGOUT ALL DEVICES
  // ========================================================

  const logoutAll = useCallback(async () => {

    if (busyRef.current) {
      throw new Error(
        "Authentication operation already in progress"
      );
    }

    busyRef.current = true;

    ++operationRef.current;

    setLoading(true);

    setError(null);

    try {

      await authApi.logoutAll();

      clearAccessToken();

      setUser(null);

    } catch (err) {

      setError(
        "Unable to confirm logout from all devices."
      );

      throw err;

    } finally {

      setLoading(false);

      setInitializing(false);

      busyRef.current = false;
    }

  }, []);


  // ========================================================
  // REFRESH USER PROFILE
  // ========================================================

  const refreshUser = useCallback(async () => {

    const operation = operationRef.current;

    const version = getSessionVersion();

    const profile = await authApi.getCurrentUser();

    if (
      operation !== operationRef.current ||
      version !== getSessionVersion() ||
      !getAccessToken()
    ) {
      throw new Error(
        "Authentication session changed"
      );
    }

    setUser(profile);

    return profile;

  }, []);


  // ========================================================
  // PERMISSIONS
  // ========================================================

  const permissions = useMemo(
    () => user?.permissions ?? [],
    [user]
  );

  const permissionSet = useMemo(
    () => new Set(permissions),
    [permissions]
  );

  const hasPermission = useCallback(
    (permission) => {

      if (!user?.is_active) {
        return false;
      }

      return permissionSet.has(permission);
    },
    [user, permissionSet]
  );


  const hasAllPermissions = useCallback(
    (...requiredPermissions) => {

      if (
        !user?.is_active ||
        requiredPermissions.length === 0
      ) {
        return false;
      }

      return requiredPermissions.every(
        (permission) => permissionSet.has(permission)
      );
    },
    [user, permissionSet]
  );


  const hasAnyPermission = useCallback(
    (...requiredPermissions) => {

      if (!user?.is_active) {
        return false;
      }

      return requiredPermissions.some(
        (permission) => permissionSet.has(permission)
      );
    },
    [user, permissionSet]
  );


  // ========================================================
  // ROLE AND AUTHENTICATION STATUS
  // ========================================================

  const isAuthenticated = Boolean(
    user?.is_active && getAccessToken()
  );

  const isAdmin =
    isAuthenticated && user?.role === ROLES.ADMIN;

  const isUser =
    isAuthenticated && user?.role === ROLES.USER;


  // ========================================================
  // CONTEXT VALUE
  // ========================================================

  const value = useMemo(() => ({

    user,

    role: user?.role ?? null,

    permissions,

    initializing,

    loading,

    error,

    isAuthenticated,

    isAdmin,

    isUser,

    login,

    logout,

    logoutAll,

    refreshUser,

    hasPermission,

    hasAllPermissions,

    hasAnyPermission,

    clearError: () => setError(null),

  }), [

    user,
    permissions,
    initializing,
    loading,
    error,
    isAuthenticated,
    isAdmin,
    isUser,
    login,
    logout,
    logoutAll,
    refreshUser,
    hasPermission,
    hasAllPermissions,
    hasAnyPermission,

  ]);


  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}
