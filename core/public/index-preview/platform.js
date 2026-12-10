"use strict";

const platform = document.getElementById("platform");
const route = document.getElementById("platform-route");
const status = document.getElementById("platform-status");

function detectPlatform(info) {
  const agent = info.userAgent || "";
  const hint = info.userAgentData?.platform || info.platform || "";
  if (/Android/i.test(agent) || /^Android$/i.test(hint)) return "android";
  if (/iPhone|iPad|iPod/i.test(agent) || /^(iOS|iPhone|iPad|iPod)$/i.test(hint) ||
      (hint === "MacIntel" && info.maxTouchPoints > 1)) return "ios";
  if (/CrOS/i.test(agent)) return "";
  if (/^Win(32|64|dows)?$/i.test(hint)) return "windows";
  if (/^(Mac(Intel|PPC|68K)?|macOS)$/i.test(hint)) return "macos";
  if (/^Linux(?:$| (?:x86_64|i[3-6]86|armv[5-8]l|aarch64)$)/i.test(hint)) return "linux";
  if (!hint) {
    if (/\bWindows NT\b/i.test(agent)) return "windows";
    if (/\bMacintosh;.*\bMac OS X\b/i.test(agent)) return "macos";
    if (/\bX11; Linux\b/i.test(agent)) return "linux";
  }
  return "";
}

function updateRoute() {
  const option = platform.selectedOptions[0];
  const destination = option?.dataset.route;
  route.hidden = !destination;
  if (destination) {
    route.setAttribute("href", destination);
    route.textContent = "View " + option.textContent + " fixture route";
    status.textContent = option.textContent + " fixture selected.";
  } else {
    route.removeAttribute("href");
    route.textContent = "";
    status.textContent = "Choose a platform to inspect its fixture route.";
  }
}

const detected = detectPlatform(navigator);
const supported = Array.from(platform.options).some(option => option.value === detected);
platform.value = supported ? detected : "";
platform.addEventListener("change", updateRoute);
updateRoute();
