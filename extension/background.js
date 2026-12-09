// Bridges the content script and the native host (yt-dlp + ffmpeg on the Mac).
const HOST = "com.ytclipper.host";

function hostError(message) {
  if (/not found|forbidden/i.test(message || "")) {
    return "Falta instalar el ayudante en la Mac (host/install.sh).";
  }
  return message || "El ayudante se cerró sin responder.";
}

chrome.runtime.onConnect.addListener((port) => {
  if (port.name !== "clip") return;
  port.onMessage.addListener((job) => {
    let finished = false;
    const native = chrome.runtime.connectNative(HOST);
    native.onMessage.addListener((msg) => {
      if (msg.type === "done" || msg.type === "error") finished = true;
      try { port.postMessage(msg); } catch (_) { /* tab closed */ }
    });
    native.onDisconnect.addListener(() => {
      // Read lastError even after "done": the host exiting sets it too.
      const err = chrome.runtime.lastError && chrome.runtime.lastError.message;
      if (finished) return;
      try { port.postMessage({ type: "error", message: hostError(err) }); } catch (_) {}
    });
    port.onDisconnect.addListener(() => { if (!finished) native.disconnect(); });
    native.postMessage({ ...job, cmd: "clip" });
  });
});

chrome.runtime.onMessage.addListener((msg, _sender, reply) => {
  if (msg && msg.cmd === "reveal") {
    chrome.runtime.sendNativeMessage(HOST, { cmd: "reveal", path: msg.path }, () => {
      void chrome.runtime.lastError;
      reply({});
    });
    return true;
  }
});
