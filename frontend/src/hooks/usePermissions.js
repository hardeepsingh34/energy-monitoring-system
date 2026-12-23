
import { useAuth } from "./useAuth";

import { PERMISSIONS } from "../utils/permissions";


export function usePermissions() {

  const {
    permissions,
    hasPermission,
    hasAllPermissions,
    hasAnyPermission,
    isAdmin,
    isUser,
  } = useAuth();


  return {

    permissions,

    isAdmin,

    isUser,

    hasPermission,

    hasAllPermissions,

    hasAnyPermission,


    // Dashboard
    canViewDashboard:
      hasPermission(PERMISSIONS.DASHBOARD_VIEW),


    // Meters
    canViewMeters:
      hasPermission(PERMISSIONS.METER_VIEW),

    canDiscoverMeters:
      hasPermission(PERMISSIONS.METER_DISCOVER),

    canRegisterMeters:
      hasPermission(PERMISSIONS.METER_REGISTER),

    canUpdateMeters:
      hasPermission(PERMISSIONS.METER_UPDATE),

    canDeleteMeters:
      hasPermission(PERMISSIONS.METER_DELETE),


    // Historical data
    canViewHistory:
      hasPermission(PERMISSIONS.HISTORY_VIEW),


    // Reports
    canViewReports:
      hasPermission(PERMISSIONS.REPORT_VIEW),

    canExportReports:
      hasPermission(PERMISSIONS.REPORT_EXPORT),


    // Single line diagram
    canViewSLD:
      hasPermission(PERMISSIONS.SLD_VIEW),

    canCreateSLD:
      hasPermission(PERMISSIONS.SLD_CREATE),

    canUpdateSLD:
      hasPermission(PERMISSIONS.SLD_UPDATE),

    canDeleteSLD:
      hasPermission(PERMISSIONS.SLD_DELETE),


    // Analytics
    canViewAnalytics:
      hasPermission(PERMISSIONS.ANALYTICS_VIEW),


    // Alarms
    canViewAlarms:
      hasPermission(PERMISSIONS.ALARM_VIEW),

    canConfigureAlarms:
      hasPermission(PERMISSIONS.ALARM_CONFIGURE),


    // Users
    canViewUsers:
      hasPermission(PERMISSIONS.USER_VIEW),

    canCreateUsers:
      hasPermission(PERMISSIONS.USER_CREATE),

    canUpdateUsers:
      hasPermission(PERMISSIONS.USER_UPDATE),

    canDisableUsers:
      hasPermission(PERMISSIONS.USER_DISABLE),


    // Settings
    canViewSettings:
      hasPermission(PERMISSIONS.SETTINGS_VIEW),

    canUpdateSettings:
      hasPermission(PERMISSIONS.SETTINGS_UPDATE),


    // Audit
    canViewAudit:
      hasPermission(PERMISSIONS.AUDIT_VIEW),

  };
}
