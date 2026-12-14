
import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import { ThemeProvider } from "./context/ThemeContext";

import { MeterProvider } from "./context/MeterContext";

import {
  AnalysisPeriodProvider,
} from "./context/AnalysisPeriodContext";

import Consumption from "./pages/Consumption";
import Devices from "./pages/Devices";
import HistoricalTrends from "./pages/HistoricalTrends";
import Settings from "./pages/Settings";
import ControlRoom from "./pages/ControlRoom";
import NotFound from "./pages/NotFound";
import Overview from "./pages/Overview";
import LiveMeters from "./pages/LiveMeters";
import Reports from "./pages/Reports";
import MeterHierarchy from "./pages/MeterHierarchy";

import DashboardLayout from
  "./components/layout/DashboardLayout";

import "./App.css";


export default function App() {

  return (

    <ThemeProvider>

      <BrowserRouter>

        <MeterProvider>

          <AnalysisPeriodProvider>

            <Routes>

              <Route element={<DashboardLayout />}>

                <Route
                  path="/control-room"
                  element={<ControlRoom />}
                />

                <Route
                  path="/hierarchy"
                  element={<MeterHierarchy />}
                />

                <Route
                  index
                  element={<Overview />}
                />

                <Route
                  path="meters"
                  element={<LiveMeters />}
                />

                <Route
                  path="history"
                  element={<HistoricalTrends />}
                />

                <Route
                  path="consumption"
                  element={<Consumption />}
                />

                <Route
                  path="reports"
                  element={<Reports />}
                />

                <Route
                  path="devices"
                  element={<Devices />}
                />

                <Route
                  path="settings"
                  element={<Settings />}
                />

                <Route
                  path="*"
                  element={<NotFound />}
                />

              </Route>

            </Routes>

          </AnalysisPeriodProvider>

        </MeterProvider>

      </BrowserRouter>

    </ThemeProvider>

  );
}
