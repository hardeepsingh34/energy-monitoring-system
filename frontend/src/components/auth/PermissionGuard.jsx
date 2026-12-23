
import { useAuth } from "../../hooks/useAuth";


export default function PermissionGuard({

  children,

  permission,

  permissions = [],

  roles = [],

  requireAll = true,

  fallback = null,

}) {

  const {
    isAuthenticated,
    role,
    hasAllPermissions,
    hasAnyPermission,
  } = useAuth();


  if (!isAuthenticated) {

    return fallback;
  }


  // ========================================================
  // COMBINE PERMISSIONS
  // ========================================================

  const requiredPermissions = [

    ...(permission ? [permission] : []),

    ...permissions,

  ];


  // ========================================================
  // ROLE CHECK
  // ========================================================

  const roleAllowed =
    roles.length === 0 ||
    roles.includes(role);


  // ========================================================
  // PERMISSION CHECK
  // ========================================================

  const permissionAllowed =
    requiredPermissions.length === 0 ||
    (
      requireAll

        ? hasAllPermissions(
            ...requiredPermissions
          )

        : hasAnyPermission(
            ...requiredPermissions
          )
    );


  if (!roleAllowed || !permissionAllowed) {

    return fallback;
  }


  return children;
}

