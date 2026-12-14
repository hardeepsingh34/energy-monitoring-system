
import { NavLink } from "react-router-dom";
import { Bell, Monitor } from "lucide-react";
import {
  Zap,
  LayoutDashboard,
  Gauge,
  ChartNoAxesCombined,
  FileDown,
  Network,
  Settings,
  X,
} from "lucide-react";

const navigation = [
  {
    name: "Overview",
    path: "/",
    icon: LayoutDashboard,
  },
  {
  path: "/control-room",
  name: "Control Room",
  icon: Monitor,
},

  {
    name: "Live Meters",
    path: "/meters",
    icon: Gauge,
  },

    {
    name: "Reports",
    path: "/reports",
    icon: FileDown,
  },
   {
    name: "Alerts",
    path: "/alerts",
    icon: Bell,
  },
    {
    name: "Consumption",
    path: "/consumption",
    icon: Zap,
  },

   {
    name: "Historical Trends",
    path: "/history",
    icon: ChartNoAxesCombined,
  },
  {
  name: "Meter Hierarchy",
  path: "/hierarchy",
  icon: Network,
},
  {
    name: "Device Management",
    path: "/devices",
    icon: Network,
  },
  {
    name: "Settings",
    path: "/settings",
    icon: Settings,
  },
];

export default function Sidebar({ open, onClose }) {
  return (
    <aside  className={`sidebar ${open ? "open" : ""}`}
      inert={!open}
      aria-hidden={!open}>

      <div className="brand">
        <div className="brand-icon">
          <Zap size={26} />
        </div>

        <div>
          <h2>Industrial IoT</h2>
          <span>Energy Management</span>
        </div>

        <button
          className="mobile-close icon-button"
          onClick={onClose}
          aria-label="Close navigation"
        >
          <X size={20} />
        </button>
      </div>

      <div className="navigation-label">
        MONITORING
      </div>

      <nav className="navigation">
        {navigation.map(({ name, path, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            
            className={({ isActive }) =>
              `nav-link ${isActive ? "active" : ""}`
            }
          >
            <Icon size={19} />
            <span>{name}</span>
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <span className="status-dot green" />

        <div>
          <strong>Industrial IoT Platform</strong>
          <small>Version 1.0.0</small>
        </div>
      </div>

    </aside>
  );
}
