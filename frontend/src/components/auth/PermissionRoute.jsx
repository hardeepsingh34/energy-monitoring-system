
import {
  Navigate,
  Outlet,
  useLocation,
} from "react-router-dom";

import { useAuth } from "../../hooks/useAuth";

import ProtectedRoute from "./ProtectedRoute";


function PermissionCheck({

  children,

  permissions = [],

  roles = [],

  requireAll = true,

}) {

  const location = useLocation();

  const {
    role,
    hasAllPermissions,
    hasAnyPermission,
  } = useAuth();


  // ========================================================
  // ROLE VALIDATION
  // ========================================================

  const roleAllowed =
    roles.length === 0 ||
    roles.includes(role);


  // ========================================================
  // PERMISSION VALIDATION
  // ========================================================

  const permissionAllowed =
    permissions.length === 0 ||
    (
      requireAll

        ? hasAllPermissions(...permissions)

        : hasAnyPermission(...permissions)
    );


  // ========================================================
  // ACCESS DENIED
  // ========================================================

  if (!roleAllowed || !permissionAllowed) {

    return (

      <Navigate
        to="/unauthorized"
        replace
        state={{
          from: location.pathname,
        }}
      />

    );
  }


  // ========================================================
  // ACCESS GRANTED
  // ========================================================

  return children ?? <Outlet />;
}


export default function PermissionRoute(props) {

  return (

    <ProtectedRoute>

      <PermissionCheck {...props} />

    </ProtectedRoute>

  );
}
