
import { useEffect, useState } from "react";

export function useWebSocket(
  url = import.meta.env.VITE_WS_URL
) {
  const [connected, setConnected] = useState(false);
  const [latestData, setLatestData] = useState(null);
  const [lastMessageAt, setLastMessageAt] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let socket = null;
    let reconnectTimer = null;
    let disposed = false;
    let reconnectAttempts = 0;

    function connect() {
      if (disposed) return;

      socket = new WebSocket(url);

      socket.onopen = () => {
        if (disposed) return;

        reconnectAttempts = 0;

        setConnected(true);
        setError(null);

        console.log("WebSocket connected");
      };

      socket.onmessage = (event) => {
        if (disposed) return;

        try {
          const message = JSON.parse(event.data);

          if (message.type === "meter_update") {
            setLatestData(message.data);
            setLastMessageAt(Date.now());
          }
        } catch (err) {
          console.error("Invalid WebSocket message", err);
        }
      };

      socket.onerror = () => {
        if (disposed) return;

        setError("WebSocket connection error");
      };

      socket.onclose = () => {
        if (disposed) return;

        setConnected(false);

        reconnectAttempts += 1;

        const delay = Math.min(
          1000 * 2 ** Math.min(reconnectAttempts - 1, 5),
          30000
        );

        console.log(
          `WebSocket disconnected. Reconnecting in ${delay}ms`
        );

        reconnectTimer = setTimeout(connect, delay);
      };
    }

    connect();

    return () => {
      disposed = true;

      clearTimeout(reconnectTimer);

      if (socket) {
        socket.onopen = null;
        socket.onmessage = null;
        socket.onerror = null;
        socket.onclose = null;

        socket.close();
      }
    };
  }, [url]);

  return {
    connected,
    latestData,
    lastMessageAt,
    error,
  };
}
