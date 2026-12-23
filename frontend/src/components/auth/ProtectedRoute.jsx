
import {
  Navigate,
  Outlet,
  useLocation,
} from "react-router-dom";

import { LoaderCircle } from "lucide-react";

import { useAuth } from "../../hooks/useAuth";

import "../../styles/login.css";


export default function ProtectedRoute({ children }) {

  const {
    isAuthenticated,
    initializing,
  } = useAuth();

  const location = useLocation();


  // ========================================================
  // WAIT FOR SESSION RESTORATION
  // ========================================================

  if (initializing) {

    return (

      <div
        className="iot-auth-loading"
        role="status"
        aria-live="polite"
      >

        <LoaderCircle
          size={32}
          className="iot-login-spinner"
        />

        <h3>Initializing secure session</h3>

        <p>Verifying authentication...</p>

      </div>
    );
  }


  // ========================================================
  // UNAUTHENTICATED USER
  // ========================================================

  if (!isAuthenticated) {

    return (

      <Navigate
        to="/login"
        replace
        state={{
          from: location,
        }}
      />

    );
  }


  // ========================================================
  // AUTHENTICATED USER
  // ========================================================

  return children ?? <Outlet />;
}
