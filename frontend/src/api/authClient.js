
import axios from "axios";

const authClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",

  timeout: 15000,

  withCredentials: true,

  headers: {
    "Content-Type": "application/json",
    "X-CSRF-Protection": "1",
  },
});

authClient.interceptors.response.use(
  (response) => response.data,

  (error) => {
    return Promise.reject(error);
  }
);

export default authClient;
