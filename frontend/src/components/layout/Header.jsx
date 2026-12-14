
import {
  Menu,
  Wifi,
  WifiOff,
  Server,
  Activity,
} from "lucide-react";

import { useMeters } from "../../hooks/useMeters";
import ThemeToggle from "./ThemeToggle";
import NotificationBell from "../alerts/NotificationBell";
import {
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";
export default function Header({
  onMenuClick,
  sidebarOpen,
}) {
  const {
    socketConnected,
    streamFresh,
    apiConnected,
    cycleTimeMs,
    lastMessageAt,
  } = useMeters();

  return (
    <header className="dashboard-header">

      <div className="header-left">
        <button
  type="button"
  className="sidebar-toggle"
  onClick={onMenuClick}
  aria-expanded={sidebarOpen}
  aria-label={
    sidebarOpen ? "Hide sidebar" : "Show sidebar"
  }
  title={
    sidebarOpen ? "Hide sidebar" : "Show sidebar"
  }
>
  {sidebarOpen ? (
    <PanelLeftClose size={22} />
  ) : (
    <PanelLeftOpen size={22} />
  )}
</button>

        <div>
          <h3>Energy Monitoring System</h3>
          
        </div>
      </div>
      <NotificationBell />
      <div className="header-status">
        <ThemeToggle />
      </div>

    </header>
  );
}
