
import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";


// ==========================================================
// CONTEXT PROVIDERS
// ==========================================================

import { ThemeProvider } from "./context/ThemeContext";

import { AuthProvider } from "./context/AuthContext";

import { MeterProvider } from "./context/MeterContext";

import {
  AnalysisPeriodProvider,
} from "./context/AnalysisPeriodContext";


// ==========================================================
// AUTHENTICATION COMPONENTS
// ==========================================================

import ProtectedRoute from
  "./components/auth/ProtectedRoute";

import PermissionRoute from
  "./components/auth/PermissionRoute";

import {
  PERMISSIONS,
  ROLES,
} from "./utils/permissions";


// ==========================================================
// PUBLIC AND AUTHENTICATION PAGES
// ==========================================================

import Login from "./pages/Login";

import Unauthorized from "./pages/Unauthorized";

import NotFound from "./pages/NotFound";


// ==========================================================
// DASHBOARD PAGES
// ==========================================================

import Consumption from "./pages/Consumption";

import Devices from "./pages/Devices";

import HistoricalTrends from "./pages/HistoricalTrends";

import Settings from "./pages/Settings";

import ControlRoom from "./pages/ControlRoom";

import Overview from "./pages/Overview";

import LiveMeters from "./pages/LiveMeters";

import Reports from "./pages/Reports";

import MeterHierarchy from "./pages/MeterHierarchy";

import Alerts from "./pages/Alerts";

// ==========================================================
// DASHBOARD LAYOUT
// ==========================================================

import DashboardLayout from
  "./components/layout/DashboardLayout";

import "./App.css";


// ==========================================================
// AUTHENTICATED DASHBOARD PROVIDERS
// ==========================================================

function AuthenticatedDashboard() {

  return (

    <MeterProvider>

      <AnalysisPeriodProvider>

        <DashboardLayout />

      </AnalysisPeriodProvider>

    </MeterProvider>

  );
}


// ==========================================================
// APPLICATION
// ==========================================================

export default function App() {

  return (

    <ThemeProvider>

      <BrowserRouter>

        <AuthProvider>

          <Routes>


            {/* ============================================
                PUBLIC LOGIN ROUTE
            ============================================ */}

            <Route
              path="/login"
              element={<Login />}
            />


            {/* ============================================
                AUTHENTICATED ROUTES
            ============================================ */}

            <Route element={<ProtectedRoute />}>


              {/* ACCESS DENIED PAGE */}

              <Route
                path="/unauthorized"
                element={<Unauthorized />}
              />


              {/* DASHBOARD LAYOUT */}

              <Route
                element={<AuthenticatedDashboard />}
              >


                {/* OVERVIEW */}

                <Route
                  index
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.DASHBOARD_VIEW,
                      ]}
                    >

                      <Overview />

                    </PermissionRoute>

                  }
                />


                {/* CONTROL ROOM */}

                <Route
                  path="/control-room"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.DASHBOARD_VIEW,
                      ]}
                    >

                      <ControlRoom />

                    </PermissionRoute>

                  }
                />
                <Route
                  path="/alerts"
                  element={
                  <PermissionRoute
                  permissions={[
                  PERMISSIONS.ALARM_VIEW,
                  ]}
                    >
                <Alerts />
                </PermissionRoute>
                }
                />


                {/* METER HIERARCHY */}

                <Route
  path="/hierarchy"
  element={
    <PermissionRoute
      roles={[ROLES.ADMIN]}
      permissions={[
        PERMISSIONS.SLD_VIEW,
      ]}
    >
      <MeterHierarchy />
    </PermissionRoute>
  }
/>


                {/* LIVE METERS */}

                <Route
                  path="/meters"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.METER_VIEW,
                      ]}
                    >

                      <LiveMeters />

                    </PermissionRoute>

                  }
                />


                {/* HISTORICAL TRENDS */}

                <Route
                  path="/history"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.HISTORY_VIEW,
                      ]}
                    >

                      <HistoricalTrends />

                    </PermissionRoute>

                  }
                />


                {/* CONSUMPTION */}

                <Route
                  path="/consumption"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.ANALYTICS_VIEW,
                      ]}
                    >

                      <Consumption />

                    </PermissionRoute>

                  }
                />


                {/* REPORTS */}

                <Route
                  path="/reports"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.REPORT_VIEW,
                      ]}
                    >

                      <Reports />

                    </PermissionRoute>

                  }
                />


                {/* DEVICE MANAGEMENT */}

                <Route
                  path="/devices"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.METER_REGISTER,
                      ]}
                    >

                      <Devices />

                    </PermissionRoute>

                  }
                />


                {/* SYSTEM SETTINGS */}

                <Route
                  path="/settings"
                  element={

                    <PermissionRoute
                      permissions={[
                        PERMISSIONS.SETTINGS_VIEW,
                      ]}
                    >

                      <Settings />

                    </PermissionRoute>

                  }
                />


                {/* PAGE NOT FOUND */}

                <Route
                  path="*"
                  element={<NotFound />}
                />


              </Route>

            </Route>

          </Routes>

        </AuthProvider>

      </BrowserRouter>

    </ThemeProvider>

  );
}
