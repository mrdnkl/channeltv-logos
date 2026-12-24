@import url(https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&amp;display=swap);
:root {
  --primary: #6366f1;
  --primary-dark: #4f46e5;
  --secondary: #06b6d4;
  --accent: #a855f7;
  --dark-bg: #111827;
  --darker-bg: #030712;
  --text-primary: #f3f4f6;
  --text-secondary: #9ca3af;
  --navbar-bg: rgba(17, 24, 39, 0.7);
  --glass-effect: blur(12px);
  --transition-normal: all 0.3s ease;
  --border-glow: rgba(99, 102, 241, 0.3);
  --neon-shadow: 0 0 15px rgba(6, 182, 212, 0.5);
  --glow-cyan: 0 0 15px rgba(6, 182, 212, 0.5);
  --glow-indigo: 0 0 15px rgba(99, 102, 241, 0.5);
  --glow-purple: 0 0 15px rgba(168, 85, 247, 0.5);
  --transition-smooth: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html {
  scroll-behavior: smooth;
  scroll-padding-top: 80px;
}

body {
  font-family: "Space Grotesk", sans-serif;
  background-color: var(--darker-bg);
  color: var(--text-primary);
  line-height: 1.6;
  overflow-x: hidden;
  min-height: 100vh;
  transition: background-color 0.5s ease;
}

/* Transparency checkerboard for logo previews */
.logo-checkerboard {
  background-color: #e5e7eb;
  background-image: linear-gradient(45deg, #d1d5db 25%, transparent 25%),
    linear-gradient(-45deg, #d1d5db 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #d1d5db 75%),
    linear-gradient(-45deg, transparent 75%, #d1d5db 75%);
  background-position:
    0 0,
    0 8px,
    8px -8px,
    -8px 0;
  background-size: 16px 16px;
}
html.dark .logo-checkerboard {
  background-color: #0d131c;
  background-image: linear-gradient(45deg, #161e2a 25%, transparent 25%),
    linear-gradient(-45deg, #161e2a 25%, transparent 25%), linear-gradient(45deg, transparent 75%, #161e2a 75%),
    linear-gradient(-45deg, transparent 75%, #161e2a 75%);
}

/* Details chevron rotation without extra CSS files */
details.country-panel summary::-webkit-details-marker {
  display: none;
}
details.country-panel[open] .country-chevron {
  transform: rotate(90deg);
}

.channels-scrollbar::-webkit-scrollbar {
  width: 6px;
}
.channels-scrollbar::-webkit-scrollbar-track {
  background: rgba(255, 255, 255, 0.04);
}
.channels-scrollbar::-webkit-scrollbar-thumb {
  background: #06b6d4;
  border-radius: 9999px;
}
