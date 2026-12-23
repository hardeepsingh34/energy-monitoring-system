
import {
  Bell,
  Monitor,
  Zap,
  LayoutDashboard,
  Gauge,
  ChartNoAxesCombined,
  FileDown,
  Network,
  Settings,
} from "lucide-react";

import { PERMISSIONS, ROLES } from "../utils/permissions";


export const navigation = [

  {
    name: "Overview",
    path: "/",
    icon: LayoutDashboard,
    permission: PERMISSIONS.DASHBOARD_VIEW,
  },

  {
    name: "Control Room",
    path: "/control-room",
    icon: Monitor,
    permission: PERMISSIONS.DASHBOARD_VIEW,
  },

  {
    name: "Live Meters",
    path: "/meters",
    icon: Gauge,
    permission: PERMISSIONS.METER_VIEW,
  },

  {
    name: "Reports",
    path: "/reports",
    icon: FileDown,
    permission: PERMISSIONS.REPORT_VIEW,
  },

  {
    name: "Alerts",
    path: "/alerts",
    icon: Bell,
    permission: PERMISSIONS.ALARM_VIEW,
  },

  {
    name: "Consumption",
    path: "/consumption",
    icon: Zap,
    permission: PERMISSIONS.ANALYTICS_VIEW,
  },

  {
    name: "Historical Trends",
    path: "/history",
    icon: ChartNoAxesCombined,
    permission: PERMISSIONS.HISTORY_VIEW,
  },

  {
  name: "Meter Hierarchy",
  path: "/hierarchy",
  icon: Network,
  permission: PERMISSIONS.SLD_VIEW,
  roles: [ROLES.ADMIN],
},

  {
    name: "Device Management",
    path: "/devices",
    icon: Network,
    permission: PERMISSIONS.METER_REGISTER,
  },

  {
    name: "Settings",
    path: "/settings",
    icon: Settings,
    permission: PERMISSIONS.SETTINGS_VIEW,
  },

];
