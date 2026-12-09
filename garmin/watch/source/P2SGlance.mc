import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Timer;
import Toybox.WatchUi;

(:glance)
class P2SGlance extends WatchUi.GlanceView {
    private var _fetcher as P2SFetcher;
    private var _timer as Timer.Timer or Null = null;

    function initialize() {
        GlanceView.initialize();
        _fetcher = new P2SFetcher(method(:onFetched));
    }

    function onShow() as Void {
        if (P2SData.stale(30)) {  // at most one request per 30 s
            _fetcher.start();
        }
        if (_timer == null) {
            var t = new Timer.Timer();
            t.start(method(:onTick), 30000, true);  // refresh while the glance is visible
            _timer = t;
        }
    }

    function onHide() as Void {
        var t = _timer;
        if (t != null) {
            t.stop();
            _timer = null;
        }
    }

    function onTick() as Void {
        _fetcher.start();  // onFetched redraws; remaining time is recomputed from the cache age
    }

    function onFetched() as Void {
        WatchUi.requestUpdate();
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        var h = dc.getHeight();
        var left = Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER;

        var w = dc.getWidth();
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.drawText(0, h * 22 / 100, Graphics.FONT_GLANCE, P2SData.str(Rez.Strings.AppName), left);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        var d = P2SData.data();
        var st = P2SData.stateOf(d);
        if (st.equals("running") && P2SData.error() == null) {
            drawRunning(dc, h * 58 / 100, P2SData.attrs(d));
        } else {
            dc.drawText(0, h * 58 / 100, Graphics.FONT_GLANCE, P2SData.glanceLine(), left);
        }

        // horizontal progress bar along the bottom
        var p = d != null ? P2SData.num(P2SData.attrs(d), "pct") : null;
        if (st.equals("finish")) {
            p = 100;
        }
        if (p == null) {
            return;
        }
        var bh = 6;
        var by = h - bh - 2;
        dc.setColor(0x404040, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(0, by, w, bh, bh / 2);
        var fw = w * (p > 100 ? 100 : p) / 100;
        if (fw > 0) {
            dc.setColor(P2SData.stateColor(st), Graphics.COLOR_TRANSPARENT);
            dc.fillRoundedRectangle(0, by, fw < bh ? bh : fw, bh, bh / 2);
        }
    }

    //! [hourglass] 1:18  [clock] 16:00 -- the finish time is left out when it does not fit.
    private function drawRunning(dc as Graphics.Dc, cy as Number, a as Dictionary) as Void {
        var f = Graphics.FONT_GLANCE;
        var s = dc.getFontHeight(f) * 7 / 10;
        var gap = s / 3;
        var rem = P2SData.fmtClock(P2SData.remNow(a));
        var end = P2SData.fmtEnd(P2SData.text(a, "end"));
        var x = s + gap;
        var total = x + dc.getTextWidthInPixels(rem, f);
        var withEnd = end.length() > 0
            && total + gap * 2 + s + gap + dc.getTextWidthInPixels(end, f) <= dc.getWidth();
        var left = Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER;
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        hourglass(dc, 0, cy - s / 2, s);
        dc.drawText(x, cy, f, rem, left);
        if (withEnd) {
            x = total + gap * 2;
            clock(dc, x, cy - s / 2, s);
            dc.drawText(x + s + gap, cy, f, end, left);
        }
    }

    private function hourglass(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        var w = s * 3 / 4;
        x += (s - w) / 2;
        var m = x + w / 2;
        dc.setPenWidth(2);
        dc.drawLine(x, y, x + w, y);
        dc.drawLine(x, y + s - 1, x + w, y + s - 1);
        dc.fillPolygon([[x + 1, y + 2], [x + w - 1, y + 2], [m, y + s / 2 - 1]]);
        dc.fillPolygon([[m, y + s / 2 + 1], [x + w - 1, y + s - 3], [x + 1, y + s - 3]]);
        dc.setPenWidth(1);
    }

    private function clock(dc as Graphics.Dc, x as Number, y as Number, s as Number) as Void {
        var r = s / 2 - 1;
        var cx = x + s / 2;
        var cy = y + s / 2;
        dc.setPenWidth(2);
        dc.drawCircle(cx, cy, r);
        dc.drawLine(cx, cy, cx, cy - r * 3 / 4);
        dc.drawLine(cx, cy, cx + r / 2, cy);
        dc.setPenWidth(1);
    }
}
