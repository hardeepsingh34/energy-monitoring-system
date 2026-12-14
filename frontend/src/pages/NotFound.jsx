import { useNavigate } from "react-router-dom";
import { AlertTriangle, Home, ArrowLeft } from "lucide-react";

import "../styles/notFound.css";

export default function NotFound() {
  const navigate = useNavigate();

  return (
    <div className="not-found-page">
      <div className="not-found-content">

        <div className="not-found-icon">
          <AlertTriangle size={48} />
        </div>

        <h1>404</h1>

        <h2>Page Not Found</h2>

        <p>
          The page you are looking for does not exist,
          has been moved, or is currently unavailable.
        </p>

        <div className="not-found-actions">

          <button
            className="not-found-back"
            onClick={() => navigate(-1)}
          >
            <ArrowLeft size={18} />
            Go Back
          </button>

          <button
            className="not-found-home"
            onClick={() => navigate("/", { replace: true })}
          >
            <Home size={18} />
            Dashboard
          </button>

        </div>

        <span className="not-found-footer">
          Industrial IoT Platform
        </span>

      </div>
    </div>
  );
}