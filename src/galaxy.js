/* ============================================================
   PTG GALAXY — پس‌زمینهٔ ستاره‌ای + ذرات نئونی + خوش‌آمد
   بدون کتابخانه؛ با respect به prefers-reduced-motion
   ============================================================ */
(() => {
  "use strict";
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const lightweight = matchMedia("(max-width: 760px), (pointer: coarse)").matches;

  /* ---------- DOM اولیه ---------- */
  function boot() {
    if (!document.getElementById("ptg-galaxy")) {
      const neb = document.createElement("div");
      neb.id = "ptg-galaxy";
      document.body.prepend(neb);
    }
    const old = document.getElementById("ptg-stars");
    if (old) old.remove();
    if (reduced || lightweight) return;

    if (!document.getElementById("ptg-planets")) {
      const pl = document.createElement("div");
      pl.id = "ptg-planets";
      pl.innerHTML = '<span class="ring"></span><span class="planet p1"></span><span class="planet p2"></span><span class="planet p3"></span>';
      document.body.appendChild(pl);
    }

    const cv = document.createElement("canvas");
    cv.id = "ptg-stars";
    document.body.appendChild(cv);
    const ctx = cv.getContext("2d", { alpha: true });

    let W = 0, H = 0, DPR = Math.min(2, window.devicePixelRatio || 1);
    const stars = [], dust = [];

    function resize() {
      W = cv.width = innerWidth * DPR;
      H = cv.height = innerHeight * DPR;
      cv.style.width = innerWidth + "px";
      cv.style.height = innerHeight + "px";
      seed();
    }

    function seed() {
      stars.length = 0; dust.length = 0;
      const nStars = Math.min(260, Math.round((W * H) / (DPR * DPR) / 9000));
      for (let i = 0; i < nStars; i++) {
        stars.push({
          x: Math.random() * W, y: Math.random() * H,
          r: (Math.random() * 1.5 + .3) * DPR,
          a: Math.random() * .55 + .25,
          tw: Math.random() * Math.PI * 2,
          sp: Math.random() * .018 + .004,
          drift: (Math.random() - .5) * .06 * DPR,
        });
      }
      const nDust = Math.min(26, Math.round(nStars / 10));
      for (let i = 0; i < nDust; i++) {
        dust.push({
          x: Math.random() * W, y: Math.random() * H,
          r: (Math.random() * 2.2 + 1) * DPR,
          vx: (Math.random() - .5) * .12 * DPR,
          vy: (Math.random() - .5) * .12 * DPR,
          hue: Math.random() < .5 ? 275 : 190,
        });
      }
    }

    let t = 0, raf = 0, running = true;
    function frame() {
      if (!running) return;
      t += 1;
      ctx.clearRect(0, 0, W, H);

      /* ستاره‌ها */
      for (const s of stars) {
        s.tw += s.sp;
        s.y += s.drift * .5;
        if (s.y > H + 4) { s.y = -4; s.x = Math.random() * W; }
        const alpha = s.a * (0.65 + 0.35 * Math.sin(s.tw));
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${alpha.toFixed(3)})`;
        ctx.fill();
        if (s.r > DPR * 1.35) {                 // ستاره‌های بزرگ: درخشش
          const g = ctx.createRadialGradient(s.x, s.y, 0, s.x, s.y, s.r * 6);
          g.addColorStop(0, `rgba(180,140,255,${alpha * .35})`);
          g.addColorStop(1, "transparent");
          ctx.fillStyle = g;
          ctx.beginPath(); ctx.arc(s.x, s.y, s.r * 6, 0, Math.PI * 2); ctx.fill();
        }
      }

      /* ذرات نئونی */
      for (const d of dust) {
        d.x += d.vx; d.y += d.vy;
        if (d.x < -20) d.x = W + 20; if (d.x > W + 20) d.x = -20;
        if (d.y < -20) d.y = H + 20; if (d.y > H + 20) d.y = -20;
        const g = ctx.createRadialGradient(d.x, d.y, 0, d.x, d.y, d.r * 8);
        g.addColorStop(0, `hsla(${d.hue},100%,70%,.16)`);
        g.addColorStop(1, "transparent");
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(d.x, d.y, d.r * 8, 0, Math.PI * 2); ctx.fill();
      }

      raf = requestAnimationFrame(frame);
    }

    addEventListener("resize", resize, { passive: true });
    document.addEventListener("visibilitychange", () => {
      running = !document.hidden;
      if (running) frame(); else cancelAnimationFrame(raf);
    });
    resize();
    frame();
  }

  /* ---------- افکت کلیک: موج نئونی ---------- */
  function ripple(e) {
    if (reduced || lightweight) return;
    const el = document.createElement("span");
    el.style.cssText = `position:fixed;left:${e.clientX}px;top:${e.clientY}px;width:6px;height:6px;border-radius:50%;
      pointer-events:none;z-index:998;transform:translate(-50%,-50%);
      background:radial-gradient(circle,#30f0ff,#b04cff 40%,transparent 70%);
      animation:ptgRipple .55s ease-out forwards`;
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 600);
  }

  function injectStyle() {
    if (document.getElementById("ptg-ripple-style")) return;
    const st = document.createElement("style");
    st.id = "ptg-ripple-style";
    st.textContent = "@keyframes ptgRipple{to{width:64px;height:64px;opacity:0}}";
    document.head.appendChild(st);
  }

  /* ---------- جشن ستاره‌ای هنگام برد ---------- */
  function burst() {
    if (reduced || lightweight) return;
    const wrap = document.createElement("div");
    wrap.id = "ptg-burst";
    const cx = innerWidth / 2, cy = innerHeight / 2;
    const colors = ["#ff3d7f", "#b04cff", "#30f0ff", "#ffffff", "#4c7dff"];
    for (let i = 0; i < 90; i++) {
      const s = document.createElement("span");
      s.className = "ptg-spark";
      const ang = Math.random() * Math.PI * 2;
      const dist = 120 + Math.random() * Math.min(innerWidth, 700) * .55;
      s.style.left = cx + "px"; s.style.top = cy + "px";
      s.style.background = colors[i % colors.length];
      s.style.boxShadow = `0 0 10px ${colors[i % colors.length]}`;
      s.style.setProperty("--dx", Math.cos(ang) * dist + "px");
      s.style.setProperty("--dy", Math.sin(ang) * dist + "px");
      s.style.setProperty("--dur", (.8 + Math.random() * .9) + "s");
      wrap.appendChild(s);
    }
    for (let i = 0; i < 3; i++) {
      const r = document.createElement("span");
      r.className = "ptg-ring";
      r.style.left = cx + "px"; r.style.top = cy + "px";
      r.style.animationDelay = (i * .18) + "s";
      wrap.appendChild(r);
    }
    document.body.appendChild(wrap);
    setTimeout(() => wrap.remove(), 2400);
  }
  window.PTGCelebrate = burst;

  /* ---------- اجرا ---------- */
  function start() {
    boot();
    injectStyle();
    if (!reduced && !lightweight) document.addEventListener("click", ripple, { passive: true });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
