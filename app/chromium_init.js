// Runs before page scripts in every frame of a Chromium profile. __CFG__ is filled by chromium.py.
(() => {
  const C = __CFG__;
  if (self.__rrk) return;
  Object.defineProperty(self, "__rrk", { value: true, enumerable: false });

  // patched functions keep looking native
  const names = new WeakMap();
  const origToString = Function.prototype.toString;
  const toString = function toString() {
    return names.has(this) ? `function ${names.get(this)}() { [native code] }` : origToString.call(this);
  };
  names.set(toString, "toString");
  Function.prototype.toString = toString;
  const mark = (fn, name) => { names.set(fn, name); return fn; };
  const getter = (proto, prop, value) => {
    const d = proto && Object.getOwnPropertyDescriptor(proto, prop);
    if (!d || !d.get) return;
    Object.defineProperty(proto, prop, { ...d, get: mark(function () { return value; }, `get ${prop}`) });
  };
  const wrap = (proto, prop, make) => {
    const orig = proto && proto[prop];
    if (typeof orig !== "function") return;
    proto[prop] = mark(make(orig), prop);
  };

  // --- navigator
  const N = self.Navigator || self.WorkerNavigator;
  if (N) {
    getter(N.prototype, "hardwareConcurrency", C.cores);
    getter(N.prototype, "deviceMemory", C.memory);
    getter(N.prototype, "platform", C.platform);
    if (C.languages.length) {
      const langs = Object.freeze([...C.languages]);
      getter(N.prototype, "languages", langs);
      getter(N.prototype, "language", C.languages[0]);
    }
    getter(N.prototype, "webdriver", false);
  }

  // --- screen (the window stays inside it)
  if (self.Screen) {
    const [w, h] = C.screen;
    getter(Screen.prototype, "width", w);
    getter(Screen.prototype, "height", h);
    getter(Screen.prototype, "availWidth", w);
    getter(Screen.prototype, "availHeight", h - C.taskbar);
    getter(Screen.prototype, "colorDepth", 24);
    getter(Screen.prototype, "pixelDepth", 24);
  }

  // --- WebGL vendor / renderer, or no WebGL at all
  for (const P of [self.WebGLRenderingContext, self.WebGL2RenderingContext]) {
    if (!P || !C.gpu) continue;
    wrap(P.prototype, "getParameter", (orig) => function (p) {
      if (p === 37445) return C.gpu[0];   // UNMASKED_VENDOR_WEBGL
      if (p === 37446) return C.gpu[1];   // UNMASKED_RENDERER_WEBGL
      return orig.call(this, p);
    });
  }
  if (C.noWebgl) {
    const block = (orig) => function (type, ...a) { return /webgl/i.test(String(type)) ? null : orig.call(this, type, ...a); };
    wrap(self.HTMLCanvasElement && HTMLCanvasElement.prototype, "getContext", block);
    wrap(self.OffscreenCanvas && OffscreenCanvas.prototype, "getContext", block);
  }

  // --- canvas: a faint, stable per-profile change of the pixels a page reads back
  if (C.noise && self.CanvasRenderingContext2D) {
    // About one pixel in 32 changes by one step. Instead of hashing every pixel, jump between the changed
    // ones: the jumps come from the profile seed, so the same image always gets the same noise.
    const touch = (data) => {
      const n = data.length >> 2;
      let k = Math.imul(C.seed, 2654435761) >>> 0;
      for (let p = C.seed % 17; p < n; p += 16 + (k & 31)) {
        k = Math.imul(k ^ p, 2654435761) >>> 0;
        const i = p << 2;
        if (data[i + 3]) data[i + (k >>> 8) % 3] ^= 1;
      }
    };
    const getImageData = CanvasRenderingContext2D.prototype.getImageData;
    wrap(CanvasRenderingContext2D.prototype, "getImageData", (orig) => function (...a) {
      const d = orig.apply(this, a); touch(d.data); return d;
    });
    const copy = (canvas) => {
      const w = canvas.width, h = canvas.height;
      if (!w || !h || w * h > 4e6 || typeof document === "undefined") return canvas;
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      const x = c.getContext("2d"); x.drawImage(canvas, 0, 0);
      const d = getImageData.call(x, 0, 0, w, h); touch(d.data); x.putImageData(d, 0, 0);
      return c;
    };
    if (self.HTMLCanvasElement) {
      wrap(HTMLCanvasElement.prototype, "toDataURL", (orig) => function (...a) { return orig.apply(copy(this), a); });
      wrap(HTMLCanvasElement.prototype, "toBlob", (orig) => function (...a) { return orig.apply(copy(this), a); });
    }
  }

  // --- audio: tiny stable offsets in rendered samples
  if (C.noise && self.AudioBuffer) {
    const done = new WeakSet();
    wrap(AudioBuffer.prototype, "getChannelData", (orig) => function (...a) {
      const data = orig.apply(this, a);
      if (!done.has(data)) {
        done.add(data);
        for (let i = 0; i < data.length; i += 100) data[i] += ((Math.imul(C.seed, i + 1) >>> 0) % 1000 - 500) * 1e-9;
      }
      return data;
    });
  }

  // --- WebRTC off
  if (C.noRtc) {
    for (const k of ["RTCPeerConnection", "webkitRTCPeerConnection", "RTCDataChannel", "RTCSessionDescription"]) {
      try { delete self[k]; } catch (e) { /* ignore */ }
    }
  }
})();
