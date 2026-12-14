import { useContext } from "react";
import { MeterContext } from "../context/MeterContext.jsx";

export function useMeters() {
  const context = useContext(MeterContext);

  if (!context) {
    throw new Error(
      "useMeters must be used inside MeterProvider"
    );
  }

  return context;
}