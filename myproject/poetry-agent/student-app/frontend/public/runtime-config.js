// Deployment-time settings. A web host or a native shell replaces this file; the app reads it once at start.
// apiBase / agentBase may be absolute (https://api.example.org/api/student/v1) for a Capacitor build.
// assetBase is pinned here (server: student.assetBase=/assets) so the first lesson does not wait on GET /config;
// GET /config still fills it when this file leaves it empty.
window.STUDENT_APP_CONFIG = {
  apiBase: '/api/student/v1',
  agentBase: '/agent/v1',
  assetBase: '/assets',
};
