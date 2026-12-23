
let accessToken = null;
let expiresAt = 0;
let sessionVersion = 0;

const listeners = new Set();

function notifyListeners() {
  listeners.forEach((listener) => listener());
}

// ==========================================================
// STORE ACCESS TOKEN
// ==========================================================

export function setAccessToken(token, expiresIn = 900) {
  if (typeof token !== "string" || !token) {
    throw new Error("Invalid access token");
  }

  accessToken = token;

  expiresAt = Date.now() + Number(expiresIn) * 1000;

  notifyListeners();
}

// ==========================================================
// RETRIEVE ACCESS TOKEN
// ==========================================================

export function getAccessToken() {
  return accessToken;
}

// ==========================================================
// TOKEN EXPIRATION
// ==========================================================

export function getTokenExpiry() {
  return expiresAt;
}

export function isTokenExpired(bufferSeconds = 30) {
  if (!accessToken) {
    return true;
  }

  return Date.now() >= expiresAt - bufferSeconds * 1000;
}

// ==========================================================
// SESSION VERSION
// ==========================================================

export function getSessionVersion() {
  return sessionVersion;
}

// ==========================================================
// CLEAR SESSION
// ==========================================================

export function clearAccessToken() {
  accessToken = null;
  expiresAt = 0;

  sessionVersion += 1;

  notifyListeners();
}

// ==========================================================
// SESSION SUBSCRIPTION
// ==========================================================

export function subscribeToTokenChanges(listener) {
  listeners.add(listener);

  return () => {
    listeners.delete(listener);
  };
}
