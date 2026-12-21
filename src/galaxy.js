/* Decorative stars, nebulae, pointer trails, and click bursts are intentionally disabled.
   Keep the celebration hook for older game flows without allocating canvases or RAF loops. */
(() => {
  "use strict";
  window.PTGCelebrate = () => {};
})();
