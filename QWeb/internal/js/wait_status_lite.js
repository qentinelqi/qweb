// JS_STATUS_LITE
// Lightweight status (no spinner logic here anymore)
return (function (quietMs) {
	var ready = (document.readyState === "complete");

	var jqActive = null;
	try {
		if (typeof jQuery !== "undefined" && jQuery && typeof jQuery.active === "number") jqActive = jQuery.active;
	} catch(e){}

	var pending = 0, last = performance.now(), watchUntil = 0;
	try {
		pending = (window.__xhrMon && typeof window.__xhrMon.pending === "number") ? window.__xhrMon.pending : 0;
		last    = (window.__xhrMon && window.__xhrMon.lastMutationTs) ? window.__xhrMon.lastMutationTs : last;
		if (window.__xhrMon && typeof window.__xhrMon.watchUntil === "number") watchUntil = window.__xhrMon.watchUntil;
	} catch(e){}

	var now = performance.now();
	var domQuiet = (now - last) >= (quietMs || 400);
	var networkIdle = (pending === 0) && (jqActive === null || jqActive === 0);
	var idle = ready && networkIdle && domQuiet;
	// Age of the last real click. null when no click has been marked.
	// Compared with RenderWait by the Python wait: while it is younger than that,
	// and no request has followed the click, the wait keeps polling.
	var watchAgeMs = watchUntil > 0 ? (now - watchUntil) : null;

	return {
		idle: idle,
		ready: ready,
		networkIdle: networkIdle,
		domQuiet: domQuiet,
		pending: pending,
		jqActive: jqActive,
		watchAgeMs: watchAgeMs
	};
})(arguments[0]);
