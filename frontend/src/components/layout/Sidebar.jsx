
import { NavLink } from "react-router-dom";

import { Zap, X } from "lucide-react";

import { navigation } from "../../config/navigationConfig";

import { useAuth } from "../../hooks/useAuth";


export default function Sidebar({ open, onClose }) {

 const { hasPermission, role } = useAuth();

const visibleNavigation = navigation.filter((item) => {

  const permissionAllowed =
    !item.permission ||
    hasPermission(item.permission);

  const roleAllowed =
    !item.roles ||
    item.roles.includes(role);

  return permissionAllowed && roleAllowed;

});


  return (

    <aside
      className={`sidebar ${open ? "open" : ""}`}
      inert={!open}
      aria-hidden={!open}
    >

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

        {visibleNavigation.map(
          ({ name, path, icon: Icon }) => (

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

          )
        )}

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
