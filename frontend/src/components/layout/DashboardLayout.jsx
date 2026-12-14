
import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";

import Sidebar from "./Sidebar";
import Header from "./Header";

export default function DashboardLayout() {

  const [sidebarOpen, setSidebarOpen] = useState(() => {

    const saved = localStorage.getItem("sidebarOpen");

    if (saved !== null) {
      return saved === "true";
    }

    return window.innerWidth > 768;
  });


  useEffect(() => {

    localStorage.setItem(
      "sidebarOpen",
      String(sidebarOpen)
    );

  }, [sidebarOpen]);


  const toggleSidebar = () => {
    setSidebarOpen(previous => !previous);
  };


  return (
    <div
      className={`dashboard-layout ${
        sidebarOpen
          ? "sidebar-expanded"
          : "sidebar-collapsed"
      }`}
    >

      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      {sidebarOpen && (
        <button
          className="sidebar-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <div className="dashboard-main">

        <Header
          onMenuClick={toggleSidebar}
          sidebarOpen={sidebarOpen}
        />

        <main className="dashboard-content">
          <Outlet />
        </main>

      </div>

    </div>
  );
}
