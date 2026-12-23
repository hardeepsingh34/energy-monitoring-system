
import {
  useNavigate,
} from "react-router-dom";

import {
  ShieldAlert,
  ArrowLeft,
  LayoutDashboard,
  LockKeyhole,
} from "lucide-react";

import { useAuth } from "../hooks/useAuth";

import "../styles/unauthorized.css";


export default function Unauthorized() {

  const navigate = useNavigate();

  const {
    user,
    role,
  } = useAuth();


  return (

    <main className="iot-unauthorized-page">

      <div className="iot-unauthorized-content">

        <div className="iot-unauthorized-icon">

          <ShieldAlert size={48} />

        </div>

        <span className="iot-unauthorized-code">

          ERROR 403

        </span>

        <h1>Access Denied</h1>

        <p className="iot-unauthorized-description">

          You do not have the required permissions
          to access this section of the Industrial
          IoT Platform.

        </p>


        <div className="iot-unauthorized-account">

          <LockKeyhole size={22} />

          <div>

            <strong>

              {user?.full_name ?? "Current user"}

            </strong>

            <span>

              Account role: {role ?? "Unknown"}

            </span>

          </div>

        </div>


        <p className="iot-unauthorized-help">

          Contact your system administrator if you
          require additional access permissions.

        </p>


        <div className="iot-unauthorized-actions">

          <button
            type="button"
            className="iot-unauthorized-secondary"
            onClick={() => navigate(-1)}
          >

            <ArrowLeft size={18} />

            Go Back

          </button>


          <button
            type="button"
            className="iot-unauthorized-primary"
            onClick={() =>
              navigate("/", {
                replace: true,
              })
            }
          >

            <LayoutDashboard size={18} />

            Dashboard

          </button>

        </div>

      </div>

    </main>

  );
}
