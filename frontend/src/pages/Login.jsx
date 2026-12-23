
import { useState } from "react";

import {
  Navigate,
  useNavigate,
  useLocation,
} from "react-router-dom";

import {
  UserRound,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  Activity,
  Zap,
  ChartNoAxesCombined,
  LoaderCircle,
  AlertCircle,
} from "lucide-react";

import { useAuth } from "../hooks/useAuth";

import logo from "../assets/LOGO.png";

import "../styles/login.css";


export default function Login() {

  const navigate = useNavigate();

  const location = useLocation();

  const {
    login,
    loading,
    initializing,
    error,
    clearError,
    isAuthenticated,
  } = useAuth();


  const [username, setUsername] = useState("");

  const [password, setPassword] = useState("");

  const [showPassword, setShowPassword] = useState(false);


  // ========================================================
  // REDIRECT DESTINATION
  // ========================================================

  const requestedPath = location.state?.from?.pathname;

  const redirectPath =
    typeof requestedPath === "string" &&
    requestedPath.startsWith("/") &&
    !requestedPath.startsWith("//") &&
    !requestedPath.includes("\\") &&
    requestedPath !== "/login"
      ? requestedPath
      : "/";


  // ========================================================
  // LOGIN HANDLER
  // ========================================================

  async function handleSubmit(event) {

    event.preventDefault();

    if (
      loading ||
      initializing ||
      !username.trim() ||
      !password
    ) {
      return;
    }

    clearError();

    try {

      await login(
        username.trim(),
        password
      );

      navigate(redirectPath, {
        replace: true,
      });

    } catch {

      // AuthContext manages authentication errors.

    } finally {

      setPassword("");

      setShowPassword(false);
    }
  }


  // ========================================================
  // SESSION RESTORATION
  // ========================================================

  if (initializing) {

    return (
      <div className="iot-auth-loading">

        <LoaderCircle
          size={32}
          className="iot-login-spinner"
        />

        <h3>Initializing secure session</h3>

        <p>Please wait...</p>

      </div>
    );
  }


  // ========================================================
  // ALREADY AUTHENTICATED
  // ========================================================

  if (isAuthenticated) {

    return (
      <Navigate
        to={redirectPath}
        replace
      />
    );
  }


  // ========================================================
  // LOGIN PAGE
  // ========================================================

  return (

    <main className="iot-login-page">

      <div className="iot-login-shell">

        {/* LEFT BRANDING PANEL */}

        <section className="iot-login-brand">

          <div className="iot-login-grid" />

          <div className="iot-brand-content">

            <div className="iot-brand-logo">

              <img
                src={logo}
                alt="Company logo"
              />

            </div>

            <div className="iot-brand-label">

              <Activity size={16} />

              INDUSTRIAL IoT PLATFORM

            </div>

            <h1>

              Intelligent Energy

              <span> Monitoring.</span>

            </h1>

            <p className="iot-brand-description">

              Centralized monitoring, real-time analytics
              and operational visibility across your
              industrial electrical infrastructure.

            </p>


            {/* DECORATIVE ENERGY CHART */}

            <div
              className="iot-energy-visual"
              aria-hidden="true"
            >

              <svg viewBox="0 0 500 180">

                <defs>

                  <linearGradient
                    id="iot-energy-fill"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >

                    <stop
                      offset="0%"
                      stopColor="#2dd4bf"
                      stopOpacity="0.25"
                    />

                    <stop
                      offset="100%"
                      stopColor="#2dd4bf"
                      stopOpacity="0"
                    />

                  </linearGradient>

                </defs>


                <g className="iot-chart-grid">

                  {[30, 60, 90, 120, 150].map(
                    (y) => (
                      <line
                        key={y}
                        x1="0"
                        y1={y}
                        x2="500"
                        y2={y}
                      />
                    )
                  )}

                  {Array.from(
                    { length: 11 },
                    (_, index) => (
                      <line
                        key={index}
                        x1={index * 50}
                        y1="0"
                        x2={index * 50}
                        y2="180"
                      />
                    )
                  )}

                </g>


                <path
                  d="
                    M0 125
                    L30 118
                    L60 130
                    L90 75
                    L120 90
                    L150 55
                    L180 82
                    L210 65
                    L240 110
                    L270 52
                    L300 72
                    L330 38
                    L360 65
                    L390 25
                    L420 48
                    L450 32
                    L480 45
                    L500 20
                    V180 H0 Z
                  "
                  fill="url(#iot-energy-fill)"
                />

                <path
                  className="iot-chart-line"
                  d="
                    M0 125
                    L30 118
                    L60 130
                    L90 75
                    L120 90
                    L150 55
                    L180 82
                    L210 65
                    L240 110
                    L270 52
                    L300 72
                    L330 38
                    L360 65
                    L390 25
                    L420 48
                    L450 32
                    L480 45
                    L500 20
                  "
                />

              </svg>

            </div>


            {/* PLATFORM FEATURES */}

            <div className="iot-login-features">

              <div className="iot-login-feature">

                <div className="iot-feature-icon">
                  <Zap size={19} />
                </div>

                <div>
                  <strong>Real-time monitoring</strong>
                  <span>Live industrial energy parameters</span>
                </div>

              </div>


              <div className="iot-login-feature">

                <div className="iot-feature-icon">
                  <ChartNoAxesCombined size={19} />
                </div>

                <div>
                  <strong>Advanced analytics</strong>
                  <span>Energy consumption and performance</span>
                </div>

              </div>


              <div className="iot-login-feature">

                <div className="iot-feature-icon">
                  <ShieldCheck size={19} />
                </div>

                <div>
                  <strong>Controlled access</strong>
                  <span>Role-based user permissions</span>
                </div>

              </div>

            </div>

          </div>

          <div className="iot-brand-footer">

            Industrial Energy Management System

          </div>

        </section>


        {/* RIGHT LOGIN PANEL */}

        <section className="iot-login-panel">

          <div className="iot-login-form-container">

            <div className="iot-login-security-icon">

              <ShieldCheck size={30} />

            </div>

            <div className="iot-login-eyebrow">

              AUTHORIZED PERSONNEL

            </div>

            <h2>Welcome back</h2>

            <p className="iot-login-subtitle">

              Sign in to access your industrial control room.

            </p>


            {/* AUTHENTICATION ERROR */}

            {error && (

              <div
                className="iot-login-error"
                role="alert"
              >

                <AlertCircle size={18} />

                <span>{error}</span>

              </div>

            )}


            <form onSubmit={handleSubmit}>

              {/* USERNAME */}

              <div className="iot-login-field">

                <label htmlFor="iot-username">
                  Username
                </label>

                <div className="iot-input-wrapper">

                  <UserRound
                    size={19}
                    className="iot-input-icon"
                  />

                  <input
                    id="iot-username"
                    name="username"
                    type="text"
                    placeholder="Enter your username"
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                    maxLength={50}
                    required
                    disabled={loading}
                    value={username}
                    onChange={(event) => {

                      setUsername(event.target.value);

                      if (error) clearError();
                    }}
                  />

                </div>

              </div>


              {/* PASSWORD */}

              <div className="iot-login-field">

                <label htmlFor="iot-password">
                  Password
                </label>

                <div className="iot-input-wrapper">

                  <LockKeyhole
                    size={19}
                    className="iot-input-icon"
                  />

                  <input
                    id="iot-password"
                    name="password"
                    type={
                      showPassword
                        ? "text"
                        : "password"
                    }
                    placeholder="Enter your password"
                    autoComplete="current-password"
                    maxLength={128}
                    required
                    disabled={loading}
                    value={password}
                    onChange={(event) => {

                      setPassword(event.target.value);

                      if (error) clearError();
                    }}
                  />

                  <button
                    type="button"
                    className="iot-password-toggle"
                    aria-label={
                      showPassword
                        ? "Hide password"
                        : "Show password"
                    }
                    aria-pressed={showPassword}
                    disabled={loading}
                    onClick={() =>
                      setShowPassword(
                        (previous) => !previous
                      )
                    }
                  >

                    {showPassword
                      ? <EyeOff size={19} />
                      : <Eye size={19} />
                    }

                  </button>

                </div>

              </div>


              {/* LOGIN BUTTON */}

              <button
                type="submit"
                className="iot-login-button"
                disabled={
                  loading ||
                  !username.trim() ||
                  !password
                }
              >

                {loading ? (

                  <>
                    <LoaderCircle
                      size={20}
                      className="iot-login-spinner"
                    />

                    Authenticating...
                  </>

                ) : (

                  <>
                    Sign in

                    <ArrowRight size={20} />
                  </>

                )}

              </button>

            </form>


            <div className="iot-login-notice">

              <ShieldCheck size={17} />

              <p>
                Access is restricted to authorized personnel.
                Contact your system administrator for account
                assistance.
              </p>

            </div>

          </div>


          <footer className="iot-login-footer">

            © {new Date().getFullYear()} Industrial IoT Platform

          </footer>

        </section>

      </div>

    </main>
  );
}
