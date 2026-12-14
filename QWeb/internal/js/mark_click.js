// JS_MARK_CLICK
// Records a real click on the document the next pre-wait reads.
// arguments[0] is true when that pre-wait reads the top document.
// A cross-origin frame cannot write there, and the mark stays local.
return (function (onTop) {
	var win = window;
	if (onTop) {
		try { if (window.top) win = window.top; } catch (e) {}
	}
	try {
		win.__xhrMon = win.__xhrMon || {};
		win.__xhrMon.watchUntil = win.performance.now();
		return true;
	} catch (e) {
		try {
			window.__xhrMon = window.__xhrMon || {};
			window.__xhrMon.watchUntil = window.performance.now();
			return true;
		} catch (e2) {
			return false;
		}
	}
})(arguments[0]);
