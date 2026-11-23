/* Praana demo store.
   Shares data between the admin panel and the app screens using the browser's localStorage.
   In the real app this is replaced by the PHP API and MySQL database. */
(function () {
  var P = 'praana.';
  var S = {
    get: function (k, def) {
      try { var v = localStorage.getItem(P + k); return v === null ? def : JSON.parse(v); } catch (e) { return def; }
    },
    set: function (k, v) {
      try { localStorage.setItem(P + k, JSON.stringify(v)); } catch (e) {}
    },
    has: function (k) {
      try { return localStorage.getItem(P + k) !== null; } catch (e) { return false; }
    },
    reset: function () {
      try {
        Object.keys(localStorage).filter(function (x) { return x.indexOf(P) === 0; })
          .forEach(function (x) { localStorage.removeItem(x); });
      } catch (e) {}
    },
    isPro: function () { return S.get('plan', 'free') === 'pro'; },
    setPlan: function (p) { S.set('plan', p); },
    /* yyyy-mm-dd for today + offset days (local time) */
    iso: function (off) {
      var d = new Date(); d.setHours(0, 0, 0, 0); d.setDate(d.getDate() + (off || 0));
      return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
    }
  };
  window.Store = S;
  /* When another tab (for example the admin panel) changes the data, refresh this page. */
  window.addEventListener('storage', function (e) {
    if (e.key === null || String(e.key).indexOf(P) === 0) location.reload();
  });
})();
